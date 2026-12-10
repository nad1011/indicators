"""Official remaining loss is dated evidence, never an unconditional baseline override."""

from datetime import datetime, timedelta
from types import SimpleNamespace as NS

import pytest
from test_az03_mt5_readiness import MIDNIGHT, NOW, deal

CONFIG = dict(login=7, server="test", program="High Stakes Summer Two-Step")


def carried_history():
    return [
        deal(1, MIDNIGHT - 864000, profit=100000),
        deal(2, MIDNIGHT - 5000, type=0, volume=1, position=9),
        deal(3, MIDNIGHT - 4000, type=1, volume=1, position=9, entry=1, profit=-2749.97),
        deal(4, MIDNIGHT - 1000, type=1, volume=.79, position=10),
        deal(5, MIDNIGHT + 1000, type=0, volume=.79, position=10, entry=1, profit=-106.95),
    ]


def evidence():
    from az03_mt5.readiness import make_daily_evidence

    return make_daily_evidence(
        CONFIG, carried_history(), 97143.08, 97143.08, NOW, 3,
        "2810.55", "97143.08", "2026-10-14",
    )


def baseline(rows=None, balance=97143.08, positions=None, now=NOW, offset=3, proof=None):
    from az03_mt5.readiness import daily_baseline

    return daily_baseline(
        rows or carried_history(), balance, positions or [], now, offset, 100000,
        official=proof if proof is not None else evidence(), binding=CONFIG,
    )


def test_official_remaining_reconciles_carry_without_claiming_measured_midnight_equity():
    out = baseline()
    assert 94332.535 <= out["daily_floor"] <= 94332.56
    assert 2810.52 <= 97143.08 - out["daily_floor"] < 2810.55
    assert out["daily_loss_limit"] == pytest.approx(out["daily_baseline"] * .03)
    assert "upper bound" in out["baseline_source"]
    assert out["official_remaining_reported"] == 2810.55
    assert out["daily_end"] == "2026-10-14T21:00:00+00:00"


@pytest.mark.parametrize("change", [
    {"native_day": "2026-10-13"},
    {"binding": CONFIG | {"login": 8}},
    {"offset": 2},
    {"equity": 97144.08},
    {"ledger_sha256": "wrong"},
    {"deal_count": 4},
    {"remaining": "nan"},
    {"remaining": "-1"},
    {"remaining": "9000"},
    {"recorded_utc": (NOW + timedelta(seconds=1)).isoformat()},
])
def test_bad_or_foreign_proof_cannot_unlock_carry(change):
    with pytest.raises(ValueError):
        baseline(proof=evidence() | change)


def test_same_day_proof_survives_later_trades_but_not_changed_prior_history():
    proof = evidence()
    rows = carried_history() + [
        deal(6, (NOW + timedelta(hours=6)).timestamp(), type=0, volume=1, position=11),
        deal(7, (NOW + timedelta(hours=7)).timestamp(), type=1, volume=1,
             position=11, entry=1, profit=-100),
    ]
    out = baseline(rows, balance=97043.08, now=NOW + timedelta(hours=5), proof=proof)
    assert out["daily_floor"] == baseline(proof=proof)["daily_floor"]
    rows[0].profit += 1
    with pytest.raises(ValueError):
        baseline(rows, balance=97044.08, now=NOW + timedelta(hours=5), proof=proof)


def test_deals_and_live_positions_still_must_reconcile_with_official_proof():
    with pytest.raises(ValueError, match="reconcile"):
        baseline(balance=97144.08)
    with pytest.raises(ValueError, match="reconcile"):
        baseline(positions=[type("P", (), dict(ticket=99, volume=1, type=0))()])


@pytest.mark.parametrize("equity,day,remaining", [
    ("97144.08", "2026-10-14", "2810.55"),
    ("97143.08", "2026-10-13", "2810.55"),
    ("97143.08", "2026-10-14", "2810.555"),
])
def test_new_evidence_requires_reported_equity_and_day_match(equity, day, remaining):
    from az03_mt5.readiness import make_daily_evidence

    with pytest.raises(ValueError):
        make_daily_evidence(
            CONFIG, carried_history(), 97143.08, 97143.08, NOW, 3,
            remaining, equity, day,
        )


def verify_objects(monkeypatch, now=NOW):
    import az03_mt5.readiness as ready

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(ready, "datetime", Clock)
    monkeypatch.setattr(ready, "clock_evidence", lambda: {"verified": True})
    monkeypatch.setattr(ready, "cost_snapshot", lambda *a: {
        "reserve_per_lot": 42, "economics_fingerprint": [1],
    })
    account = NS(login=7, server="test", currency="USD", margin_mode=2,
                 balance=97143.08, equity=97143.08)
    api = NS(
        account_info=lambda: account, positions_get=lambda: [], orders_get=lambda: [],
        symbol_info_tick=lambda s: NS(time=now.timestamp() + 10800, ask=30000),
        symbol_info=lambda s: NS(), history_deals_get=lambda *a: carried_history(),
    )
    config = CONFIG | {"initial_balance": 100000}
    archive = NS(bars=lambda tf: [NS(open_time=now)])
    return ready, api, config, archive


def test_verify_accepts_then_reuses_dated_official_evidence(monkeypatch):
    ready, api, config, archive = verify_objects(monkeypatch)
    values, report = ready.verify(api, config, archive, official=dict(
        remaining="2810.55", equity="97143.08", native_day="2026-10-14",
    ))
    assert report["daily_evidence"]["source"] == "The5ers dashboard; user reported"
    config.update(values)
    repeated, _ = ready.verify(api, config, archive)
    assert repeated["daily_floor"] == values["daily_floor"]


def test_old_evidence_does_not_replace_next_days_flat_midnight_ledger(monkeypatch):
    ready, api, config, archive = verify_objects(monkeypatch, NOW + timedelta(days=1))
    config["the5ers_daily_evidence"] = evidence()
    values, report = ready.verify(api, config, archive)
    assert values["daily_baseline"] == 97143.08
    assert values["the5ers_daily_evidence"] is None
    assert report["daily_evidence"] is None


def test_reusing_proof_allows_quote_equity_changes_with_same_ledger_and_exposure(monkeypatch):
    ready, api, config, archive = verify_objects(monkeypatch, NOW + timedelta(hours=2))
    config["the5ers_daily_evidence"] = evidence()
    initial = api.account_info()
    initial.equity = 97150
    samples = iter([initial, NS(**(vars(initial) | {"equity": 97151}))])
    api.account_info = lambda: next(samples)
    api.positions_get = lambda: [NS(ticket=11, type=0, volume=1)]
    api.history_deals_get = lambda *a: carried_history() + [
        deal(6, (NOW + timedelta(hours=4)).timestamp(), type=0, volume=1, position=11),
    ]
    values, _ = ready.verify(api, config, archive)
    assert values["daily_floor"] == baseline()["daily_floor"]


@pytest.mark.parametrize("issue", ["position", "order", "account_changed"])
def test_new_official_import_requires_stable_bound_flat_account(monkeypatch, issue):
    ready, api, config, archive = verify_objects(monkeypatch)
    if issue == "position":
        api.positions_get = lambda: [NS(ticket=10, type=0, volume=1)]
    if issue == "order":
        api.orders_get = lambda: [NS(ticket=10)]
    if issue == "account_changed":
        original = api.account_info()
        samples = iter([original, NS(**(vars(original) | {"balance": 97100}))])
        api.account_info = lambda: next(samples)
    with pytest.raises(ValueError):
        ready.verify(api, config, archive, official=dict(
            remaining="2810.55", equity="97143.08", native_day="2026-10-14",
        ))


def test_cli_routes_explicit_report_without_changing_authority_on_failure(
    tmp_path, monkeypatch, capsys
):
    import json
    import sys

    from test_az03_mt5_execution import Terminal, live_config

    import az03_mt5.runtime as runtime
    from az03_mt5.state import atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    before = (tmp_path / "config.json").read_bytes()
    received = []

    def fail(*args, official=None):
        received.append(official)
        raise ValueError("test blocked import")

    monkeypatch.setattr(runtime, "verify", fail)
    assert runtime.main([
        "verify", "--home", str(tmp_path), "--the5ers-remaining", "2810.55",
        "--the5ers-equity", "97143.08", "--the5ers-day", "2026-10-14",
    ]) == 1
    assert received == [dict(remaining="2810.55", equity="97143.08", native_day="2026-10-14")]
    assert json.loads(capsys.readouterr().out)["blockers"] == ["test blocked import"]
    assert (tmp_path / "config.json").read_bytes() == before
    assert not api.sent


@pytest.mark.parametrize("args", [
    ["verify", "--the5ers-remaining", "2810.55"],
    ["live", "--the5ers-remaining", "2810.55", "--the5ers-equity", "97143.08",
     "--the5ers-day", "2026-10-14"],
])
def test_official_arguments_require_complete_explicit_verify(args):
    from az03_mt5.runtime import main

    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2
