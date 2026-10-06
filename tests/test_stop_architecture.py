from dataclasses import replace

import pytest
from test_context_tiers import fixture
from test_research_search import SPEC

from indicators.research_search import CandleSeries
from indicators.stop_architecture import StopRule, transform


def test_geometry_definitions_use_known_signal_context():
    bars, setup = fixture()
    series = CandleSeries(bars)
    assert transform(setup, series, SPEC, StopRule("structural", 1)).stop_loss == 170
    assert transform(setup, series, SPEC, StopRule("structural", 0.75)).stop_loss == 172.5
    assert transform(setup, series, SPEC, StopRule("atr", 1.5)).stop_loss == 177
    assert transform(setup, series, SPEC, StopRule("zone", buffer_atr=0.25)).stop_loss == 172.5
    assert transform(setup, series, SPEC, StopRule("sweep", buffer_atr=0.25)).stop_loss == 170.5
    assert transform(setup, series, SPEC, StopRule("bars", lookback=3)).stop_loss == 176
    assert setup.stop_loss == 170


def test_signal_only_transform_ignores_every_opening_field_and_future():
    bars, setup = fixture()
    rule = StopRule("bars", buffer_atr=0.1, lookback=6)
    before = transform(setup, CandleSeries(bars), SPEC, rule)
    changed = bars[:80] + [
        replace(b, open=5000, high=10000, low=1, close=9000, spread=999) for b in bars[80:]
    ]
    assert transform(setup, CandleSeries(changed), SPEC, rule) == before
    assert transform(setup, CandleSeries(bars[:80]), SPEC, rule) == before
    changed[74] = replace(changed[74], low=1)
    assert transform(setup, CandleSeries(changed), SPEC, rule) != before


def test_short_geometry_is_symmetric_and_stops_round_outward():
    bars, setup = fixture()
    reflected = [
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
    )
    for rule in [
        StopRule("structural", 1.25),
        StopRule("atr", 0.751),
        StopRule("zone", buffer_atr=0.251),
        StopRule("sweep", buffer_atr=0.251),
        StopRule("bars", lookback=3),
    ]:
        long_result = transform(setup, CandleSeries(bars), SPEC, rule)
        short_result = transform(short, CandleSeries(reflected), SPEC, rule)
        assert short_result.stop_loss == pytest.approx(400 - long_result.stop_loss)
    assert transform(setup, CandleSeries(bars), SPEC, StopRule("atr", 0.751)).stop_loss == 178.49
    assert (
        transform(short, CandleSeries(reflected), SPEC, StopRule("atr", 0.751)).stop_loss == 221.51
    )


def test_invalid_context_and_parameters_are_not_silently_absolute_risk():
    bars, setup = fixture()
    series = CandleSeries(bars)
    with pytest.raises(ValueError, match="signed"):
        transform(replace(setup, stop_loss=181), series, SPEC, StopRule("structural"))
    with pytest.raises(ValueError, match="zone"):
        transform(replace(setup, zone_low=None), series, SPEC, StopRule("zone"))
    with pytest.raises(ValueError, match="sweep"):
        transform(replace(setup, sweep_time=bars[80].close_time), series, SPEC, StopRule("sweep"))
    with pytest.raises(ValueError, match="warmup"):
        transform(setup, CandleSeries(bars[78:]), SPEC, StopRule("bars", lookback=3))
    series.unresolved[78] = True
    with pytest.raises(ValueError, match="gap"):
        transform(setup, series, SPEC, StopRule("bars", lookback=3))
    for kwargs in [
        dict(mode="bad"),
        dict(mode="atr", multiple=float("nan")),
        dict(mode="zone", buffer_atr=-1),
        dict(mode="bars", lookback=0),
    ]:
        with pytest.raises(ValueError):
            StopRule(**kwargs)
