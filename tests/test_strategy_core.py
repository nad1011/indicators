from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from indicators import strategy_core as core
from indicators.domain import Candle, StrategyConfig, SymbolSpec


def sequence(direction="long"):
    values = [
        (101, 103, 100, 102),
        (102, 104, 99, 103),
        (103, 105, 98, 104),
        (104, 106, 99, 105),
        (105, 105.5, 100, 104),
        (104, 104.5, 99, 102),
        (102, 103, 97, 99),
        (98, 98.5, 97, 98),
        (98, 108, 98, 107),
    ]
    start = datetime(2024, 1, 2, 0, tzinfo=UTC)
    if direction == "short":
        values = [(210 - o, 210 - level, 210 - h, 210 - c) for o, h, level, c in values]
    return [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), *v, 1)
        for i, v in enumerate(values)
    ]


@pytest.mark.parametrize("direction", ["long", "short"])
def test_required_sequence_with_confirmed_structure(direction):
    bars = sequence(direction)
    setups = core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec())
    assert len(setups) == 1
    setup = setups[0]
    assert setup.direction == direction
    assert setup.sweep_time == bars[6].close_time
    assert setup.mss_time == bars[8].close_time
    assert setup.fvg_time == bars[7].close_time
    assert setup.inversion_time == bars[8].close_time
    assert setup.entry == bars[8].close
    assert setup.smt_status == "no_corresponding_anchor"
    assert setup.h1_status == "unavailable"
    assert not setup.eligible
    assert setup.actual_rr >= 1.2


def test_prefix_invariance_and_incremental_parity():
    bars = sequence()
    config, spec = StrategyConfig(), SymbolSpec()
    engine = core.StrategyEngine(config, spec)
    events = []
    for i, bar in enumerate(bars):
        events.extend(engine.on_bar(bar))
        assert core.replay(bars[: i + 1], [], [], [], config, spec) == events
    future = [
        replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5 * i))
        for i in range(1, 10)
    ]
    full = core.replay(bars + future, [], [], [], config, spec)
    assert [s for s in full if s.inversion_time <= bars[-1].close_time] == events


def test_mss_wick_does_not_confirm_and_inversion_cannot_precede_mss():
    bars = sequence()
    bars[-1] = replace(bars[-1], close=105)
    assert core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec()) == []


def test_ambiguous_sweep_does_not_start_sequence():
    bars = sequence()
    bars[6] = replace(bars[6], high=107, close=103)
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    output = []
    for b in bars:
        output += engine.on_bar(b)
    assert output == []
    assert any(e["reason"] == "ambiguous_sweep" for e in engine.events)


def test_invalidated_sequence_never_emits():
    bars = sequence()
    bars[7] = replace(bars[7], low=95, close=96)
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    output = []
    for b in bars:
        output += engine.on_bar(b)
    assert output == []
    assert any(e["reason"] == "invalidated" for e in engine.events)


def test_unclosed_h1_is_never_used():
    bars = sequence()
    h1 = [Candle("NAS100", "H1", datetime(2024, 1, 2, 0, tzinfo=UTC), 100, 200, 99, 199)]
    setup = core.replay(bars, h1, [], [], StrategyConfig(h1_warmup=1), SymbolSpec())[0]
    assert setup.h1_status == "unavailable"


def test_suspected_gap_resets_active_sequence():
    bars = sequence()
    bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(hours=2))
    assert core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec()) == []


def test_pivot_needs_two_right_closed_bars():
    bars = sequence()
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    for b in bars[:4]:
        engine.on_bar(b)
    assert not any(level.price == 98 for level in engine.levels)
    engine.on_bar(bars[4])
    pivot = next(level for level in engine.levels if level.price == 98)
    assert pivot.pivot_time == bars[2].close_time
    assert pivot.confirmed_at == bars[4].close_time


@pytest.mark.parametrize("age,expected", [(12, 1), (13, 0)])
def test_mss_expiry_includes_twelfth_closed_bar(age, expected):
    bars = sequence()
    final = bars.pop()
    for index in range(8, 6 + age):
        bars.append(
            Candle(
                "NAS100",
                "M5",
                bars[0].open_time + timedelta(minutes=5 * index),
                99,
                100,
                97.5,
                99,
                1,
            )
        )
    bars.append(replace(final, open_time=bars[0].open_time + timedelta(minutes=5 * (6 + age))))
    assert len(core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec())) == expected


def test_same_closed_bar_is_idempotent():
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    output = []
    for bar in sequence():
        output.extend(engine.on_bar(bar))
        assert engine.on_bar(bar) == []
    assert len(output) == 1


def test_h1_contributes_points_without_blocking_opposed_setup():
    bars = sequence()
    start = bars[0].open_time - timedelta(hours=100)
    h1 = [
        Candle("NAS100", "H1", start + timedelta(hours=i), 200 - i, 201 - i, 198 - i, 199 - i)
        for i in range(100)
    ]
    setup = core.replay(bars, h1, [], [], StrategyConfig(), SymbolSpec())[0]
    assert setup.h1_status == "opposed"
    assert setup.score["h1"] == 0
    assert setup.direction == "long"


def test_future_comparison_candle_cannot_supply_smt():
    bars = sequence()
    sp = [replace(bars[6], symbol="SP500", open_time=bars[6].open_time + timedelta(minutes=5))]
    setup = core.replay(bars, [], sp, [], StrategyConfig(), SymbolSpec())[0]
    assert setup.score["smt"] == 0


def test_completed_daily_anchors_enable_causal_smt():
    start = datetime(2024, 1, 1, tzinfo=UTC)
    warm = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), 102, 106, 98, 102, 1)
        for i in range(288)
    ]
    sp = [replace(b, symbol="SP500", open=50, high=52, low=48, close=50) for b in warm]
    bars = sequence()
    sp.extend(replace(b, symbol="SP500", open=50, high=52, low=48, close=50) for b in bars)
    setup = core.replay(warm + bars, [], sp, [], StrategyConfig(), SymbolSpec())[0]
    assert "day" in setup.level_sources
    assert setup.smt_status == "divergent"
    assert setup.score["smt"] == 20
    # Missing sweep bar cannot reuse the previous comparison close.
    sp = [b for b in sp if b.open_time != bars[6].open_time]
    setup = core.replay(warm + bars, [], sp, [], StrategyConfig(), SymbolSpec())[0]
    assert setup.smt_status == "missing_synchronized_bar"
    assert setup.score["smt"] == 0


def test_zone_inverted_before_mss_cannot_be_reused_later():
    bars = sequence()
    bars[-1] = replace(bars[-1], close=105)
    bars.append(
        Candle("NAS100", "M5", bars[-1].open_time + timedelta(minutes=5), 105, 109, 104, 107, 1)
    )
    assert core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec()) == []


@pytest.mark.parametrize("age,expected", [(30, 1), (31, 0)])
def test_whole_sequence_lifetime_includes_thirtieth_bar(age, expected):
    bars = sequence()[:8]
    for index in range(8, 6 + age):
        bars.append(
            Candle(
                "NAS100", "M5", bars[0].open_time + timedelta(minutes=5 * index), 99, 100, 97.5, 99
            )
        )
    bars.append(
        Candle(
            "NAS100", "M5", bars[0].open_time + timedelta(minutes=5 * (6 + age)), 99, 108, 98, 107
        )
    )
    # Isolate the sequence cap from the shorter MSS cap in the configurable reducer.
    config = StrategyConfig(mss_expiry=40)
    assert len(core.replay(bars, [], [], [], config, SymbolSpec())) == expected


def test_level_cluster_is_consumed_once_without_duplicate_source_points():
    bars = sequence()
    start = datetime(2024, 1, 1, tzinfo=UTC)
    warm = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), 102, 106, 98, 102)
        for i in range(288)
    ]
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    output = []
    for bar in warm + bars:
        output.extend(engine.on_bar(bar))
    assert len(output) == 1
    assert output[0].score["sweep"]["source"] == 15
    consumed = [
        level for level in engine.levels if level.price == 98 and level.level_id in engine.consumed
    ]
    assert len(consumed) >= 2


def test_multiple_inverted_zones_choose_most_recent_on_equal_score_and_rr():
    bars = sequence()[:6]
    values = [
        (102, 103, 90, 99),
        (98, 98.5, 97, 98),
        (97, 97.5, 96, 97),
        (96, 96.5, 95, 96),
        (96, 108, 95, 107),
    ]
    for v in values:
        bars.append(Candle("NAS100", "M5", bars[-1].close_time, *v))
    setups = core.replay(bars, [], [], [], StrategyConfig(), SymbolSpec())
    assert len(setups) == 1
    assert setups[0].fvg_time == bars[9].close_time


def test_stale_h1_cannot_contribute_points():
    bars = sequence()
    old = bars[0].open_time - timedelta(days=30)
    h1 = [Candle("NAS100", "H1", old + timedelta(hours=i), 100, 108, 99, 107) for i in range(100)]
    setup = core.replay(bars, h1, [], [], StrategyConfig(), SymbolSpec())[0]
    assert setup.h1_status == "unavailable"
    assert setup.score["h1"] == 0


def test_gap_does_not_recreate_cross_gap_pivot_or_fvg():
    bars = sequence()
    engine = core.StrategyEngine(StrategyConfig(), SymbolSpec())
    for b in bars[:4]:
        engine.on_bar(b)
    engine.on_bar(replace(bars[4], open_time=bars[4].open_time + timedelta(hours=2)))
    assert engine.levels == []
