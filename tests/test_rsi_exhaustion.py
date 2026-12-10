from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False):
    rows = [(100, 100.5, 99.5, 100)] * 15
    rows += [(100, 100.1, 98.9, 99), (99, 99.1, 97.9, 98), (98, 99.3, 97.95, 99.2)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_rsi_recovery_mirrors_and_stop_covers_pretrigger_and_full_recovery(short):
    from indicators.rsi_exhaustion import ExhaustionRule, scan

    bars = sample(short)
    out = scan(bars, [], SPEC, ExhaustionRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("short" if short else "long") and s.actual_rr == 2.25
    e = s.details["rsi_exhaustion"]
    assert e["rsi"] == (100 if short else 0)
    assert e["atr"] == 1 and e["known_at"] == bars[15].close_time
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[12].open_time
    assert region["low"] == min(b.low for b in bars[12:])
    assert region["high"] == max(b.high for b in bars[12:])
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[16].close_time
    assert not scan(bars[:16], [], SPEC, ExhaustionRule())["setups"]


@pytest.mark.parametrize("kind", ["weak", "ambiguous", "location"])
def test_first_recovery_cannot_be_upgraded(kind):
    from indicators.rsi_exhaustion import ExhaustionRule, scan

    bars = sample()
    if kind == "weak":
        bars[-1] = replace(bars[-1], open=99.1)
    elif kind == "ambiguous":
        bars[-1] = replace(bars[-1], high=101, low=97.5)
    else:
        bars[-1] = replace(bars[-1], high=100.5)
    future = candles([(99.2, 100.2, 99.1, 100)], "M5", start=bars[-1].close_time)
    out = scan(bars + future, [], SPEC, ExhaustionRule())
    assert not out["setups"]
    assert any(
        d["reason"]
        == {
            "weak": "weak_recovery_body",
            "ambiguous": "two_sided_recovery_sweep",
            "location": "poor_recovery_location",
        }[kind]
        for d in out["decisions"]
    )


def test_fourth_recovery_expires_gap_resets_and_future_h1_cannot_filter():
    from indicators.rsi_exhaustion import ExhaustionRule, scan

    bars = sample()
    waits = candles([(98, 98.1, 97.9, 98)] * 2, "M5", start=bars[-2].close_time)
    fourth = replace(bars[-1], open_time=waits[-1].close_time)
    assert not scan(bars[:-1] + waits + [fourth], [], SPEC, ExhaustionRule())["setups"]
    gap = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars[:-1] + [gap], [], SPEC, ExhaustionRule())["setups"]
    context = [dict(observed_at=bars[-1].close_time + timedelta(minutes=5), slope_direction="long")]
    assert not scan(bars, context, SPEC, ExhaustionRule(h1_slope=True))["setups"]
    context[0]["observed_at"] = bars[-1].close_time.replace(minute=0)
    assert scan(bars, context, SPEC, ExhaustionRule(h1_slope=True))["setups"]
    assert not scan(sample(True), [], SPEC, ExhaustionRule(long_only=True))["setups"]


def test_prefix_and_neutral_reset_no_recycling():
    from indicators.rsi_exhaustion import ExhaustionRule, scan

    bars = sample()
    base = scan(bars, [], SPEC, ExhaustionRule())
    future = candles([(99.2, 99.3, 98, 98.1)] * 8, "M5", start=bars[-1].close_time)
    full = scan(bars + future, [], SPEC, ExhaustionRule())
    assert base["setups"] == [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    assert base["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]
    assert len(full["setups"]) == 1
