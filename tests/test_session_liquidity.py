from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC

from indicators.domain import Candle
from indicators.session_liquidity import scan, session_levels


def sample():
    start = datetime(2026, 1, 5, 5, tzinfo=UTC)  # midnight New York
    rows = [(100, 103, 97, 100)] * 72
    rows += [(100, 101, 99, 100)] * 15
    rows += [(99, 101, 96, 100), (100, 104, 98, 103), (103, 104, 102, 103)]
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), *row) for i, row in enumerate(rows)
    ]
    contexts = [
        dict(
            direction="long",
            observed_at=start + timedelta(hours=i),
            structure_known_at=start,
            protected_level=90,
        )
        for i in range(9)
    ]
    return bars, contexts


def test_session_not_known_before_boundary_and_future_extreme_cannot_revise_it():
    bars, _ = sample()
    earlier = session_levels(bars[:71])
    assert earlier["levels"] == []
    complete = session_levels(bars[:72])
    levels = complete["levels"]
    assert len(levels) == 2
    assert {level["price"] for level in levels} == {97, 103}
    assert all(level["known_at"] == bars[71].close_time for level in levels)
    altered = list(bars)
    altered[-1] = replace(altered[-1], high=900, low=1)
    assert [
        level
        for level in session_levels(altered)["levels"]
        if level["known_at"] <= bars[71].close_time
    ] == levels


def test_incomplete_bracket_is_recorded_and_does_not_create_liquidity():
    bars, _ = sample()
    result = session_levels(bars[:10] + bars[11:72])
    assert result["levels"] == []
    assert any(
        r["reason"] == "missing_m5_clocks" and r["missing_bars"] == 1 for r in result["decisions"]
    )


@pytest.mark.parametrize("date,expected", [("2025-03-09", 60), ("2025-11-02", 84)])
def test_dst_brackets_use_actual_utc_duration(date, expected):
    from zoneinfo import ZoneInfo

    ny = ZoneInfo("America/New_York")
    local = datetime.fromisoformat(date).replace(tzinfo=ny)
    start, end = local.astimezone(UTC), (local + timedelta(hours=6)).astimezone(UTC)
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=i * 5), 100, 103, 97, 100)
        for i in range(expected)
    ]
    result = session_levels(bars)
    assert len(result["levels"]) == 2
    assert result["decisions"][-1]["expected_bars"] == expected
    assert all(level["known_at"] == end for level in result["levels"])


@pytest.mark.parametrize("confirmation,index", [("reclaim", 87), ("breakout", 88)])
def test_session_sweep_uses_closed_confirmation_and_sequence_stop(confirmation, index):
    bars, contexts = sample()
    result = scan(bars, contexts, SPEC, confirmation=confirmation)
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.inversion_time == bars[index].close_time
    assert s.sweep_time == bars[87].close_time
    assert s.details["sweep"]["level"]["price"] == 97
    assert s.details["opposite_session_boundary"] == 103
    assert s.details["stop_regions"]["sequence"]["low"] == 96
    assert s.fvg_time is None and s.zone_low is None


def test_first_penetration_consumes_level_even_without_h1_or_rejection():
    bars, contexts = sample()
    bars[80] = replace(bars[80], low=96, close=96.5)
    assert scan(bars, contexts, SPEC, confirmation="reclaim")["setups"] == []


def test_pending_does_not_use_sweep_bar_and_cancels_before_confirmation():
    bars, contexts = sample()
    assert scan(bars[:88], contexts, SPEC, confirmation="breakout")["setups"] == []
    bars[88] = replace(bars[88], low=95)
    result = scan(bars, contexts, SPEC, confirmation="breakout")
    assert result["setups"] == []
    assert any(d["reason"] == "sweep_extreme_breached" for d in result["decisions"])


def test_future_and_prefix_cannot_rewrite_entries_and_opposed_h1_rejects():
    bars, contexts = sample()
    expected = scan(bars[:89], contexts, SPEC, confirmation="breakout")["setups"]
    assert expected
    bars[-1] = replace(bars[-1], high=900, low=1)
    assert scan(bars, contexts, SPEC, confirmation="breakout")["setups"] == expected
    assert (
        scan(bars, [c | dict(direction="short") for c in contexts], SPEC, confirmation="reclaim")[
            "setups"
        ]
        == []
    )
