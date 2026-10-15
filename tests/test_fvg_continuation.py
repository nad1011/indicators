from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_ict_sweep_fvg import fixture

from indicators.fvg_continuation import ContinuationRule, entry_reason, scan


def sample(timing="before_formation", midpoint=False, short=False):
    bars, context = fixture()
    if timing == "pullback":
        bars[22] = replace(bars[22], low=99)
        bars[25] = replace(bars[25], low=98.9)
    if midpoint:
        bars[25] = replace(bars[25], open=102, close=104)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        context = [c | dict(direction="short", protected_level=110) for c in context]
    return bars, context


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("timing", ["before_formation", "pullback"])
@pytest.mark.parametrize("depth", ["near", "midpoint"])
def test_both_sweep_timings_and_depths_create_real_closed_bar_continuation(short, timing, depth):
    bars, context = sample(timing, short=short)
    result = scan(bars, context, SPEC, ContinuationRule(timing, depth))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.inversion_time == bars[25].close_time
    assert setup.sweep_time == bars[22 if timing == "before_formation" else 25].close_time
    assert setup.fvg_time == bars[24].close_time
    assert setup.mss_time is None
    assert setup.entry == bars[25].close
    p = setup.details["ict_pattern"]
    assert p["family"] == "fvg_continuation"
    assert p["entry_type"] == "completed_retest_then_next_open"
    assert p["reclaim_level"] == (
        (106 if not short else 94) if depth == "near" else 103.5 if not short else 96.5
    )
    assert (
        p["sweep"]["level"]["known_at"]
        <= bars[22 if timing == "before_formation" else 25].open_time
    )
    assert setup.details["stop_regions"]["pullback"]["low"] == bars[25].low


def test_fvg_continuation_does_not_require_breaking_opposite_m5_swing():
    bars, context = sample()
    bars[23] = replace(bars[23], high=104.8, close=104)
    bars[24] = replace(bars[24], open=104, high=104.9, low=103, close=104.5)
    bars[25] = replace(bars[25], open=102, high=104.5, low=101.5, close=104)
    result = scan(bars[:26], context, SPEC, ContinuationRule())
    assert len(result["setups"]) == 1
    assert all(b.close < 105 for b in bars[:26])


def test_midpoint_can_confirm_before_price_reclaims_near_edge():
    bars, context = sample(midpoint=True)
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []
    result = scan(bars[:26], context, SPEC, ContinuationRule(entry_depth="midpoint"))
    assert len(result["setups"]) == 1 and result["setups"][0].entry == 104


def test_missing_sweep_or_wrong_timing_rejects_without_fallback():
    bars, context = sample()
    assert scan(bars[:26], context, SPEC, ContinuationRule("pullback"))["setups"] == []
    bars[22] = replace(bars[22], low=99)
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []
    assert scan(bars[:26], context, SPEC, ContinuationRule("pullback"))["setups"] == []


def test_strict_far_edge_close_or_gap_invalidates_pending_fvg():
    bars, context = sample()
    bars[25] = replace(bars[25], low=100, close=100.99)
    bars[26] = replace(bars[26], low=100, open=100.99)
    assert scan(bars, context, SPEC, ContinuationRule())["setups"] == []
    bars, context = sample()
    bars[25] = replace(bars[25], open_time=bars[25].open_time + timedelta(minutes=5))
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []


def test_opposite_stale_missing_or_future_h1_rejects():
    bars, context = sample()
    for events in (
        [],
        [c | dict(direction="short") for c in context],
        [c | dict(structure_known_at=c["observed_at"] - timedelta(hours=25)) for c in context],
        [c | dict(observed_at=c["observed_at"] + timedelta(days=1)) for c in context],
    ):
        assert scan(bars, events, SPEC, ContinuationRule())["setups"] == []


def test_prefix_and_future_prices_context_cannot_change_known_signals():
    bars, context = sample()
    expected = scan(bars[:26], context, SPEC, ContinuationRule())
    assert scan(bars, context, SPEC, ContinuationRule())["setups"] == expected["setups"]
    bars[-1] = replace(bars[-1], high=200, low=1, close=1)
    assert scan(bars, context, SPEC, ContinuationRule())["setups"] == expected["setups"]


def test_public_reason_has_no_mss_claim_and_shows_actual_fill():
    bars, context = sample()
    setup = scan(bars, context, SPEC, ContinuationRule())["setups"][0]
    note = entry_reason(setup, 107.25)
    assert "FVG tiếp diễn" in note and "MSS" not in note and "IFVG" not in note
    assert "107.25" in note and "open M5" in note


def test_invalid_rules_and_unordered_bars_reject():
    with pytest.raises(ValueError, match="declared"):
        ContinuationRule("future")
    bars, context = sample()
    with pytest.raises(ValueError, match="ordered"):
        scan(bars[::-1], context, SPEC, ContinuationRule())


def test_duplicate_h1_snapshots_reject_instead_of_arbitrary_tie_selection():
    bars, context = sample()
    with pytest.raises(ValueError, match="unique"):
        scan(bars, [context[0], context[0], *context[1:]], SPEC, ContinuationRule())


def test_two_sided_sweep_cancels_existing_pending_zone_before_reclaim():
    bars, context = sample()
    bars[25] = replace(bars[25], low=93, high=110)
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []


def test_pullback_sweep_before_first_touch_does_not_qualify_later_entry():
    bars, context = sample("pullback")
    # A sweep can occur above a bullish gap; midpoint was not touched yet.
    bars[22] = replace(bars[22], open=106, low=104, high=107, close=106)
    bars[23] = replace(bars[23], open=106, low=104, high=110, close=109)
    bars[24] = replace(bars[24], open=109, low=108, high=112, close=111)
    for i in (25, 26):
        bars[i] = replace(bars[i], open=108.5, low=108.2, high=109, close=108.5)
    for _ in range(4):
        bars.append(replace(bars[-1], open_time=bars[-1].close_time))
    bars.append(
        replace(
            bars[-1], open_time=bars[-1].close_time, open=108.3, low=108.1, high=109, close=108.6
        )
    )
    bars.append(
        replace(
            bars[-1], open_time=bars[-1].close_time, open=107.6, low=107.4, high=108, close=107.7
        )
    )
    result = scan(bars, context, SPEC, ContinuationRule("pullback", "midpoint"))
    assert any(
        d["stage"] == "sweep" and d["allowed"] and d["known_at"] == bars[-2].close_time
        for d in result["decisions"]
    )
    assert result["setups"] == []


def test_flat_confirmation_and_weak_middle_displacement_reject():
    bars, context = sample()
    bars[25] = replace(bars[25], open=107)
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []


@pytest.mark.parametrize("delay,allowed", [(3, True), (4, False)])
def test_preformation_sweep_age_at_entry_six_allowed_seven_expired(delay, allowed):
    bars, context = sample()
    wait = candles([(100, 101, 99, 100)] * delay, "M5", bars[23].open_time)
    later = [replace(b, open_time=b.open_time + timedelta(minutes=5 * delay)) for b in bars[23:26]]
    assert (
        bool(scan(bars[:23] + wait + later, context, SPEC, ContinuationRule())["setups"]) == allowed
    )


@pytest.mark.parametrize("delay,allowed", [(11, True), (12, False)])
def test_pullback_retest_age_twelve_allowed_thirteen_expired(delay, allowed):
    bars, context = sample("pullback")
    wait = candles([(107.5, 108, 107, 107.5)] * delay, "M5", bars[25].open_time)
    last = replace(
        bars[25], open_time=bars[25].open_time + timedelta(minutes=5 * delay), close=107.1
    )
    assert (
        bool(scan(bars[:25] + wait + [last], context, SPEC, ContinuationRule("pullback"))["setups"])
        == allowed
    )


def test_confirmed_pivot_is_recorded_when_same_candle_also_sweeps_range():
    bars, context = sample()
    setup = scan(bars, context, SPEC, ContinuationRule())["setups"][0]
    assert setup.details["sweep"]["level"]["kind"] == "pivot"
    assert setup.details["sweep"]["level"]["price"] == 95


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("body,allowed", [(1.3, True), (1.299999, False)])
def test_displacement_exact_half_prior_atr_equal_vs_below(short, body, allowed):
    bars, context = sample()
    for i in range(9, 22):
        bars[i] = replace(bars[i], high=101.15, low=98.85)
    bars[22] = replace(bars[22], high=100.5)
    bars[23] = replace(bars[23], open=107 - body, low=105)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        context = [c | dict(direction="short") for c in context]
    assert bool(scan(bars[:26], context, SPEC, ContinuationRule())["setups"]) == allowed


@pytest.mark.parametrize("timing", ["before_formation", "pullback"])
@pytest.mark.parametrize("depth", ["near", "midpoint"])
@pytest.mark.parametrize("short", [False, True])
def test_every_prefix_preserves_complete_known_decision_and_setup_stream(timing, depth, short):
    bars, context = sample(timing, short=short)
    rule = ContinuationRule(timing, depth)
    full = scan(bars, context, SPEC, rule)
    for length in range(1, len(bars) + 1):
        result = scan(bars[:length], context, SPEC, rule)
        clock = bars[length - 1].close_time
        assert result["decisions"] == [d for d in full["decisions"] if d["known_at"] <= clock]
        assert result["setups"] == [s for s in full["setups"] if s.inversion_time <= clock]
    bars, context = sample()
    bars[23] = replace(bars[23], open=106.9)
    assert scan(bars[:26], context, SPEC, ContinuationRule())["setups"] == []
