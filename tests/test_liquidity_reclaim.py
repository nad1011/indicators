from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.liquidity_reclaim import ReclaimRule, entry_reason, scan


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 22
    rows[8] = (100, 101, 95, 100)
    rows[17] = (100, 101, 96, 100)
    rows += [(98, 101, 94, 100), (100, 104, 98, 103), (103, 106, 102, 105)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    contexts = [
        dict(
            direction="short" if short else "long",
            structure_known_at=START - timedelta(hours=1),
            observed_at=START + timedelta(hours=i),
            protected_level=110 if short else 90,
        )
        for i in range(4)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("source", ["pivot", "range"])
@pytest.mark.parametrize("confirmation", ["reclaim", "breakout"])
def test_real_sweep_without_fvg_creates_closed_confirmation(short, source, confirmation):
    bars, contexts = sample(short)
    result = scan(bars, contexts, SPEC, ReclaimRule(source, confirmation))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.sweep_time == bars[22].close_time
    assert setup.inversion_time == bars[22 if confirmation == "reclaim" else 23].close_time
    assert setup.fvg_time is None and setup.mss_time is None
    assert setup.zone_low is None and setup.zone_high is None
    sweep = setup.details["ict_pattern"]["sweep"]
    assert sweep["level"]["price"] == (96 if not short else 104)
    assert sweep["level"]["known_at"] <= bars[22].open_time
    assert setup.details["stop_regions"]["sweep"]["low"] == bars[22].low
    note = entry_reason(setup, 101.25)
    assert "101.25" in note and "open M5" in note
    assert "Liquidity reclaim" in note and "FVG" not in note and "MSS" not in note


@pytest.mark.parametrize("confirmation", ["reclaim", "breakout"])
def test_future_bars_contexts_and_prefixes_do_not_change_entries(confirmation):
    bars, contexts = sample()
    expected = scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", confirmation))["setups"]
    bars[-1] = replace(bars[-1], low=1, high=199, close=10)
    future = dict(
        direction="short",
        observed_at=START + timedelta(days=2),
        structure_known_at=START + timedelta(days=2),
        protected_level=110,
    )
    assert (
        scan(bars, contexts + [future], SPEC, ReclaimRule("pivot", confirmation))["setups"]
        == expected
    )


def test_breakout_cannot_use_sweep_bar_and_requires_later_displacement():
    bars, contexts = sample()
    assert scan(bars[:23], contexts, SPEC, ReclaimRule("pivot", "breakout"))["setups"] == []
    bars[23] = replace(bars[23], open=103, close=103)
    assert scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", "breakout"))["setups"] == []


@pytest.mark.parametrize("change", [dict(open=101, close=100), dict(open=94, high=110, close=96.1)])
def test_adverse_or_weak_close_location_sweep_is_not_entry(change):
    bars, contexts = sample()
    bars[22] = replace(bars[22], **change)
    assert scan(bars[:23], contexts, SPEC, ReclaimRule())["setups"] == []


@pytest.mark.parametrize(
    "reason,change",
    [
        ("sweep_extreme_breached", dict(low=93)),
        ("swept_level_close_broken", dict(low=94.5, close=95)),
    ],
)
def test_pending_cancellation_precedes_breakout(reason, change):
    bars, contexts = sample()
    bars[23] = replace(bars[23], **change)
    result = scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", "breakout"))
    assert result["setups"] == []
    assert any(d["reason"] == reason for d in result["decisions"])


def test_two_sided_sweep_is_ambiguous_and_cancels_pending():
    bars, contexts = sample()
    # A previously known pivot high is added without changing the swept low.
    bars[14] = replace(bars[14], high=105)
    bars[23] = replace(bars[23], open=100, low=98, high=102, close=100)
    bars[24] = replace(bars[24], open=100, low=98, high=102, close=100)
    # The sweep low at22 becomes a confirmed pivot at24, known before25.
    bars.append(replace(bars[24], open_time=bars[24].close_time, low=93, high=110))
    result = scan(bars, contexts, SPEC, ReclaimRule("pivot", "breakout"))
    assert result["setups"] == []
    assert any(d["reason"] == "ambiguous_two_sided_sweep" for d in result["decisions"])


def test_gap_and_missing_current_or_opposite_h1_reject():
    bars, contexts = sample()
    assert scan(bars, contexts[:1], SPEC, ReclaimRule())["setups"] == []
    assert (
        scan(bars, [c | dict(direction="short") for c in contexts], SPEC, ReclaimRule())["setups"]
        == []
    )
    bars[23] = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5))
    assert scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", "breakout"))["setups"] == []


def test_invalid_rules_order_and_duplicate_context_reject():
    bars, contexts = sample()
    with pytest.raises(ValueError, match="declared"):
        ReclaimRule("future")
    with pytest.raises(ValueError, match="ordered"):
        scan(bars[::-1], contexts, SPEC, ReclaimRule())
    with pytest.raises(ValueError, match="unique"):
        scan(bars, [contexts[0], *contexts], SPEC, ReclaimRule())


@pytest.mark.parametrize("distance,allowed", [(0.1, True), (0.099999, False)])
@pytest.mark.parametrize("short", [False, True])
def test_exact_one_tick_sweep_threshold(distance, allowed, short):
    bars, contexts = sample(short)
    bars[22] = replace(bars[22], **({"high": 104 + distance} if short else {"low": 96 - distance}))
    result = scan(bars[:23], contexts, SPEC, ReclaimRule())
    assert bool(result["setups"]) == allowed


@pytest.mark.parametrize("close,allowed", [(101.1, True), (101.099999, False)])
def test_breakout_exact_tick_boundary(close, allowed):
    bars, contexts = sample()
    bars[23] = replace(bars[23], open=99, close=close)
    assert (
        bool(scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", "breakout"))["setups"]) == allowed
    )


@pytest.mark.parametrize("age,allowed", [(6, True), (7, False)])
def test_breakout_age_six_allowed_seven_expired(age, allowed):
    bars, contexts = sample()
    wait = candles([(100, 101, 98, 100)] * (age - 1), "M5", bars[23].open_time)
    last = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5 * (age - 1)))
    result = scan(bars[:23] + wait + [last], contexts, SPEC, ReclaimRule("pivot", "breakout"))
    assert bool(result["setups"]) == allowed


def test_warmup_swept_pivot_cannot_be_reused_when_atr_available():
    rows = [(100, 101, 99, 100)] * 16
    rows[3] = (100, 101, 96, 100)
    rows[8] = (98, 101, 95, 100)
    rows[14] = (98, 101, 95.5, 100)
    bars = candles(rows, "M5")
    _, contexts = sample()
    result = scan(bars, contexts, SPEC, ReclaimRule())
    assert result["setups"] == []
    assert any(d["reason"] == "atr_warmup" for d in result["decisions"])


def test_old_or_future_structure_known_at_cannot_entry():
    bars, contexts = sample()
    for time in (START - timedelta(hours=25), START + timedelta(days=1)):
        assert (
            scan(bars, [c | dict(structure_known_at=time) for c in contexts], SPEC, ReclaimRule())[
                "setups"
            ]
            == []
        )


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("body,allowed", [(1.3, True), (1.299999, False)])
def test_breakout_body_exact_half_prior_atr(short, body, allowed):
    bars, contexts = sample()
    bars[9] = replace(bars[9], high=101.4)
    bars[23] = replace(bars[23], open=103 - body)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        contexts = [c | dict(direction="short") for c in contexts]
    assert (
        bool(scan(bars[:24], contexts, SPEC, ReclaimRule("pivot", "breakout"))["setups"]) == allowed
    )


@pytest.mark.parametrize("close,allowed", [(98, True), (97.999999, False)])
def test_favorable_half_close_location_exact_boundary(close, allowed):
    bars, contexts = sample()
    bars[22] = replace(bars[22], open=95, high=102, close=close)
    assert bool(scan(bars[:23], contexts, SPEC, ReclaimRule())["setups"]) == allowed


def test_new_sweep_supersedes_old_pending_before_breakout():
    bars, contexts = sample()
    bars[23] = replace(bars[23], low=93)
    result = scan(bars, contexts, SPEC, ReclaimRule("range", "breakout"))
    assert len(result["setups"]) == 1
    assert result["setups"][0].sweep_time == bars[23].close_time
    assert result["setups"][0].inversion_time == bars[24].close_time
    assert any(d["reason"] == "new_sweep_supersedes" for d in result["decisions"])


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("source", ["pivot", "range"])
@pytest.mark.parametrize("confirmation", ["reclaim", "breakout"])
def test_all_decisions_and_setups_are_prefix_causal(short, source, confirmation):
    bars, contexts = sample(short)
    rule = ReclaimRule(source, confirmation)
    whole = scan(bars, contexts, SPEC, rule)
    for length in range(len(bars) + 1):
        prefix = scan(bars[:length], contexts, SPEC, rule)
        clock = bars[length - 1].close_time if length else START - timedelta(seconds=1)
        assert prefix["setups"] == [s for s in whole["setups"] if s.inversion_time <= clock]
        assert prefix["decisions"] == [d for d in whole["decisions"] if d["known_at"] <= clock]
