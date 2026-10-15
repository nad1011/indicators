from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import START, candles
from test_m15_structure_context import structure_bars

from indicators.domain import canonical_json


def fixture(rows=None, short_bos=False):
    bars = structure_bars()
    bars += candles(rows or [(106, 107, 103, 104)], "M5", bars[-1].close_time)
    if short_bos:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short_bos", [False, True])
def test_first_completed_reclaim_fades_bos_with_original_tokens_and_wholeleg(short_bos):
    from indicators.m15_failed_break import FailureRule, scan

    bars = fixture(short_bos=short_bos)
    out = scan(bars, [], SPEC, FailureRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("long" if short_bos else "short")
    assert s.inversion_time == bars[-1].close_time
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == START + timedelta(minutes=225)
    assert event["protected"]["formed_at"] == START + timedelta(minutes=270)
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[51].open_time
    assert region["low"] == min(b.low for b in bars[51:])
    assert region["high"] == max(b.high for b in bars[51:])
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.details["region_buffer_atr"] == 0.25


def test_wick_subtick_reclaim_is_not_consumed_but_weak_first_close_cannot_retry():
    from indicators.m15_failed_break import FailureRule, scan

    out = scan(fixture([(106, 107, 103, 104.95), (106, 107, 103, 104)]), [], SPEC, FailureRule())
    assert out["setups"]
    weak = scan(fixture([(104.5, 106, 103, 104.4), (106, 107, 103, 104)]), [], SPEC, FailureRule())
    assert not weak["setups"]
    assert any(d["reason"] == "weak_first_reclaim" for d in weak["decisions"])


def test_exact_sixth_bar_qualifies_seventh_expires_and_gap_cancels():
    from indicators.m15_failed_break import FailureRule, scan

    for count, expected in ((5, True), (6, False)):
        bars = fixture([(106, 107, 105, 106)] * count + [(106, 107, 103, 104)])
        assert bool(scan(bars, [], SPEC, FailureRule())["setups"]) == expected
    bars = structure_bars() + candles(
        [(106, 107, 103, 104)], "M5", structure_bars()[-1].close_time + timedelta(minutes=5)
    )
    assert not scan(bars, [], SPEC, FailureRule())["setups"]


def test_exact_one_hold_and_bos_wick_penetration_fail_without_retry():
    from indicators.m15_failed_break import FailureRule, scan

    good = scan(
        fixture([(106, 107, 103, 104), (104, 104.5, 102, 103)]), [], SPEC, FailureRule(hold=True)
    )
    assert good["setups"]
    for row in ((104, 107.1, 102, 103), (104, 105.5, 103, 105.2)):
        bad = scan(
            fixture([(106, 107, 103, 104), row, (104, 105, 102, 103)]),
            [],
            SPEC,
            FailureRule(hold=True),
        )
        assert not bad["setups"]


def test_h1_filter_uses_fade_direction_at_reclaim_only_and_cash_actual_rule():
    from indicators.m15_failed_break import FailureRule, scan

    bars = fixture()
    clock = bars[-1].close_time
    h = dict(observed_at=clock, slope_direction="short", observed_hours=100)
    out = scan(bars, [h], SPEC, FailureRule(h1_slope=True))
    assert out["setups"]
    for bad in (
        h | dict(slope_direction="long"),
        h | dict(observed_hours=99),
        h | dict(observed_at=clock + timedelta(minutes=5)),
    ):
        assert not scan(bars, [bad], SPEC, FailureRule(h1_slope=True))["setups"]
    rule = FailureRule(cash_only=True)
    assert not scan(bars, [], SPEC, rule)["setups"]
    cash = [replace(b, open_time=b.open_time + timedelta(hours=10, minutes=15)) for b in bars]
    assert scan(cash, [], SPEC, rule)["setups"][0].details["execution_rule"].cash_only


def test_future_data_does_not_change_reclaim_sources_or_lifecycle():
    from indicators.m15_failed_break import FailureRule, scan

    bars = fixture()
    prefix = scan(bars, [], SPEC, FailureRule())
    extra = candles([(100, 150, 50, 100)] * 3, "M5", bars[-1].close_time)
    full = scan(bars + extra, [], SPEC, FailureRule())
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time]
    )


def test_hold_reference_is_full_m15_bos_extreme_not_only_last_m5_candle():
    from indicators.m15_failed_break import FailureRule, scan

    bars = fixture([(106, 107, 103, 104), (104, 106.6, 102, 103)])
    bars[62] = replace(bars[62], high=106.5)
    out = scan(bars, [], SPEC, FailureRule(hold=True))
    assert out["setups"]
    assert out["setups"][0].details["failed_break"]["bos_extreme"] == 107
