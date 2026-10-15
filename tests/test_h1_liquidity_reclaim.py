from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_m15_context_source import source_bars

from indicators.domain import canonical_json


def sample(short=False, pivot=False):
    rows = [(100, 101, 99, 100)] * 14
    if pivot:
        rows += [(100, 101, 98, 100), (100, 101, 99, 100), (100, 101, 99, 100)]
        rows += [(99, 100.9, 97.8, 100.5)]
    else:
        rows += [(99.5, 100.9, 98.8, 100.6)]
    if short:
        rows = [(300 - o, 300 - low, 300 - high, 300 - c) for o, high, low, c in rows]
    return candles(rows, "H1")


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("reference", ["range", "pivot"])
def test_completed_first_reclaim_activates_mirrored_protection(short, reference):
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample(short, reference == "pivot")
    out = timeline(bars, SPEC, LiquidityRule(reference=reference))
    c = out["context_events"][-1]
    assert c["direction"] == ("short" if short else "long")
    assert c["structure_known_at"] == bars[-1].close_time
    assert c["protected_level"] == (bars[-1].high if short else bars[-1].low)
    assert c["h1_liquidity"]["level"]["known_at"] <= bars[-1].open_time
    assert out["context_events"][-2]["direction"] is None


def test_weak_first_penetration_is_consumed_without_later_retry():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample(pivot=True)
    bars[-1] = replace(bars[-1], open=100.5, close=100.6)
    bars += candles([(99.5, 100.9, 97.7, 100.6)], "H1", bars[-1].close_time)
    out = timeline(bars, SPEC, LiquidityRule(reference="pivot"))
    assert all(c["direction"] is None for c in out["context_events"])
    assert any(d["reason"] == "weak_first_liquidity_penetration" for d in out["decisions"])


def test_two_sided_first_penetration_consumes_both_and_cancels_context():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample()
    bars[-1] = replace(bars[-1], high=101.2)
    out = timeline(bars, SPEC, LiquidityRule())
    assert out["context_events"][-1]["direction"] is None
    d = next(d for d in out["decisions"] if d["reason"] == "two_sided_h1_penetration")
    assert {v["side"] for v in d["levels"]} == {"low", "high"}


def test_equal_reference_extrema_use_original_earliest_physical_clock():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample()
    c = timeline(bars, SPEC, LiquidityRule())["context_events"][-1]
    level = c["h1_liquidity"]["level"]
    assert level["formed_at"] == bars[0].close_time
    assert level["known_at"] == bars[-2].close_time


def test_distal_strict_close_invalidation_and_twenty_four_hour_age():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample()
    bars += candles([(100, 100.9, 98.8, 98.8)], "H1", bars[-1].close_time)
    assert timeline(bars, SPEC, LiquidityRule())["context_events"][-1]["direction"] == "long"
    bars += candles([(98.8, 100, 98.6, 98.7)], "H1", bars[-1].close_time)
    assert timeline(bars, SPEC, LiquidityRule())["context_events"][-1]["direction"] is None
    bars = sample()
    bars += candles([(100.6, 100.9, 100.1, 100.6)] * 25, "H1", bars[-1].close_time)
    out = timeline(bars, SPEC, LiquidityRule())
    assert out["context_events"][-2]["direction"] == "long"
    assert out["context_events"][-1]["direction"] is None


def test_unknown_gap_clears_references_atr_and_context():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample()
    bars += candles([(100.6, 100.9, 100.1, 100.6)], "H1", bars[-1].close_time + timedelta(hours=1))
    out = timeline(bars, SPEC, LiquidityRule())
    assert out["context_events"][-1]["direction"] is None
    assert any(d["reason"] == "unknown_closure_reset" for d in out["decisions"])


def test_third_identical_closure_retains_context_but_references_need_rewarm():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    day = sample()
    day += candles([(100.6, 100.9, 100.1, 100.6)] * 3, "H1", day[-1].close_time)
    bars = [replace(b, open_time=b.open_time + timedelta(days=d)) for d in range(4) for b in day]
    out = timeline(bars, SPEC, LiquidityRule())
    assert out["context_events"][18]["direction"] is None
    assert out["context_events"][54]["direction"] == "long"
    assert out["context_events"][54]["h1_closure"]["recognized"] is True


def test_future_suffix_and_missing_current_pivot_do_not_change_prefix():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    bars = sample(pivot=True)
    rule = LiquidityRule(reference="pivot")
    full = timeline(bars, SPEC, rule)
    cut = timeline(bars[:-1], SPEC, rule)
    assert canonical_json(cut["context_events"]) == canonical_json(full["context_events"][:-1])
    assert cut["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-2].close_time
    ]
    bars[16] = replace(bars[16], low=97.8)
    assert timeline(bars[:17], SPEC, rule)["context_events"][-1]["direction"] is None


def test_slope_filter_needs_completed_hundred_hours():
    from indicators.h1_liquidity_reclaim import LiquidityRule, timeline

    c = timeline(sample(pivot=True), SPEC, LiquidityRule(reference="pivot", h1_slope=True))[
        "context_events"
    ][-1]
    assert c["h1_liquidity"] and c["direction"] is None


def test_source_adapter_preserves_full_sweep_and_physical_zone_tokens():
    from indicators.h1_liquidity_reclaim import LiquidityRule, scan

    bars = source_bars()
    start = bars[0].open_time.replace(minute=0)
    contexts = []
    while start <= bars[-1].close_time:
        contexts.append(
            dict(observed_at=start, structure_known_at=start, direction="long", protected_level=99)
        )
        start += timedelta(hours=1)
    out = scan(bars, contexts, SPEC, LiquidityRule())
    assert out["setups"]
    s = out["setups"][0]
    assert s.details["campaign_region"] == s.details["stop_regions"]["regional"]
    assert s.details["target_r"] == 2.25 and s.details["sweep"]
    assert any(
        c["name"] == "sweep_to_confirmation" for c in s.details["regional_evidence"]["components"]
    )
    assert s.details["m5_structure"]["protected"]["formed_at"] < s.inversion_time
    assert not scan(bars, contexts, SPEC, LiquidityRule(cash_only=True))["setups"]
    assert not scan(
        bars,
        [contexts[-1] | dict(observed_at=bars[-1].close_time + timedelta(hours=1))],
        SPEC,
        LiquidityRule(),
    )["setups"]


def test_rule_is_typed_and_target_is_immutable():
    from indicators.h1_liquidity_reclaim import LiquidityRule

    assert LiquidityRule().target_r == 2.25
    for field in ("h1_slope", "cash_only"):
        with pytest.raises(ValueError):
            LiquidityRule(**{field: 1})
    with pytest.raises(ValueError):
        LiquidityRule(reference="future")
