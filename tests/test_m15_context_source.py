from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import lower

from indicators.domain import canonical_json


def source_bars():
    bars = lower()
    bars[6] = replace(bars[6], low=98.8)
    return bars


def context_sample(bars, direction="long"):
    first = bars[0].open_time.replace(minute=0, second=0, microsecond=0)
    end = bars[-1].close_time
    events = []
    while first <= end:
        events.append(
            dict(
                direction=direction,
                structure_known_at=first,
                observed_at=first,
                timeframe="M15",
                context_kind="observed_m15_respected_fvg",
            )
        )
        first += timedelta(minutes=15)
    return dict(context_events=events, decisions=[])


def test_original_m5_source_and_union_protection_with_actual_forming_tokens():
    from indicators.m15_context_source import ContextRule, scan

    bars = source_bars()
    out = scan(bars, [], SPEC, ContextRule(), m15=context_sample(bars))
    assert out["setups"]
    s = out["setups"][0]
    assert s.actual_rr == 2.25 and s.details["region_buffer_atr"] == 0.25
    assert s.details["context_timeframe"] == "M15" and s.h1_status == "m15_aligned"
    assert s.details["sweep"] is not None
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] < s.inversion_time
    assert event["protected"]["formed_at"] < s.inversion_time
    assert event["known_at"] <= s.inversion_time
    old = s.details["stop_regions"]["regional"]
    wider = scan(bars, [], SPEC, ContextRule(full_sweep=True), m15=context_sample(bars))["setups"][
        0
    ]
    reg = wider.details["stop_regions"]["regional"]
    assert reg["low"] <= old["low"] and reg["high"] >= old["high"]
    assert wider.details["campaign_region"] == reg
    assert canonical_json(
        scan(bars[:-1], [], SPEC, ContextRule(), m15=context_sample(bars))["setups"]
    ) == canonical_json([s for s in out["setups"] if s.inversion_time <= bars[-2].close_time])


def test_future_and_opposite_h1_context_never_admit_filtered_source():
    from indicators.m15_context_source import ContextRule, scan

    bars = source_bars()
    out = scan(bars, [], SPEC, ContextRule(), m15=context_sample(bars))
    clock = out["setups"][0].inversion_time
    h = [dict(observed_at=clock + timedelta(minutes=5), slope_direction="long")]
    assert not scan(bars, h, SPEC, ContextRule(h1_slope=True), m15=context_sample(bars))["setups"]
    h[0]["observed_at"] = clock.replace(minute=0, second=0, microsecond=0)
    assert scan(bars, h, SPEC, ContextRule(h1_slope=True), m15=context_sample(bars))["setups"]
    h[0]["slope_direction"] = "short"
    assert not scan(bars, h, SPEC, ContextRule(h1_slope=True), m15=context_sample(bars))["setups"]


def test_rule_rejects_nontyped_filters_and_never_offers_target_choices():
    from indicators.m15_context_source import ContextRule

    assert ContextRule().target_r == 2.25
    with pytest.raises(ValueError):
        ContextRule(full_sweep=1)
