from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import START, candles
from test_m15_structure_context import structure_bars

from indicators.domain import canonical_json


@pytest.mark.parametrize("short", [False, True])
def test_direct_bos_source_has_original_m15_tokens_and_full_protective_leg(short):
    from indicators.m15_break_entry import BreakRule, scan

    bars = structure_bars(short)
    out = scan(bars, [], SPEC, BreakRule(sequence=True))
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.direction == ("short" if short else "long")
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == START + timedelta(minutes=225)
    assert event["protected"]["formed_at"] == START + timedelta(minutes=270)
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[51].open_time
    assert region["low"] == min(b.low for b in bars[51:])
    assert region["high"] == max(b.high for b in bars[51:])
    tr = [
        max(b.high - b.low, abs(b.high - bars[i + 47].close), abs(b.low - bars[i + 47].close))
        for i, b in enumerate(bars[48:62])
    ]
    assert s.details["atr_inversion"] == pytest.approx(sum(tr) / 14)
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.details["region_buffer_atr"] == 0.25


def test_weak_break_is_consumed_and_old_context_never_produces_new_sources():
    from indicators.m15_break_entry import BreakRule, scan

    bars = structure_bars(weak=True)
    extra = candles([(100, 110, 99, 109)] * 3, "M5", bars[-1].close_time)
    assert not scan(bars + extra, [], SPEC, BreakRule())["setups"]
    bars = structure_bars()
    extra = candles([(106, 108, 105, 107)] * 3, "M5", bars[-1].close_time)
    assert len(scan(bars + extra, [], SPEC, BreakRule())["setups"]) == 1


def test_cash_and_completed_h1_warmup_hour_future_checks_apply_at_bos():
    from indicators.m15_break_entry import BreakRule, scan

    bars = structure_bars()
    bos = bars[-1].close_time
    rule = BreakRule(sequence=True, h1_slope=True)
    valid = dict(observed_at=bos.replace(minute=0), slope_direction="long", observed_hours=100)
    assert scan(bars, [valid], SPEC, rule)["setups"]
    for h in (
        valid | dict(observed_at=bos + timedelta(minutes=5)),
        valid | dict(observed_hours=99),
        valid | dict(slope_direction="short"),
        valid | dict(observed_at=valid["observed_at"] - timedelta(hours=1)),
    ):
        assert not scan(bars, [h], SPEC, rule)["setups"]
    cashrule = BreakRule(sequence=True, cash_only=True)
    assert not scan(bars, [], SPEC, cashrule)["setups"]
    cash = [replace(b, open_time=b.open_time + timedelta(hours=10, minutes=15)) for b in bars]
    assert scan(cash, [], SPEC, cashrule)["setups"][0].details["execution_rule"].cash_only


def test_future_context_prefix_and_gap_cannot_create_precompletion_entry():
    from indicators.m15_break_entry import BreakRule, scan

    bars = structure_bars()
    extra = candles([(100, 150, 50, 100)] * 3, "M5", bars[-1].close_time)
    prefix = scan(bars, [], SPEC, BreakRule())
    full = scan(bars + extra, [], SPEC, BreakRule())
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time]
    )
    assert not scan(bars[:-1], [], SPEC, BreakRule())["setups"]
    gapped = bars[:-3] + [
        replace(b, open_time=b.open_time + timedelta(minutes=15)) for b in bars[-3:]
    ]
    assert not scan(gapped, [], SPEC, BreakRule())["setups"]
