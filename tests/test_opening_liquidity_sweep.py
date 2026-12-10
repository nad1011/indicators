from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json


def example(short=False):
    bars, s = fixture(short)
    row = (100, 111, 95, 100) if short else (100, 105, 89, 100)
    bars += candles([row], "M5", bars[-1].close_time)
    s = replace(
        s, inversion_time=bars[-1].close_time, details=s.details | dict(source_family="opening")
    )
    return bars, s


def test_disabled_and_s04_keep_original_objects_without_sweep():
    from indicators.opening_liquidity_sweep import sweep_sources

    bars, s = fixture()
    out = sweep_sources([s], bars, SPEC, enabled=True)
    assert out["setups"][0] is s
    opening = replace(s, details=s.details | dict(source_family="opening"))
    assert sweep_sources([opening], bars, SPEC, enabled=False)["setups"][0] is opening
    assert not sweep_sources([opening], bars, SPEC, enabled=True)["setups"]


@pytest.mark.parametrize("short", [False, True])
def test_known_pivot_sweep_whole_leg_union_mirror_original_tokens(short):
    from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline

    bars, s = example(short)
    extra = candles([(100, 112, 88, 100)], "M5", bars[-1].close_time)
    s = replace(s, inversion_time=extra[-1].close_time)
    allbars = bars + extra
    state = sweep_timeline(allbars, SPEC)
    before = canonical_json(s)
    out = sweep_sources(
        [s], allbars, SPEC, enabled=True, events=state["events"], daily_levels=state["levels"]
    )
    child = out["setups"][0]
    assert child.inversion_time == s.inversion_time and child.entry == s.entry
    assert child.details["campaign_region"]["low"] == 88
    assert child.details["campaign_region"]["high"] == 112
    assert child.stop_loss == (114 if short else 86)
    assert child.take_profit == child.entry + 2.25 * (child.entry - child.stop_loss)
    for field in (
        "m5_structure",
        "campaign_evidence",
        "execution_priority",
        "shared_parent_setup_id",
        "execution_rule",
        "atr_inversion",
    ):
        assert child.details[field] == s.details[field]
    assert canonical_json(s) == before
    assert out["sweep_decisions"][0]["reason"] == "opening_liquidity_sweep_union"


def test_snapshot_ambiguity_missing_future_and_no_recovery_refuse():
    from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline

    bars, s = example()
    state = sweep_timeline(bars, SPEC)
    e = state["events"][-1]
    for edit in (
        dict(ambiguous=True),
        dict(sweeps={}),
        dict(known_at=s.inversion_time + timedelta(minutes=5)),
    ):
        assert not sweep_sources(
            [s], bars, SPEC, enabled=True, events=[e | edit], daily_levels=state["levels"]
        )["setups"]
    # A wick through a known low with no closed recovery never supplies evidence.
    bars[-1] = replace(bars[-1], close=90)
    assert not sweep_sources([s], bars, SPEC, enabled=True)["setups"]


def test_real_prefix_sweep_level_known_before_open_and_duplicate_validation():
    from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline

    bars, s = example()
    prefix = sweep_sources([s], bars, SPEC, enabled=True)
    future = candles([(100, 1000, 1, 500)], "M5", bars[-1].close_time)
    full = sweep_sources([s], bars + future, SPEC, enabled=True)
    assert canonical_json(prefix) == canonical_json(full)
    state = sweep_timeline(bars, SPEC)
    e = state["events"][-1]
    sweep = e["sweeps"]["long"]
    bad = sweep | dict(level=sweep["level"] | dict(known_at=bars[-1].close_time))
    with pytest.raises(ValueError):
        sweep_sources(
            [s],
            bars,
            SPEC,
            enabled=True,
            events=[e | dict(sweeps=dict(long=bad))],
            daily_levels=state["levels"],
        )
    for badparents in (
        [s, s],
        [replace(s, direction="bad")],
        [replace(s, details=s.details | dict(atr_inversion=0))],
    ):
        with pytest.raises(ValueError):
            sweep_sources(badparents, bars, SPEC, enabled=True)


def test_observed_daily_level_before_open_and_sweep_age_twelve_inclusive():
    from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline

    start = datetime(2026, 1, 8, 22, tzinfo=UTC)
    bars = candles([(100, 102, 98, 100)] * 288, "M5", start)
    bars += candles([(100, 101, 97, 100)], "M5", bars[-1].close_time)
    _, s = fixture()
    opening = replace(
        s, inversion_time=bars[-1].close_time, details=s.details | dict(source_family="opening")
    )
    state = sweep_timeline(bars, SPEC)
    assert state["events"][-1]["sweeps"]["long"]["level"] in state["levels"]
    assert sweep_sources([opening], bars, SPEC, enabled=True)["setups"]
    more = candles([(100, 101, 99, 100)] * 13, "M5", bars[-1].close_time)
    edge = replace(opening, inversion_time=more[-2].close_time)
    assert sweep_sources([edge], bars + more[:-1], SPEC, enabled=True)["setups"]
    expired = replace(edge, inversion_time=more[-1].close_time)
    assert not sweep_sources([expired], bars + more, SPEC, enabled=True)["setups"]


def test_injected_stale_sweep_across_gap_refuses_entire_leg():
    from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline

    bars, s = example()
    e = sweep_timeline(bars, SPEC)["events"][-1]
    extra = candles([(100, 105, 99, 100)], "M5", bars[-1].close_time + timedelta(minutes=5))
    later = replace(s, inversion_time=extra[-1].close_time)
    out = sweep_sources(
        [later],
        bars + extra,
        SPEC,
        enabled=True,
        events=[e | dict(known_at=later.inversion_time)],
        daily_levels=[],
    )
    assert not out["setups"]
    assert out["sweep_decisions"][0]["reason"] == "opening_sweep_leg_gap"


def test_injected_pivot_formed_across_a_gap_is_invalid():
    from indicators.h1_session_continuity import _pivots
    from indicators.opening_liquidity_sweep import sweep_sources

    bars, s = example()
    bars = [
        b if i < 2 else replace(b, open_time=b.open_time + timedelta(minutes=5))
        for i, b in enumerate(bars)
    ]
    s = replace(s, inversion_time=bars[-1].close_time)
    level = _pivots(bars, 4, 0)[0]
    sweep = dict(
        level=level, known_at=bars[-1].close_time, index=5, low=bars[-1].low, high=bars[-1].high
    )
    events = [dict(known_at=s.inversion_time, sweeps=dict(long=sweep), ambiguous=False)]
    with pytest.raises(ValueError, match="pivot"):
        sweep_sources([s], bars, SPEC, enabled=True, events=events, daily_levels=[])
