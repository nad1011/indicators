from dataclasses import replace
from datetime import timedelta

from test_entry_confirmation import fixture
from test_research_search import SPEC

from indicators.direct_ifvg_confirmation import funded_population, prepare, selection
from indicators.domain import canonical_json
from indicators.entry_confirmation import EntryRule
from indicators.research import Costs
from indicators.research_search import CandleSeries, ExitRule, simulate_episodes
from indicators.stop_architecture import StopRule


def test_original_body_and_metadata_stay_frozen_after_large_confirmation_candle():
    data, signal = fixture(
        [(99.8, 101, 99.5, 100), (100, 102, 99.8, 101.5), (101.5, 103, 100.5, 102)]
    )
    before = canonical_json(signal)
    result = prepare(
        signal,
        CandleSeries(data),
        SPEC,
        StopRule("structural", 1.5),
        EntryRule("progress", 0.25, 2),
    )
    assert result["allowed"]
    assert result["original_features"]["inversion_body_atr"] < 0.5
    assert not selection(signal, result, "body0.5", (0, 1440))["allowed"]
    assert selection(signal, result, "none", (0, 1440))["allowed"]
    assert result["setup"].stop_loss == 97
    assert result["setup"].details == signal.details
    assert result["setup"].total == signal.total and result["setup"].tier == signal.tier
    assert canonical_json(signal) == before


def test_confirmation_uses_first_closed_trigger_and_never_next_open_intrabar_fields():
    data, signal = fixture([(99, 101, 98.5, 100), (100, 101, 99.5, 100.5), (100.5, 102, 99, 101)])
    args = (SPEC, StopRule("structural"), EntryRule("progress", 0.25, 2))
    first = prepare(signal, CandleSeries(data), *args)
    changed = data[:2] + [replace(data[2], high=1000, low=1, close=900, spread=999)]
    assert prepare(signal, CandleSeries(changed), *args) == first
    assert prepare(signal, CandleSeries(data[:2]), *args) == first
    assert first["decision_time"] == data[1].close_time


def test_both_original_and_confirmation_clock_must_be_in_window():
    data, signal = fixture([(99, 101, 98.5, 100), (100, 101, 99.5, 100.5)])
    result = prepare(
        signal, CandleSeries(data), SPEC, StopRule("structural"), EntryRule("progress", 0.25, 2)
    )
    # Fixture UTC00:05/00:10 is previous NY19:05/19:10.
    assert not selection(signal, result, "none", (1145, 1150))["allowed"]
    assert not selection(signal, result, "none", (1150, 1155))["allowed"]
    assert selection(signal, result, "none", (1145, 1155))["allowed"]


def test_transformed_stop_cancellation_gap_and_immediate_identity():
    data, signal = fixture([(99, 101, 98.5, 100), (100, 103, 96.9, 102)])
    args = (SPEC, StopRule("structural", 1.5), EntryRule("progress"))
    result = prepare(signal, CandleSeries(data), *args)
    assert not result["allowed"] and result["reason"] == "stop_invalidated_while_waiting"
    assert not selection(signal, result, "none", (0, 1440))["allowed"]
    shifted = data[:1] + [replace(data[1], open_time=data[1].open_time + timedelta(minutes=5))]
    assert prepare(signal, CandleSeries(shifted), *args)["reason"] == "waiting_market_gap"
    immediate = prepare(
        signal, CandleSeries(data), SPEC, StopRule("structural"), EntryRule("immediate")
    )
    assert immediate["setup"].inversion_time == signal.inversion_time
    assert immediate["setup"].setup_id == signal.setup_id


def test_delayed_triggers_are_ordered_by_actual_entry_before_account_overlap():
    data, first = fixture(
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
    assert decisions[0]["decision_time"] > decisions[1]["decision_time"]
    episodes = funded_population(
        decisions, {first.setup_id, second.setup_id}, series, SPEC, Costs(), 3, ExitRule(), None
    )
    assert [ep["setup"].setup_id for ep in episodes] == ["second", first.setup_id]
    result = simulate_episodes(episodes, SPEC)
    assert [t["setup_id"] for t in result["trades"]] == ["second"]
    assert result["skipped_overlap"] == 1
    # Future execution failure cannot erase the already-recorded confirmation permission.
    assert all(
        selection(s, d, "none", (0, 1440))["allowed"]
        for s, d in zip((first, second), decisions, strict=True)
    )
