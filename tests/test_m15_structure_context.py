from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import START, candles
from test_m15_context_source import source_bars

from indicators.domain import canonical_json
from indicators.m15_fvg_context import aggregate


def structure_bars(short=False, sequence=True, start=START, weak=False):
    quarters = [(100, 101, 99, 100)] * 14
    quarters[11] = (100, 101, 96 if sequence else 98, 100)
    quarters += [
        (100, 105, 99, 104),
        (103, 104, 99, 100),
        (100, 103, 99, 100),
        (100, 102, 97, 100),
        (100, 102, 99, 100),
        (100, 103, 99, 100),
        (105.5 if weak else 100, 107, 99.5, 106.5),
    ]
    bars = candles([q for q in quarters for _ in range(3)], "M5", start)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_completed_pivot_break_and_prior_protection_are_causal(short):
    from indicators.m15_structure_context import StructureRule, timeline

    quarters = aggregate(structure_bars(short), SPEC)
    out = timeline(quarters, SPEC, StructureRule())
    assert out["context_events"][-2]["direction"] is None
    latest = out["context_events"][-1]
    assert latest["direction"] == ("short" if short else "long")
    assert latest["protected_level"] == (103 if short else 97)
    event = latest["m15_bos"]
    assert event["broken"]["pivot_time"] == START + timedelta(minutes=225)
    assert event["protected"]["pivot_time"] == START + timedelta(minutes=270)
    assert event["protected"]["known_at"] <= quarters[-1].open_time
    assert event["known_at"] == START + timedelta(minutes=315)


def test_weak_first_close_consumes_and_cannot_upgrade_later():
    from indicators.m15_structure_context import StructureRule, timeline

    bars = structure_bars(weak=True)
    later = candles([(100, 110, 99, 109)] * 3, "M5", bars[-1].close_time)
    out = timeline(aggregate(bars + later, SPEC), SPEC, StructureRule())
    assert out["context_events"][-1]["direction"] is None
    assert any(d["reason"] == "weak_first_displacement" for d in out["decisions"])
    assert (
        sum(
            d["pivot"]["side"] == "high"
            for d in out["decisions"]
            if d["reason"] == "first_pivot_close_consumed"
        )
        == 1
    )


@pytest.mark.parametrize("short", [False, True])
def test_higher_low_lower_high_sequence_is_observed_before_break(short):
    from indicators.m15_structure_context import StructureRule, timeline

    for sequence in (True, False):
        out = timeline(
            aggregate(structure_bars(short, sequence), SPEC), SPEC, StructureRule(sequence=True)
        )
        assert bool(out["context_events"][-1]["direction"]) == sequence
    assert any(d["reason"] == "no_protective_swing_sequence" for d in out["decisions"])


def test_first_close_below_tick_does_not_consume_break_reference():
    from indicators.m15_structure_context import StructureRule, timeline

    bars = structure_bars()[:-3]
    near = candles([(100, 106, 99.5, 105.05)] * 3, "M5", bars[-1].close_time)
    crossed = candles([(100, 107, 99.5, 106.5)] * 3, "M5", near[-1].close_time)
    out = timeline(aggregate(bars + near + crossed, SPEC), SPEC, StructureRule())
    assert out["context_events"][-2]["direction"] is None
    assert out["context_events"][-1]["direction"] == "long"


def test_sequence_uses_immediately_previous_confirmed_pivot_even_after_age_expiry():
    from indicators.m15_structure_context import StructureRule, timeline

    bars = structure_bars()
    for index in range(21, 24):
        bars[index] = replace(bars[index], low=96)
    for index in range(33, 36):
        bars[index] = replace(bars[index], low=99)
    out = timeline(aggregate(bars, SPEC), SPEC, StructureRule(sequence=True))
    assert out["context_events"][-1]["direction"] == "long"
    previous = out["context_events"][-1]["m15_bos"]["previous"]
    assert previous["formed_at"] == START + timedelta(minutes=120)


def test_active_protection_wick_and_equal_close_survive_strict_close_breaks():
    from indicators.m15_structure_context import StructureRule, timeline

    bars = structure_bars()
    for close in (100, 97, 96.9):
        extra = candles([(100, 101, 96, close)] * 3, "M5", bars[-1].close_time)
        out = timeline(aggregate(bars + extra, SPEC), SPEC, StructureRule())
        # The strict adverse close fails the original long context regardless of
        # whether a separate short break then qualifies.
        assert (out["context_events"][-1]["direction"] == "long") == (close >= 97)


def test_missing_quarter_resets_and_prefix_context_and_journal_match():
    from indicators.m15_structure_context import StructureRule, timeline

    bars = structure_bars()
    extra = candles([(106, 107, 105, 106)] * 3, "M5", bars[-1].close_time + timedelta(minutes=15))
    q = aggregate(bars + extra, SPEC)
    out = timeline(q, SPEC, StructureRule())
    assert out["context_events"][-1]["direction"] is None
    assert any(d["reason"] == "missing_m15_slot_reset" for d in out["decisions"])
    prefix = timeline(q[:-1], SPEC, StructureRule())
    assert canonical_json(prefix["context_events"]) == canonical_json(out["context_events"][:-1])
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in out["decisions"] if d["known_at"] <= q[-2].close_time]
    )


def test_context_ttl_inclusive_and_rechecked_between_quarters():
    from indicators.m15_structure_context import bounded_bridge

    bars = candles(
        [(100, 101, 99, 100)] * 3, "M5", START + timedelta(hours=3) - timedelta(minutes=5)
    )
    context = dict(
        observed_at=START + timedelta(hours=3),
        structure_known_at=START,
        direction="long",
        protected_level=97,
    )
    out = bounded_bridge(bars, [context])
    assert out[0]["direction"] == "long"
    assert out[1]["direction"] is None and out[2]["direction"] is None


@pytest.mark.parametrize("short", [False, True])
def test_original_m5_sources_receive_full_observed_m15_protection(short):
    from indicators.m15_structure_context import StructureRule, scan

    bars = source_bars()
    prior = structure_bars(start=bars[0].open_time - timedelta(minutes=315))
    bars = prior + bars
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    out = scan(bars, [], SPEC, StructureRule(sequence=True))
    assert out["setups"]
    child = out["setups"][-1]
    assert child.details["campaign_region"] == child.details["stop_regions"]["regional"]
    assert child.details["stop_regions"]["regional"]["high" if short else "low"] == (
        103 if short else 97
    )
    assert child.actual_rr == child.details["target_r"] == 2.25
    assert child.details["region_buffer_atr"] == 0.25
    assert child.details["m5_structure"]["broken"]["formed_at"] < child.inversion_time
    assert child.details["m15_protection"]
    future = candles([(100, 150, 50, 100)] * 3, "M5", bars[-1].close_time)
    prefix = scan(bars + future, [], SPEC, StructureRule(sequence=True))
    assert canonical_json(out["setups"]) == canonical_json(
        [s for s in prefix["setups"] if s.inversion_time <= bars[-1].close_time]
    )


def test_h1_future_stale_opposite_and_cash_filters_reject_source():
    from indicators.m15_structure_context import StructureRule, scan

    bars = source_bars()
    bars = structure_bars(start=bars[0].open_time - timedelta(minutes=315)) + bars
    plain = scan(bars, [], SPEC, StructureRule(sequence=True))
    assert plain["setups"]
    clock = plain["setups"][-1].inversion_time
    for h in (
        [dict(observed_at=clock + timedelta(minutes=5), slope_direction="long")],
        [dict(observed_at=bars[0].open_time, slope_direction="long")],
        [dict(observed_at=clock, slope_direction="short")],
    ):
        assert not scan(bars, h, SPEC, StructureRule(sequence=True, h1_slope=True))["setups"]
    assert not scan(bars, [], SPEC, StructureRule(sequence=True, cash_only=True))["setups"]


def test_runner_prefix_verifies_original_scanner_decision_time_journals():
    from run_m15_structure_context import verify_prefix

    from indicators.m15_structure_context import StructureRule, scan

    bars = source_bars()
    bars = structure_bars(start=bars[0].open_time - timedelta(minutes=315)) + bars
    cutoff = bars[-1].close_time
    later = candles([(100, 150, 50, 100)] * 3, "M5", cutoff)
    full = scan(bars + later, [], SPEC, StructureRule(sequence=True))
    prefix = scan(bars, [], SPEC, StructureRule(sequence=True))
    assert full["ifvg_decisions"]
    assert "decision_time" in full["ifvg_decisions"][0]
    verify_prefix(prefix, full, cutoff)
