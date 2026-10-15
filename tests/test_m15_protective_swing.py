from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import START, candles
from test_h1_trend_zone import hours
from test_m15_context_source import source_bars

from indicators.domain import canonical_json
from indicators.h1_trend_zone import TrendZoneRule, scan
from indicators.m15_fvg_context import aggregate


def quarter_rows(lows=(96, 95, 90, 94, 95), start=START):
    rows = [(100, 105, lo, 100) for lo in lows for _ in range(3)]
    return candles(rows, "M5", start)


def source_fixture(short=False):
    bars = source_bars()
    prior = quarter_rows(start=bars[0].open_time - timedelta(minutes=75))
    bars = prior + bars
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    parents = scan(
        bars, hours(bars, "short" if short else "long"), SPEC, TrendZoneRule(full_sweep=True)
    )["setups"]
    assert parents
    return bars, parents


@pytest.mark.parametrize("short", [False, True])
def test_pivot_requires_two_completed_wings_and_mirrors_direction(short):
    from indicators.m15_protective_swing import timeline

    bars = quarter_rows()
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    quarters = aggregate(bars, SPEC)
    assert not timeline(quarters[:-1], SPEC)["context_events"][-1]["pivots"]
    pivot = timeline(quarters, SPEC)["context_events"][-1]["pivots"][0]
    assert pivot["price"] == (110 if short else 90)
    assert pivot["side"] == ("high" if short else "low")
    assert pivot["formed_at"] == START + timedelta(minutes=45)
    assert pivot["known_at"] == START + timedelta(minutes=75)


def test_equal_neighbor_is_not_a_strict_pivot():
    from indicators.m15_protective_swing import timeline

    assert not timeline(aggregate(quarter_rows((96, 90, 90, 94, 95)), SPEC), SPEC)[
        "context_events"
    ][-1]["pivots"]


def test_wick_and_equal_close_preserve_protection_strict_close_consumes():
    from indicators.m15_protective_swing import timeline

    bars = quarter_rows()
    for close in (100, 90, 89.9):
        extra = candles([(100, 105, 89, close)] * 3, "M5", bars[-1].close_time)
        out = timeline(aggregate(bars + extra, SPEC), SPEC)
        assert bool(out["context_events"][-1]["pivots"]) == (close >= 90)
    assert out["decisions"][-1]["reason"] == "protective_close_broken"


def test_age_uses_center_close_inclusive_three_hours():
    from indicators.m15_protective_swing import timeline

    bars = quarter_rows() + quarter_rows((95,) * 11, START + timedelta(minutes=75))
    out = timeline(aggregate(bars, SPEC), SPEC)
    assert out["context_events"][-2]["observed_at"] == START + timedelta(minutes=225)
    assert out["context_events"][-2]["pivots"]
    assert not out["context_events"][-1]["pivots"]


def test_missing_quarter_clears_and_prefix_is_exact():
    from indicators.m15_protective_swing import timeline

    bars = quarter_rows() + quarter_rows((95,) * 3, START + timedelta(minutes=90))
    quarters = aggregate(bars, SPEC)
    out = timeline(quarters, SPEC)
    assert not out["context_events"][5]["pivots"]
    assert any(d["reason"] == "missing_m15_slot_reset" for d in out["decisions"])
    for cut in (4, 5):
        prefix = timeline(quarters[: cut + 1], SPEC)
        assert canonical_json(prefix["context_events"]) == canonical_json(
            out["context_events"][: cut + 1]
        )
        assert canonical_json(prefix["decisions"]) == canonical_json(
            [d for d in out["decisions"] if d["known_at"] <= quarters[cut].close_time]
        )


@pytest.mark.parametrize("short", [False, True])
def test_full_leg_widens_stop_and_lock_without_freshening_tokens(short):
    from indicators.m15_protective_swing import ProtectionRule, protect_source

    bars, parents = source_fixture(short)
    out = protect_source(parents, bars, SPEC, ProtectionRule())
    old, new = parents[-1], out["setups"][-1]
    region = new.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (110 if short else 90)
    assert new.details["campaign_region"] == region
    for field in ("atr_inversion", "m5_structure", "campaign_evidence", "execution_priority"):
        assert new.details[field] == old.details[field]
    assert new.details["region_buffer_atr"] == 0.25
    assert new.actual_rr == 2.25
    assert new.details["target_r"] == 2.25
    assert out["decisions"][-1]["reason"] == "m15_protective_leg_applied"


def test_missing_pivot_optional_fallback_required_reject_and_control_exact():
    from indicators.m15_protective_swing import ProtectionRule, protect_source

    bars, parents = source_fixture()
    for rule, count in ((ProtectionRule(), len(parents)), (ProtectionRule(required=True), 0)):
        out = protect_source(parents, bars, SPEC, rule, contexts=[])
        assert len(out["setups"]) == count
        assert out["decisions"][-1]["reason"] == "no_eligible_m15_protection"
    assert protect_source(parents, bars, SPEC, ProtectionRule(control=True))["setups"] == parents


def test_stale_quarter_after_m5_gap_cannot_supply_protection():
    from indicators.m15_protective_swing import ProtectionRule, protect_source, timeline

    bars, parents = source_fixture()
    contexts = timeline(aggregate(bars, SPEC), SPEC)["context_events"]
    stale = [contexts[4]]
    assert not protect_source(parents, bars, SPEC, ProtectionRule(required=True), stale)["setups"]
    cut = 16
    bars = bars[:cut] + [
        replace(b, open_time=b.open_time + timedelta(minutes=1)) for b in bars[cut:]
    ]
    parents = [replace(p, inversion_time=p.inversion_time + timedelta(minutes=1)) for p in parents]
    assert not protect_source(parents, bars, SPEC, ProtectionRule(required=True), contexts)[
        "setups"
    ]


def test_future_protection_or_nonadverse_pivot_cannot_qualify():
    from indicators.m15_protective_swing import ProtectionRule, protect_source, timeline

    bars, parents = source_fixture()
    contexts = timeline(aggregate(bars, SPEC), SPEC)["context_events"]
    last = contexts[-1]
    for edits in (
        dict(known_at=parents[-1].inversion_time + timedelta(seconds=1)),
        dict(price=parents[-1].entry),
    ):
        edited = last | dict(pivots=[p | edits for p in last["pivots"]])
        out = protect_source(parents[-1:], bars, SPEC, ProtectionRule(required=True), [edited])
        assert not out["setups"]


def test_newest_eligible_pivot_and_leg_include_intermediate_wicks():
    from indicators.m15_protective_swing import ProtectionRule, protect_source, timeline

    bars, parents = source_fixture()
    contexts = timeline(aggregate(bars, SPEC), SPEC)["context_events"]
    actual = contexts[-1]["pivots"][0]
    # Later observed wick must be protected even though it does not close-break M15.
    bars[12] = replace(bars[12], low=85)
    out = protect_source(parents[-1:], bars, SPEC, ProtectionRule(), contexts)
    assert out["setups"][0].details["stop_regions"]["regional"]["low"] == 85
    broken = actual | dict(center_open=actual["center_open"] + timedelta(minutes=5))
    with pytest.raises(ValueError, match="center"):
        protect_source(
            parents[-1:], bars, SPEC, ProtectionRule(), [contexts[-1] | dict(pivots=[broken])]
        )


def test_source_prefix_ignores_future_m5_geometry():
    from indicators.m15_protective_swing import ProtectionRule, protect_source

    bars, parents = source_fixture()
    future = candles([(100, 150, 50, 100)] * 3, "M5", bars[-1].close_time)
    assert canonical_json(protect_source(parents, bars, SPEC, ProtectionRule())) == canonical_json(
        protect_source(parents, bars + future, SPEC, ProtectionRule())
    )


@pytest.mark.parametrize("short", [False, True])
def test_executable_stop_uses_protected_price_and_original_atr_buffer(short):
    from indicators.fixed_structure_account import initialize
    from indicators.m15_protective_swing import ProtectionRule, protect_source
    from indicators.research import Costs

    bars, parents = source_fixture(short)
    child = protect_source(parents, bars, SPEC, ProtectionRule())["setups"][-1]
    next_bar = candles([(100, 101, 99, 100)], "M5", bars[-1].close_time)[0]
    new = initialize(
        child, next_bar, SPEC, Costs(spread_points=0), None, target_r=2.25, stop_mode="regional"
    )
    old = initialize(
        parents[-1],
        next_bar,
        SPEC,
        Costs(spread_points=0),
        None,
        target_r=2.25,
        stop_mode="regional",
    )
    buffer = max(SPEC.tick_size, 0.25 * parents[-1].details["atr_inversion"])
    sign = -1 if short else 1
    assert abs(new["initial_stop"] - ((110 if short else 90) - sign * buffer)) <= SPEC.tick_size
    assert sign * (new["initial_stop"] - old["initial_stop"]) <= 0
    assert new["initial_target"] == pytest.approx(
        new["entry_price"] + 2.25 * (new["entry_price"] - new["initial_stop"]), abs=SPEC.tick_size
    )
