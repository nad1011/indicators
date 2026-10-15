from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_h1_trend_zone import hours
from test_m15_context_source import source_bars

from indicators.domain import canonical_json
from indicators.h1_trend_zone import TrendZoneRule
from indicators.h1_trend_zone import scan as parent_scan


def fixture(short=False, tail=None):
    bars = source_bars()
    parent = parent_scan(bars, hours(bars), SPEC, TrendZoneRule(full_sweep=True))["setups"][0]
    extra = candles(tail or [(99.8, 100.2, 99.65, 99.9)], "M5", bars[-1].close_time)
    bars += extra
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
        # Build real mirrored parent from the original prefix, never hand-relabeled tokens.
        parent = parent_scan(bars[:16], hours(bars, "short"), SPEC, TrendZoneRule(full_sweep=True))[
            "setups"
        ][0]
    return parent, bars, hours(bars, "short" if short else "long")


@pytest.mark.parametrize("short", [False, True])
def test_completed_midpoint_rejection_improves_price_and_preserves_original_tokens(short):
    from indicators.confirmed_zone_retest import RetestRule, defer

    parent, bars, context = fixture(short)
    out = defer([parent], bars, context, SPEC, RetestRule(context="slope"))
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time > parent.inversion_time
    assert s.entry == (200.1 if short else 99.9)
    assert s.details["m5_structure"] == parent.details["m5_structure"]
    assert s.details["campaign_evidence"] == parent.details["campaign_evidence"]
    assert s.details["campaign_region"] == s.details["stop_regions"]["regional"]
    assert s.actual_rr == 2.25 and s.details["region_buffer_atr"] == 0.25
    region = s.details["stop_regions"]["regional"]
    assert region["low"] <= parent.details["campaign_region"]["low"]
    assert region["high"] >= parent.details["campaign_region"]["high"]
    sign = -1 if short else 1
    assert sign * (parent.entry - s.entry) >= SPEC.tick_size
    assert sign * (s.entry - s.stop_loss) > 0
    assert s.take_profit == s.entry + 2.25 * (s.entry - s.stop_loss)
    assert not defer([parent], bars[:-1], context, SPEC, RetestRule(context="slope"))["setups"]


def test_weak_first_touch_consumes_attempt_and_later_rejection_cannot_retry():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture(tail=[(100.1, 100.2, 99.5, 99.6), (99.6, 100.1, 99.5, 99.9)])
    assert not defer([p], bars, context, SPEC, RetestRule(context="slope"))["setups"]


def test_midpoint_touch_without_better_close_is_rejected():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture(tail=[(99.8, 100.3, 99.7, 100.2)])
    assert not defer([p], bars, context, SPEC, RetestRule(context="slope"))["setups"]


def test_wick_joins_protected_stop_region_and_stop_hit_bar_cannot_admit():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture(tail=[(99.7, 100.2, 98.4, 99.9)])
    out = defer([p], bars, context, SPEC, RetestRule(context="slope"))
    assert out["setups"][0].details["campaign_region"]["low"] == 98.4
    assert out["setups"][0].stop_loss < 98.4
    stop = 98.5 - max(SPEC.tick_size, 0.25 * p.details["atr_inversion"])
    bars[-1] = replace(bars[-1], low=stop - 0.1)
    assert not defer([p], bars, context, SPEC, RetestRule(context="slope"))["setups"]


def test_sixth_bar_qualifies_but_seventh_is_expired():
    from indicators.confirmed_zone_retest import RetestRule, defer

    for wait, allowed in ((5, True), (6, False)):
        p, bars, context = fixture(
            tail=[(100.1, 100.2, 100, 100.1)] * wait + [(99.8, 100.2, 99.7, 99.9)]
        )
        assert (
            bool(defer([p], bars, context, SPEC, RetestRule(context="slope"))["setups"]) == allowed
        )


def test_gap_and_future_or_opposite_context_never_license_retest():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture()
    rule = RetestRule(context="slope")
    assert not defer([p], bars, hours(bars, "short"), SPEC, rule)["setups"]
    future = [context[-1] | dict(observed_at=bars[-1].close_time + timedelta(hours=1))]
    assert not defer([p], bars, future, SPEC, rule)["setups"]
    gap = bars[:-1] + [replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))]
    assert not defer([p], gap, context, SPEC, rule)["setups"]


def test_pre_parent_gap_requires_a_real_later_completed_h1_observation():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture()
    # Earlier run ends one minute before parent candle open, within the same hour.
    bars = [replace(b, open_time=b.open_time - timedelta(minutes=1)) for b in bars[:-2]] + bars[-2:]
    assert not defer([p], bars, context, SPEC, RetestRule(context="slope"))["setups"]


def test_cash_filter_consumes_first_touch_and_prefix_remains_exact():
    from indicators.confirmed_zone_retest import RetestRule, defer

    p, bars, context = fixture()
    assert not defer([p], bars, context, SPEC, RetestRule(context="slope", cash_only=True))[
        "setups"
    ]
    future = candles([(100, 120, 95, 110)], "M5", bars[-1].close_time)
    full = defer([p], bars + future, hours(bars + future), SPEC, RetestRule(context="slope"))
    expected = defer([p], bars, context, SPEC, RetestRule(context="slope"))
    assert canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    ) == canonical_json(expected["setups"])
    assert canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time]
    ) == canonical_json(expected["decisions"])


def test_exact_tick_executable_improvement_survives_float_quote_noise():
    from indicators.confirmed_retest_account import initialize
    from indicators.confirmed_zone_retest import RetestRule, defer
    from indicators.research import Costs

    parent, bars, context = fixture()
    child = defer([parent], bars, context, SPEC, RetestRule(context="slope"))["setups"][0]
    child = replace(
        child,
        details=child.details
        | dict(retest_evidence=child.details["retest_evidence"] | dict(parent_reference=100.2)),
    )
    first = replace(
        bars[-1], open_time=bars[-1].close_time, open=99.9, high=99.9, low=99.9, close=99.9
    )
    assert initialize(
        child, first, SPEC, Costs(spread_points=0.2), {}, target_r=2.25, stop_mode="regional"
    )


def test_rule_rejects_other_targets_and_untyped_filters():
    from indicators.confirmed_zone_retest import RetestRule

    assert RetestRule().target_r == 2.25
    with pytest.raises(ValueError):
        RetestRule(context="none")
    with pytest.raises(ValueError):
        RetestRule(cash_only=1)


@pytest.mark.parametrize("short", [False, True])
def test_actual_open_quote_must_keep_reference_price_improvement(short):
    from indicators.confirmed_retest_account import initialize
    from indicators.confirmed_zone_retest import RetestRule, defer
    from indicators.research import Costs

    parent, bars, context = fixture(short)
    child = defer([parent], bars, context, SPEC, RetestRule(context="slope"))["setups"][0]
    sign = -1 if short else 1
    # Onepoint of executable improvement; input open is bid, spread is charged.
    price = parent.entry - sign * 1.0
    first = replace(
        bars[-1], open_time=bars[-1].close_time, open=price, high=price, low=price, close=price
    )
    state = initialize(
        child, first, SPEC, Costs(spread_points=0.2), {}, target_r=2.25, stop_mode="regional"
    )
    assert sign * (parent.entry - state["entry_price"]) >= SPEC.tick_size
    price = parent.entry
    first = replace(first, open=price, high=price, low=price, close=price)
    with pytest.raises(ValueError, match="open_loses_retest_price_improvement"):
        initialize(
            child, first, SPEC, Costs(spread_points=0.2), {}, target_r=2.25, stop_mode="regional"
        )
