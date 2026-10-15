from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.order_block import BlockRule, entry_reason, regionalize, scan


def sample(short=False, entry="near"):
    rows = [(100, 101, 99, 100)] * 18
    rows[17] = (100, 101, 98, 99)
    rows += [(99, 104, 97.5, 103), (101.3, 102, 100, 101.6), (101.6, 104, 101, 103)]
    if entry == "midpoint":
        rows[19] = (99.8, 101, 99, 100.5)
        rows[20] = (100.5, 104, 100, 103)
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
        for i in range(5)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("entry", ["near", "midpoint"])
def test_real_block_displacement_and_later_confirmation(short, entry):
    bars, contexts = sample(short, entry)
    result = scan(bars, contexts, SPEC, BlockRule(entry))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    ev = s.details["order_block"]
    assert s.inversion_time == bars[19].close_time
    assert ev["block"]["candle_time"] == bars[17].close_time
    assert ev["formation_known_at"] == bars[18].close_time
    assert ev["block"]["known_at"] == bars[18].close_time
    assert ev["break_level"]["known_at"] == bars[18].open_time
    assert ev["displacement_atr"] == pytest.approx(29 / 14)
    expected = (99 if short else 101) if entry == "near" else (100.5 if short else 99.5)
    assert ev["entry_level"] == expected
    assert s.entry == bars[19].close and s.fvg_time is None
    for mode in ("block", "origin"):
        child = regionalize(s, bars, SPEC, mode)
        assert child.setup_id != s.setup_id
        assert child.details["regional_evidence"]["mode"] == mode
        assert child.details["regional_evidence"]["lookback"] is None
        assert child.details["atr_inversion"] == ev["displacement_atr"]
        assert (
            child.stop_loss > (102 if mode == "block" else 102.5)
            if short
            else child.stop_loss < (98 if mode == "block" else 97.5)
        )
    text = entry_reason(s, 101.25)
    assert "order block" in text and "101.25" in text and "open M5" in text
    assert "Sweep" in text
    assert "IFVG" not in text


def test_formation_cannot_retest_and_future_cannot_select_block():
    bars, contexts = sample()
    assert scan(bars[:19], contexts, SPEC, BlockRule())["setups"] == []
    before = scan(bars[:20], contexts, SPEC, BlockRule())
    bars[-1] = replace(bars[-1], high=190, low=2, close=5)
    assert scan(bars, contexts, SPEC, BlockRule())["setups"] == before["setups"]


@pytest.mark.parametrize("delay,allowed", [(12, True), (13, False)])
def test_confirmation_on_twelfth_bar_but_not_thirteenth(delay, allowed):
    bars, contexts = sample()
    rows = [(102, 102.5, 101.2, 102)] * (delay - 1)
    rows += [(101.3, 102, 100, 101.6)]
    bars = bars[:19] + candles(rows, "M5", bars[18].close_time)
    result = scan(bars, contexts, SPEC, BlockRule())
    assert bool(result["setups"]) is allowed
    assert not allowed or result["setups"][0].inversion_time == bars[-1].close_time


def test_cancelled_block_cannot_be_recreated_by_second_break():
    bars, contexts = sample()
    bars[19] = replace(bars[19], open=96.5, low=96, close=97.9)
    bars[20] = replace(bars[20], open=97.9, high=108, low=97.7, close=107)
    result = scan(bars, contexts, SPEC, BlockRule())
    assert not result["setups"]
    assert any(d["reason"] == "block_already_used" for d in result["decisions"])


@pytest.mark.parametrize("closing,allowed", [(101.1, True), (101.099999, False)])
def test_exact_break_tick_threshold(closing, allowed):
    bars, contexts = sample()
    bars[18] = replace(bars[18], open=99, close=closing)
    result = scan(bars[:19], contexts, SPEC, BlockRule())
    assert any(d["reason"] == "order_block_frozen" for d in result["decisions"]) is allowed


def test_reclaim_is_directional_and_strictly_better_than_displacement():
    bars, contexts = sample()
    bars[19] = replace(bars[19], open=103, high=104, close=103)
    assert scan(bars[:20], contexts, SPEC, BlockRule())["setups"] == []
    bars[19] = replace(bars[19], open=101.7, high=102, close=101.6)
    assert scan(bars[:20], contexts, SPEC, BlockRule())["setups"] == []


@pytest.mark.parametrize("short", [False, True])
def test_origin_wick_allowed_but_strict_close_invalidates(short):
    bars, contexts = sample(short)
    bars[19] = replace(
        bars[19], high=103 if short else bars[19].high, low=97 if not short else bars[19].low
    )
    assert len(scan(bars[:20], contexts, SPEC, BlockRule())["setups"]) == 1
    bars[19] = replace(bars[19], close=102.1 if short else 97.9)
    result = scan(bars[:20], contexts, SPEC, BlockRule())
    assert not result["setups"]
    assert any(d["reason"] == "block_close_invalidated" for d in result["decisions"])


def test_gap_cancels_pending_and_resets_atr():
    bars, contexts = sample()
    bars[19:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[19:]]
    result = scan(bars, contexts, SPEC, BlockRule())
    assert result["setups"] == []
    assert any(d["reason"] == "m5_gap" for d in result["decisions"])


@pytest.mark.parametrize("state", ["opposed", "stale", "missing_hour"])
def test_current_h1_context_is_required_at_formation_and_retest(state):
    bars, contexts = sample()
    if state == "opposed":
        contexts[1] = contexts[1] | dict(direction="short")
    elif state == "stale":
        contexts = [c | dict(structure_known_at=START - timedelta(hours=25)) for c in contexts]
    else:
        contexts = contexts[:1]
    assert scan(bars, contexts, SPEC, BlockRule())["setups"] == []


def test_last_opposing_candle_selected_and_doji_cannot_form_block():
    bars, contexts = sample()
    bars[16] = replace(bars[16], open=101, close=100)
    s = scan(bars, contexts, SPEC, BlockRule())["setups"][0]
    assert s.details["order_block"]["block"]["candle_time"] == bars[17].close_time
    bars[16] = replace(bars[16], open=100, close=100)
    bars[17] = replace(bars[17], close=100)
    assert scan(bars, contexts, SPEC, BlockRule())["setups"] == []


def test_prefix_source_decisions_and_setups_are_exact():
    bars, contexts = sample()
    rule = BlockRule()
    full = scan(bars, contexts, SPEC, rule)
    for n in range(1, len(bars) + 1):
        prefix = scan(bars[:n], contexts, SPEC, rule)
        assert prefix["setups"] == [
            s for s in full["setups"] if s.inversion_time <= bars[n - 1].close_time
        ]
        assert prefix["decisions"] == [
            d for d in full["decisions"] if d["known_at"] <= bars[n - 1].close_time
        ]


def test_near_and_midpoint_touch_differ_without_limit_fill():
    bars, contexts = sample()
    assert len(scan(bars[:20], contexts, SPEC, BlockRule())["setups"]) == 1
    assert scan(bars[:20], contexts, SPEC, BlockRule("midpoint"))["setups"] == []


def test_fresh_sweep_advisory_records_known_range_and_ambiguity():
    bars, contexts = sample()
    bars[18] = replace(bars[18], low=98.2)
    bars[19] = replace(bars[19], low=97.4)
    s = scan(bars[:20], contexts, SPEC, BlockRule())["setups"][0]
    ev = s.details["order_block"]["sweep"]
    assert ev["known_at"] == bars[19].close_time and ev["level"]["price"] == 98
    assert "98" in entry_reason(s, 101.25)
    bars[19] = replace(bars[19], high=104.1)
    s = scan(bars[:20], contexts, SPEC, BlockRule())["setups"][0]
    assert s.details["order_block"]["sweep"] is None


def test_rule_context_geometry_validation():
    with pytest.raises(ValueError):
        BlockRule("limit")
    bars, contexts = sample()
    with pytest.raises(ValueError):
        scan(bars, contexts[::-1], SPEC, BlockRule())
    s = scan(bars, contexts, SPEC, BlockRule())["setups"][0]
    with pytest.raises(ValueError):
        regionalize(s, bars, SPEC, "arbitrary")
    future = s.details["stop_regions"]["block"] | dict(known_at=bars[-1].close_time)
    s = replace(
        s, details=s.details | dict(stop_regions=s.details["stop_regions"] | dict(block=future))
    )
    with pytest.raises(ValueError):
        regionalize(s, bars, SPEC, "block")
