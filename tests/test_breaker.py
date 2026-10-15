from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.breaker import BreakerRule, entry_reason, regionalize, scan


def sample(short=False, entry="near"):
    rows = [(100, 101, 99, 100)] * 18
    rows[17] = (100, 102, 99, 101)
    rows += [
        (101, 101.5, 95, 96),
        (96, 103.5, 95.5, 103),
        (102.2, 103.2, 101.8, 102.5),
        (102.5, 104, 102.2, 103.5),
    ]
    if entry == "midpoint":
        rows[20] = (100.4, 101.2, 100.3, 101)
        rows[21] = (101, 103, 100.8, 102.5)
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
        for i in range(10)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("entry", ["near", "midpoint"])
def test_actual_opposing_seed_failure_later_retest_and_regional_stop(short, entry):
    bars, contexts = sample(short, entry)
    result = scan(bars, contexts, SPEC, BreakerRule(entry))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    ev = s.details["breaker"]
    assert s.inversion_time == bars[20].close_time
    assert ev["seed"]["formation_known_at"] == bars[18].close_time
    assert ev["seed"]["direction"] == ("long" if short else "short")
    assert ev["failure_known_at"] == bars[19].close_time
    assert ev["block"]["candle_time"] == bars[17].close_time
    assert ev["touch_known_at"] == bars[20].close_time
    assert s.fvg_time is None and s.mss_time is None
    assert s.details["h1_structure"]["direction"] == s.direction
    assert ev["origin"]["low"] == min(b.low for b in bars[17:20])
    assert ev["origin"]["high"] == max(b.high for b in bars[17:20])
    for mode in ("block", "origin"):
        child = regionalize(s, bars, SPEC, mode)
        region = s.details["stop_regions"][mode]
        assert child.stop_loss > region["high"] if short else child.stop_loss < region["low"]
        assert child.details["regional_evidence"]["lookback"] is None
        assert child.details["atr_inversion"] == ev["failure_atr"]
    text = entry_reason(s, 102.25)
    assert "breaker" in text.lower() and "102.25" in text and "open M5" in text
    assert "IFVG" not in text and "Sweep" in text


def test_no_same_bar_failure_entry_and_future_cannot_change_prefix():
    bars, contexts = sample()
    assert scan(bars[:20], contexts, SPEC, BreakerRule())["setups"] == []
    before = scan(bars[:21], contexts, SPEC, BreakerRule())
    bars[-1] = replace(bars[-1], high=180, low=20, close=50)
    assert scan(bars, contexts, SPEC, BreakerRule())["setups"] == before["setups"]


@pytest.mark.parametrize("delay,allowed", [(24, True), (25, False)])
def test_candidate_failure_24_inclusive_25_expired(delay, allowed):
    bars, contexts = sample()
    rows = [(96, 96.8, 95.5, 96)] * (delay - 1) + [
        (96, 103.5, 95.5, 103),
        (102.2, 103.2, 101.8, 102.5),
    ]
    bars = bars[:19] + candles(rows, "M5", bars[18].close_time)
    assert bool(scan(bars, contexts, SPEC, BreakerRule())["setups"]) is allowed


@pytest.mark.parametrize("delay,allowed", [(12, True), (13, False)])
def test_retest_12_inclusive_13_expired(delay, allowed):
    bars, contexts = sample()
    rows = [(103, 103.4, 102.2, 103)] * (delay - 1) + [(102.2, 103.2, 101.8, 102.5)]
    bars = bars[:20] + candles(rows, "M5", bars[19].close_time)
    assert bool(scan(bars, contexts, SPEC, BreakerRule())["setups"]) is allowed


@pytest.mark.parametrize("bad", ["weak", "subtick", "h1"])
def test_first_failure_consumes_seed_even_when_rejected(bad):
    bars, contexts = sample()
    if bad == "weak":
        bars[19] = replace(bars[19], open=102.9)
    elif bad == "subtick":
        bars[19] = replace(bars[19], close=102.05)
    else:
        contexts = [c | dict(direction="short") for c in contexts]
    bars[20] = replace(bars[20], open=96, high=104, low=95.5, close=103.5)
    contexts.append(
        dict(
            direction="long",
            observed_at=bars[20].close_time,
            structure_known_at=bars[20].close_time,
            protected_level=90,
        )
    )
    contexts.sort(key=lambda c: c["observed_at"])
    bars[21] = replace(bars[21], open=102.2, low=101.8, close=102.5)
    result = scan(bars, contexts, SPEC, BreakerRule())
    assert not result["setups"]
    assert any(d["stage"] == "failure" and not d["allowed"] for d in result["decisions"])


def test_wick_only_does_not_consume_and_doji_is_not_seed():
    bars, contexts = sample()
    wick = replace(bars[19], open=96, high=103.5, low=95.5, close=96)
    tail = candles([(96, 104, 95.5, 103.5), (102.2, 103.2, 101.8, 102.5)], "M5", wick.close_time)
    assert scan(bars[:19] + [wick] + tail, contexts, SPEC, BreakerRule())["setups"]
    bars[17] = replace(bars[17], close=100)
    assert not scan(bars, contexts, SPEC, BreakerRule())["setups"]


@pytest.mark.parametrize("when", [19, 20])
def test_gap_cancels_candidates_and_pending(when):
    bars, contexts = sample()
    bars[when:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[when:]]
    assert not scan(bars, contexts, SPEC, BreakerRule())["setups"]


@pytest.mark.parametrize("bad", ["opposed", "stale", "missing_hour"])
def test_h1_required_at_failure_and_retest(bad):
    bars, contexts = sample()
    if bad == "opposed":
        contexts = [c | dict(direction="short") for c in contexts]
    elif bad == "stale":
        contexts = [c | dict(structure_known_at=START - timedelta(hours=25)) for c in contexts]
    else:
        contexts = contexts[:1]
    assert not scan(bars, contexts, SPEC, BreakerRule())["setups"]


def test_retest_strictly_better_directional_and_full_block_invalidation():
    bars, contexts = sample()
    for changes in (
        dict(open=103, close=103),
        dict(open=102.7, close=102.5),
        dict(open=102.2, low=98, close=98.5),
    ):
        changed = bars[:20] + [replace(bars[20], **changes, high=104)]
        assert not scan(changed, contexts, SPEC, BreakerRule())["setups"]
    changed = bars[:20] + [replace(bars[20], low=98)]
    assert len(scan(changed, contexts, SPEC, BreakerRule())["setups"]) == 1


def test_prefix_all_decisions_and_setups():
    bars, contexts = sample()
    rule = BreakerRule()
    full = scan(bars, contexts, SPEC, rule)
    for n in range(1, len(bars) + 1):
        p = scan(bars[:n], contexts, SPEC, rule)
        assert p["setups"] == [
            s for s in full["setups"] if s.inversion_time <= bars[n - 1].close_time
        ]
        assert p["decisions"] == [
            d for d in full["decisions"] if d["known_at"] <= bars[n - 1].close_time
        ]


@pytest.mark.parametrize("entry", ["near", "midpoint"])
def test_invalid_rule(entry):
    assert BreakerRule(entry).entry == entry
    with pytest.raises(ValueError):
        BreakerRule("direct")


@pytest.mark.parametrize("closing,allowed", [(102.1, True), (102.099999, False)])
def test_failure_exact_tick_threshold(closing, allowed):
    bars, contexts = sample()
    bars[19] = replace(bars[19], close=closing)
    result = scan(bars[:20], contexts, SPEC, BreakerRule())
    assert any(d["reason"] == "breaker_frozen" for d in result["decisions"]) is allowed


@pytest.mark.parametrize("closing,allowed", [(102.1, True), (102.099999, False)])
def test_retest_exact_tick_threshold(closing, allowed):
    bars, contexts = sample()
    bars[20] = replace(bars[20], open=102, close=closing)
    assert bool(scan(bars[:21], contexts, SPEC, BreakerRule())["setups"]) is allowed


def test_remembered_touch_and_first_confirmation_consumes_zone():
    bars, contexts = sample()
    touch = replace(bars[20], open=102.7, close=102.5)
    tail = candles(
        [(102.5, 103.2, 102.4, 102.8), (102.2, 103, 101.9, 102.6)],
        "M5",
        touch.close_time,
    )
    result = scan(bars[:20] + [touch] + tail, contexts, SPEC, BreakerRule())
    assert len(result["setups"]) == 1
    ev = result["setups"][0].details["breaker"]
    assert ev["touch_known_at"] == touch.close_time
    assert result["setups"][0].inversion_time == tail[0].close_time


def test_sweep_evidence_and_two_sided_ambiguity():
    bars, contexts = sample()
    bars[20] = replace(bars[20], low=94.8)
    s = scan(bars[:21], contexts, SPEC, BreakerRule())["setups"][0]
    sweep = s.details["breaker"]["sweep"]
    assert sweep["known_at"] == bars[20].close_time
    assert sweep["level"]["price"] == 95
    assert sweep["level"]["known_at"] == bars[20].open_time
    bars[20] = replace(bars[20], high=103.7)
    result = scan(bars[:21], contexts, SPEC, BreakerRule())
    assert result["setups"][0].details["breaker"]["sweep"] is None
    assert any(d["reason"] == "ambiguous_two_sided_sweep" for d in result["decisions"])
