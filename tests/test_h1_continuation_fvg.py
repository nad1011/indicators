from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles


def fixture(short=False):
    rows = [(100, 101, 99, 100)] * 18
    rows[17] = (100, 101, 97, 100)
    rows += [(100, 106, 99.5, 105), (105, 107, 104, 106), (103.8, 106, 102, 105)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    direction = "short" if short else "long"
    contexts = [
        dict(
            direction=direction,
            structure_known_at=START - timedelta(hours=1),
            observed_at=START + timedelta(hours=i),
            protected_level=110 if short else 90,
        )
        for i in range(4)
    ]
    level = dict(
        id="known-liquidity",
        side="high" if short else "low",
        price=102 if short else 98,
        known_at=START,
        source="previous_trading_day_high" if short else "previous_trading_day_low",
        valid_until=START + timedelta(days=4),
    )
    return bars, contexts, [level]


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("edge", ["near", "midpoint"])
def test_sweep_then_displacement_then_ordinary_fvg_later_reclaim(short, edge):
    from indicators.h1_continuation_fvg import FvgRule, scan

    bars, contexts, levels = fixture(short)
    out = scan(bars, contexts, SPEC, FvgRule(edge), levels)
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.fvg_time == bars[19].close_time
    assert s.sweep_time == bars[17].close_time
    assert s.details["source_kind"] == "ordinary_fvg"
    assert s.details["ordinary_fvg"]["displacement_known_at"] == bars[18].close_time
    assert s.details["ordinary_fvg"]["sweep"]["known_at"] <= bars[18].open_time
    assert s.details["stop_regions"]["origin"]["known_at"] == bars[19].close_time
    assert not scan(bars[:20], contexts, SPEC, FvgRule(edge), levels)["setups"]


def test_future_cannot_change_confirmation_and_no_sweep_after_displacement():
    from indicators.h1_continuation_fvg import FvgRule, scan

    bars, contexts, levels = fixture()
    base = scan(bars, contexts, SPEC, FvgRule(), levels)["setups"]
    future = candles([(105, 150, 1, 100)], "M5", bars[-1].close_time)
    assert scan(bars + future, contexts, SPEC, FvgRule(), levels)["setups"] == base
    later = [levels[0] | dict(known_at=bars[18].close_time)]
    assert not scan(bars, contexts, SPEC, FvgRule(), later)["setups"]


def test_far_wick_break_or_gap_consumes_pending_fvg_without_revival():
    from indicators.h1_continuation_fvg import FvgRule, scan

    bars, contexts, levels = fixture()
    broken = (
        bars[:20]
        + [replace(bars[20], low=100.8)]
        + candles([(102, 106, 102, 105)], "M5", bars[-1].close_time)
    )
    assert not scan(broken, contexts, SPEC, FvgRule(), levels)["setups"]
    gapped = bars[:20] + [replace(bars[20], open_time=bars[20].open_time + timedelta(minutes=5))]
    assert not scan(gapped, contexts, SPEC, FvgRule(), levels)["setups"]


def test_weak_displacement_or_changed_h1_rejects_entry():
    from indicators.h1_continuation_fvg import FvgRule, scan

    bars, contexts, levels = fixture()
    weak = list(bars)
    weak[18] = replace(weak[18], open=104.8)
    assert not scan(weak, contexts, SPEC, FvgRule(), levels)["setups"]
    reversed_context = contexts[:2] + [
        contexts[2] | dict(observed_at=bars[-1].close_time, direction="short")
    ]
    assert not scan(bars, reversed_context, SPEC, FvgRule(), levels)["setups"]


def test_h1_must_be_aligned_when_displacement_closes_before_fvg_formation():
    from indicators.h1_continuation_fvg import FvgRule, scan

    bars, contexts, levels = fixture()
    delayed = [
        contexts[0] | dict(direction=None),
        contexts[1] | dict(observed_at=bars[19].close_time),
    ]
    assert not scan(bars, delayed, SPEC, FvgRule(), levels)["setups"]
