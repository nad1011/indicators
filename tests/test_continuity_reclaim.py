from dataclasses import replace
from datetime import timedelta

from test_h1_m5_account import START, candles
from test_h1_m5_limit_entry import setup
from test_h1_m5_management import SPEC

from indicators.continuity_reclaim import confirmed_source
from indicators.h1_m5_reclaim_confirmation import ReclaimRule
from indicators.research_search import CandleSeries


def context():
    return [dict(direction="long", structure_known_at=START, observed_at=START)]


def test_same_clock_prefers_earliest_original_signal_over_input_order_and_id():
    rows = candles(
        [(100, 100.1, 99.9, 100)] * 2 + [(99.7, 100, 99.3, 99.9), (100, 100.3, 99.8, 100.1)],
        "M5",
    )
    early = replace(setup(), setup_id="z-early")
    later = replace(setup(), setup_id="a-later", inversion_time=rows[1].close_time)
    out = confirmed_source([later, early], CandleSeries(rows), context(), SPEC, ReclaimRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.details["parent_setup_id"] == "z-early"
    assert s.inversion_time == rows[3].open_time
    assert [d["status"] for d in out["decisions"]] == ["confirmed", "confirmed"]
    assert [d["selected"] for d in out["decisions"]] == [True, False]


def test_cancelled_parent_and_missing_next_open_stay_visible_but_are_not_entries():
    rows = candles([(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9)], "M5")
    out = confirmed_source([setup()], CandleSeries(rows), context(), SPEC, ReclaimRule())
    assert not out["setups"]
    assert out["decisions"][0]["status"] == "confirmed_no_next_open"
    opposite = [dict(direction="short", structure_known_at=START, observed_at=START)]
    cancelled = confirmed_source([setup()], CandleSeries(rows), opposite, SPEC, ReclaimRule())
    assert not cancelled["setups"]
    assert cancelled["decisions"][0]["status"] == "h1_context_cancelled"


def test_future_price_changes_do_not_change_selected_confirmation():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9), (100, 100.3, 99.8, 100.1)],
        "M5",
    )
    future = [replace(rows[-1], open=10, high=900, low=1, close=500)]
    expected = confirmed_source([setup()], CandleSeries(rows), context(), SPEC, ReclaimRule())
    actual = confirmed_source(
        [setup()], CandleSeries(rows[:2] + future), context(), SPEC, ReclaimRule()
    )
    assert actual == expected
    assert actual["setups"][0].details["reclaim_evidence"]["known_at"] == rows[1].close_time


def test_future_h1_cannot_license_confirmation():
    rows = candles(
        [(100, 100.1, 99.9, 100), (99.7, 100, 99.3, 99.9), (100, 100.3, 99.8, 100.1)],
        "M5",
    )
    events = [
        dict(direction="long", structure_known_at=START, observed_at=START + timedelta(hours=1))
    ]
    out = confirmed_source([setup()], CandleSeries(rows), events, SPEC, ReclaimRule())
    assert not out["setups"]
    assert out["decisions"][0]["status"] == "h1_context_cancelled"


def test_month_statistics_do_not_treat_extreme_partial_month_as_typical():
    from indicators.continuity_reclaim import month_statistics

    rows = [
        dict(month="2025-01", partial_month=False, equity_profit_r=-9),
        dict(month="2025-02", partial_month=False, equity_profit_r=-8),
        dict(month="2025-03", partial_month=False, equity_profit_r=20),
        dict(month="2026-01", partial_month=False, equity_profit_r=7),
        dict(month="2026-02", partial_month=True, equity_profit_r=1000),
    ]
    out = month_statistics(rows)
    assert out["median_monthly_r"] == -0.5
    assert out["full_months_above_six_r"] == 2
    assert out["yearly_average_monthly_r"] == {"2025": 1, "2026": 7}
