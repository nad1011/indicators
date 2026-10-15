from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.domain import canonical_json
from indicators.fvg_sweep_optional import FvgRule, entry_reason, scan


def sample(short=False, swept=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [(100, 101, 99, 100), (100, 106, 100, 105), (105, 107, 103, 106)]
    rows += [(102.5, 105, 98.8 if swept else 102, 104)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    contexts = [
        dict(
            direction="short" if short else "long",
            protected_level=110 if short else 90,
            structure_known_at=START - timedelta(hours=1),
            observed_at=START + timedelta(hours=i),
        )
        for i in range(4)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("depth", ["near", "midpoint"])
def test_advisory_can_retest_without_sweep_and_retains_all_formation_to_entry_wicks(short, depth):
    bars, contexts = sample(short)
    result = scan(bars, contexts, SPEC, FvgRule(depth, "advisory"))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.inversion_time == bars[17].close_time and s.fvg_time == bars[16].close_time
    assert s.sweep_time is None and s.mss_time is None
    assert s.details["fvg_continuation"]["sweep"] is None
    region = s.details["stop_regions"]["origin"]
    assert region["low"] == min(b.low for b in bars[14:18])
    assert region["high"] == max(b.high for b in bars[14:18])
    assert region["first_open"] == bars[14].open_time
    assert region["known_at"] == s.inversion_time
    assert scan(bars, contexts, SPEC, FvgRule(depth, "required"))["setups"] == []


@pytest.mark.parametrize("short", [False, True])
def test_required_sweep_uses_known_six_bar_level_and_current_reclaim(short):
    bars, contexts = sample(short, swept=True)
    result = scan(bars, contexts, SPEC, FvgRule("near", "required"))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    ev = s.details["fvg_continuation"]["sweep"]
    assert s.sweep_time == bars[17].close_time
    assert ev["level"]["price"] == (101 if short else 99)
    assert ev["level"]["known_at"] <= bars[17].open_time
    assert ev["level"]["source_close"] == bars[14].close_time


def test_midpoint_can_confirm_below_near_edge():
    bars, contexts = sample()
    bars[17] = replace(bars[17], open=102, low=101.5, high=103, close=102.5)
    assert scan(bars, contexts, SPEC, FvgRule("near"))["setups"] == []
    assert len(scan(bars, contexts, SPEC, FvgRule("midpoint"))["setups"]) == 1


def test_cannot_enter_on_formation_bar_or_use_wick_only_confirmation():
    bars, contexts = sample()
    assert scan(bars[:17], contexts, SPEC, FvgRule())["setups"] == []
    bars[17] = replace(bars[17], open=104, close=104)
    assert scan(bars, contexts, SPEC, FvgRule())["setups"] == []


@pytest.mark.parametrize("case", ["gap", "far_close", "wrong_h1", "stale_h1", "two_sided"])
def test_invalidated_fvg_cannot_recover_into_entry(case):
    bars, contexts = sample()
    if case == "gap":
        bars[17] = replace(bars[17], open_time=bars[17].open_time + timedelta(minutes=5))
    elif case == "far_close":
        bars[17] = replace(bars[17], low=100, close=100.9)
    elif case == "wrong_h1":
        contexts = [c | dict(direction="short") for c in contexts]
    elif case == "stale_h1":
        contexts = [c | dict(structure_known_at=START - timedelta(hours=25)) for c in contexts]
    else:
        bars[17] = replace(bars[17], low=98, high=108)
    assert scan(bars, contexts, SPEC, FvgRule())["setups"] == []


@pytest.mark.parametrize("delay,allowed", [(11, True), (12, False)])
def test_retest_twelve_is_inclusive_and_thirteen_expires(delay, allowed):
    bars, contexts = sample()
    dry = candles([(106, 107, 104, 106)] * delay, "M5", start=bars[16].close_time)
    final = replace(bars[17], open_time=dry[-1].close_time)
    result = scan(bars[:17] + dry + [final], contexts, SPEC, FvgRule())
    assert bool(result["setups"]) is allowed


def test_prefix_decisions_are_immutable_when_pending_region_extends_and_gap_reopens():
    bars, contexts = sample()
    prefix = scan(bars[:17], contexts, SPEC, FvgRule())
    full = scan(bars, contexts, SPEC, FvgRule())
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[16].close_time]
    )
    bars[17] = replace(bars[17], open_time=bars[17].open_time + timedelta(minutes=5))
    full = scan(bars, contexts, SPEC, FvgRule())
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[17].open_time]
    )


def test_doji_zero_atr_middle_cannot_create_directional_fvg():
    rows = [(100, 100, 100, 100)] * 15 + [(102, 102, 102, 102), (103, 103, 103, 103)]
    bars = candles(rows, "M5")
    _, contexts = sample()
    result = scan(bars, contexts, SPEC, FvgRule())
    assert not any(d["reason"] == "ordinary_fvg_formed" for d in result["decisions"])


def test_reason_explicitly_discloses_missing_sweep_and_no_invented_mss():
    bars, contexts = sample()
    s = scan(bars, contexts, SPEC, FvgRule())["setups"][0]
    text = entry_reason(s, 104.25)
    assert "104.25" in text and "Không ghi nhận sweep" in text
    assert "MSS" not in text and "IFVG" not in text


@pytest.mark.parametrize("change", [dict(entry_depth="future"), dict(sweep_policy="other")])
def test_invalid_rules_reject(change):
    with pytest.raises(ValueError, match="declared"):
        FvgRule(**change)
