from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.breakout_retest import RetestRule, entry_reason, scan
from indicators.domain import canonical_json


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [(100, 105, 99.5, 104), (104, 104.5, 102, 103.5), (101.2, 103, 100.5, 102.5)]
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
@pytest.mark.parametrize("lookback", [6, 12])
@pytest.mark.parametrize("confirmation", ["retest", "held_retest"])
def test_breakout_then_retest_uses_known_level_and_whole_observed_region(
    short, lookback, confirmation
):
    bars, contexts = sample(short)
    result = scan(bars, contexts, SPEC, RetestRule(lookback, confirmation))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.inversion_time == bars[16].close_time
    assert setup.mss_time == bars[14].close_time and setup.fvg_time is None
    assert setup.direction == ("short" if short else "long")
    evidence = setup.details["breakout_retest"]
    assert evidence["level"]["price"] == (99 if short else 101)
    assert evidence["level"]["known_at"] <= bars[14].open_time
    assert evidence["level"]["source_close"] == bars[13].close_time
    region = setup.details["stop_regions"]["origin"]
    assert region["low"] == min(b.low for b in bars[14:17])
    assert region["high"] == max(b.high for b in bars[14:17])
    assert region["known_at"] == setup.inversion_time
    if confirmation == "held_retest":
        assert evidence["hold_known_at"] == bars[15].close_time <= bars[16].open_time
    assert canonical_json(result)


def test_held_confirmation_needs_a_separate_earlier_hold_not_current_retest_close():
    bars, contexts = sample()
    bars[15] = replace(bars[15], open=100.9, high=103, low=100.5, close=102)
    assert len(scan(bars[:16], contexts, SPEC, RetestRule(6, "retest"))["setups"]) == 1
    assert scan(bars[:16], contexts, SPEC, RetestRule(6, "held_retest"))["setups"] == []
    setups = scan(bars, contexts, SPEC, RetestRule(6, "held_retest"))["setups"]
    assert len(setups) == 1 and setups[0].inversion_time == bars[16].close_time


def test_adverse_close_cancels_even_if_a_later_bar_recovers_and_gap_cancels():
    bars, contexts = sample()
    bars[15] = replace(bars[15], open=103, high=104, low=100, close=100.5)
    assert scan(bars, contexts, SPEC, RetestRule())["setups"] == []
    bars, contexts = sample()
    bars[15:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[15:]]
    assert scan(bars, contexts, SPEC, RetestRule())["setups"] == []


def test_complete_prefix_and_future_extremes_do_not_rewrite_breakout_or_retest():
    bars, contexts = sample()
    expected = scan(bars, contexts, SPEC, RetestRule())
    future = candles([(102.5, 999, 1, 50)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, contexts, SPEC, RetestRule())
    assert full["setups"] == expected["setups"]
    assert [d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time] == expected[
        "decisions"
    ]


def test_pending_region_extension_does_not_rewrite_prior_formation_decision():
    bars, contexts = sample()
    prefix = scan(bars[:15], contexts, SPEC, RetestRule())
    full = scan(bars, contexts, SPEC, RetestRule())
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= bars[14].close_time]
    )


def test_a_wick_break_without_completed_close_or_wrong_h1_does_not_form_entry():
    bars, contexts = sample()
    bars[14] = replace(bars[14], close=100.5)
    assert scan(bars[:15], contexts, SPEC, RetestRule())["setups"] == []
    assert not any(
        d["reason"] == "completed_breakout"
        for d in scan(bars[:15], contexts, SPEC, RetestRule())["decisions"]
    )
    bars, contexts = sample()
    assert (
        scan(bars, [c | dict(direction="short") for c in contexts], SPEC, RetestRule())["setups"]
        == []
    )


def test_retest_expiry_is_inclusive_at_twelve_and_no_entry_at_thirteen():
    bars, contexts = sample()
    dry = candles([(104, 104.5, 102, 103.5)] * 11, "M5", start=bars[14].close_time)
    final = candles([(101.2, 103, 100.5, 102.5)], "M5", start=dry[-1].close_time)
    accepted = scan(bars[:15] + dry + final, contexts, SPEC, RetestRule())
    assert len(accepted["setups"]) == 1
    late = candles([(104, 104.5, 102, 103.5)], "M5", start=dry[-1].close_time)
    final = [replace(final[0], open_time=late[0].close_time)]
    rejected = scan(bars[:15] + dry + late + final, contexts, SPEC, RetestRule())
    assert rejected["setups"] == []
    assert any(d["reason"] == "retest_expired" for d in rejected["decisions"])


def test_weak_first_cross_is_consumed_and_cannot_create_a_pending_zone():
    bars, contexts = sample()
    bars[14] = replace(bars[14], open=103.9, close=104)
    result = scan(bars[:15], contexts, SPEC, RetestRule())
    assert any(d["reason"] == "first_range_close_cross" for d in result["decisions"])
    assert any(d["reason"] == "weak_breakout_body" for d in result["decisions"])
    assert not any(d["reason"] == "completed_breakout" for d in result["decisions"])


@pytest.mark.parametrize("short", [False, True])
def test_zero_atr_gap_doji_is_consumed_but_is_not_directional_displacement(short):
    price = 98 if short else 102
    bars = candles([(100, 100, 100, 100)] * 14 + [(price, price, price, price)], "M5")
    _, contexts = sample(short)
    result = scan(bars, contexts, SPEC, RetestRule())
    assert any(d["reason"] == "first_range_close_cross" for d in result["decisions"])
    assert any(d["reason"] == "weak_breakout_body" for d in result["decisions"])
    assert not any(d["reason"] == "completed_breakout" for d in result["decisions"])


def test_gap_reopen_cancellation_is_known_only_when_the_new_bar_completes():
    bars, contexts = sample()
    bars[15:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[15:]]
    boundary = bars[15].open_time
    prefix = scan([b for b in bars if b.close_time <= boundary], contexts, SPEC, RetestRule())
    full = scan(bars, contexts, SPEC, RetestRule())
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in full["decisions"] if d["known_at"] <= boundary]
    )
    cancellation = next(d for d in full["decisions"] if d["reason"] == "m5_gap")
    assert cancellation["known_at"] == bars[15].close_time


def test_entry_explanation_describes_observed_level_and_hold_without_inventing_fvg():
    bars, contexts = sample()
    setup = scan(bars, contexts, SPEC, RetestRule(6, "held_retest"))["setups"][0]
    text = entry_reason(setup, 102.75)
    assert "102.75" in text and "101" in text and "open M5" in text
    assert "nến giữ mức đã đóng" in text
    assert "FVG" not in text and "order block" not in text


@pytest.mark.parametrize(
    "change", [dict(lookback=True), dict(lookback=5), dict(confirmation="future")]
)
def test_undeclared_rule_and_noncausal_input_order_are_rejected(change):
    with pytest.raises(ValueError, match="declared"):
        RetestRule(**change)
    bars, contexts = sample()
    with pytest.raises(ValueError, match="ordered"):
        scan(bars[::-1], contexts, SPEC, RetestRule())
    with pytest.raises(ValueError, match="unique"):
        scan(bars, contexts + [contexts[0]], SPEC, RetestRule())
