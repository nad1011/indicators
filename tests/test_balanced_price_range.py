from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC

from indicators.balanced_price_range import scan
from indicators.domain import Candle, canonical_json


def sample(*, sweep=False, short=False):
    start = datetime(2026, 1, 5, 10, tzinfo=UTC)
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (102, 104, 101, 103),
        (103, 104, 97, 98),
        (98, 99, 97, 98),
        (98, 103, 97.5, 102),
        (102, 104, 100, 103),
        (99.6, 101.2, 96.8 if sweep else 99.4, 100.8),
        (100.8, 102, 100, 101),
    ]
    if short:
        rows = [(200 - o, 200 - low, 200 - high, 200 - c) for o, high, low, c in rows]
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), *row) for i, row in enumerate(rows)
    ]
    contexts = [
        dict(
            direction="short" if short else "long",
            observed_at=start + timedelta(hours=i),
            structure_known_at=start,
            protected_level=90,
        )
        for i in range(3)
    ]
    return bars, contexts


@pytest.mark.parametrize("depth", ["near", "midpoint"])
@pytest.mark.parametrize("short", [False, True])
def test_bpr_is_intersection_and_retest_follows_known_newer_gap(depth, short):
    bars, contexts = sample(short=short)
    result = scan(bars, contexts, SPEC, depth=depth, require_sweep=False)
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert (setup.zone_low, setup.zone_high) == ((100, 101) if short else (99, 100))
    assert setup.direction == ("short" if short else "long")
    assert setup.inversion_time == bars[19].close_time
    assert setup.fvg_time == bars[18].close_time
    assert setup.sweep_time is None
    region = setup.details["stop_regions"]["sequence"]
    assert region["known_at"] == bars[19].close_time
    assert region["high" if short else "low"] == (103 if short else 97)
    assert scan(bars[:19], contexts, SPEC, depth=depth, require_sweep=False)["setups"] == []


def test_sweep_is_advisory_or_required_and_stop_includes_actual_retest_wick():
    bars, contexts = sample()
    assert scan(bars, contexts, SPEC, depth="near", require_sweep=True)["setups"] == []
    bars, contexts = sample(sweep=True)
    setup = scan(bars, contexts, SPEC, depth="near", require_sweep=True)["setups"][0]
    assert setup.sweep_time == bars[19].close_time
    assert setup.details["stop_regions"]["sequence"]["low"] == 96.8
    assert setup.details["sweep"]["level"]["known_at"] == bars[19].open_time


@pytest.mark.parametrize("cause", ["gap", "h1", "far_close"])
def test_pending_bpr_cancels_before_retest_entry(cause):
    bars, contexts = sample()
    if cause == "gap":
        bars[19:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[19:]]
    elif cause == "h1":
        contexts.append(
            dict(
                direction="short",
                observed_at=bars[19].close_time,
                structure_known_at=bars[19].close_time,
                protected_level=110,
            )
        )
        contexts.sort(key=lambda c: c["observed_at"])
    else:
        bars[19] = replace(bars[19], low=98, close=98.5)
    result = scan(bars, contexts, SPEC, depth="near", require_sweep=False)
    assert result["setups"] == []
    assert any(d["stage"] == "cancelled" for d in result["decisions"])


def test_full_prefix_decisions_and_future_wick_cannot_rewrite_confirmed_setup():
    bars, contexts = sample()
    prefix = scan(bars[:20], contexts, SPEC, depth="near", require_sweep=False)
    bars[-1] = replace(bars[-1], high=900, low=1)
    full = scan(bars, contexts, SPEC, depth="near", require_sweep=False)
    assert full["setups"] == prefix["setups"]
    assert [d for d in full["decisions"] if d["known_at"] <= bars[19].close_time] == prefix[
        "decisions"
    ]


def test_invalid_configuration_and_missing_opposite_overlap_cannot_create_bpr():
    bars, contexts = sample()
    with pytest.raises(ValueError):
        scan(bars, contexts, SPEC, depth="invented", require_sweep=False)
    bars[18] = replace(bars[18], low=101.2)
    assert scan(bars, contexts, SPEC, depth="near", require_sweep=False)["setups"] == []


def test_whole_source_evidence_serializes_without_losing_exact_retest_level():
    bars, contexts = sample()
    result = scan(bars, contexts, SPEC, depth="midpoint", require_sweep=False)
    assert "99.5" in canonical_json(result)
