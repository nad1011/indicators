from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.domain import Setup
from indicators.impulse_retracement import ImpulseRule, entry_reason, regionalize, scan
from indicators.research_search import CandleSeries


def sample(short=False, depth=0.5):
    rows = [(100, 101, 99, 100)] * 22
    rows[18] = (100, 101, 96, 100)
    rows += [(100, 108, 99, 107), (102, 104, 101, 103), (103, 105, 102, 104)]
    if depth == 0.618:
        rows[23] = (100, 103, 99.5, 102)
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    contexts = [
        dict(
            direction="short" if short else "long",
            observed_at=START + timedelta(hours=i),
            structure_known_at=START - timedelta(hours=1),
            protected_level=110 if short else 90,
        )
        for i in range(4)
    ]
    parent = Setup(
        "parent",
        SPEC.symbol,
        "short" if short else "long",
        bars[22].close_time,
        bars[22].close,
        110 if short else 90,
        80 if short else 120,
        2.25,
        fvg_time=bars[20].close_time,
        zone_low=99 if not short else 98,
        zone_high=102 if not short else 101,
        details=dict(atr_inversion=2, h1_structure=contexts[1], stop_regions={}),
    )
    return parent, bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("depth", [0.5, 0.618])
def test_frozen_anchors_and_real_closed_reclaim(short, depth):
    parent, bars, contexts = sample(short, depth)
    result = scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule(depth))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    ev = setup.details["impulse_retracement"]
    assert setup.inversion_time == bars[23].close_time
    assert ev["frozen_low"] == (96 if not short else 92)
    assert ev["frozen_high"] == (108 if not short else 104)
    assert (
        ev["entry_level_exact"] == ("102.0" if depth == 0.5 else "100.584")
        if not short
        else ev["entry_level_exact"] == ("98.0" if depth == 0.5 else "99.416")
    )
    child = regionalize(setup, bars, SPEC)
    assert child.details["stop_regions"]["regional"]["known_at"] == parent.inversion_time
    assert child.details["regional_evidence"]["components"][0]["name"] == "frozen_impulse_6"
    assert child.setup_id != setup.setup_id
    text = entry_reason(child, 101.25)
    assert "101.25" in text and "hồi" in text and "open M5" in text
    assert "đảo chiều IFVG" not in text


def test_original_bar_cannot_retest_and_future_peak_cannot_ratchet_level():
    parent, bars, contexts = sample()
    assert scan([parent], CandleSeries(bars[:23]), contexts, SPEC, ImpulseRule())["setups"] == []
    baseline = scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule())["setups"]
    bars[-1] = replace(bars[-1], high=199, low=1, close=10)
    assert scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())["setups"] == baseline


@pytest.mark.parametrize("change", [dict(open=103, close=103), dict(close=107)])
def test_flat_or_not_better_than_original_signal_does_not_confirm(change):
    parent, bars, contexts = sample()
    bars[23] = replace(bars[23], high=108, **change)
    assert scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule())["setups"] == []


def test_original_weak_inversion_or_noncontiguous_anchor_rejects():
    parent, bars, contexts = sample()
    bars[22] = replace(bars[22], open=106.5)
    assert scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())["setups"] == []
    parent, bars, contexts = sample()
    bars[18] = replace(bars[18], open_time=bars[18].open_time + timedelta(minutes=1))
    with pytest.raises(ValueError, match="ordered"):
        scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())


def test_adverse_origin_close_or_gap_cancels_waiting():
    parent, bars, contexts = sample()
    bars[23] = replace(bars[23], open=100, low=95, close=95.5)
    result = scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())
    assert result["setups"] == []
    assert any(d["reason"] == "impulse_origin_close_broken" for d in result["decisions"])
    parent, bars, contexts = sample()
    bars[23] = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5))
    assert scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule())["setups"] == []


def test_required_sweep_differs_from_advisory_without_invented_evidence():
    parent, bars, contexts = sample()
    result = scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule(0.5, True))
    assert result["setups"] == []
    assert any(d["reason"] == "missing_recent_sweep" for d in result["decisions"])
    assert (
        len(scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule())["setups"]) == 1
    )


def test_recent_original_sweep_qualifies_required_without_future_level():
    parent, bars, contexts = sample()
    sweep = dict(
        known_at=bars[21].close_time,
        low=99,
        high=101,
        level=dict(price=99.5, known_at=bars[20].close_time, side="low"),
    )
    parent = replace(parent, details=parent.details | dict(sweep=sweep))
    assert (
        len(
            scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule(0.5, True))[
                "setups"
            ]
        )
        == 1
    )


def test_all_prefixes_have_identical_decisions_and_setups():
    parent, bars, contexts = sample()
    rule = ImpulseRule()
    whole = scan([parent], CandleSeries(bars), contexts, SPEC, rule)
    for n in range(1, len(bars) + 1):
        clock = bars[n - 1].close_time
        prefix = scan([parent], CandleSeries(bars[:n]), contexts, SPEC, rule)
        assert prefix["setups"] == [s for s in whole["setups"] if s.inversion_time <= clock]
        assert prefix["decisions"] == [d for d in whole["decisions"] if d["known_at"] <= clock]


def test_invalid_rules_duplicate_parent_and_context_clocks_reject():
    parent, bars, contexts = sample()
    with pytest.raises(ValueError, match="declared"):
        ImpulseRule(0.6)
    with pytest.raises(ValueError, match="unique"):
        scan([parent, parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())
    with pytest.raises(ValueError, match="unique"):
        scan([parent], CandleSeries(bars), [contexts[0], *contexts], SPEC, ImpulseRule())


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("offset,allowed", [(0.1, True), (0.099999, False)])
def test_reclaim_exact_tick_at_fractional_level(short, offset, allowed):
    parent, bars, contexts = sample(False, 0.618)
    bars[23] = replace(bars[23], open=100, close=round(100.584 + offset, 6))
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        contexts = [c | dict(direction="short") for c in contexts]
        parent = replace(
            parent,
            direction="short",
            entry=93,
            details=parent.details | dict(h1_structure=contexts[1]),
        )
    assert (
        bool(scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule(0.618))["setups"])
        == allowed
    )


@pytest.mark.parametrize("age,allowed", [(12, True), (13, False)])
def test_retest_expiry_twelve_thirteen(age, allowed):
    parent, bars, contexts = sample()
    waits = candles([(107, 108, 106, 107)] * (age - 1), "M5", bars[23].open_time)
    last = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5 * (age - 1)))
    assert (
        bool(
            scan([parent], CandleSeries(bars[:23] + waits + [last]), contexts, SPEC, ImpulseRule())[
                "setups"
            ]
        )
        == allowed
    )


def test_new_range_sweep_qualifies_and_too_old_parent_sweep_does_not():
    parent, bars, contexts = sample()
    bars[23] = replace(bars[23], low=95.8)
    got = scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule(0.5, True))
    assert len(got["setups"]) == 1
    assert got["setups"][0].details["impulse_retracement"]["sweep"]["source"] == "new_range6_sweep"
    parent, bars, contexts = sample()
    bars[4] = replace(bars[4], low=98)
    parent = replace(
        parent,
        details=parent.details
        | dict(
            sweep=dict(
                known_at=bars[4].close_time,
                low=98,
                high=101,
                level=dict(price=99, side="low", known_at=bars[3].close_time),
            )
        ),
    )
    assert (
        scan([parent], CandleSeries(bars[:24]), contexts, SPEC, ImpulseRule(0.5, True))["setups"]
        == []
    )


def test_missing_current_or_opposite_context_cancels_after_parent():
    parent, bars, contexts = sample()
    assert scan([parent], CandleSeries(bars), contexts[:2], SPEC, ImpulseRule())["setups"] == []
    contexts[2] = contexts[2] | dict(direction="short")
    result = scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())
    assert result["setups"] == []
    assert any(d["reason"] == "h1_context_cancelled" for d in result["decisions"])
