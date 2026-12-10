from dataclasses import replace
from datetime import timedelta

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators.research import Costs
from indicators.research_search import CandleSeries, ExitRule, retarget, simulate_episodes
from indicators.research_search import build_episode as fixed_episode
from indicators.supported_tp2 import ManagementRule, build_episode, evidence


def fixture(last=(100, 103, 99.8, 102.8)):
    return bars([(100, 101, 99, 100)] * 6 + [last, (102.8, 104, 102, 103)])


def test_breakout_support_prior_level_body_close_location_and_prefix_only():
    data = fixture()
    result = evidence(CandleSeries(data), 6, "long", 1, "breakout", 6)
    assert result["available"] and result["supported"] and not result["defensive_sweep"]
    assert result["liquidity_level"] == 101
    changed = data[:7] + [replace(data[7], high=10000, low=1, close=9000, spread=999)]
    assert evidence(CandleSeries(changed), 6, "long", 1, "breakout", 6) == result
    assert evidence(CandleSeries(data[:7]), 6, "long", 1, "breakout", 6) == result
    weak = fixture((100, 105, 99.8, 101.2))
    assert not evidence(CandleSeries(weak), 6, "long", 1, "breakout", 6)["supported"]


def test_swept_liquidity_closed_rejection_is_defensive_not_breakout_support():
    data = fixture((101.5, 103, 99.5, 100.5))
    result = evidence(CandleSeries(data), 6, "long", 1, "either", 6)
    assert result["defensive_sweep"] and not result["supported"]
    reflection = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in data
    ]
    short = evidence(CandleSeries(reflection), 6, "short", 1, "either", 6)
    assert short["defensive_sweep"] and not short["supported"]
    assert short["liquidity_level"] == 400 - result["liquidity_level"]
    touch = fixture((100.9, 101, 99.5, 100.5))
    assert not evidence(CandleSeries(touch), 6, "long", 1, "either", 6)["defensive_sweep"]


def test_continuation_fvg_requires_three_closed_bars_and_strong_middle():
    data = bars([(100, 101, 99, 100)] * 5 + [(100, 104, 99.5, 103.8), (102, 104, 101.5, 103.8)])
    result = evidence(CandleSeries(data), 6, "long", 1, "continuation_fvg", 6)
    assert result["supported"] and result["continuation_fvg"]
    assert result["fvg_boundary"] == 101
    data[5] = replace(data[5], open=103.5, close=103.8)
    assert not evidence(CandleSeries(data), 6, "long", 1, "continuation_fvg", 6)["supported"]


def test_missing_warmup_gap_and_invalid_atr_do_not_license_management():
    data = fixture()
    for atr in [None, 0, float("nan")]:
        assert not evidence(CandleSeries(data), 6, "long", atr, "either", 6)["available"]
    assert not evidence(CandleSeries(data), 3, "long", 1, "either", 6)["available"]
    series = CandleSeries(data)
    series.unresolved[4] = True
    assert not evidence(series, 6, "long", 1, "either", 6)["available"]
    with pytest.raises(ValueError, match="mode"):
        evidence(CandleSeries(data), 6, "long", 1, "future_outcome", 6)


def managed_fixture(tail):
    data = bars([(100, 100.5, 99.5, 100)] * 7 + tail)
    start = data[0].open_time.replace(hour=14)
    data = [replace(b, open_time=start + timedelta(minutes=5 * i)) for i, b in enumerate(data)]
    signal = setup(
        data,
        inversion_time=data[6].close_time,
        details=dict(atr_inversion=1),
        stop_loss=98,
        take_profit=104,
    )
    return data, signal


def test_tp2_control_exactly_matches_frozen_fill_cost_budget_and_floating_paths():
    data, signal = managed_fixture([(100, 101, 99.8, 100.8), (100.8, 104.5, 100.5, 104)])
    original = fixed_episode(
        retarget(signal, 2, SPEC), data, SPEC, Costs(), ExitRule(hours=24, flat_hour=16)
    )
    actual = build_episode(signal, data, SPEC, Costs(), ManagementRule(), None, flat_hour=16)
    for key in original:
        if key != "setup":
            assert actual[key] == original[key], key
    assert actual["setup"] == original["setup"]
    assert actual["management_updates"] == []


def test_default_no_early_be_despite_profit_then_returns_to_original_stop():
    data, signal = managed_fixture([(100, 101.5, 99.8, 101.2), (101.2, 101.4, 97.8, 98)])
    ep = build_episode(signal, data, SPEC, Costs(), ManagementRule())
    assert ep["exit_reason"] == "stop_loss" and ep["exit_price"] == 98
    assert ep["stop_updates"] == []


def test_supported_target_extension_precedes_tp2_and_samebar_target_cannot_be_rescued():
    data, signal = managed_fixture(
        [(100, 102, 99.8, 101.8), (101.8, 105, 101.5, 104.8), (104.8, 108.1, 104.6, 108)]
    )
    rule = ManagementRule(mode="breakout", extended_target_r=4, trail_lookback=3)
    ep = build_episode(signal, data, SPEC, Costs(), rule)
    assert ep["exit_price"] == 108
    assert ep["management_updates"][0]["armed_at"] == data[7].close_time
    assert ep["management_updates"][0]["target"] == 108
    assert all(u["armed_at"] >= data[8].close_time for u in ep["stop_updates"])
    samebar = data[:7] + [replace(data[7], high=105, close=104.5)] + data[8:]
    old_target = build_episode(signal, samebar, SPEC, Costs(), rule)
    assert old_target["exit_price"] == 104 and old_target["management_updates"] == []


def test_liquidity_rejection_arms_be_for_next_bar_only_with_prior_known_level():
    data, signal = managed_fixture(
        [(100, 101.8, 99.8, 101.5), (101.8, 102.5, 100.8, 101.1), (101.1, 101.4, 99.5, 100)]
    )
    ep = build_episode(signal, data, SPEC, Costs(), ManagementRule(defensive_be=True))
    assert ep["exit_reason"] == "breakeven_stop" and ep["exit_price"] == 100
    assert ep["stop_updates"][0]["armed_at"] == data[8].close_time
    assert ep["management_updates"][0]["kind"] == "liquidity_rejection_be"
    assert ep["management_updates"][0]["evidence"]["liquidity_level"] == 101.8


def test_unsupported_expiry_schedules_next_open_and_never_retrospective_close():
    data, signal = managed_fixture(
        [(100, 102, 99.8, 101.8)] + [(101.8, 102, 101.5, 101.8)] * 6 + [(101.7, 102, 101.4, 101.8)]
    )
    rule = ManagementRule(mode="breakout", lease_bars=6)
    ep = build_episode(signal, data, SPEC, Costs(), rule)
    assert ep["exit_reason"] == "support_expired_exit"
    assert ep["exit_time"] == data[14].open_time and ep["exit_price"] == 101.7
    assert ep["management_updates"][-1]["armed_at"] == data[13].close_time


def test_executed_entry_tp2_and_cost_budget_match_static_reference_at_same_actual_target():
    data, signal = managed_fixture([(100, 102, 99.8, 101), (101, 106, 100.8, 105)])
    costs = Costs("stress", 0.2, 0.1, commission_per_lot=0.05)
    ep = build_episode(signal, data, SPEC, costs, ManagementRule())
    assert ep["entry_price"] == pytest.approx(100.3)
    assert ep["initial_target"] == pytest.approx(104.9)
    normalized = replace(signal, take_profit=ep["initial_target"])
    fixed = fixed_episode(normalized, data, SPEC, costs, ExitRule(flat_hour=16))
    for key in fixed:
        if key != "setup":
            assert ep[key] == fixed[key], key
    account = simulate_episodes([ep], SPEC, initial_equity=100000)
    assert account["trades"][0]["risk_money"] <= 1000
    assert account["trades"][0]["net_r"] < 2


def test_supported_long_short_reflection_and_nextbar_trailing_gap_fill():
    data, signal = managed_fixture(
        [(100, 102, 99.8, 101.8), (101.8, 105, 101.5, 104.8), (99, 100, 98, 99)]
    )
    rule = ManagementRule(mode="breakout", defensive_be=True, trail_lookback=3)
    long = build_episode(signal, data, SPEC, Costs(), rule)
    assert long["exit_reason"] == "gap_stop"
    assert long["exit_price"] == 99
    assert long["stop_updates"][-1]["armed_at"] == data[8].close_time
    assert any(u["kind"] == "supported_trailing" for u in long["management_updates"])
    mirrored = [
        replace(b, open=400 - b.open, high=400 - b.low, low=400 - b.high, close=400 - b.close)
        for b in data
    ]
    short_signal = replace(signal, direction="short", entry=300, stop_loss=302, take_profit=296)
    short = build_episode(short_signal, mirrored, SPEC, Costs(), rule)
    assert short["pnl_points"] == pytest.approx(long["pnl_points"])
    assert short["budget_points"] == long["budget_points"]
    assert short["exit_price"] == 400 - long["exit_price"]
    assert short["dd_pairs"] == long["dd_pairs"]


def test_stop_priority_cannot_be_rescued_by_liquidity_rejection_and_uncertain_gap_retained():
    data, signal = managed_fixture(
        [(100, 101.8, 99.8, 101.5), (101.8, 102.5, 97, 100.8), (100.8, 101, 99, 100)]
    )
    ep = build_episode(signal, data, SPEC, Costs(), ManagementRule(defensive_be=True))
    assert ep["exit_reason"] == "stop_loss" and ep["stop_updates"] == []
    data[8:] = [replace(b, open_time=b.open_time + timedelta(hours=1)) for b in data[8:]]
    uncertain = build_episode(signal, data, SPEC, Costs(), ManagementRule())
    assert uncertain["uncertain"] and uncertain["exit_reason"] == "unresolved_gap_exit"


def test_management_evidence_before_future_candles_is_invariant_and_financing_matches():
    data, signal = managed_fixture(
        [(100, 102, 99.8, 101.8), (101.8, 105, 101.5, 104.8), (104.8, 106, 103, 105)]
    )
    rule = ManagementRule(mode="breakout", trail_lookback=3)
    ep = build_episode(signal, data, SPEC, Costs(), rule)
    changed = data[:9] + [replace(data[9], open=90, high=91, low=89, close=90)]
    altered = build_episode(signal, changed, SPEC, Costs(), rule)
    assert ep["stop_updates"] == altered["stop_updates"]
    assert ep["management_updates"] == altered["management_updates"]
    # Same rollover reserve and realized financing as the frozen static engine.
    late_start = data[0].open_time.replace(hour=23, minute=15)
    shifted = [
        replace(b, open_time=late_start + timedelta(minutes=5 * i)) for i, b in enumerate(data)
    ]
    late = replace(signal, inversion_time=shifted[6].close_time)
    swap = dict(long=2, short=3, triple_weekday=4)
    costs = Costs("stress", 0.2, 0.1)
    actual = build_episode(
        late, shifted, SPEC, costs, ManagementRule(), swap, hours=2, flat_hour=None
    )
    fixed = fixed_episode(
        replace(late, take_profit=actual["initial_target"]),
        shifted,
        SPEC,
        costs,
        ExitRule(hours=2),
        swap,
    )
    assert actual["financing_reserve_points"] == fixed["financing_reserve_points"]
    assert actual["financing_points"] == fixed["financing_points"]
    assert actual["financing_points"] == 2
    assert actual["dd_pairs"] == fixed["dd_pairs"]


def test_new_support_renews_lease_and_holds_past_original_expiry():
    data, signal = managed_fixture(
        [(100, 102, 99.8, 101.8)]
        + [(101.8, 102, 101.5, 101.8)] * 5
        + [(101.8, 103.1, 101.5, 103)]
        + [(103, 103.1, 102.8, 103)] * 2
        + [(103, 108.1, 102.8, 108)]
    )
    ep = build_episode(signal, data, SPEC, Costs(), ManagementRule(mode="breakout", lease_bars=6))
    assert ep["exit_reason"] == "take_profit"
    assert ep["exit_price"] == 108
    renew = [u for u in ep["management_updates"] if u["kind"] == "support_renewed"]
    assert renew[0]["armed_at"] == data[13].close_time
    assert ep["entry_time"] < renew[0]["armed_at"] < ep["exit_time"]
