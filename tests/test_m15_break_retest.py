from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import START, candles
from test_m15_structure_context import structure_bars

from indicators.domain import canonical_json


def fixture(rows=None, short=False):
    bars = structure_bars()
    rows = rows or [(105, 108, 104.5, 107)]
    bars += candles(rows, "M5", bars[-1].close_time)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_nextbar_first_retest_original_m15_tokens_full_leg_and_frozen_m5_atr(short):
    from indicators.m15_break_retest import RetestRule, scan

    bars = fixture(short=short)
    out = scan(bars, [], SPEC, RetestRule(sequence=True))
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.direction == ("short" if short else "long")
    event = s.details["m5_structure"]
    assert event["timeframe"] == "M15"
    assert event["broken"]["formed_at"] == START + timedelta(minutes=225)
    assert event["protected"]["formed_at"] == START + timedelta(minutes=270)
    leg = bars[51:]
    region = s.details["campaign_region"]
    assert region["first_open"] == leg[0].open_time
    assert region["low"] == min(b.low for b in leg)
    assert region["high"] == max(b.high for b in leg)
    prior = bars[48:62]
    tr = [
        max(b.high - b.low, abs(b.high - bars[i + 47].close), abs(b.low - bars[i + 47].close))
        for i, b in enumerate(prior)
    ]
    assert s.details["atr_inversion"] == pytest.approx(sum(tr) / 14)
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.details["region_buffer_atr"] == 0.25
    assert (s.stop_loss > region["high"]) if short else (s.stop_loss < region["low"])


def test_bos_candle_touch_does_not_enter_and_weak_first_retest_cannot_retry():
    from indicators.m15_break_retest import RetestRule, scan

    assert not scan(structure_bars(), [], SPEC, RetestRule())["setups"]
    out = scan(fixture([(106, 107, 104.5, 106.05), (105, 108, 104, 107)]), [], SPEC, RetestRule())
    assert not out["setups"]
    assert any(d["reason"] == "weak_first_retest" for d in out["decisions"])


def test_wick_beyond_protective_level_widens_sl_but_strict_close_cancels():
    from indicators.m15_break_retest import RetestRule, scan

    good = scan(fixture([(105, 108, 96, 107)]), [], SPEC, RetestRule())
    assert good["setups"][0].details["campaign_region"]["low"] == 96
    bad = scan(fixture([(106, 107, 96, 96.9), (104, 107, 103, 106)]), [], SPEC, RetestRule())
    assert not bad["setups"]
    assert any(d["reason"] == "protective_m5_close_broken" for d in bad["decisions"])


def test_gap_cancels_pending_and_future_data_cannot_change_source_or_decisions():
    from indicators.m15_break_retest import RetestRule, scan

    bars = fixture()
    extra = candles([(100, 150, 50, 100)] * 3, "M5", bars[-1].close_time)
    prefix = scan(bars, [], SPEC, RetestRule())
    full = scan(bars + extra, [], SPEC, RetestRule())
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time]
    )
    gapbars = structure_bars() + candles(
        [(106, 107, 104, 106.5)], "M5", structure_bars()[-1].close_time + timedelta(minutes=5)
    )
    assert not scan(gapbars, [], SPEC, RetestRule())["setups"]


def test_h1_seed_and_pending_filters_and_cash_rule_survive_final_source():
    from indicators.m15_break_retest import RetestRule, scan

    bars = fixture()
    bos = bars[-2].close_time
    valid = [dict(observed_at=bos.replace(minute=0), slope_direction="long", observed_hours=100)]
    rule = RetestRule(sequence=True, h1_slope=True)
    assert scan(bars, valid, SPEC, rule)["setups"]
    for context in (
        [],
        [dict(observed_at=bos + timedelta(minutes=5), slope_direction="long", observed_hours=100)],
        [dict(observed_at=valid[0]["observed_at"], slope_direction="long", observed_hours=99)],
    ):
        assert not scan(bars, context, SPEC, rule)["setups"]
    assert not scan(bars, [], SPEC, RetestRule(sequence=True, cash_only=True))["setups"]
    shift = timedelta(hours=10, minutes=15)  # BOS/retest 10:30/10:35 New York in January.
    cash = [replace(b, open_time=b.open_time + shift) for b in bars]
    out = scan(cash, [], SPEC, RetestRule(sequence=True, cash_only=True))
    assert out["setups"]
    assert out["setups"][0].details["execution_rule"].cash_only


def test_retest_ttl_is_inclusive_between_completed_quarters():
    from indicators.m15_break_retest import RetestRule, scan

    for count, expected in ((35, True), (36, False)):
        bars = fixture([(106, 108, 105.5, 107)] * count + [(105, 108, 104.5, 107)])
        out = scan(bars, [], SPEC, RetestRule())
        assert bool(out["setups"]) == expected


def test_h1_context_loss_cancels_pending_without_same_bos_rearming():
    from indicators.m15_break_retest import RetestRule, scan

    bars = fixture([(106, 108, 105.5, 107), (105, 108, 104.5, 107)])
    bos = bars[-3].close_time
    contexts = [
        dict(observed_at=bos.replace(minute=0), slope_direction="long", observed_hours=100),
        dict(observed_at=bos + timedelta(minutes=5), slope_direction="short", observed_hours=101),
        dict(observed_at=bos + timedelta(minutes=10), slope_direction="long", observed_hours=102),
    ]
    out = scan(bars, contexts, SPEC, RetestRule(sequence=True, h1_slope=True))
    assert not out["setups"]
    assert any(d["reason"] == "missing_completed_h1_pending" for d in out["decisions"])
