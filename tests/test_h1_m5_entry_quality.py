from dataclasses import replace

import pytest
from test_h1_m5_account import candles, signal
from test_h1_m5_management import SPEC

from indicators.h1_m5_entry_quality import EntryQuality, decision
from indicators.research import Costs
from indicators.research_search import CandleSeries


def data():
    return candles([(100, 100.7, 99.9, 100.5), (100.5, 101, 100.4, 100.6)], "M5")


def test_policy_uses_closed_inversion_body_and_known_entry_quotes():
    rows = data()
    setup = signal()
    out = decision(
        setup,
        CandleSeries(rows),
        SPEC,
        Costs(spread_points=1, slippage_points=0.5),
        "ifvg",
        EntryQuality("body0.5"),
    )
    assert out["allowed"]
    assert out["features"]["body_atr"] == 0.5
    assert out["features"]["friction_points_estimate"] == 2
    assert out["features"]["gross_risk_points"] == 4
    assert out["features"]["friction_to_stop"] == 0.5
    assert not decision(
        setup,
        CandleSeries(rows),
        SPEC,
        Costs(spread_points=1, slippage_points=0.5),
        "ifvg",
        EntryQuality("cost0.1"),
    )["allowed"]


def test_short_body_and_friction_are_directional_without_double_spread():
    rows = [
        replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
        for b in data()
    ]
    s = signal()
    old = s.details["stop_regions"]["ifvg"]
    short = replace(
        s,
        direction="short",
        details=s.details
        | dict(stop_regions={"ifvg": old | dict(low=300 - old["high"], high=300 - old["low"])}),
    )
    out = decision(
        short,
        CandleSeries(rows),
        SPEC,
        Costs(spread_points=1, slippage_points=0.5),
        "ifvg",
        EntryQuality("body0.5"),
    )
    assert out["features"]["body_atr"] == 0.5
    assert out["features"]["friction_points_estimate"] == 2
    assert out["features"]["gross_risk_points"] == 3


def test_sweep_close_policy_missing_region_and_future_bar_invariance():
    rows = data()
    s = signal()
    assert not decision(s, CandleSeries(rows), SPEC, Costs(), "ifvg", EntryQuality("sweep_close"))[
        "allowed"
    ]
    s = replace(s, sweep_time=rows[0].close_time)
    rows[0] = replace(rows[0], close=100.65)
    expected = decision(s, CandleSeries(rows), SPEC, Costs(), "ifvg", EntryQuality("sweep_close"))
    assert expected["allowed"]
    assert not decision(s, CandleSeries(rows), SPEC, Costs(), "sweep", EntryQuality())["allowed"]
    future = rows + [replace(rows[-1], open_time=rows[-1].close_time, high=1000, low=1, close=900)]
    assert (
        decision(s, CandleSeries(future), SPEC, Costs(), "ifvg", EntryQuality("sweep_close"))
        == expected
    )


def test_rule_cannot_use_arbitrary_outcome_thresholds():
    with pytest.raises(ValueError):
        EntryQuality("fit_after_win")
