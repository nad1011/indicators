from dataclasses import replace

import pytest
from test_context_tiers import fixture

from indicators.regime_management import RegimeRule, snapshot
from indicators.research_search import CandleSeries


def test_known_directional_context_arithmetic_and_inclusive_routing():
    bars, setup = fixture()
    context = snapshot(setup, CandleSeries(bars))
    assert context == dict(
        momentum12_atr=6, directional_efficiency12=1, volatility_ratio=1, inversion_body_atr=0.5
    )
    assert RegimeRule("momentum12_atr", 6).select(context) == "true"
    assert RegimeRule("momentum12_atr", 6.01).select(context) == "false"
    assert RegimeRule("inversion_body_atr", 0.5).select(context) == "true"


def test_context_reads_no_opening_or_future_fields_and_is_prefix_stable():
    bars, setup = fixture()
    context = snapshot(setup, CandleSeries(bars))
    changed = bars[:80] + [
        replace(b, open=500, high=1000, low=1, close=800, spread=999) for b in bars[80:]
    ]
    assert snapshot(setup, CandleSeries(changed)) == context
    assert snapshot(setup, CandleSeries(bars[:80])) == context
    changed[78] = replace(changed[78], open=175, high=182, low=174, close=181)
    assert snapshot(setup, CandleSeries(changed)) != context


def test_signed_directional_flow_reflects_price_inversion_and_flat_is_defined():
    bars, setup = fixture()
    context = snapshot(setup, CandleSeries(bars))
    mirrored = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in bars
    ]
    assert snapshot(replace(setup, direction="short"), CandleSeries(mirrored)) == context
    against = snapshot(replace(setup, direction="short"), CandleSeries(bars))
    assert against["momentum12_atr"] == -6
    assert against["directional_efficiency12"] == -1
    flat = [replace(b, open=100, high=101, low=99, close=100) for b in bars]
    assert snapshot(setup, CandleSeries(flat))["directional_efficiency12"] == 0


def test_missing_unverified_gaps_and_invalid_features_cannot_become_routes():
    bars, setup = fixture()
    with pytest.raises(ValueError, match="warmup"):
        snapshot(setup, CandleSeries(bars[20:]))
    with pytest.raises(ValueError, match="ATR"):
        snapshot(replace(setup, details={}), CandleSeries(bars))
    series = CandleSeries(bars)
    series.unresolved[75] = True
    with pytest.raises(ValueError, match="gap"):
        snapshot(setup, series)
    for kwargs in [
        dict(feature="bad", threshold=0),
        dict(feature="momentum12_atr", threshold=float("nan")),
    ]:
        with pytest.raises(ValueError):
            RegimeRule(**kwargs)
    with pytest.raises(ValueError, match="finite"):
        RegimeRule("momentum12_atr", 0).select(dict(momentum12_atr=float("nan")))
