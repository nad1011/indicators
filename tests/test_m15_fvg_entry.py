from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_m15_fvg_context import m5_sample

from indicators.domain import canonical_json


@pytest.mark.parametrize("short", [False, True])
def test_direct_first_respect_has_actual_original_extrema_tokens_and_full_leg(short):
    from indicators.m15_fvg_entry import FVGRule, scan

    bars = m5_sample(short)[:54]
    out = scan(bars, [], SPEC, FVGRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("short" if short else "long")
    assert s.inversion_time == bars[53].close_time
    event = s.details["m5_structure"]
    assert event["timeframe"] == "M15"
    assert event["broken"]["formed_at"] == bars[42].close_time
    assert event["protected"]["formed_at"] == bars[48].close_time
    assert event["broken"]["known_at"] == bars[44].close_time
    assert event["protected"]["known_at"] == bars[50].close_time
    assert "pivot_time" not in event["broken"]
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[42].open_time
    assert region["low"] == min(b.low for b in bars[42:])
    assert region["high"] == max(b.high for b in bars[42:])
    tr = []
    for i in range(36, 50):
        high, low, prior = (Decimal(str(v)) for v in (bars[i].high, bars[i].low, bars[i - 1].close))
        tr.append(max(high - low, abs(high - prior), abs(low - prior)))
    assert s.details["atr_inversion"] == float(sum(tr) / 14)
    assert s.details["atr_known_at"] == bars[50].close_time
    assert s.actual_rr == s.details["target_r"] == 2.25
    assert s.details["region_buffer_atr"] == 0.25
    assert s.stop_loss < region["low"] if not short else s.stop_loss > region["high"]


def test_active_context_never_repeats_and_weak_first_respect_cannot_retry():
    from indicators.m15_fvg_entry import FVGRule, scan

    bars = m5_sample()[:54]
    extra = candles([(106, 107, 105, 106)] * 6, "M5", bars[-1].close_time)
    assert len(scan(bars + extra, [], SPEC, FVGRule())["setups"]) == 1
    weak = bars.copy()
    weak[51] = replace(weak[51], open=107)
    assert not scan(weak + extra, [], SPEC, FVGRule())["setups"]


@pytest.mark.parametrize("short", [False, True])
def test_exact_next_hold_full_m15_extreme_touch_allowed_tick_penetration_consumed(short):
    from indicators.m15_fvg_entry import FVGRule, scan

    bars = m5_sample()[:54]
    holds = candles([(105, 107, 103, 106), (106, 107, 105, 106.5)], "M5", bars[-1].close_time)
    if short:
        bars = m5_sample(True)[:54]
        holds = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in holds
        ]
    rule = FVGRule(hold=True)
    out = scan(bars + holds, [], SPEC, rule)
    assert len(out["setups"]) == 1
    assert out["setups"][0].inversion_time == holds[0].close_time
    assert out["setups"][0].details["m5_structure"]["protected"]["formed_at"] == bars[48].close_time
    bad = replace(holds[0], **({"high": 97.01} if short else {"low": 102.99}))
    assert scan(bars + [bad] + holds[1:], [], SPEC, rule)["setups"]
    bad = replace(holds[0], **({"high": 97.1} if short else {"low": 102.9}))
    assert not scan(bars + [bad] + holds[1:], [], SPEC, rule)["setups"]
    doji = replace(holds[0], open=holds[0].close)
    assert not scan(bars + [doji] + holds[1:], [], SPEC, rule)["setups"]
    gap = replace(holds[0], open_time=holds[0].open_time + timedelta(minutes=5))
    assert not scan(bars + [gap], [], SPEC, rule)["setups"]


def test_completed_h1_freshness_cash_and_future_context_checked_at_source():
    from indicators.m15_fvg_entry import FVGRule, scan

    bars = m5_sample()[:54]
    known = bars[-1].close_time
    valid = dict(observed_at=known.replace(minute=0), slope_direction="long", observed_hours=100)
    rule = FVGRule(h1_slope=True)
    assert scan(bars, [valid], SPEC, rule)["setups"]
    for h in (
        valid | dict(observed_hours=99),
        valid | dict(slope_direction="short"),
        valid | dict(observed_at=valid["observed_at"] - timedelta(hours=1)),
        valid | dict(observed_at=known + timedelta(minutes=5)),
    ):
        assert not scan(bars, [h], SPEC, rule)["setups"]
    assert not scan(bars, [], SPEC, FVGRule(cash_only=True))["setups"]
    shifted = [replace(b, open_time=b.open_time + timedelta(hours=10, minutes=15)) for b in bars]
    assert (
        scan(shifted, [], SPEC, FVGRule(cash_only=True))["setups"][0]
        .details["execution_rule"]
        .cash_only
    )


def test_future_prices_prefix_and_incomplete_missing_quarters_cannot_change_sources():
    from indicators.m15_fvg_entry import FVGRule, scan

    bars = m5_sample()[:54]
    future = candles([(106, 200, 50, 100)] * 3, "M5", bars[-1].close_time)
    prefix = scan(bars, [], SPEC, FVGRule())
    full = scan(bars + future, [], SPEC, FVGRule())
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time]
    )
    assert not scan(bars[:-1], [], SPEC, FVGRule())["setups"]
    assert not scan(bars[:52] + bars[53:], [], SPEC, FVGRule())["setups"]
    assert not scan(bars[42:], [], SPEC, FVGRule())["setups"]
