from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest

NOW = datetime(2026, 10, 14, 11, tzinfo=UTC)
MIDNIGHT = datetime(2026, 10, 14, tzinfo=UTC).timestamp()


@pytest.mark.parametrize("reason", [
    "midnight open exposure; dashboard equity baseline required",
    "local UTC disagrees with external reference",
])
def test_verify_failure_returns_structured_blocker_without_changing_authority(
    tmp_path, monkeypatch, capsys, reason
):
    import json
    import sys

    from test_az03_mt5_execution import Terminal, live_config

    import az03_mt5.runtime as runtime
    from az03_mt5.state import StateStore, atomic_json

    api = Terminal()
    api.initialize = lambda **kw: True
    api.shutdown = lambda: None
    monkeypatch.setitem(sys.modules, "MetaTrader5", api)
    atomic_json(tmp_path / "config.json", live_config())
    atomic_json(tmp_path / "readiness.json", {"old": "evidence"})
    store = StateStore(tmp_path / "state.json")
    store.data["halt"] = "account binding changed"
    store.save()
    protected = {
        name: (tmp_path / name).read_bytes()
        for name in ("config.json", "readiness.json", "state.json")
    }

    def fail(*args):
        raise ValueError(reason)

    monkeypatch.setattr(runtime, "verify", fail)
    assert runtime.main(["verify", "--home", str(tmp_path)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["blockers"] == [reason]
    assert report["verification"] == "failed"
    assert json.loads((tmp_path / "preflight.json").read_text()) == report
    for name, before in protected.items():
        assert (tmp_path / name).read_bytes() == before
    assert not api.sent


@pytest.mark.parametrize("expiry", ["readiness_expires", "daily_end"])
def test_entry_verification_expires_during_state_save_cannot_send(tmp_path, expiry):
    from test_az03_mt5_execution import NOW as entry_now
    from test_az03_mt5_execution import objects

    api, store, executor, setup, plan = objects(tmp_path, "live")
    current = entry_now
    executor.clock = lambda: current
    executor.config.update(
        readiness_required=True,
        readiness_expires=(entry_now + timedelta(hours=1)).isoformat(),
    )
    executor.config[expiry] = (entry_now + timedelta(seconds=1)).isoformat()
    original_save = store.save

    def delayed_save():
        nonlocal current
        original_save()
        current = entry_now + timedelta(seconds=2)

    store.save = delayed_save
    executor.enter(setup, plan, entry_now)
    assert not api.sent
    assert store.data["intent"] is None


def test_amendment_verification_expires_during_state_save_cannot_send(tmp_path):
    from test_az03_mt5_execution import NOW as entry_now
    from test_az03_mt5_execution import objects

    api, store, executor, setup, _ = objects(tmp_path, "live")
    current = entry_now
    executor.clock = lambda: current
    executor.config.update(
        readiness_required=True,
        readiness_expires=(entry_now + timedelta(seconds=1)).isoformat(),
    )
    store.data["position"] = dict(
        ticket=42,
        setup=setup,
        entry=100,
        initial_sl=94,
        active_sl=94,
        tp=113.5,
        at=entry_now,
        earned=True,
        pending_sl=95,
    )
    api.positions = [
        NS(
            ticket=42,
            magic=420225,
            symbol="NAS100",
            type=0,
            price_open=100,
            volume=1,
            sl=94,
            tp=113.5,
            swap=0,
        )
    ]
    original_save = store.save

    def delayed_save():
        nonlocal current
        original_save()
        current = entry_now + timedelta(seconds=2)

    store.save = delayed_save
    executor.amend(42, 95, 113.5, entry_now)
    assert not api.sent
    assert store.data["halt"] == "readiness_expired"


def deal(ticket, clock, type=2, profit=0, volume=0, position=0, entry=0, **extra):
    return NS(
        ticket=ticket,
        time=clock,
        time_msc=int(clock * 1000),
        type=type,
        profit=profit,
        volume=volume,
        position_id=position,
        entry=entry,
        commission=0,
        swap=0,
        fee=0,
        symbol="NAS100" if type in (0, 1) else "",
        comment="",
        **extra,
    )


def history():
    return [
        deal(1, MIDNIGHT - 864000, profit=100000),
        deal(2, MIDNIGHT - 2000, type=0, volume=1, position=10),
        deal(3, MIDNIGHT - 1000, type=1, volume=1, position=10, entry=1, profit=28.95),
        deal(4, MIDNIGHT + 3600, type=0, volume=1, position=11),
        deal(5, MIDNIGHT + 4000, type=1, volume=1, position=11, entry=1, profit=-2029.82),
    ]


def test_flat_midnight_complete_history_derives_true_baseline_not_current_balance():
    from az03_mt5.readiness import daily_baseline

    out = daily_baseline(history(), 97999.13, [], NOW, 3, 100000)
    assert out["daily_baseline"] == 100028.95
    assert out["daily_loss_limit"] == 3000.8685
    assert out["daily_floor"] == 97028.0815
    assert out["daily_start"] == "2026-10-13T21:00:00+00:00"
    assert out["daily_end"] == "2026-10-14T21:00:00+00:00"


def test_baseline_refuses_carry_open_midnight_incomplete_or_duplicate_history():
    from az03_mt5.readiness import daily_baseline

    for rows in (
        history()[1:],
        history() + [history()[1]],
        [r for r in history() if r.ticket != 3],
        [
            deal(1, MIDNIGHT - 864000, profit=100000),
            deal(2, MIDNIGHT - 1000, type=0, volume=1, position=10),
            deal(3, MIDNIGHT + 1000, type=1, volume=1, position=10, entry=1, profit=-2000.87),
        ],
    ):
        with pytest.raises(ValueError):
            daily_baseline(rows, 97999.13, [], NOW, 3, 100000)
    with pytest.raises(ValueError, match="reconcile"):
        daily_baseline(history(), 97999.14, [], NOW, 3, 100000)


def test_cost_reserve_includes_week_financing_and_observed_stop_slippage():
    from az03_mt5.readiness import cost_snapshot

    spec = NS(
        point=0.01,
        trade_tick_size=0.01,
        swap_mode=1,
        swap_long=-357.5,
        swap_short=-343.8,
        swap_rollover3days=5,
        trade_tick_value_loss=0.01,
        trade_tick_value_profit=0.01,
    )
    api = NS(
        ORDER_TYPE_BUY=0,
        ORDER_TYPE_SELL=1,
        order_calc_profit=lambda side, symbol, lot, entry, end: (
            (end - entry) * (1 if side == 0 else -1) * lot
        ),
    )
    rows = history()
    rows[-1].price = 30000
    rows[-1].comment = "[sl 30016.77]"
    out = cost_snapshot(api, spec, rows, 30000)
    assert out["commission_round_trip_per_lot"] == 0
    assert out["seven_day_financing_reserve_per_lot"] == 25.025
    assert out["observed_stop_slippage_points"] == 16.77
    assert out["reserve_per_lot"] == 42
    spec.swap_mode = 4
    with pytest.raises(ValueError):
        cost_snapshot(api, spec, rows, 30000)


def test_clock_evidence_rejects_disagreement_cache_and_slow_response():
    from az03_mt5.readiness import validate_clock_samples

    a = dict(
        start=NOW.isoformat(),
        end=(NOW + timedelta(seconds=0.3)).isoformat(),
        remote=NOW.isoformat(),
        age=None,
        source="cloudflare",
    )
    b = a | dict(source="google")
    assert validate_clock_samples([a, b], NOW + timedelta(seconds=1))["verified"]
    for other in (
        b | dict(remote=(NOW - timedelta(seconds=10)).isoformat()),
        b | dict(age="20"),
        b | dict(end=(NOW + timedelta(seconds=8)).isoformat()),
    ):
        with pytest.raises(ValueError):
            validate_clock_samples([a, other], NOW)


def test_readiness_expiry_blocks_entry():
    from test_az03_mt5_risk import account, config

    from az03_mt5.guards import entry_guard
    from az03_mt5.readiness import readiness_guard

    c = config() | dict(
        clock_confirmed=True,
        readiness_required=True,
        readiness_expires=(NOW + timedelta(hours=1)).isoformat(),
    )
    assert not readiness_guard(c, NOW)
    assert "readiness_expired" in readiness_guard(c, NOW + timedelta(hours=1))
    assert "readiness_expired" in entry_guard(c, account(), [], [], NOW + timedelta(hours=1), 0, 0)


def test_changed_verified_swap_cannot_send_entry(tmp_path):
    from test_az03_mt5_execution import NOW as entry_now
    from test_az03_mt5_execution import objects

    api, _, executor, setup, plan = objects(tmp_path, "live")
    original = api.symbol_info

    def spec(symbol):
        value = original(symbol)
        value.swap_mode = 1
        value.swap_long = -357.5
        value.swap_short = -343.8
        value.swap_rollover3days = 5
        value.trade_tick_value_profit = 0.01
        return value

    api.symbol_info = spec
    executor.config["economics_fingerprint"] = [
        1,
        -350.0,
        -343.8,
        5,
        0.01,
        0.01,
        0.01,
        0.01,
    ]
    with pytest.raises(ValueError, match="economics changed"):
        executor.enter(setup, plan, entry_now)
    assert not api.sent
