from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_m15_fvg_context import m5_sample

from indicators.domain import canonical_json


@pytest.mark.parametrize("short", [False, True])
def test_completed_formation_full_origin_leg_original_atr_and_physical_tokens(short):
    from indicators.m15_fvg_formation_entry import FormationRule, scan

    bars = m5_sample(short)[:51]
    s = scan(bars, [], SPEC, FormationRule())["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.direction == ("short" if short else "long")
    assert s.actual_rr == s.details["target_r"] == 2.25
    region = s.details["campaign_region"]
    assert region["first_open"] == bars[42].open_time
    assert region["low"] == min(b.low for b in bars[42:])
    assert region["high"] == max(b.high for b in bars[42:])
    event = s.details["m5_structure"]
    assert event["timeframe"] == "M15"
    assert event["broken"]["formed_at"] == bars[42].close_time
    assert event["protected"]["formed_at"] == bars[48].close_time
    assert event["broken"]["known_at"] == bars[44].close_time
    assert event["protected"]["known_at"] == bars[50].close_time
    tr = []
    for i in range(36, 50):
        high, low, prior = (Decimal(str(v)) for v in (bars[i].high, bars[i].low, bars[i - 1].close))
        tr.append(max(high - low, abs(high - prior), abs(low - prior)))
    assert s.details["atr_inversion"] == float(sum(tr) / 14)
    assert s.stop_loss > region["high"] if short else s.stop_loss < region["low"]
    assert s.details["campaign_evidence"]["known_at"] == bars[-1].close_time


def test_repeated_active_and_duplicate_qualification_journal_cannot_repeat_source():
    from indicators.m15_fvg_context import aggregate, timeline
    from indicators.m15_fvg_formation_entry import FormationRule, scan

    bars = m5_sample()[:54]
    m15 = timeline(aggregate(bars, SPEC), SPEC)
    first = next(d for d in m15["decisions"] if d["reason"] == "completed_m15_fvg_qualified")
    m15["decisions"].insert(m15["decisions"].index(first) + 1, deepcopy(first))
    assert len(scan(bars, [], SPEC, FormationRule(), m15=m15)["setups"]) == 1


def test_missing_quarter_weak_middle_and_future_prefix_cannot_create_early_source():
    from indicators.m15_fvg_formation_entry import FormationRule, scan

    bars = m5_sample()[:51]
    assert not scan(bars[:-1], [], SPEC, FormationRule())["setups"]
    assert not scan(bars[:49] + bars[50:], [], SPEC, FormationRule())["setups"]
    weak = bars.copy()
    weak[45] = replace(weak[45], open=104.5)
    assert not scan(weak, [], SPEC, FormationRule())["setups"]
    extra = candles([(107, 180, 30, 150)] * 3, "M5", bars[-1].close_time)
    p = scan(bars, [], SPEC, FormationRule())
    f = scan(bars + extra, [], SPEC, FormationRule())
    assert canonical_json(p["setups"]) == canonical_json(
        [s for s in f["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert canonical_json(p["decisions"]) == canonical_json(
        [d for d in f["decisions"] if d["known_at"] <= bars[-1].close_time]
    )


def test_h1_slope_dual_warmup_future_freshness_and_cash_policies():
    from indicators.m15_fvg_formation_entry import FormationRule, scan

    bars = m5_sample()[:51]
    known = bars[-1].close_time
    h = dict(
        observed_at=known.replace(minute=0),
        observed_hours=100,
        slope_direction="long",
        dual_direction=None,
    )
    assert scan(bars, [h], SPEC, FormationRule(h1="slope"))["setups"]
    assert not scan(bars, [h], SPEC, FormationRule(h1="dual"))["setups"]
    assert scan(bars, [h | dict(dual_direction="long")], SPEC, FormationRule(h1="dual"))["setups"]
    for bad in (
        h | dict(observed_hours=99),
        h | dict(slope_direction="short"),
        h | dict(observed_at=known + timedelta(minutes=5)),
        h | dict(observed_at=h["observed_at"] - timedelta(hours=1)),
    ):
        assert not scan(bars, [bad], SPEC, FormationRule(h1="slope"))["setups"]
    assert not scan(bars, [], SPEC, FormationRule(cash_only=True))["setups"]
    shifted = [replace(b, open_time=b.open_time + timedelta(hours=10, minutes=30)) for b in bars]
    assert scan(shifted, [], SPEC, FormationRule(cash_only=True))["setups"]


def test_declared_rule_is_fixed_and_rejects_undeclared_combination():
    from indicators.m15_fvg_formation_entry import FormationRule

    assert FormationRule().target_r == 2.25
    for kwargs in (dict(h1="other"), dict(cash_only=1), dict(h1="slope", cash_only=True)):
        with pytest.raises(ValueError):
            FormationRule(**kwargs)
