from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_trend_zone import hours
from test_m15_context_source import source_bars
from test_structure_campaign import fixture, tagged

from indicators.h1_trend_zone import TrendZoneRule, scan


def parent():
    bars = source_bars()
    return bars, scan(bars, hours(bars), SPEC, TrendZoneRule())["setups"][-1]


def test_preparation_preserves_original_physical_tokens_and_binds_full_region():
    from indicators.shared_source_book import BookRule, prepare_source

    bars, old = parent()
    child = prepare_source(old, bars, SPEC, BookRule(), "s04")
    for field in ("m5_structure", "execution_priority", "atr_inversion", "campaign_evidence"):
        assert child.details[field] == old.details[field]
    assert child.details["campaign_region"] == child.details["stop_regions"]["regional"]
    assert child.details["execution_rule"].cash_only is False
    assert child.actual_rr == child.details["target_r"] == 2.25


def test_full_sweep_source_never_tightens_and_uses_complete_observed_leg():
    from indicators.shared_source_book import BookRule, prepare_source

    bars, old = parent()
    child = prepare_source(old, bars, SPEC, BookRule(full_sweep=True), "s04")
    region = child.details["stop_regions"]["regional"]
    assert region["low"] <= 98.5 and region["high"] >= 100.2
    assert region["low"] <= old.details["campaign_region"]["low"]
    assert child.details["m5_structure"] == old.details["m5_structure"]
    assert child.details["campaign_region"] == region


def test_same_direction_collision_uses_physical_priority_not_child_id():
    from indicators.shared_source_book import merge_sources

    _, s = parent()
    first = replace(s, setup_id="z", details=s.details | dict(execution_priority="a"))
    second = replace(s, setup_id="a", details=s.details | dict(execution_priority="z"))
    for stream in ([first, second], [second, first]):
        out = merge_sources(stream)
        assert out["setups"] == [first]
        assert len(out["decisions"]) == 2
        rejected = [d for d in out["decisions"] if not d["allowed"]][0]
        assert rejected["setup_id"] == "a"
        assert rejected["selected_setup_id"] == "z"


def test_opposite_direction_is_retained_and_new_clock_cannot_change_past_selection():
    from indicators.shared_source_book import merge_sources

    _, s = parent()
    opposite = replace(
        s,
        setup_id="opposite",
        direction="short",
        details=s.details | dict(execution_priority="opposite"),
    )
    later = replace(
        s,
        setup_id="future",
        inversion_time=s.inversion_time + timedelta(minutes=5),
        details=s.details | dict(execution_priority="a"),
    )
    assert len(merge_sources([s, opposite])["setups"]) == 2
    out = merge_sources([later, opposite, s])
    assert [x for x in out["setups"] if x.inversion_time == s.inversion_time] == merge_sources(
        [s, opposite]
    )["setups"]
    with pytest.raises(ValueError, match="duplicate"):
        merge_sources([s, replace(s, setup_id="copy")])


def test_cross_family_live_overlap_uses_one_account_ledger_and_denial_does_not_consume():
    from indicators.fixed_structure_account import simulate
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.shared_source_book import BookRule

    s, series = fixture()
    first = tagged(s, s.inversion_time)
    later = tagged(
        s,
        series.bars[2].open_time,
        key="range",
        event=dict(
            id="fresh-opening-range",
            known_at=series.bars[2].open_time,
            broken=dict(formed_at=series.bars[1].close_time),
            protected=dict(formed_at=series.bars[1].close_time),
        ),
    )
    first = replace(
        first, details=first.details | dict(execution_rule=BookRule(), source_family="s04")
    )
    later = replace(
        later, details=later.details | dict(execution_rule=BookRule(), source_family="opening")
    )
    args = dict(
        campaign=True,
        maximum_positions=6,
        target_r=2.25,
        minimum_extension_r=1,
        be_mode="liquidity",
        stop_mode="regional",
    )
    out = simulate([first, later], series, SPEC, Costs(), None, **args)
    assert out["trade_count"] == 1
    assert out["entry_decisions"][1]["reason"] == "live_region_overlap"
    bad = replace(
        first,
        details=first.details
        | dict(
            stop_regions=dict(regional=dict(low=100.3, high=100.4, known_at=first.inversion_time)),
            atr_inversion=0.01,
        ),
    )
    out = simulate([bad, later], CandleSeries(series.bars), SPEC, Costs(), None, **args)
    assert out["trade_count"] == 1
    assert out["trades"][0]["setup"].setup_id == "range"
