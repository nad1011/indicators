from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_m15_fvg_context import m5_sample

from indicators.domain import canonical_json


def touched(short=False):
    bars = m5_sample()[:51]
    extra = candles([(103.5, 108, 103, 106), (105, 107, 103, 106)], "M5", bars[-1].close_time)
    if short:
        bars = m5_sample(True)[:51]
        extra = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in extra
        ]
    return bars, extra


@pytest.mark.parametrize("short", [False, True])
def test_first_m5_touch_precedes_m15_respect_with_original_tokens_atr_fullleg(short):
    from indicators.m15_fvg_m5_touch import TouchRule, scan

    bars, extra = touched(short)
    full = bars + extra
    s = scan(full, [], SPEC, TouchRule())["setups"][0]
    assert s.inversion_time == extra[0].close_time
    assert s.direction == ("short" if short else "long")
    assert s.details["atr_known_at"] == bars[-1].close_time
    assert s.actual_rr == s.details["target_r"] == 2.25
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == bars[42].close_time
    assert event["protected"]["formed_at"] == bars[48].close_time
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[42].open_time
    assert region["low"] == min(b.low for b in full[42:52])
    assert region["high"] == max(b.high for b in full[42:52])
    assert len(scan(full, [], SPEC, TouchRule())["setups"]) == 1


def test_weak_first_touch_consumes_farclose_invalidates_but_farwick_included():
    from indicators.m15_fvg_m5_touch import TouchRule, scan

    bars, extra = touched()
    weak = replace(extra[0], open=107)
    assert not scan(bars + [weak] + extra[1:], [], SPEC, TouchRule())["setups"]
    bad = replace(extra[0], low=100, close=100.9)
    assert not scan(bars + [bad] + extra[1:], [], SPEC, TouchRule())["setups"]
    wick = replace(extra[0], low=100)
    s = scan(bars + [wick], [], SPEC, TouchRule())["setups"][0]
    assert s.details["campaign_region"]["low"] <= 100
    assert s.stop_loss < s.details["campaign_region"]["low"]


@pytest.mark.parametrize("short", [False, True])
def test_exact_next_hold_first_touch_extreme_touch_allowed_fulltick_cancel(short):
    from indicators.m15_fvg_m5_touch import TouchRule, scan

    bars, extra = touched(short)
    rule = TouchRule(hold=True)
    assert not scan(bars + extra[:1], [], SPEC, rule)["setups"]
    assert scan(bars + extra, [], SPEC, rule)["setups"][0].inversion_time == extra[1].close_time
    bad = replace(extra[1], **({"high": 97.1} if short else {"low": 102.9}))
    assert not scan(bars + extra[:1] + [bad], [], SPEC, rule)["setups"]
    gap = replace(extra[1], open_time=extra[1].open_time + timedelta(minutes=5))
    assert not scan(bars + extra[:1] + [gap], [], SPEC, rule)["setups"]


def test_source_h1_warmup_freshness_future_cash_and_prefix():
    from indicators.m15_fvg_m5_touch import TouchRule, scan

    bars, extra = touched()
    source = extra[0].close_time
    h = dict(observed_at=source.replace(minute=0), observed_hours=100, slope_direction="long")
    assert scan(bars + extra, [h], SPEC, TouchRule(h1_slope=True))["setups"]
    for bad in (
        h | dict(observed_hours=99),
        h | dict(slope_direction="short"),
        h | dict(observed_at=source + timedelta(minutes=5)),
        h | dict(observed_at=h["observed_at"] - timedelta(hours=1)),
    ):
        assert not scan(bars + extra, [bad], SPEC, TouchRule(h1_slope=True))["setups"]
    assert not scan(bars + extra, [], SPEC, TouchRule(cash_only=True))["setups"]
    shifted = [
        replace(b, open_time=b.open_time + timedelta(hours=10, minutes=15)) for b in bars + extra
    ]
    assert scan(shifted, [], SPEC, TouchRule(cash_only=True))["setups"]
    p = scan(bars + extra[:1], [], SPEC, TouchRule())
    f = scan(bars + extra, [], SPEC, TouchRule())
    assert canonical_json(p["setups"]) == canonical_json(
        [s for s in f["setups"] if s.inversion_time <= source]
    )
    assert canonical_json(p["decisions"]) == canonical_json(
        [d for d in f["decisions"] if d["known_at"] <= source]
    )
    assert not scan(bars, [], SPEC, TouchRule())["setups"]
