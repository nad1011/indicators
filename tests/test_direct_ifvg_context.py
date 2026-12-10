from dataclasses import replace
from datetime import timedelta

import pytest
from test_context_tiers import fixture
from test_research_search import SPEC

from indicators.direct_ifvg_context import annotate, features, permits
from indicators.domain import Candle, canonical_json
from indicators.research_search import CandleSeries
from indicators.stop_architecture import StopRule, transform


def test_closed_annotation_preserves_original_plan_and_is_prefix_stable():
    bars, s = fixture()
    before = canonical_json(s)
    expected = annotate([s], bars[:80], [], SPEC)[0]
    future = [replace(b, open=500, high=1000, low=1, close=800, spread=999) for b in bars[80:]]
    future_h1 = Candle("NAS100", "H1", s.inversion_time + timedelta(hours=1), 500, 1000, 1, 800)
    assert annotate([s], bars[:80] + future, [future_h1], SPEC)[0] == expected
    assert canonical_json(s) == before
    for key in ["setup_id", "entry", "stop_loss", "take_profit", "actual_rr", "fvg_time", "score"]:
        assert getattr(expected, key) == getattr(s, key)
    assert expected.details["atr_inversion"] == 3
    assert expected.h1_status == "unavailable"
    assert expected.details["direct_ifvg_context"]["m5_close"] == s.inversion_time


def test_directional_features_and_zone_stop_mirror_without_future_fields():
    bars, s = fixture()
    original = features(s, CandleSeries(bars))
    assert original == dict(inversion_body_atr=0.5, zone_width_atr=1)
    assert permits("body0.5", original)
    assert not permits("body1", original)
    assert permits("zone0.25", original)
    changed = bars[:80] + [replace(b, high=1000, low=1, close=800) for b in bars[80:]]
    assert features(s, CandleSeries(changed)) == original
    mirrored_bars = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in bars
    ]
    mirrored = replace(
        s,
        direction="short",
        entry=400 - s.entry,
        stop_loss=400 - s.stop_loss,
        take_profit=400 - s.take_profit,
        zone_low=400 - s.zone_high,
        zone_high=400 - s.zone_low,
    )
    assert features(mirrored, CandleSeries(mirrored_bars)) == original
    a = transform(s, CandleSeries(bars), SPEC, StopRule("zone", buffer_atr=0.1))
    b = transform(mirrored, CandleSeries(mirrored_bars), SPEC, StopRule("zone", buffer_atr=0.1))
    assert a.stop_loss == pytest.approx(400 - b.stop_loss)


def test_missing_closed_context_never_passes_required_filter_and_controls_survive():
    bars, s = fixture()
    for atr in [None, 0, float("nan"), float("inf")]:
        f = features(replace(s, details=dict(atr_inversion=atr)), CandleSeries(bars))
        assert permits("none", f)
        assert not permits("body0.5", f)
        assert not permits("zone0.1", f)
    assert not permits("body0.5", features(s, CandleSeries(bars[:79])))
    assert not permits("zone0.1", features(replace(s, zone_low=None), CandleSeries(bars)))
    assert not permits(
        "zone0.1",
        features(replace(s, fvg_time=s.inversion_time + timedelta(minutes=5)), CandleSeries(bars)),
    )
    with pytest.raises(ValueError):
        permits("future_profit", {})
