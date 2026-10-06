from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_research_search import SPEC

from indicators import context_tiers
from indicators.domain import Candle, Setup
from indicators.research_search import CandleSeries
from indicators.temporal_tiers import fit_temporal_ridge


def fixture():
    start = datetime(2024, 1, 10, 8, tzinfo=UTC)
    bars = [
        Candle(
            "NAS100",
            "M5",
            start + timedelta(minutes=5 * i),
            100 + i,
            102 + i,
            99 + i,
            101 + i,
            spread=5,
        )
        for i in range(82)
    ]
    setup = Setup(
        "context",
        "NAS100",
        "long",
        bars[79].close_time,
        180,
        170,
        200,
        2,
        sweep_time=bars[72].close_time,
        mss_time=bars[75].close_time,
        fvg_time=bars[77].close_time,
        zone_low=173,
        zone_high=175,
        score=dict(
            sweep=dict(source=8, penetration=5, reclaim=5),
            mss=dict(body=15, body_range=5, break_distance=5),
        ),
        h1_status="aligned",
        details=dict(
            atr_inversion=2,
            frozen_structure=dict(price=173, confirmed_at=bars[70].close_time),
            swept_levels=[dict(price=173, confirmed_at=bars[70].close_time)],
        ),
    )
    return bars, setup


def test_closed_context_ignores_opening_intrabar_data_and_all_future_bars():
    bars, setup = fixture()
    base = context_tiers.entry_context(setup, CandleSeries(bars), SPEC, "combined")
    changed = bars[:80] + [replace(b, high=10000, low=1, close=5000, spread=999) for b in bars[80:]]
    assert base == context_tiers.entry_context(setup, CandleSeries(changed), SPEC, "combined")
    assert base == context_tiers.entry_context(setup, CandleSeries(bars[:81]), SPEC, "combined")
    changed[80] = replace(changed[80], open=181)
    assert base != context_tiers.entry_context(setup, CandleSeries(changed), SPEC, "combined")


def test_directional_geometry_uses_actual_closed_sweep_and_structure():
    bars, setup = fixture()
    features = context_tiers.entry_context(setup, CandleSeries(bars), SPEC, "geometry")
    assert features["sweep_depth_atr"] == 1
    assert features["mss_break_atr"] == 1.5
    assert features["mss_body_atr"] == 0.5
    assert features["zone_width_atr"] == 1
    assert features["inversion_close_location"] == 2 / 3
    mirrored = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in bars
    ]
    short = replace(
        setup,
        direction="short",
        entry=220,
        stop_loss=230,
        take_profit=200,
        zone_low=225,
        zone_high=227,
        details=dict(
            atr_inversion=2,
            frozen_structure=dict(price=227, confirmed_at=bars[70].close_time),
            swept_levels=[dict(price=227, confirmed_at=bars[70].close_time)],
        ),
    )
    other = context_tiers.entry_context(short, CandleSeries(mirrored), SPEC, "geometry")
    for name in [
        "sweep_depth_atr",
        "mss_break_atr",
        "mss_body_atr",
        "zone_width_atr",
        "inversion_close_location",
        "opening_zone_distance_atr",
    ]:
        assert other[name] == pytest.approx(features[name])


def test_missing_warmup_or_future_structure_is_rejected():
    bars, setup = fixture()
    with pytest.raises(ValueError, match="warmup"):
        context_tiers.entry_context(setup, CandleSeries(bars[10:]), SPEC, "regime")
    bad = replace(
        setup,
        details=setup.details
        | dict(frozen_structure=dict(price=173, confirmed_at=bars[80].close_time)),
    )
    with pytest.raises(ValueError, match="available"):
        context_tiers.entry_context(bad, CandleSeries(bars), SPEC, "geometry")


def test_forecasts_preserve_signals_without_future_trade_labels():
    bars, setup = fixture()
    features = context_tiers.entry_context(setup, CandleSeries(bars), SPEC, "combined")
    decision = setup.inversion_time - timedelta(days=1)
    row = dict(
        setup_id="training",
        features=features,
        net_r=0.5,
        entry_time=decision - timedelta(days=3),
        exit_time=decision - timedelta(days=2),
        deadline=decision - timedelta(days=2),
        outcome_uncertain=False,
    )
    future = row | dict(setup_id="future", exit_time=decision + timedelta(days=5), net_r=-100)
    first = fit_temporal_ridge([row, future], decision, minimum_training=1)
    second = fit_temporal_ridge([row], decision, minimum_training=1)
    result = context_tiers.forecast_context_window(
        first, [setup], CandleSeries(bars), SPEC, decision, decision + timedelta(days=2), "combined"
    )
    assert set(result) == {setup.setup_id}
    assert result == context_tiers.forecast_context_window(
        second,
        [setup],
        CandleSeries(bars),
        SPEC,
        decision,
        decision + timedelta(days=2),
        "combined",
    )


def test_unknown_schema_is_rejected():
    bars, setup = fixture()
    with pytest.raises(ValueError, match="schema"):
        context_tiers.entry_context(setup, CandleSeries(bars), SPEC, "unknown")
