from dataclasses import replace
from datetime import timedelta

import pytest
from test_breaker import sample
from test_h1_m5_account import SPEC, START, candles

from indicators.breaker import BreakerRule
from indicators.breaker import scan as archived_scan
from indicators.breaker_confirmation import ConfirmationRule, entry_reason, regionalize, scan


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("timing", ["failure_and_entry", "entry_only"])
@pytest.mark.parametrize("body", [0, 0.5])
def test_all_profiles_causal_signal_money_regions(short, timing, body):
    bars, contexts = sample(short)
    rule = ConfirmationRule(timing, body)
    result = scan(bars, contexts, SPEC, rule)
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.inversion_time == bars[20].close_time
    assert s.details["breaker"]["rule"] == rule
    assert s.fvg_time is None and s.mss_time is None
    child = regionalize(s, bars, SPEC, "origin")
    assert child.details["regional_evidence"]["mode"] == "origin"
    assert child.details["atr_inversion"] == s.details["breaker"]["failure_atr"]
    text = entry_reason(s, 101.25)
    assert "Breaker" in text and timing in text and "101.25" in text


@pytest.mark.parametrize("short", [False, True])
def test_h1_changes_after_failure_allow_entry_only(short):
    bars, contexts = sample(short)
    direction = "short" if short else "long"
    contexts = [c | dict(direction="long" if short else "short") for c in contexts]
    contexts.append(
        dict(
            direction=direction,
            observed_at=bars[20].close_time,
            structure_known_at=bars[20].close_time,
            protected_level=110 if short else 90,
        )
    )
    contexts.sort(key=lambda c: c["observed_at"])
    assert not scan(bars, contexts, SPEC, ConfirmationRule())["setups"]
    out = scan(bars, contexts, SPEC, ConfirmationRule("entry_only"))
    assert len(out["setups"]) == 1
    assert out["setups"][0].details["h1_structure"]["observed_at"] == bars[20].close_time


def test_pending_can_wait_for_h1_but_never_emit_opposed():
    bars, contexts = sample()
    contexts = [c | dict(direction="short") for c in contexts]
    contexts.append(
        dict(
            direction="long",
            observed_at=bars[21].close_time,
            structure_known_at=bars[21].close_time,
            protected_level=90,
        )
    )
    contexts.sort(key=lambda c: c["observed_at"])
    bars[21] = replace(bars[21], open=102.2, low=101.9, close=102.6)
    rule = ConfirmationRule("entry_only")
    assert not scan(bars[:21], contexts, SPEC, rule)["setups"]
    full = scan(bars, contexts, SPEC, rule)
    assert len(full["setups"]) == 1 and full["setups"][0].inversion_time == bars[21].close_time
    assert any(d["reason"] == "waiting_aligned_h1" for d in full["decisions"])


@pytest.mark.parametrize("delay,allowed", [(12, True), (13, False)])
def test_h1_wait_does_not_extend_expiry(delay, allowed):
    bars, contexts = sample()
    rows = [(102.2, 103.2, 101.8, 102.5)] * delay
    bars = bars[:20] + candles(rows, "M5", bars[19].close_time)
    contexts = [c | dict(direction="short") for c in contexts]
    contexts.append(
        dict(
            direction="long",
            observed_at=bars[-1].close_time,
            structure_known_at=bars[-1].close_time,
            protected_level=90,
        )
    )
    contexts.sort(key=lambda c: c["observed_at"])
    assert bool(scan(bars, contexts, SPEC, ConfirmationRule("entry_only"))["setups"]) is allowed


def test_weak_failure_body_comparison_and_first_consumption():
    bars, contexts = sample()
    bars[19] = replace(bars[19], open=102.9)
    assert not scan(bars, contexts, SPEC, ConfirmationRule())["setups"]
    assert (
        len(scan(bars, contexts, SPEC, ConfirmationRule(minimum_failure_body_atr=0))["setups"]) == 1
    )
    bars[19] = replace(bars[19], open=103.1)
    assert not scan(bars, contexts, SPEC, ConfirmationRule(minimum_failure_body_atr=0))["setups"]
    bars[19] = replace(bars[19], open=103)
    assert (
        len(scan(bars, contexts, SPEC, ConfirmationRule(minimum_failure_body_atr=0))["setups"]) == 1
    )


@pytest.mark.parametrize("timing", ["failure_and_entry", "entry_only"])
def test_prefix_and_same_bar_cannot_emit(timing):
    bars, contexts = sample()
    rule = ConfirmationRule(timing)
    full = scan(bars, contexts, SPEC, rule)
    assert not scan(bars[:20], contexts, SPEC, rule)["setups"]
    for n in range(1, len(bars) + 1):
        p = scan(bars[:n], contexts, SPEC, rule)
        assert p["setups"] == [
            s for s in full["setups"] if s.inversion_time <= bars[n - 1].close_time
        ]
        assert p["decisions"] == [
            d for d in full["decisions"] if d["known_at"] <= bars[n - 1].close_time
        ]


@pytest.mark.parametrize("bad", ["stale", "missing_hour", "opposed"])
def test_entry_h1_always_required(bad):
    bars, contexts = sample()
    if bad == "stale":
        contexts = [c | dict(structure_known_at=START - timedelta(hours=25)) for c in contexts]
    elif bad == "missing_hour":
        contexts = contexts[:1]
    else:
        contexts = [c | dict(direction="short") for c in contexts]
    assert not scan(bars, contexts, SPEC, ConfirmationRule("entry_only", 0))["setups"]


def test_gap_and_close_invalidation_during_h1_wait():
    bars, contexts = sample()
    contexts = [c | dict(direction="short") for c in contexts]
    rule = ConfirmationRule("entry_only")
    bars[20] = replace(bars[20], low=98, close=98.5)
    result = scan(bars, contexts, SPEC, rule)
    assert not result["setups"] and any(
        d["reason"] == "breaker_close_invalidated" for d in result["decisions"]
    )
    bars, contexts = sample()
    bars[20:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[20:]]
    assert not scan(bars, contexts, SPEC, rule)["setups"]


def test_original_profile_signal_geometry_unchanged_with_new_ids():
    bars, contexts = sample()
    old = archived_scan(bars, contexts, SPEC, BreakerRule())["setups"][0]
    new = scan(bars, contexts, SPEC, ConfirmationRule())["setups"][0]
    assert old.setup_id != new.setup_id
    for key in ("entry", "stop_loss", "take_profit", "inversion_time", "direction"):
        assert getattr(old, key) == getattr(new, key)
    assert (
        old.details["stop_regions"]["origin"]["low"] == new.details["stop_regions"]["origin"]["low"]
    )
