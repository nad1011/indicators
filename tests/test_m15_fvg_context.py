from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_fvg_delivery import sample
from test_h1_m5_account import SPEC, candles

from indicators.domain import Candle, canonical_json


def m5_sample(short=False):
    src = sample(short)
    start = src[0].open_time
    bars = []
    for i, b in enumerate(src):
        clock = start + timedelta(minutes=15 * i)
        bars.extend(
            [
                Candle("NAS100", "M5", clock, b.open, b.high, b.low, b.close),
                Candle(
                    "NAS100", "M5", clock + timedelta(minutes=5), b.close, b.close, b.close, b.close
                ),
                Candle(
                    "NAS100",
                    "M5",
                    clock + timedelta(minutes=10),
                    b.close,
                    b.close,
                    b.close,
                    b.close,
                ),
            ]
        )
    return bars


def move(bar, clock, **fields):
    return replace(
        bar,
        open_time=clock,
        source_opens=tuple(clock + timedelta(minutes=5 * k) for k in range(3)),
        **fields,
    )


def test_exact_aggregation_provenance_and_incomplete_slots_never_emit():
    from indicators.m15_fvg_context import aggregate

    bars = m5_sample()
    result = aggregate(bars, SPEC)
    assert len(result) == 19
    assert result[0].timeframe == "M15" and result[0].close_time == bars[2].close_time
    assert result[0].open == bars[0].open and result[0].high == max(b.high for b in bars[:3])
    assert result[0].source_opens == tuple(b.open_time for b in bars[:3])
    assert len(aggregate(bars[:-1], SPEC)) == 18
    assert len(aggregate(bars[1:], SPEC)) == 18
    assert len(aggregate(bars[:1] + bars[2:], SPEC)) == 18
    assert canonical_json(aggregate(bars[:20], SPEC)) == canonical_json(result[:6])


@pytest.mark.parametrize("short", [False, True])
def test_formation_respect_and_farclose_invalidation_mirrored(short):
    from indicators.m15_fvg_context import aggregate, timeline

    bars = aggregate(m5_sample(short), SPEC)
    out = timeline(bars, SPEC)
    events = out["context_events"]
    assert events[16]["direction"] is None
    assert events[17]["direction"] == ("short" if short else "long")
    assert events[17]["m15_fvg"]["formation_known_at"] == bars[16].close_time
    assert events[17]["timeframe"] == "M15"
    assert events[18]["direction"] is None
    assert "h1_fvg" not in events[17]
    assert canonical_json(timeline(bars[:18], SPEC)) == canonical_json(
        {
            "context_events": events[:18],
            "decisions": [d for d in out["decisions"] if d["known_at"] <= bars[17].close_time],
        }
    )


def test_missing_quarterhour_clears_active_pending_and_prior_atr():
    from indicators.m15_fvg_context import aggregate, timeline

    bars = aggregate(m5_sample()[:54], SPEC)
    bars.append(move(bars[-1], bars[-1].close_time + timedelta(minutes=15)))
    e = timeline(bars, SPEC)["context_events"][-1]
    assert e["direction"] is None and "m15_fvg" not in e


def test_weak_first_touch_cannot_retry_and_active_expires_from_formation():
    from indicators.m15_fvg_context import aggregate, timeline

    bars = aggregate(m5_sample()[:54], SPEC)
    weak = bars[:-1] + [replace(bars[-1], open=105, close=104)]
    weak.append(move(bars[-1], bars[-1].close_time))
    assert timeline(weak, SPEC)["context_events"][-1]["direction"] is None
    for _ in range(24):
        bars.append(move(bars[-1], bars[-1].close_time, open=106, low=105, high=107, close=106))
    events = timeline(bars, SPEC)["context_events"]
    assert events[-2]["direction"] == "long"
    assert events[-1]["direction"] is None


def test_context_bridge_has_real_observation_clock_and_strict_quarter_freshness():
    from indicators.m15_context_source import bridge

    bars = candles([(100, 101, 99, 100)] * 5, "M5", start=m5_sample()[0].open_time)
    ctx = [
        dict(
            direction="long",
            structure_known_at=bars[0].open_time,
            observed_at=bars[0].open_time,
            timeframe="M15",
            context_kind="observed_m15_respected_fvg",
        )
    ]
    out = bridge(bars, ctx)
    assert out[0]["direction"] == "long" and out[0]["observed_at"] == bars[0].close_time
    assert out[0]["last_m15_observed_at"] == ctx[0]["observed_at"]
    assert out[2]["direction"] is None
    assert out[2]["observed_at"] == bars[2].close_time
    assert out[2]["last_m15_observed_at"] == ctx[0]["observed_at"]


def test_m5_gap_inside_current_quarter_cannot_reuse_pre_gap_context():
    from indicators.m15_context_source import bridge

    bars = candles([(100, 101, 99, 100)] * 2, "M5", start=m5_sample()[0].open_time)
    bars[1] = replace(bars[1], open_time=bars[1].open_time + timedelta(minutes=1))
    ctx = [
        dict(
            direction="long",
            structure_known_at=bars[0].open_time,
            observed_at=bars[0].open_time,
            timeframe="M15",
        )
    ]
    assert bridge(bars, ctx)[-1]["direction"] is None
