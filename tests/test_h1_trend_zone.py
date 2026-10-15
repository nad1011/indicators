from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_m15_context_source import source_bars

from indicators.domain import canonical_json


def hours(bars, slope="long", dual=None):
    clock = bars[0].open_time.replace(minute=0, second=0, microsecond=0)
    out = []
    while clock <= bars[-1].close_time:
        out.append(
            dict(
                observed_at=clock,
                slope_direction=slope,
                dual_direction=dual,
                ema20=100,
                ema50=99,
                observed_hours=100,
                context_kind="observed_h1_ema_trend",
            )
        )
        clock += timedelta(hours=1)
    return out


def test_trend_sources_keep_sweep_structural_stops_and_real_forming_extrema():
    from indicators.h1_trend_zone import TrendZoneRule, scan

    bars = source_bars()
    union = scan(bars, hours(bars), SPEC, TrendZoneRule())
    assert union["setups"]
    s = union["setups"][0]
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.details["sweep"] is not None and s.h1_status == "h1_trend_aligned"
    context = s.details["h1_structure"]
    assert context["context_kind"] == "observed_h1_ema_trend"
    assert context["last_h1_observed_at"] <= context["observed_at"] == s.inversion_time
    assert "h1_fvg" not in context
    e = s.details["m5_structure"]
    assert e["broken"]["formed_at"] < s.inversion_time
    assert e["protected"]["formed_at"] < s.inversion_time
    wide = scan(bars, hours(bars), SPEC, TrendZoneRule(full_sweep=True))["setups"][0]
    region = wide.details["stop_regions"]["regional"]
    assert region["low"] <= s.details["campaign_region"]["low"]
    assert region["high"] >= s.details["campaign_region"]["high"]
    assert wide.details["campaign_region"] == region


def test_future_stale_opposite_and_dual_contexts_cannot_create_source():
    from indicators.h1_trend_zone import TrendZoneRule, scan

    bars = source_bars()
    h = hours(bars)
    assert not scan(
        bars,
        [h[-1] | dict(observed_at=bars[-1].close_time + timedelta(hours=1))],
        SPEC,
        TrendZoneRule(),
    )["setups"]
    assert not scan(
        bars,
        [h[0] | dict(observed_at=h[0]["observed_at"] - timedelta(hours=1))],
        SPEC,
        TrendZoneRule(),
    )["setups"]
    assert not scan(bars, hours(bars, "short"), SPEC, TrendZoneRule())["setups"]
    assert not scan(bars, h, SPEC, TrendZoneRule(trend="dual"))["setups"]
    assert scan(bars, hours(bars, dual="long"), SPEC, TrendZoneRule(trend="dual"))["setups"]


def test_same_hour_gap_cannot_reintroduce_pre_gap_context():
    from indicators.h1_trend_zone import TrendZoneRule, bridge

    bars = source_bars()[:2]
    bars[1] = replace(bars[1], open_time=bars[1].open_time + timedelta(minutes=1))
    out = bridge(bars, hours(bars), TrendZoneRule())
    assert out[0]["direction"] == "long"
    assert out[1]["direction"] is None


def test_less_than_one_hundred_observed_hours_cannot_supply_trend():
    from indicators.h1_trend_zone import TrendZoneRule, bridge

    bars = source_bars()
    context = [h | dict(observed_hours=99) for h in hours(bars)]
    assert all(c["direction"] is None for c in bridge(bars, context, TrendZoneRule()))


def test_cash_filter_and_prefix_are_causal_with_future_hours_present():
    from indicators.h1_trend_zone import TrendZoneRule, scan

    bars = source_bars()
    h = hours(bars)
    assert not scan(bars, h, SPEC, TrendZoneRule(cash_only=True))["setups"]
    full = scan(bars, h, SPEC, TrendZoneRule())
    cut = scan(bars[:-1], h, SPEC, TrendZoneRule())
    assert canonical_json(cut["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-2].close_time]
    )
    assert canonical_json(cut["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-2].close_time]
    )


def test_rule_has_fixed_target_and_only_predeclared_typed_filters():
    from indicators.h1_trend_zone import TrendZoneRule

    assert TrendZoneRule().target_r == 2.25
    with pytest.raises(ValueError):
        TrendZoneRule(trend="future")
    with pytest.raises(ValueError):
        TrendZoneRule(full_sweep=1)
    with pytest.raises(ValueError):
        TrendZoneRule(cash_only=1)
