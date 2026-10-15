from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import START, candles
from test_h1_m5_limit_entry import events, setup
from test_h1_m5_management import SPEC

from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.h1_m5_reclaim_confirmation import ReclaimRule, confirmation
from indicators.research_search import CandleSeries


def check(rows, rule=None, parent=None, context=None):
    default = events() + [
        dict(
            direction="long",
            structure_known_at=START,
            observed_at=START + timedelta(hours=1),
        )
    ]
    return confirmation(
        parent or setup(),
        CandleSeries(rows),
        ContextTimeline(context or default),
        SPEC,
        rule or ReclaimRule(),
    )


def test_completed_reclaim_schedules_next_open_and_stop_region_is_known():
    rows = candles(
        [
            (100, 100.1, 99.9, 100),
            (100, 100.2, 99.6, 99.7),
            (99.7, 100, 99.3, 99.9),
            (100, 100.3, 99.8, 100.1),
        ],
        "M5",
    )
    out = check(rows)
    assert out["status"] == "confirmed"
    s = out["setup"]
    assert s.inversion_time == rows[2].close_time == rows[3].open_time
    assert s.details["parent_inversion_time"] == setup().inversion_time
    assert s.details["stop_regions"]["pullback"]["low"] == 99.3
    assert s.details["stop_regions"]["pullback"]["known_at"] == s.inversion_time
    assert s.details["stop_regions"]["ifvg"] == setup().details["stop_regions"]["ifvg"]
    alt = rows[:3] + [replace(rows[3], high=1000, low=1, close=900)]
    assert check(alt) == out


def test_touch_before_reclaim_accumulates_region_but_first_confirmation_is_fixed():
    rows = candles(
        [
            (100, 100.1, 99.9, 100),
            (100, 100.1, 99.2, 99.5),
            (99.5, 100, 98.8, 99.5),
            (99.5, 100.3, 99.4, 100),
            (100, 100.3, 99.8, 100.1),
        ],
        "M5",
    )
    out = check(rows)
    assert out["setup"].inversion_time == rows[3].close_time
    assert out["setup"].details["stop_regions"]["pullback"]["low"] == 98.8
    assert out["evidence"]["retest_known_at"] == rows[1].close_time


def test_short_confirmation_is_reflected_with_bid_evidence():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9), (100, 100.3, 99.8, 100.1)], "M5"
    )
    long = check(rows)
    original = setup()
    short = replace(
        original,
        direction="short",
        zone_low=200 - original.zone_high,
        zone_high=200 - original.zone_low,
    )
    reflected = [
        replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
        for b in rows
    ]
    context = [dict(direction="short", structure_known_at=START, observed_at=START)]
    out = check(reflected, parent=short, context=context)
    assert out["status"] == long["status"] == "confirmed"
    assert out["setup"].inversion_time == long["setup"].inversion_time
    assert out["setup"].details["stop_regions"]["pullback"]["high"] == 100.7


def test_sweep_reclaim_requires_prior_six_contiguous_candles_and_recovery():
    rows = candles(
        [(100, 100.1, 99.8, 100)] * 7 + [(99.7, 100.2, 99.3, 100)] + [(100, 100.3, 99.8, 100.1)],
        "M5",
    )
    parent = replace(setup(), inversion_time=rows[6].close_time)
    out = check(rows, ReclaimRule("sweep_reclaim", 6), parent=parent)
    assert out["status"] == "confirmed"
    assert out["evidence"]["liquidity_level"] == 99.8
    assert out["setup"].sweep_time == rows[7].close_time
    small = rows[:7] + [replace(rows[7], open=99.4, close=99.7)] + rows[8:]
    assert check(small, ReclaimRule("sweep_reclaim", 6), parent=parent)["status"] != "confirmed"


def test_strong_body_is_directional_and_exact_tick_reclaim_is_accepted():
    rows = candles([(100, 100.1, 99.9, 100), (99.2, 99.7, 99, 99.7), (99.7, 100, 99.6, 99.8)], "M5")
    out = check(rows, ReclaimRule("strong_reclaim", 6))
    assert out["status"] == "confirmed"
    exact = rows[:1] + [replace(rows[1], close=99.6)] + rows[2:]
    assert check(exact)["status"] == "confirmed"
    assert check(exact, ReclaimRule("strong_reclaim", 6))["status"] != "confirmed"


def test_opposite_and_stale_h1_cancel_and_future_h1_cannot_license():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9), (100, 100.3, 99.8, 100.1)], "M5"
    )
    opposite = events() + [
        dict(
            direction="short", structure_known_at=rows[1].close_time, observed_at=rows[1].close_time
        )
    ]
    assert check(rows, context=opposite)["status"] == "h1_context_cancelled"
    stale = [
        dict(direction="long", structure_known_at=START - timedelta(hours=24), observed_at=START)
    ]
    assert check(rows, context=stale)["status"] == "h1_context_cancelled"
    future = [
        dict(
            direction="long", structure_known_at=rows[2].close_time, observed_at=rows[2].close_time
        )
    ]
    assert check(rows, context=future)["status"] == "h1_context_cancelled"


@pytest.mark.parametrize("expiry", [6, 12])
def test_exact_expiry_and_missing_next_open_are_audited(expiry):
    rows = candles([(100, 100.1, 99.9, 100)] * (expiry + 1), "M5")
    assert check(rows, ReclaimRule(expiry_bars=expiry))["status"] == "expired"
    rows[-1] = replace(rows[-1], open=99.7, low=99.3, high=100, close=99.9)
    assert check(rows, ReclaimRule(expiry_bars=expiry))["status"] == "confirmed_no_next_open"
    rows += candles([(100, 100.2, 99.8, 100)], "M5", rows[-1].close_time)
    assert check(rows, ReclaimRule(expiry_bars=expiry))["status"] == "confirmed"


def test_gap_and_far_edge_close_cancel_before_later_reclaim():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99, 99.2, 98.3, 98.4), (98.4, 100.1, 98.4, 100)], "M5"
    )
    assert check(rows)["status"] == "zone_close_invalidated"
    gap = rows[:1] + [replace(rows[1], open_time=rows[1].open_time + timedelta(minutes=5))]
    assert check(gap)["status"] == "missing_bar_cancelled"


def test_unknown_rule_is_rejected():
    with pytest.raises(ValueError):
        ReclaimRule("outcome_fitted", 6)


def test_missing_h1_observation_cancels_even_if_old_bos_is_still_within_24h():
    rows = candles(
        [(100, 100.1, 99.9, 100)] * 12 + [(99.7, 100, 99.3, 99.9), (100, 100.2, 99.8, 100)], "M5"
    )
    parent = replace(setup(), inversion_time=rows[11].close_time)
    assert check(rows, parent=parent, context=events())["status"] == "h1_context_cancelled"


def test_missing_next_open_does_not_change_completed_setup_evidence():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9), (100, 100.2, 99.8, 100)], "M5"
    )
    expected = check(rows)
    futuregap = rows[:2] + [replace(rows[2], open_time=rows[2].open_time + timedelta(minutes=5))]
    out = check(futuregap)
    assert out["status"] == "confirmed_next_open_gap"
    assert out["setup"] == expected["setup"] and out["evidence"] == expected["evidence"]
