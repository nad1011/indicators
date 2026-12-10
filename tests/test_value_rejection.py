from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False, late=False, start=None):
    rows = [(100, 100.4, 99.6, 100)] * 20
    rows += (
        [(98.5, 98.8, 98.1, 98.2), (98.3, 98.6, 97.9, 98.5)] if late else [(98.3, 98.6, 97.7, 98.5)]
    )
    bars = candles(rows, "M5", **(dict(start=start) if start else {}))
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_mirrored_initial_wick_rejection_prior_reference_atr_whole_stop_and_prefix(short):
    from indicators.value_rejection import RejectionRule, scan

    bars = sample(short)
    result = scan(bars, SPEC, RejectionRule())
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    e = s.details["value_stretch"]
    assert e["mean"] == 100
    assert e["atr"] == pytest.approx(0.8)
    assert e["boundary"] == pytest.approx(101.6 if short else 98.4)
    assert e["reference_last_close"] == bars[-1].open_time
    assert s.stop_loss == pytest.approx(102.5 if short else 97.5)
    assert s.take_profit == pytest.approx(100)
    assert s.details["m5_structure"]["broken"]["formed_at"] == bars[-1].close_time
    future = candles([(100, 104, 96, 100)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, SPEC, RejectionRule())
    assert result["setups"] == [
        s for s in full["setups"] if s.inversion_time <= bars[-1].close_time
    ]
    assert result["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


@pytest.mark.parametrize("short", [False, True])
def test_later_confirmation_keeps_frozen_boundary_and_entire_sweep_leg(short):
    from indicators.value_rejection import RejectionRule, scan

    bars = sample(short, late=True)
    out = scan(bars, SPEC, RejectionRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.details["value_stretch"]["known_at"] == bars[-2].close_time
    assert s.details["value_stretch"]["last_attempt"] == bars[-1].close_time
    assert s.details["atr_inversion"] == pytest.approx(0.8)
    r = s.details["stop_regions"]["regional"]
    assert (r["low"], r["high"]) == ((101.2, 102.1) if short else (97.9, 98.8))


def test_first_room_failure_is_consumed_no_later_retry():
    from indicators.value_rejection import RejectionRule, scan

    bars = sample()
    future = candles([(98.3, 98.6, 97.7, 98.5)] * 3, "M5", start=bars[-1].close_time)
    out = scan(bars + future, SPEC, RejectionRule(target_r=2.25))
    assert not out["setups"]
    assert sum(d["reason"] == "insufficient_reference_value_room" for d in out["decisions"]) == 1


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize(
    "changes",
    [dict(open=98.45), dict(low=98.1), dict(high=99.4), dict(open=98.2, close=98.4)],
    ids=["weak_body", "short_wick", "poor_close_location", "no_tick_reclaim"],
)
def test_each_rejection_shape_gate_blocks_source(short, changes):
    from indicators.value_rejection import RejectionRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], **changes)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    out = scan(bars, SPEC, RejectionRule())
    assert any(d["reason"] == "boundary_sweep_observed" for d in out["decisions"])
    assert not out["setups"]


def test_known_value_touch_and_two_sided_sweep_never_create_source():
    from indicators.value_rejection import RejectionRule, scan

    bars = sample(late=True)
    touched = bars[:-1] + [replace(bars[-1], high=100.1)]
    out = scan(touched, SPEC, RejectionRule())
    assert not out["setups"]
    assert any(d["reason"] == "value_touched_before_confirmation" for d in out["decisions"])
    both = sample()[:-1] + [replace(sample()[-1], high=102)]
    out = scan(both, SPEC, RejectionRule())
    assert not out["setups"]
    assert any(d["reason"] == "two_sided_boundary_sweep" for d in out["decisions"])


def test_gap_clears_reference_and_long_only_blocks_short():
    from indicators.value_rejection import RejectionRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars, SPEC, RejectionRule())["setups"]
    assert not scan(sample(True), SPEC, RejectionRule(long_only=True))["setups"]


@pytest.mark.parametrize(
    "start", [datetime(2026, 1, 5, 12, 50, tzinfo=UTC), datetime(2026, 7, 6, 11, 50, tzinfo=UTC)]
)
def test_cash_source_clock_uses_dst_without_erasing_lock(start):
    from indicators.value_rejection import RejectionRule, scan

    assert scan(sample(start=start), SPEC, RejectionRule(cash_only=True))["setups"]
    assert not scan(sample(start=start - timedelta(hours=2)), SPEC, RejectionRule(cash_only=True))[
        "setups"
    ]


def test_new_value_regime_requires_twenty_fully_new_reference_bars_then_new_structure():
    from indicators.value_rejection import RejectionRule, scan

    bars = sample(late=True)[:-1]
    future = candles([(90, 90.4, 89.6, 90)] * 26, "M5", start=bars[-1].close_time)
    end = future[-1].close_time
    new = candles([(88.3, 88.6, 87.7, 88.5)], "M5", start=end)
    out = scan(bars + future + new, SPEC, RejectionRule())
    refresh = [d for d in out["decisions"] if d["reason"] == "new_value_reference_reset"]
    assert refresh
    assert refresh[0]["reference_first_open"] > refresh[0]["last_attempt"]
    assert refresh[0]["known_at"] >= refresh[0]["last_attempt"] + timedelta(minutes=100)
    assert len(out["setups"]) == 1
    assert out["setups"][0].inversion_time == new[-1].close_time
    assert out["setups"][0].details["value_stretch"]["mean"] == 90


def test_shared_account_checks_actual_executable_room_with_new_source_contract():
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.value_rejection import RejectionRule, scan
    from indicators.value_reversion_account import simulate

    bars = sample()
    setup = scan(bars, SPEC, RejectionRule())["setups"][0]
    future = candles([(98.4, 98.6, 98.3, 98.5)], "M5", start=setup.inversion_time)
    out = simulate(
        [setup],
        CandleSeries(bars + future),
        SPEC,
        Costs(),
        None,
        campaign=True,
        target_r=1.5,
        stop_mode="regional",
        minimum_extension_r=1,
        be_mode="liquidity",
    )
    assert len(out["trades"]) == 1
    assert out["trades"][0]["planned_risk_money"] <= 100
    denied = simulate(
        [setup],
        CandleSeries(bars + future),
        SPEC,
        Costs(spread_points=1.52),
        None,
        campaign=True,
        target_r=1.5,
        stop_mode="regional",
        minimum_extension_r=1,
        be_mode="liquidity",
    )
    assert not denied["trades"]
    assert denied["entry_decisions"][0]["reason"] == "insufficient_executable_value_room"
