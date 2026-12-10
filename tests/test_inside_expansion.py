from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False):
    rows = [(100, 100.5, 99.5, 100)] * 15
    rows += [(100, 101, 99, 100.5), (100.5, 100.8, 99.5, 100.3), (100.3, 101.5, 100.2, 101.4)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_whole_observed_cluster_stop_and_real_structure_clocks(short):
    from indicators.inside_expansion import InsideRule, scan

    bars = sample(short)
    result = scan(bars, [], SPEC, InsideRule())
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.direction == ("short" if short else "long") and s.actual_rr == 2.25
    region = s.details["stop_regions"]["regional"]
    assert region["first_open"] == bars[15].open_time
    assert region["low"] == min(b.low for b in bars[15:])
    assert region["high"] == max(b.high for b in bars[15:])
    assert s.details["atr_inversion"] == 1
    assert s.details["m5_structure"]["broken"]["formed_at"] == bars[15].close_time
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[15].close_time
    assert (s.stop_loss > region["high"]) if short else (s.stop_loss < region["low"])


@pytest.mark.parametrize("kind", ["ambiguous", "weak", "poor_location"])
def test_first_failed_break_consumes_cluster(kind):
    from indicators.inside_expansion import InsideRule, scan

    bars = sample()
    if kind == "ambiguous":
        bars[-1] = replace(bars[-1], low=98.5)
    elif kind == "weak":
        bars[-1] = replace(bars[-1], open=101.3)
    else:
        bars[-1] = replace(bars[-1], high=104)
    future = candles([(101.4, 102, 101.3, 101.9)], "M5", start=bars[-1].close_time)
    out = scan(bars + future, [], SPEC, InsideRule())
    assert not out["setups"]
    assert any(
        d["reason"]
        == {
            "ambiguous": "two_sided_cluster_sweep",
            "weak": "weak_break_body",
            "poor_location": "poor_break_location",
        }[kind]
        for d in out["decisions"]
    )


def test_third_confirmation_allowed_fourth_expires_and_gap_clears():
    from indicators.inside_expansion import InsideRule, scan

    bars = sample()
    waits = candles([(100.3, 100.9, 99.5, 100.4)] * 2, "M5", start=bars[-2].close_time)
    shifted = replace(bars[-1], open_time=waits[-1].close_time)
    assert len(scan(bars[:-1] + waits + [shifted], [], SPEC, InsideRule())["setups"]) == 1
    fourth = replace(shifted, open_time=shifted.open_time + timedelta(minutes=5))
    extra = replace(waits[-1], open_time=shifted.open_time)
    assert not scan(bars[:-1] + waits + [extra, fourth], [], SPEC, InsideRule())["setups"]
    gap = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars[:-1] + [gap], [], SPEC, InsideRule())["setups"]


def test_prefix_and_future_context_filters():
    from indicators.inside_expansion import InsideRule, scan

    bars = sample()
    assert not scan(bars[:-1], [], SPEC, InsideRule())["setups"]
    base = scan(bars, [], SPEC, InsideRule())
    future = candles([(101.4, 102, 101.3, 101.9)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, [], SPEC, InsideRule())
    assert base["setups"] == [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    assert base["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]
    ctx = [dict(observed_at=bars[-1].close_time + timedelta(minutes=5), slope_direction="long")]
    assert not scan(bars, ctx, SPEC, InsideRule(h1_slope=True))["setups"]
    ctx[0]["observed_at"] = bars[-1].close_time.replace(minute=0)
    assert scan(bars, ctx, SPEC, InsideRule(h1_slope=True))["setups"]
    assert not scan(sample(True), [], SPEC, InsideRule(long_only=True))["setups"]
