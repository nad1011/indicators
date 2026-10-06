from dataclasses import replace

import pytest
from test_context_tiers import fixture
from test_research_search import SPEC

from indicators import entry_economics
from indicators.research_search import CandleSeries


def test_estimated_cost_uses_closed_spread_and_signed_opening_risk():
    bars, setup = fixture()
    features = entry_economics.snapshot(setup, CandleSeries(bars), SPEC)
    assert features["bid_stop_points"] == 10
    assert features["risk_atr"] == 5
    assert features["estimated_friction_r"] == pytest.approx(0.405)
    assert features["volatility_ratio"] == 1


def test_future_intrabar_quotes_and_outcomes_cannot_change_permission():
    bars, setup = fixture()
    features = entry_economics.snapshot(setup, CandleSeries(bars), SPEC)
    changed = bars[:80] + [replace(b, high=10000, low=1, close=5000, spread=999) for b in bars[80:]]
    assert features == entry_economics.snapshot(setup, CandleSeries(changed), SPEC)
    assert features == entry_economics.snapshot(setup, CandleSeries(bars[:81]), SPEC)
    changed[79] = replace(changed[79], spread=10)
    assert features != entry_economics.snapshot(setup, CandleSeries(changed), SPEC)


def test_invalid_signed_risk_is_rejected_instead_of_becoming_absolute_risk():
    bars, setup = fixture()
    with pytest.raises(ValueError, match="signed"):
        entry_economics.snapshot(replace(setup, stop_loss=181), CandleSeries(bars), SPEC)
    with pytest.raises(ValueError, match="warmup"):
        entry_economics.snapshot(setup, CandleSeries(bars[20:]), SPEC)


def test_gate_thresholds_are_inclusive_and_invalid_ranges_rejected():
    rule = entry_economics.EconomicsGate(
        minimum_risk_atr=1,
        maximum_risk_atr=5,
        maximum_friction_r=0.1,
        minimum_volatility_ratio=0.75,
    )
    assert rule.allow(dict(risk_atr=5, estimated_friction_r=0.1, volatility_ratio=0.75))["allowed"]
    result = rule.allow(dict(risk_atr=0.9, estimated_friction_r=0.11, volatility_ratio=0.7))
    assert not result["allowed"]
    assert set(result["reasons"]) == {
        "risk_atr_below_minimum",
        "friction_above_maximum",
        "volatility_below_minimum",
    }
    with pytest.raises(ValueError, match="range"):
        entry_economics.EconomicsGate(minimum_risk_atr=5, maximum_risk_atr=1)
    with pytest.raises(ValueError, match="finite"):
        entry_economics.EconomicsGate(maximum_friction_r=float("nan"))
