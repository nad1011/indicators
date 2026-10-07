from dataclasses import replace
from datetime import timedelta

import pytest
from test_context_tiers import fixture
from test_research_search import SPEC

from indicators.direct_ifvg_economics import decision, snapshot_known
from indicators.entry_economics import EconomicsGate
from indicators.research_search import CandleSeries
from indicators.stop_architecture import StopRule, transform


def test_economics_uses_transformed_stop_and_ignores_opening_intrabar_data():
    bars, setup = fixture()
    series = CandleSeries(bars)
    shaped = transform(setup, series, SPEC, StopRule("structural", 1.5))
    values, reason = snapshot_known(shaped, series, SPEC)
    assert reason is None
    assert values["bid_stop_points"] == 15
    assert values["estimated_friction_r"] == pytest.approx(4.05 / 15)
    changed = bars[:80] + [replace(b, high=1000, low=1, close=800, spread=999) for b in bars[80:]]
    assert snapshot_known(shaped, CandleSeries(changed), SPEC) == (values, None)
    assert snapshot_known(shaped, CandleSeries(bars[:81]), SPEC) == (values, None)
    assert decision(EconomicsGate(maximum_friction_r=0.3), values)["allowed"]
    assert not decision(EconomicsGate(maximum_friction_r=0.2), values)["allowed"]


def test_unknown_past_gap_denies_required_economics_but_not_unfiltered_control():
    bars, setup = fixture()
    shifted = bars[:40] + [
        replace(b, open_time=b.open_time + timedelta(minutes=10)) for b in bars[40:]
    ]
    s = replace(setup, inversion_time=shifted[79].close_time)
    values, reason = snapshot_known(s, CandleSeries(shifted), SPEC)
    assert values is None
    assert reason == "unverified_gap_in_required_economics_context"
    assert not decision(EconomicsGate(maximum_friction_r=0.4), values, reason)["allowed"]
    assert decision(EconomicsGate(), values, reason)["allowed"]
    missing, cause = snapshot_known(replace(setup, details={}), CandleSeries(bars), SPEC)
    assert missing is None
    assert not decision(EconomicsGate(minimum_volatility_ratio=0.75), missing, cause)["allowed"]
