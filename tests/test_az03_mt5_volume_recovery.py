"""Recover only volume-only latches, with full archive and manual-position reconciliation."""

import json
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_clock_recovery import recovery_objects
from test_az03_mt5_execution import NOW

from az03_mt5.feed import Archive, BarRevisionError
from az03_mt5.state import StateStore
from indicators.domain import Candle


def objects(tmp_path):
    from datetime import timedelta

    api, config, store = recovery_objects(tmp_path)
    archive = Archive(tmp_path / "feed.sqlite")
    bars = [
        Candle("NAS100", tf, NOW - delta, 100, 102, 99, 101, 20, 0.1)
        for tf, delta in (("M5", timedelta(minutes=5)), ("H1", timedelta(hours=1)))
    ]
    archive.append(bars)
    with pytest.raises(BarRevisionError) as error:
        archive.append([replace(bars[0], volume=21)])
    store.data["halt"] = str(error.value)
    store.save()
    api.TIMEFRAME_M5, api.TIMEFRAME_H1 = "M5", "H1"
    rows = {
        b.timeframe: [
            dict(
                time=b.open_time.timestamp() + 10800,
                open=b.open,
                high=b.high,
                low=b.low,
                close=b.close,
                tick_volume=21,
                spread=10,
            )
        ]
        for b in bars
    }
    api.copy_rates_range = lambda symbol, tf, start, end: rows[tf]
    api.positions = [
        NS(
            ticket=50,
            identifier=500,
            symbol="NAS100",
            magic=99,
            type=0,
            volume=1,
            price_open=100,
            sl=95,
            tp=112,
        )
    ]
    return api, config, store, archive, rows


def test_volume_recovery_preserves_manual_position_archive_and_entire_other_state(tmp_path):
    from az03_mt5.readiness import recover_volume_halt

    api, config, store, archive, _ = objects(tmp_path)
    before, bars = dict(store.data), archive.bars("M5") + archive.bars("H1")
    out = recover_volume_halt(api, config, tmp_path, NOW, archive, clock=lambda: NOW)
    assert out["recovered"]
    assert StateStore(store.path).data == before | {"halt": None}
    assert archive.bars("M5") + archive.bars("H1") == bars
    saved = json.loads((tmp_path / "volume-halt-recovery.json").read_text())
    assert saved["archive_check"]["M5"]["volume_changes"] == 1
    assert saved["archive_check"]["H1"]["volume_changes"] == 1
    assert len(saved["manual_positions"]) == 1
    assert api.positions[0].sl == 95 and api.positions[0].tp == 112 and not api.sent


@pytest.mark.parametrize(
    "problem",
    [
        "price",
        "spread",
        "missing",
        "duplicate",
        "extra_native_bar",
        "second_extra_native_bar",
        "second_price",
        "second_position",
        "intent",
        "amendment",
        "position",
        "bot_position",
        "order",
        "foreign_halt",
        "missing_evidence",
        "new_bot_deal",
        "foreign_account",
        "offset",
        "expired",
    ],
)
def test_volume_recovery_refuses_other_uncertainty(tmp_path, problem):
    from az03_mt5.readiness import recover_volume_halt

    api, config, store, archive, rows = objects(tmp_path)
    if problem == "price":
        rows["M5"][0]["close"] = 101.1
    if problem == "spread":
        rows["H1"][0]["spread"] = 11
    if problem == "missing":
        rows["M5"] = []
    if problem == "duplicate":
        rows["H1"] *= 2
    if problem in ("extra_native_bar", "second_extra_native_bar"):
        earlier = replace(archive.bars("M5")[0], open_time=NOW - timedelta(minutes=15))
        archive.append([earlier])
        rows["M5"].insert(0, dict(rows["M5"][0], time=earlier.open_time.timestamp() + 10800))
        if problem == "extra_native_bar":
            rows["M5"].insert(1, dict(rows["M5"][0], time=rows["M5"][0]["time"] + 300))
    if problem in ("intent", "amendment", "position"):
        store.data[problem] = {"uncertain": True}
    if problem == "bot_position":
        api.positions[0].magic = config["magic"]
    if problem == "order":
        api.orders_get = lambda: [NS(ticket=1)]
    if problem == "foreign_halt":
        store.data["halt"] = "completed bar revision; fields=close"
    if problem == "missing_evidence":
        import sqlite3

        with sqlite3.connect(archive.path) as db:
            db.execute("DELETE FROM revisions")
    if problem == "new_bot_deal":
        api.history_deals_get = lambda *a: [NS(magic=config["magic"], symbol="NAS100")]
    if problem == "foreign_account":
        api.account_info = lambda: NS(login=8, server="test")
    if problem == "offset":
        config["verified_live_offset"] = 2
    if problem == "expired":
        config["readiness_expires"] = NOW.isoformat()
    if problem in ("second_price", "second_position", "second_extra_native_bar"):
        reads = 0

        def read(symbol, tf, start, end):
            nonlocal reads
            reads += 1
            if reads == 3:
                if problem == "second_price":
                    rows[tf][0]["high"] = 103
                elif problem == "second_extra_native_bar":
                    rows[tf].insert(1, dict(rows[tf][0], time=rows[tf][0]["time"] + 300))
                else:
                    api.positions[0].sl = 96
            return rows[tf]

        api.copy_rates_range = read
    store.save()
    before = dict(store.data)
    try:
        result = recover_volume_halt(api, config, tmp_path, NOW, archive, clock=lambda: NOW)
        assert not result["recovered"]
    except ValueError:
        pass
    assert StateStore(store.path).data == before and not api.sent


def test_verify_report_never_claims_clear_when_recovery_refused(tmp_path, monkeypatch, capsys):
    import sys

    from test_az03_mt5_execution import Terminal, live_config

    import az03_mt5.runtime as runtime
    from az03_mt5.state import atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    store = StateStore(tmp_path / "state.json")
    store.data["halt"] = "retained data uncertainty"
    store.save()
    monkeypatch.setattr(runtime, "verify", lambda *a: ({}, {}))
    monkeypatch.setattr(runtime, "preflight", lambda *a: {"blockers": []})
    monkeypatch.setattr(runtime, "refresh_calendar", lambda *a: live_config()["calendar"])
    for name in (
        "recover_clock_halt",
        "recover_binding_halt",
        "recover_feed_halt",
        "recover_volume_halt",
    ):
        monkeypatch.setattr(runtime, name, lambda *a: {"recovered": False})
    runtime.main(["verify", "--home", str(tmp_path)])
    report = json.loads(capsys.readouterr().out)
    assert report["blockers"] == ["durable_halt: retained data uncertainty"]
    assert StateStore(store.path).data["halt"] == "retained data uncertainty" and not api.sent
