from dataclasses import replace
from datetime import timedelta

import pytest
from test_entry_confirmation import fixture
from test_research_search import SPEC

from indicators.confirmed_tp2 import funded_population
from indicators.direct_ifvg_confirmation import prepare
from indicators.domain import canonical_json
from indicators.entry_confirmation import EntryRule
from indicators.research import Costs
from indicators.research_search import CandleSeries, simulate_episodes
from indicators.stop_architecture import StopRule
from indicators.supported_tp2 import ManagementRule


def daytime(values, offset=timedelta(hours=15)):
    data, signal = fixture(values)
    data = [replace(b, open_time=b.open_time + offset) for b in data]
    signal = replace(signal, inversion_time=signal.inversion_time + offset)
    return data, signal


def population(decisions, series, *, hours=24, flat_hour=16):
    return funded_population(
        decisions,
        {d["setup"].setup_id for d in decisions if d["allowed"]},
        series,
        SPEC,
        Costs(spread_points=0.2, slippage_points=0.1),
        ManagementRule(),
        None,
        hours=hours,
        flat_hour=flat_hour,
    )


def test_confirmed_tp2_rebases_on_executed_open_after_confirmation_and_costs():
    data, signal = daytime(
        [
            (100, 101, 99.5, 100),
            (100, 101, 99.5, 100.5),
            (101, 102, 100, 101.5),
            (101.5, 107, 100, 106),
        ]
    )
    series = CandleSeries(data)
    decision = prepare(signal, series, SPEC, StopRule("structural"), EntryRule("progress", 0.25, 2))
    snapshot = canonical_json(decision)
    (episode,) = population([decision], series)
    assert episode["entry_price"] == pytest.approx(101.3)
    assert episode["initial_target"] == pytest.approx(107.9)
    assert episode["setup"].stop_loss == 98
    assert episode["entry_time"] == decision["decision_time"]
    assert not episode["management_updates"]
    assert canonical_json(decision) == snapshot


def test_maximum_holding_and_noon_cutoff_are_actual_funded_deadlines():
    data, signal = daytime([(100, 100.5, 99.5, 100)] * 70)
    series = CandleSeries(data)
    decision = prepare(signal, series, SPEC, StopRule("structural"), EntryRule("immediate"))
    (one_hour,) = population([decision], series, hours=1)
    (noon,) = population([decision], series, flat_hour=12)
    assert one_hour["exit_time"] == signal.inversion_time + timedelta(hours=1)
    assert noon["exit_time"].hour == 17  # January New York noon is UTC17.
    assert one_hour["exit_reason"] == noon["exit_reason"] == "time_exit"
    assert one_hour["exit_time"] < noon["exit_time"]


def test_delayed_population_is_sorted_before_account_overlap_and_rejections_retained():
    data, first = daytime(
        [
            (99, 101, 98.5, 100),
            (100, 100.2, 99.8, 100.1),
            (100.1, 100.3, 99.8, 100.2),
            (100.2, 100.6, 99.8, 100.5),
            (100.5, 100.6, 99.8, 100.5),
            (100.5, 100.6, 97, 98),
        ]
    )
    second = replace(
        first,
        setup_id="second",
        inversion_time=data[1].close_time,
        entry=100.1,
        stop_loss=98.1,
        take_profit=104.1,
        details=dict(atr_inversion=0.1),
    )
    series = CandleSeries(data)
    decisions = [
        prepare(s, series, SPEC, StopRule("structural"), EntryRule("progress", 0.25, 6))
        for s in (first, second)
    ]
    rejected = decisions[0] | dict(allowed=False, setup=None)
    ledger = []
    episodes = funded_population(
        decisions + [rejected],
        {first.setup_id, second.setup_id},
        series,
        SPEC,
        Costs(),
        ManagementRule(),
        None,
        hours=24,
        flat_hour=16,
        rejected=ledger,
    )
    assert [ep["setup"].setup_id for ep in episodes] == ["second", first.setup_id]
    result = simulate_episodes(episodes, SPEC)
    assert [t["setup_id"] for t in result["trades"]] == ["second"]
    assert result["skipped_overlap"] == 1
    assert len(ledger) == 2 and all(d["executable"] for d in ledger)
