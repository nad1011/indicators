from dataclasses import replace
from datetime import timedelta

import pytest
from test_context_tiers import fixture
from test_research_search import SPEC

from indicators.direct_ifvg_quality import entry_features
from indicators.research_search import CandleSeries


def test_direct_quality_features_only_use_completed_context_and_opening_bid():
    bars, setup = fixture()
    original = entry_features(setup, CandleSeries(bars), SPEC)
    assert original["inversion_body_atr"] == 0.5
    assert original["zone_width_atr"] == 1
    assert original["risk_atr"] == 5
    assert original["ny_cash"] == 1
    changed = bars[:80] + [replace(b, high=10000, low=1, close=5000, spread=999) for b in bars[80:]]
    assert entry_features(setup, CandleSeries(changed), SPEC) == original
    assert entry_features(setup, CandleSeries(bars[:81]), SPEC) == original
    changed[80] = replace(changed[80], open=181)
    assert entry_features(setup, CandleSeries(changed), SPEC) != original


def test_direct_geometry_mirrors_and_unknown_context_never_gets_a_score():
    bars, setup = fixture()
    original = entry_features(setup, CandleSeries(bars), SPEC)
    mirrored = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in bars
    ]
    short = replace(
        setup,
        direction="short",
        entry=400 - setup.entry,
        stop_loss=400 - setup.stop_loss,
        take_profit=400 - setup.take_profit,
        zone_low=400 - setup.zone_high,
        zone_high=400 - setup.zone_low,
    )
    reflected = entry_features(short, CandleSeries(mirrored), SPEC)
    assert reflected.pop("direction_long") == 0
    original.pop("direction_long")
    assert reflected == pytest.approx(original)
    with pytest.raises(ValueError, match="zone"):
        entry_features(replace(setup, zone_low=None), CandleSeries(bars), SPEC)
    with pytest.raises(ValueError, match="zone"):
        entry_features(
            replace(setup, fvg_time=setup.inversion_time + timedelta(minutes=5)),
            CandleSeries(bars),
            SPEC,
        )
    with pytest.raises(ValueError, match="gap"):
        series = CandleSeries(bars)
        series.unresolved[30] = True
        entry_features(setup, series, SPEC)
    with pytest.raises(ValueError, match="H1"):
        entry_features(replace(setup, h1_status="not_applicable"), CandleSeries(bars), SPEC)
    available = entry_features(replace(setup, h1_status="unavailable"), CandleSeries(bars), SPEC)
    assert available["h1_unavailable"] == 1
