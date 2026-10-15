from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_structure import SPEC, candles, higher, lower

from indicators.domain import canonical_json
from indicators.h1_session_continuity import SignalRule, structure_timeline


def test_day_extrema_only_publish_after_ny17_and_keep_friday_until_monday():
    from indicators.ob_pdh_ifvg import previous_day_levels

    start = datetime(2026, 1, 8, 22, tzinfo=UTC)
    bars = candles([(100, 102, 98, 101)] * 288, "M5", start)
    assert previous_day_levels(bars[:-1])["levels"] == []
    result = previous_day_levels(bars)
    assert len(result["levels"]) == 2
    low, high = sorted(result["levels"], key=lambda x: x["price"])
    assert (low["price"], high["price"]) == (98, 102)
    assert low["known_at"] == datetime(2026, 1, 9, 22, tzinfo=UTC)
    assert low["valid_until"] == datetime(2026, 1, 13, 22, tzinfo=UTC)
    assert low["source"] == "previous_trading_day_low"


def test_dst_day_uses_new_york_boundary_and_partial_day_is_disclosed():
    from indicators.ob_pdh_ifvg import previous_day_levels

    bars = candles([(100, 102, 98, 101)] * 288, "M5", datetime(2026, 7, 1, 21, tzinfo=UTC))
    result = previous_day_levels(bars)
    assert result["levels"][0]["known_at"] == datetime(2026, 7, 2, 21, tzinfo=UTC)
    assert previous_day_levels(bars[1:])["levels"] == []
    assert previous_day_levels(bars[1:])["decisions"][0]["reason"] == "partial_first_day"


def day_low(clock, price=99.5):
    return dict(
        id="day-low",
        side="low",
        price=price,
        known_at=clock,
        range_first_open=clock - timedelta(days=1),
        source="previous_trading_day_low",
        valid_until=clock + timedelta(days=4),
    )


@pytest.mark.parametrize("short", [False, True])
def test_external_sweep_licenses_real_ifvg_without_future_level_use(short):
    from indicators.ob_pdh_ifvg_scan import scan

    bars = lower()
    contexts = structure_timeline(higher(), SPEC, 1)
    level = day_low(bars[14].open_time)
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
        contexts = [
            c | dict(direction="short" if c["direction"] == "long" else None) for c in contexts
        ]
        level = level | dict(side="high", price=200.5, source="previous_trading_day_high")
    rule = SignalRule(h1_hours=24, sweep_required=True)
    got = scan(bars, contexts, SPEC, rule, [level])
    assert len(got["setups"]) == 1
    assert got["setups"][0].details["sweep"]["level"]["id"] == "day-low"
    assert got["setups"][0].sweep_time == bars[-1].close_time
    future = level | dict(known_at=bars[-1].close_time + timedelta(minutes=5))
    assert scan(bars, contexts, SPEC, rule, [future])["setups"] == []


def test_append_future_daily_bars_cannot_rewrite_published_levels():
    from indicators.ob_pdh_ifvg import previous_day_levels

    start = datetime(2026, 1, 8, 22, tzinfo=UTC)
    bars = candles([(100, 102, 98, 101)] * 288, "M5", start)
    future = candles([(100, 1000, 1, 900)] * 288, "M5", bars[-1].close_time)
    full = previous_day_levels(bars + future)
    assert canonical_json(
        [x for x in full["levels"] if x["known_at"] <= bars[-1].close_time]
    ) == canonical_json(previous_day_levels(bars)["levels"])


def test_union_same_direction_clock_keeps_one_entry_with_ifvg_priority():
    from indicators.h1_fvg_ifvg import scan
    from indicators.ob_pdh_ifvg import merge_sources

    s = scan(lower(), structure_timeline(higher(), SPEC, 1), SPEC, SignalRule(h1_hours=24))[
        "setups"
    ][0]
    block = replace(s, setup_id="ob", details=s.details | dict(source_kind="order_block"))
    opposite = replace(block, setup_id="opposite", direction="short")
    result = merge_sources([s], [block, opposite])
    assert len(result) == 2
    assert next(x for x in result if x.direction == "long").setup_id == s.setup_id


def test_swept_daily_level_is_consumed_and_expired_level_cannot_license_trade():
    from indicators.ob_pdh_ifvg import sweep_events

    bars = candles([(100, 100.2, 99.4, 100)] * 3, "M5")
    events = sweep_events(bars, [day_low(bars[0].open_time)], SPEC)
    assert events[0]["sweeps"]["long"]["known_at"] == bars[0].close_time
    assert events[-1]["sweeps"]["long"]["known_at"] == bars[0].close_time
    old = day_low(bars[0].open_time) | dict(valid_until=bars[0].open_time)
    assert all(not e["sweeps"] for e in sweep_events(bars, [old], SPEC))


def test_two_sided_sweep_does_not_create_direction_and_gap_resets_recent():
    from indicators.ob_pdh_ifvg import sweep_events

    bars = candles([(100, 101, 99, 100)], "M5")
    lo = day_low(bars[0].open_time)
    hi = lo | dict(id="day-high", side="high", price=100.5, source="previous_trading_day_high")
    assert sweep_events(bars, [lo, hi], SPEC)[0]["ambiguous"]
    assert sweep_events(bars, [lo, hi], SPEC)[0]["sweeps"] == {}
    tail = candles([(100, 100.1, 99.9, 100)], "M5", bars[0].close_time + timedelta(minutes=5))
    assert sweep_events(bars + tail, [lo], SPEC)[-1]["sweeps"] == {}


def test_order_block_waits_for_confirmation_and_records_external_sweep():
    from test_order_block import sample

    from indicators.ob_pdh_ifvg import order_block_source

    bars, contexts = sample()
    level = day_low(bars[0].open_time, 98.5)
    full = order_block_source(bars, contexts, SPEC, [level])
    assert len(full["setups"]) == 1
    s = full["setups"][0]
    assert s.inversion_time == bars[19].close_time
    assert s.details["sweep"]["level"]["source"] == "previous_trading_day_low"
    assert s.details["stop_regions"]["sweep"]["low"] == 98
    assert order_block_source(bars[:19], contexts, SPEC, [level])["setups"] == []


def test_friday_daily_level_can_be_swept_monday_but_consumed_level_is_not_restored():
    from indicators.ob_pdh_ifvg import sweep_events

    friday = datetime(2026, 1, 9, 22, tzinfo=UTC)
    monday = datetime(2026, 1, 12, 12, tzinfo=UTC)
    before = candles([(100, 100.2, 99.9, 100)], "M5", friday)
    after = candles([(100, 100.2, 99.4, 100)], "M5", monday)
    level = day_low(friday)
    assert (
        sweep_events(before + after, [level], SPEC)[-1]["sweeps"]["long"]["known_at"]
        == after[0].close_time
    )
    consumed = candles([(100, 100.2, 99.4, 100)], "M5", friday)
    assert sweep_events(consumed + after, [level], SPEC)[-1]["sweeps"] == {}


def test_order_block_regional_stop_includes_block_origin_and_actual_sweep():
    from test_order_block import sample

    from indicators.ob_pdh_ifvg import order_block_source, regionalize

    bars, contexts = sample()
    parent = order_block_source(bars, contexts, SPEC, [day_low(bars[0].open_time, 98.5)])["setups"][
        0
    ]
    child = regionalize(parent, bars, SPEC)
    assert {x["name"] for x in child.details["regional_evidence"]["components"]} == {
        "block",
        "origin",
        "sweep",
    }
    assert child.details["stop_regions"]["regional"]["low"] == 97.5
    assert child.details["execution_priority"]
