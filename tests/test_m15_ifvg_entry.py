from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_m15_fvg_context import m5_sample

from indicators.domain import canonical_json


def inverted(short_gap=False):
    bars = m5_sample()[:51]
    extra = candles([(104, 105, 100, 100.8), (101, 105, 99, 100.7)], "M5", bars[-1].close_time)
    if short_gap:
        bars = m5_sample(True)[:51]
        extra = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in extra
        ]
    return bars, extra


@pytest.mark.parametrize("short_gap", [False, True])
def test_first_closing_inversion_keeps_original_gap_token_sides_and_full_leg(short_gap):
    from indicators.m15_ifvg_entry import InversionRule, scan

    bars, extra = inverted(short_gap)
    s = scan(bars + extra, [], SPEC, InversionRule())["setups"][0]
    assert s.direction == ("long" if short_gap else "short")
    assert s.inversion_time == extra[0].close_time
    event = s.details["m5_structure"]
    assert event["broken"]["side"] == ("low" if short_gap else "high")
    assert event["protected"]["side"] == ("high" if short_gap else "low")
    assert event["broken"]["formed_at"] == bars[42].close_time
    assert event["protected"]["formed_at"] == bars[48].close_time
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[42].open_time
    assert region["low"] == min(b.low for b in (bars + extra[:1])[42:])
    assert region["high"] == max(b.high for b in (bars + extra[:1])[42:])
    assert s.details["atr_known_at"] == bars[-1].close_time
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.stop_loss < region["low"] if short_gap else s.stop_loss > region["high"]


def test_wick_equal_subtick_not_inversion_but_first_weak_fulltick_consumed():
    from indicators.m15_ifvg_entry import InversionRule, scan

    bars, extra = inverted()
    for close in (101, 100.99):
        first = replace(extra[0], close=close)
        s = scan(bars + [first] + extra[1:], [], SPEC, InversionRule())["setups"][0]
        assert s.inversion_time == extra[1].close_time
    weak = replace(extra[0], open=100.8)
    assert not scan(bars + [weak] + extra[1:], [], SPEC, InversionRule())["setups"]
    wick = replace(extra[0], close=104.5)
    assert not scan(bars + [wick], [], SPEC, InversionRule())["setups"]


@pytest.mark.parametrize("short_gap", [False, True])
def test_exact_next_hold_inversion_extreme_touch_allowed_tick_cross_cancel(short_gap):
    from indicators.m15_ifvg_entry import InversionRule, scan

    bars, extra = inverted(short_gap)
    rule = InversionRule(hold=True)
    assert not scan(bars + extra[:1], [], SPEC, rule)["setups"]
    assert scan(bars + extra, [], SPEC, rule)["setups"][0].inversion_time == extra[1].close_time
    bad = replace(extra[1], **({"low": 94.9} if short_gap else {"high": 105.1}))
    assert not scan(bars + extra[:1] + [bad], [], SPEC, rule)["setups"]
    gap = replace(extra[1], open_time=extra[1].open_time + timedelta(minutes=5))
    assert not scan(bars + extra[:1] + [gap], [], SPEC, rule)["setups"]


def test_h1_fade_at_source_cash_future_prefix_no_formation_entry():
    from indicators.m15_ifvg_entry import InversionRule, scan

    bars, extra = inverted()
    source = extra[0].close_time
    h = dict(observed_at=source.replace(minute=0), observed_hours=100, slope_direction="short")
    assert scan(bars + extra, [h], SPEC, InversionRule(h1_slope=True))["setups"]
    for bad in (
        h | dict(slope_direction="long"),
        h | dict(observed_hours=99),
        h | dict(observed_at=source + timedelta(minutes=5)),
        h | dict(observed_at=h["observed_at"] - timedelta(hours=1)),
    ):
        assert not scan(bars + extra, [bad], SPEC, InversionRule(h1_slope=True))["setups"]
    assert not scan(bars + extra, [], SPEC, InversionRule(cash_only=True))["setups"]
    shifted = [
        replace(b, open_time=b.open_time + timedelta(hours=10, minutes=15)) for b in bars + extra
    ]
    assert scan(shifted, [], SPEC, InversionRule(cash_only=True))["setups"]
    p = scan(bars + extra[:1], [], SPEC, InversionRule())
    f = scan(bars + extra, [], SPEC, InversionRule())
    assert canonical_json(p["setups"]) == canonical_json(
        [s for s in f["setups"] if s.inversion_time <= source]
    )
    assert canonical_json(p["decisions"]) == canonical_json(
        [d for d in f["decisions"] if d["known_at"] <= source]
    )
    assert not scan(bars, [], SPEC, InversionRule())["setups"]
