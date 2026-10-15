from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_protected_additions_account import fixture
from test_s04_refinement import campaign_setup


def structural_sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (100, 103, 99, 101),
        (101, 102, 99, 100),
        (100, 101, 99, 100),
        (100, 101, 99, 100),
        (100, 101, 97, 100),
        (100, 101, 99, 100),
        (100, 101, 99, 100),
        (100, 105, 99, 104),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_event_needs_prior_confirmed_pivots_and_displacement(short):
    from indicators import structure_campaign as m

    bars = structural_sample(short)
    events = m.structure_events(bars, SPEC)
    assert all(e is None for e in events[:-1])
    event = events[-1]
    assert event["direction"] == ("short" if short else "long")
    assert event["known_at"] == bars[-1].close_time
    assert event["protected"]["pivot_time"] == bars[18].close_time
    assert event["broken"]["pivot_time"] == bars[14].close_time
    weak = bars[:-1] + [replace(bars[-1], open=103.9 if not short else 96.1)]
    assert m.structure_events(weak, SPEC)[-1] is None


def test_prefix_future_extremes_gap_and_protected_swing_invalidation():
    from indicators import structure_campaign as m

    bars = structural_sample()
    future = candles([(96.6, 106, 96, 96.5)], "M5", start=bars[-1].close_time)
    full = m.structure_events(bars + future, SPEC)
    assert full[:-1] == m.structure_events(bars, SPEC)
    assert full[-1] is None
    gap = [
        replace(
            future[0],
            open_time=future[0].open_time + timedelta(minutes=5),
            open=104,
            low=100,
            close=104,
        )
    ]
    assert m.structure_events(bars + gap, SPEC)[-1] is None


def tagged(setup, clock, *, key="first", event=None):
    result = campaign_setup(replace(setup, inversion_time=clock), identity=key, sweep=clock)
    return replace(
        result,
        details=result.details
        | dict(campaign_evidence=dict(id=key, known_at=clock), m5_structure=event),
    )


def test_new_h1_or_fresh_sweep_alone_cannot_unlock_but_new_pivots_can():
    from indicators import structure_campaign as m

    setup, _ = fixture()
    first = tagged(setup, setup.inversion_time)
    ledger = m.StructureCampaignLedger()
    ledger.consume(first)
    later = tagged(setup, setup.inversion_time + timedelta(hours=1), key="second")
    assert ledger.check(later) == "consumed_region"
    event = dict(
        id="new",
        known_at=setup.inversion_time + timedelta(minutes=40),
        broken=dict(pivot_time=setup.inversion_time + timedelta(minutes=10)),
        protected=dict(pivot_time=setup.inversion_time + timedelta(minutes=20)),
    )
    later = replace(later, details=later.details | dict(m5_structure=event))
    assert ledger.check(later) is None
    old_swing = event | dict(protected=dict(pivot_time=setup.inversion_time))
    assert (
        ledger.check(replace(later, details=later.details | dict(m5_structure=old_swing)))
        == "consumed_region"
    )
    assert ledger.check_live(later, [dict(setup=first)]) == "live_region_overlap"
    assert ledger.check_live(later, []) is None


def test_campaign_locks_both_directions_and_identical_evidence_after_exit():
    from indicators import structure_campaign as m

    setup, _ = fixture()
    first = tagged(setup, setup.inversion_time)
    ledger = m.StructureCampaignLedger()
    ledger.consume(first)
    opposite = replace(
        tagged(setup, setup.inversion_time + timedelta(minutes=5), key="next"), direction="short"
    )
    assert ledger.check(opposite) == "consumed_region"
    assert ledger.check(first) == "consumed_evidence"


@pytest.mark.parametrize("short", [False, True])
def test_retest_protects_entire_prebreak_range_and_future_does_not_change_it(short):
    from test_breakout_retest import sample

    from indicators import structure_campaign as m
    from indicators.breakout_retest import RetestRule, scan

    bars, contexts = sample(short)
    setup = scan(bars, contexts, SPEC, RetestRule())["setups"][0]
    protected = m.prepare_retest(setup, bars, SPEC)
    region = protected.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (101 if short else 99)
    assert region["known_at"] == setup.inversion_time
    assert protected.details["region_buffer_atr"] == 0.25
    future = candles([(100, 999, 1, 100)], "M5", start=bars[-1].close_time)
    assert m.prepare_retest(setup, bars + future, SPEC) == protected


def test_account_blocks_live_overlap_even_with_new_structure_and_denials_do_not_consume():
    from indicators import structure_campaign_account as account
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    setup, series = fixture()
    first = tagged(setup, setup.inversion_time)
    later_clock = series.bars[2].open_time
    event = dict(
        id="new",
        known_at=later_clock,
        broken=dict(pivot_time=series.bars[1].close_time),
        protected=dict(pivot_time=series.bars[1].close_time),
    )
    later = tagged(setup, later_clock, key="second", event=event)
    args = dict(
        campaign=True,
        maximum_positions=6,
        minimum_extension_r=1,
        be_mode="liquidity",
        stop_mode="regional",
    )
    result = account.simulate([first, later], series, SPEC, Costs(), None, **args)
    assert result["trade_count"] == 1
    assert result["entry_decisions"][1]["reason"] == "live_region_overlap"
    # A stop-rejected first attempt must leave the later opportunity available.
    bad = replace(
        first,
        details=first.details
        | dict(
            stop_regions=dict(regional=dict(low=100.3, high=100.4, known_at=first.inversion_time)),
            atr_inversion=0.01,
        ),
    )
    result = account.simulate([bad, later], CandleSeries(series.bars), SPEC, Costs(), None, **args)
    assert not result["entry_decisions"][0]["allowed"]
    assert result["trade_count"] == 1
    assert result["trades"][0]["setup"].setup_id == "second"


def test_account_baseline_delegates_exactly():
    from indicators import structure_campaign_account as account
    from indicators.recent_ict_capacity import simulate as original
    from indicators.research import Costs

    setup, series = fixture()
    assert account.simulate([setup], series, SPEC, Costs(), None) == original(
        [setup], series, SPEC, Costs(), None
    )


def test_colliding_extra_source_has_explicit_disposition():
    from indicators.structure_campaign import merge_dispositions

    setup, _ = fixture()
    competing = replace(
        setup, setup_id="extra", details=setup.details | dict(execution_priority="z")
    )
    setup = replace(setup, details=setup.details | dict(execution_priority="a"))
    merged, rejected = merge_dispositions([setup], [competing], "N02")
    assert merged == [setup]
    assert len(rejected) == 1
    assert rejected[0]["setup_id"] == "extra"
    assert rejected[0]["reason"] == "existing_source_priority"
    assert rejected[0]["profile"] == "N02"


def test_new_completed_range_extrema_use_real_formation_clocks_not_pivot_claims():
    from indicators.structure_campaign import StructureCampaignLedger

    setup, _ = fixture()
    first = tagged(setup, setup.inversion_time)
    ledger = StructureCampaignLedger()
    ledger.consume(first)
    clock = setup.inversion_time + timedelta(hours=1)
    event = dict(
        id="opening-range",
        kind="completed_session_range_break",
        known_at=clock,
        broken=dict(formed_at=clock - timedelta(minutes=15)),
        protected=dict(formed_at=clock - timedelta(minutes=10)),
    )
    later = tagged(setup, clock, key="new-range", event=event)
    assert ledger.check(later) is None
    old_extreme = event | dict(protected=dict(formed_at=setup.inversion_time))
    assert (
        ledger.check(replace(later, details=later.details | dict(m5_structure=old_extreme)))
        == "consumed_region"
    )
