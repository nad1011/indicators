from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles
from test_structure_campaign import structural_sample


def contexts(short=False):
    return [
        dict(
            observed_at=START + timedelta(hours=i),
            structure_known_at=START + timedelta(hours=i),
            dual_direction="short" if short else "long",
            slope_direction="short" if short else "long",
            ema20=100,
            ema50=100,
        )
        for i in range(5)
    ]


def test_h1_trend_is_warmed_and_only_completed_closes_affect_prefix():
    from indicators import trend_structure as m

    bars = candles([(100 + i, 102 + i, 99 + i, 101 + i) for i in range(102)], "H1")
    result = m.trend_timeline(bars, SPEC)
    assert all(c["dual_direction"] is None for c in result[:99])
    assert result[99]["dual_direction"] == "long"
    assert m.trend_timeline(bars[:100], SPEC) == result[:100]
    assert result[99]["observed_at"] == bars[99].close_time


@pytest.mark.parametrize("short", [False, True])
def test_immediate_break_entry_stop_protects_entire_swing_leg(short):
    from indicators import trend_structure as m

    bars = structural_sample(short)
    result = m.scan(bars, contexts(short), SPEC, m.TrendRule("dual", "break"))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.inversion_time == bars[-1].close_time
    region = setup.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (103 if short else 97)
    assert setup.details["campaign_evidence"]["known_at"] == setup.inversion_time
    assert setup.details["sweep"] is None


def test_pullback_requires_later_retracement_then_closed_reclaim_no_duplicate():
    from indicators import trend_structure as m

    bars = structural_sample()
    future = candles(
        [(104, 105, 102, 103), (103, 105.5, 102.5, 105.2), (105.2, 107, 104, 106)],
        "M5",
        start=bars[-1].close_time,
    )
    rule = m.TrendRule("dual", "pullback")
    assert m.scan(bars, contexts(), SPEC, rule)["setups"] == []
    result = m.scan(bars + future, contexts(), SPEC, rule)
    assert len(result["setups"]) == 1
    assert result["setups"][0].inversion_time == future[1].close_time
    prefix = m.scan(bars + future[:2], contexts(), SPEC, rule)
    assert prefix["setups"] == result["setups"]
    assert prefix["decisions"] == [
        d for d in result["decisions"] if d["known_at"] <= future[1].close_time
    ]


def test_developing_h1_wrong_trend_and_long_only_cannot_admit_entry():
    from indicators import trend_structure as m

    bars = structural_sample()
    future_context = contexts()[2:]
    assert m.scan(bars, future_context, SPEC, m.TrendRule())["setups"] == []
    wrong = [c | dict(dual_direction="short") for c in contexts()]
    assert m.scan(bars, wrong, SPEC, m.TrendRule())["setups"] == []
    short = structural_sample(True)
    assert m.scan(short, contexts(True), SPEC, m.TrendRule("dual", "break", True))["setups"] == []


def test_gap_cancels_pending_pullback_and_future_extremes_do_not_rewrite_stop():
    from indicators import trend_structure as m

    bars = structural_sample()
    extra = candles([(103, 106, 102, 105)], "M5", start=bars[-1].close_time + timedelta(minutes=5))
    assert m.scan(bars + extra, contexts(), SPEC, m.TrendRule("dual", "pullback"))["setups"] == []
    immediate = m.scan(bars, contexts(), SPEC, m.TrendRule())
    future = [replace(extra[0], high=999, low=1)]
    assert m.scan(bars + future, contexts(), SPEC, m.TrendRule())["setups"] == immediate["setups"]
