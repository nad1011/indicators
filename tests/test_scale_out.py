from dataclasses import replace
from datetime import timedelta

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators.research import Costs
from indicators.research_search import CandleSeries, ExitRule, build_episode, simulate_episodes
from indicators.scale_out import ScaleOutRule, scale_out_episode


def partial(data, *, direction="long", lots=50, costs=None, trigger=1):
    costs = costs or Costs()
    s = setup(
        data,
        direction=direction,
        stop_loss=98 if direction == "long" else 102,
        take_profit=120 if direction == "long" else 80,
    )
    series = CandleSeries(data)
    ep = build_episode(s, series, SPEC, costs, ExitRule(hours=1))
    return ep, scale_out_episode(ep, series, SPEC, costs, ScaleOutRule(trigger, 0.5), lots)


def test_partial_fills_next_open_and_conserves_realized_plus_remaining_equity():
    data = bars(
        [(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 104, 107), (107, 108, 97, 98)]
    )
    ep, scaled = partial(data)
    assert scaled["partial_fills"][0]["time"] == data[2].open_time
    assert scaled["partial_fills"][0]["lots"] == 25
    assert scaled["pnl_points"] == pytest.approx(1.5)  # .5*5 + .5*(-2)
    assert scaled["peak_points"] == pytest.approx(6.5)  # .5*5 + .5*8
    assert scaled["trough_points"] == pytest.approx(-1)
    result = simulate_episodes(
        [ep],
        SPEC,
        episode_transform=lambda e, lots: scale_out_episode(
            e, CandleSeries(data), SPEC, Costs(), ScaleOutRule(1, 0.5), lots
        ),
    )
    assert result["total_r"] == pytest.approx(0.75)
    assert result["return_pct"] == pytest.approx(0.75)
    assert result["trades"][0]["risk_money"] == pytest.approx(100)
    assert len(result["trades"][0]["partial_fills"]) == 1


def test_short_partial_is_directional_and_next_open():
    data = bars([(100, 101, 99, 100), (100, 101, 94, 96), (95, 96, 92, 94), (94, 103, 93, 102)])
    _, scaled = partial(data, direction="short")
    assert scaled["pnl_points"] == pytest.approx(1.5)
    assert scaled["partial_fills"][0]["price"] == 95


def test_intrabar_high_alone_cannot_trigger_partial():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 101), (101, 102, 97, 98)])
    ep, scaled = partial(data)
    assert scaled["partial_fills"] == []
    assert scaled["pnl_points"] == ep["pnl_points"]


def test_gap_stop_has_priority_over_pending_partial():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 104), (95, 96, 94, 95)])
    ep, scaled = partial(data)
    assert scaled["partial_fills"] == []
    assert scaled["pnl_points"] == ep["pnl_points"] == -5


def test_broker_minimum_lots_skip_partial_without_reducing_initial_risk():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 104, 107)])
    ep, scaled = partial(data, lots=0.01)
    assert scaled["partial_fills"] == []
    assert scaled["partial_skip_reason"] == "minimum_partial_or_remainder"
    assert scaled["pnl_points"] == ep["pnl_points"]


def test_exit_costs_are_proportional_to_each_leg():
    data = bars(
        [(100, 101, 99, 100), (100, 107, 100, 105), (106, 109, 105, 108), (108, 109, 97, 98)]
    )
    costs = Costs("costed", 0, 0.5, commission_per_lot=1)
    ep, scaled = partial(data, costs=costs)
    # Entry100.5; first exit105.5 minus entry and commission1 =4;
    # stop exit97.5 minus entry and commission1 =-4. Half each gives0.
    assert scaled["pnl_points"] == pytest.approx(0)
    assert scaled["budget_points"] == ep["budget_points"] == 4


def test_fraction_rounds_down_to_lot_step():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 104, 107)])
    _, scaled = partial(data, lots=0.03)
    assert scaled["partial_fills"][0]["lots"] == pytest.approx(0.01)
    assert scaled["pnl_points"] == pytest.approx((5 + 2 * 7) / 3)


def test_partial_before_rollover_pays_swap_only_on_remaining_lots():
    data = bars(
        [(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 104, 107), (107, 108, 97, 98)]
    )
    data = [replace(b, open_time=b.open_time + timedelta(hours=23, minutes=45)) for b in data]
    series = CandleSeries(data)
    swap = dict(long=4, short=3, triple_weekday=4)
    ep = build_episode(setup(data, take_profit=120), series, SPEC, Costs(), ExitRule(hours=1), swap)
    scaled = scale_out_episode(ep, series, SPEC, Costs(), ScaleOutRule(1, 0.5), 50, swap)
    assert scaled["partial_fills"][0]["financing_money"] == 0
    assert scaled["financing_points"] == 2
    assert scaled["pnl_points"] == pytest.approx(-0.5)
    assert scaled["budget_points"] == 6


@pytest.mark.parametrize("minutes,finance,pnl", [(45, 1.5, 0), (50, 3, -1.5)])
def test_partial_financing_at_friday_triple_midnight(minutes, finance, pnl):
    data = bars(
        [(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 104, 107), (107, 108, 97, 98)]
    )
    data = [
        replace(b, open_time=b.open_time + timedelta(days=3, hours=23, minutes=minutes))
        for b in data
    ]
    series = CandleSeries(data)
    swap = dict(long=1, short=1, triple_weekday=4)
    ep = build_episode(setup(data, take_profit=120), series, SPEC, Costs(), ExitRule(hours=1), swap)
    scaled = scale_out_episode(ep, series, SPEC, Costs(), ScaleOutRule(1, 0.5), 50, swap)
    assert scaled["financing_points"] == finance
    assert scaled["pnl_points"] == pytest.approx(pnl)


def test_partial_preserves_next_bar_trailing_stop():
    data = bars(
        [(100, 101, 99, 100), (100, 105, 99, 104), (104, 109, 103, 108), (108, 109, 105, 106)]
    )
    series = CandleSeries(data)
    ep = build_episode(
        setup(data, take_profit=120),
        series,
        SPEC,
        Costs(),
        ExitRule(hours=1, trail_mode="r", trail_activation_r=2, trail_distance=1),
    )
    scaled = scale_out_episode(ep, series, SPEC, Costs(), ScaleOutRule(1, 0.5), 50)
    assert scaled["pnl_points"] == 5  # half104 and half106, initial entry100
    assert scaled["exit_reason"] == "trailing_stop"


def test_pending_partial_executes_before_final_intrabar_stop():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 104), (105, 108, 97, 98)])
    _, scaled = partial(data)
    assert len(scaled["partial_fills"]) == 1
    assert scaled["pnl_points"] == 1.5


def test_gap_target_closes_whole_position_before_pending_partial():
    data = bars([(100, 101, 99, 100), (100, 106, 99, 104), (125, 126, 124, 125)])
    ep, scaled = partial(data)
    assert scaled["partial_fills"] == []
    assert ep["pnl_points"] == scaled["pnl_points"] == 20


@pytest.mark.parametrize("trigger,fraction", [(0, 0.5), (float("nan"), 0.5), (1, 0), (1, 1)])
def test_invalid_partial_rules_are_rejected(trigger, fraction):
    with pytest.raises(ValueError):
        ScaleOutRule(trigger, fraction)
