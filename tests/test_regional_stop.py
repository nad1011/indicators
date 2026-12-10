from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles, signal

from indicators.regional_account import initialize, simulate
from indicators.regional_stop import RegionalRule, transform
from indicators.research import Costs
from indicators.research_search import CandleSeries


def sample():
    data = candles([(100, 101, 97 + i * 0.1, 100) for i in range(7)], "M5")
    setup = replace(signal(), inversion_time=data[-1].close_time, zone_low=98.1, zone_high=99)
    return setup, data


def test_union_stop_uses_outer_known_regions_and_preserves_entry_signal():
    setup, data = sample()
    setup.details["stop_regions"]["sweep"] = dict(low=96, high=101, known_at=data[2].close_time)
    setup.details["stop_regions"]["origin"] = dict(low=97, high=102, known_at=data[3].close_time)
    out = transform(setup, data, SPEC, RegionalRule("union", 6, 0.25))
    assert out.inversion_time == setup.inversion_time and out.entry == setup.entry
    assert out.details["stop_regions"]["regional"]["low"] == 96
    assert out.details["stop_regions"]["regional"]["high"] == 102
    assert setup.details["atr_inversion"] == 1
    assert out.details["atr_inversion"] == 1
    first = replace(data[-1], open_time=setup.inversion_time)
    state = initialize(out, first, SPEC, Costs(), None, stop_mode="regional")
    assert state["initial_stop"] == pytest.approx(95.7)  # tick-rounded below96-.25


def test_swing_uses_only_completed_contiguous_bars_at_signal():
    setup, data = sample()
    future = [replace(data[-1], open_time=setup.inversion_time, low=1, high=200)]
    out = transform(setup, data + future, SPEC, RegionalRule("swing", 6, 0.05))
    region = out.details["stop_regions"]["regional"]
    assert region["low"] == 97.1 and region["high"] == 101
    assert region["known_at"] == setup.inversion_time
    assert region["low"] != 1 and region["high"] != 200
    assert transform(setup, data, SPEC, RegionalRule("swing", 6, 0.05)) == out


def test_future_components_and_missing_lookback_are_rejected():
    setup, data = sample()
    setup.details["stop_regions"]["sweep"] = dict(
        low=1, high=200, known_at=setup.inversion_time + timedelta(minutes=5)
    )
    with pytest.raises(ValueError, match="future"):
        transform(setup, data, SPEC, RegionalRule("union", 6, 0.05))
    with pytest.raises(ValueError, match="contiguous"):
        transform(setup, data[:2] + data[3:], SPEC, RegionalRule("swing", 6, 0.05))


def test_short_region_uses_outer_high_and_keeps_original_atr_evidence():
    setup, data = sample()
    setup = replace(setup, direction="short")
    out = transform(setup, data, SPEC, RegionalRule("swing", 6, 0.5))
    first = replace(data[-1], open_time=setup.inversion_time)
    state = initialize(out, first, SPEC, Costs(), None, stop_mode="regional")
    assert state["initial_stop"] == pytest.approx(101.5)
    assert out.details["regional_evidence"]["original_atr"] == 1
    assert state["setup"] is out
    assert state["setup"].details["atr_inversion"] == 1


def test_regional_monthly_runner_resets_loss_and_risk_budget(monkeypatch):
    from datetime import UTC, datetime
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_regional_stop_study import monthly_account

    from indicators.monthly_reset import month_windows

    first = datetime(2026, 1, 5, 12, tzinfo=UTC)
    second = datetime(2026, 2, 2, 12, tzinfo=UTC)
    jan = candles([(100, 100.1, 99.9, 100), (100, 100.1, 90, 99)], "M5", first)
    feb = candles([(100, 100.1, 99.9, 100), (100, 106, 99.9, 105)], "M5", second)
    data = jan + feb
    setups = [
        replace(signal(), setup_id=str(n), inversion_time=b.close_time)
        for n, b in enumerate((jan[0], feb[0]))
    ]
    setups = [transform(s, data, SPEC, RegionalRule()) for s in setups]
    windows = month_windows(
        datetime(2026, 1, 1, 5, tzinfo=UTC), datetime(2026, 3, 1, 5, tzinfo=UTC)
    )
    cfg = dict(
        target_r=2.25,
        stop_mode="regional",
        maximum_positions=3,
        support_mode="none",
        trailing=False,
    )
    series = CandleSeries(data)
    a, b = [monthly_account(setups, series, SPEC, Costs(), w, cfg, swap=None) for w in windows]
    assert a["balance"] < 10000
    assert b["trades"][0]["entry_equity"] == 10000
    assert b["trades"][0]["entry_risk_budget_money"] == 100
    assert b["trades"][0]["setup"].details["atr_inversion"] == 1
    assert b["balance"] > 10000


def test_same_clock_selection_retains_parent_priority_without_using_hashed_variant_ids():
    setup, data = sample()
    first = replace(data[-1], open_time=setup.inversion_time)
    parents = [replace(setup, setup_id=name) for name in ("a", "z")]
    children = [transform(p, data, SPEC, RegionalRule()) for p in parents]
    children = [replace(children[0], setup_id="z"), replace(children[1], setup_id="a")]
    result = simulate(
        children,
        CandleSeries(data + [first]),
        SPEC,
        Costs(),
        None,
        stop_mode="regional",
        maximum_positions=3,
    )
    assert result["trade_count"] == 1
    assert result["trades"][0]["setup"].details["parent_setup_id"] == "a"


def test_independent_regional_episode_uses_actual_stop_budget_and_preserves_atr():
    from indicators.regional_episode import episode

    setup, data = sample()
    out = transform(setup, data, SPEC, RegionalRule("swing", 6, 0.25))
    after = candles([(100, 115, 99.9, 110)], "M5", setup.inversion_time)
    costs = Costs(slippage_points=0.1)
    swap = dict(long=3.575, short=3.438, triple_weekday=4)
    result = episode(out, CandleSeries(data + after), SPEC, costs, swap, stop_mode="regional")
    assert result["exit_reason"] == "take_profit"
    assert result["financing_reserve_points"] == 0
    assert result["budget_points"] == pytest.approx(result["gross_risk_points"] + 0.1)
    assert result["setup"].details["atr_inversion"] == 1
    assert result["initial_gross_rr"] > 2
