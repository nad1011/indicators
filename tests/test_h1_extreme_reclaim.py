from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.h1_extreme_reclaim import ExtremeRule, scan


def sample(short=False):
    bars = candles(
        [(100, 102, 98, 100)] * 22
        + [(98, 102, 94, 100), (100, 106, 98, 104), (104, 108, 103, 106)],
        "M5",
    )
    # H1 known at START+1h; next H1 is still forming at sweep.
    h1 = candles([(100, 120, 95, 100), (100, 121, 90, 100)], "H1", START)
    contexts = [
        dict(
            direction="long",
            observed_at=START + timedelta(hours=i),
            structure_known_at=START - timedelta(hours=1),
            protected_level=90,
        )
        for i in range(4)
    ]
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
        h1 = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in h1
        ]
        contexts = [c | dict(direction="short", protected_level=110) for c in contexts]
    return bars, h1, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("confirmation", ["reclaim", "breakout"])
def test_completed_h1_extreme_sweep_emits_actual_confirmed_m5_setup(short, confirmation):
    bars, h1, contexts = sample(short)
    result = scan(bars, h1, contexts, SPEC, ExtremeRule(1, confirmation))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    ev = s.details["ict_pattern"]
    level = ev["sweep"]["level"]
    assert s.sweep_time == bars[22].close_time
    assert s.inversion_time == bars[22 if confirmation == "reclaim" else 23].close_time
    assert level["price"] == (105 if short else 95)
    assert level["known_at"] == h1[0].close_time <= bars[22].open_time
    assert level["candle_time"] == h1[0].open_time
    assert s.fvg_time is None and s.mss_time is None
    assert s.details["stop_regions"]["sweep"]["low"] == bars[22].low
    assert s.details["atr_inversion"] == 4


def test_forming_or_future_h1_cannot_change_prefix_setups_or_decisions():
    bars, h1, contexts = sample()
    prefix = scan(bars[:23], h1, contexts, SPEC, ExtremeRule())
    h1[1] = replace(h1[1], low=1, high=999)
    altered = scan(bars[:23], h1, contexts, SPEC, ExtremeRule())
    assert prefix == altered
    for n in range(1, len(bars) + 1):
        out = scan(bars[:n], h1, contexts, SPEC, ExtremeRule())
        whole = scan(bars, h1, contexts, SPEC, ExtremeRule())
        assert out["setups"] == [
            s for s in whole["setups"] if s.inversion_time <= bars[n - 1].close_time
        ]
        assert out["decisions"] == [
            d for d in whole["decisions"] if d["known_at"] <= bars[n - 1].close_time
        ]


def test_level_consumed_by_unaligned_first_sweep_cannot_reenter_later():
    bars, h1, contexts = sample()
    contexts = [c | dict(direction="short" if i < 2 else "long") for i, c in enumerate(contexts)]
    bars[23] = replace(bars[23], open=100, high=102, low=96, close=100)
    bars[24] = replace(bars[24], open=98, high=102, low=94.5, close=100)
    h1 = h1[:1]
    out = scan(bars, h1, contexts, SPEC, ExtremeRule())
    assert out["setups"] == []
    assert any(d["reason"] == "missing_aligned_h1" for d in out["decisions"])


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("distance,allowed", [(0.1, True), (0.099999, False)])
def test_sweep_one_tick_exact_edge(short, distance, allowed):
    bars, h1, contexts = sample(short)
    bars[22] = replace(bars[22], **({"high": 105 + distance} if short else {"low": 95 - distance}))
    assert bool(scan(bars[:23], h1, contexts, SPEC, ExtremeRule())["setups"]) == allowed


@pytest.mark.parametrize(
    "change,reason",
    [
        (dict(low=93), "sweep_extreme_breached"),
        (dict(low=94.5, close=94.9), "swept_level_close_broken"),
    ],
)
def test_delayed_signal_cancels_before_breakout(change, reason):
    bars, h1, contexts = sample()
    bars[23] = replace(bars[23], **change)
    out = scan(bars[:24], h1, contexts, SPEC, ExtremeRule(1, "breakout"))
    assert out["setups"] == []
    assert any(d["reason"] == reason for d in out["decisions"])


@pytest.mark.parametrize("age,allowed", [(6, True), (7, False)])
def test_delayed_age_six_inclusive_and_seven_expired(age, allowed):
    bars, h1, contexts = sample()
    wait = candles([(100, 102, 98, 100)] * (age - 1), "M5", bars[23].open_time)
    last = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5 * (age - 1)))
    assert (
        bool(
            scan(bars[:23] + wait + [last], h1, contexts, SPEC, ExtremeRule(1, "breakout"))[
                "setups"
            ]
        )
        == allowed
    )


def test_same_physical_reference_priority_independent_of_h1_lookback():
    bars, h1, contexts = sample()
    # All three prior H1 bars share the actual low source: earliest low95.
    older = candles([(100, 120, 95, 100)] * 2, "H1", START - timedelta(hours=2))
    a = scan(bars, h1, contexts, SPEC, ExtremeRule(1, "reclaim"))["setups"][0]
    h1[0] = replace(h1[0], low=96)
    b = scan(bars, older + h1, contexts, SPEC, ExtremeRule(3, "reclaim"))["setups"][0]
    # Different actual extreme candles are different opportunities despite price equality.
    assert a.details["execution_priority"] != b.details["execution_priority"]


def test_bad_rule_h1_order_or_duplicate_context_rejected():
    bars, h1, contexts = sample()
    with pytest.raises(ValueError):
        ExtremeRule(2)
    with pytest.raises(ValueError):
        ExtremeRule(1, "future")
    with pytest.raises(ValueError):
        scan(bars, h1[::-1], contexts, SPEC, ExtremeRule())
    with pytest.raises(ValueError):
        scan(bars, h1, [contexts[0], *contexts], SPEC, ExtremeRule())


def test_h1_closing_during_sweep_is_not_reference_until_next_m5_open():
    bars, h1, contexts = sample()
    h1[0] = replace(h1[0], low=90)
    h1[1] = replace(h1[1], low=95)
    bars[22] = replace(bars[22], open=100, high=102, low=98, close=100)
    bars[23] = replace(
        bars[23],
        open_time=START + timedelta(hours=1, minutes=55),
        open=98,
        high=102,
        low=94,
        close=100,
    )
    bars[24] = replace(
        bars[24], open_time=START + timedelta(hours=2), open=98, high=102, low=94, close=100
    )
    # No warmup after the gap; retain contiguous pre-sweep candles.
    prior = candles([(100, 102, 98, 100)] * 23, "M5", START)
    whole = prior + [bars[23], bars[24]]
    out = scan(whole, h1, contexts, SPEC, ExtremeRule())
    assert len(out["setups"]) == 1
    assert out["setups"][0].inversion_time == bars[24].close_time
    assert (
        out["setups"][0].details["ict_pattern"]["sweep"]["level"]["candle_time"] == h1[1].open_time
    )


def test_consumed_level_survives_m5_gap_and_warmup():
    bars, h1, contexts = sample()
    h1 = h1[:1]
    # First penetration closes outside rather than reclaiming.
    bars[22] = replace(bars[22], open=98, low=94, close=94.5)
    later = candles(
        [(100, 102, 98, 100)] * 14 + [(98, 102, 94, 100)],
        "M5",
        bars[23].open_time + timedelta(minutes=5),
    )
    out = scan(bars[:23] + later, h1, contexts, SPEC, ExtremeRule())
    assert out["setups"] == []
    consumed = [d for d in out["decisions"] if d["stage"] == "level_consumed"]
    assert len(consumed) == 1


def test_gap_cancels_pending_even_when_later_bar_would_breakout():
    bars, h1, contexts = sample()
    bars[23] = replace(bars[23], open_time=bars[23].open_time + timedelta(minutes=5))
    out = scan(bars[:24], h1, contexts, SPEC, ExtremeRule(1, "breakout"))
    assert out["setups"] == []
    assert any(d["reason"] == "m5_gap" for d in out["decisions"])


@pytest.mark.parametrize("body,allowed", [(2, True), (1.999999, False)])
def test_strong_breakout_body_uses_frozen_sweep_prior_atr(body, allowed):
    bars, h1, contexts = sample()
    bars[23] = replace(bars[23], open=104 - body)
    assert (
        bool(scan(bars[:24], h1, contexts, SPEC, ExtremeRule(1, "breakout"))["setups"]) == allowed
    )


@pytest.mark.parametrize("close,allowed", [(102.1, True), (102.099999, False)])
def test_delayed_breakout_exact_one_tick(close, allowed):
    bars, h1, contexts = sample()
    bars[23] = replace(bars[23], open=99, close=close)
    assert (
        bool(scan(bars[:24], h1, contexts, SPEC, ExtremeRule(1, "breakout"))["setups"]) == allowed
    )


def test_qualifying_breakout_consumes_pending_even_if_h1_rejects():
    bars, h1, contexts = sample()
    contexts = [c | dict(direction="short") for c in contexts]
    contexts.append(
        dict(
            direction="long",
            observed_at=bars[23].close_time + timedelta(seconds=1),
            structure_known_at=START,
            protected_level=90,
        )
    )
    contexts.sort(key=lambda c: c["observed_at"])
    out = scan(bars, h1, contexts, SPEC, ExtremeRule(1, "breakout"))
    assert out["setups"] == []
    assert any(
        d["reason"] == "missing_aligned_h1" and d["known_at"] == bars[23].close_time
        for d in out["decisions"]
    )


def test_shared_extreme_has_identical_priority_across_lookbacks():
    bars, h1, contexts = sample()
    older = candles([(100, 119, 96, 100)] * 5, "H1", START - timedelta(hours=5))
    sources = [
        scan(bars, older + h1, contexts, SPEC, ExtremeRule(span))["setups"][0] for span in (1, 3, 6)
    ]
    assert len({s.setup_id for s in sources}) == 1
    assert len({s.details["execution_priority"] for s in sources}) == 1


@pytest.mark.parametrize("close,allowed", [(98, True), (97.999999, False)])
def test_supporting_half_sweep_close_exact_edge(close, allowed):
    bars, h1, contexts = sample()
    bars[22] = replace(bars[22], open=95, close=close)
    assert bool(scan(bars[:23], h1, contexts, SPEC, ExtremeRule())["setups"]) == allowed


def test_new_h1_level_sweep_replaces_old_pending_before_old_breakout():
    bars, h1, contexts = sample()
    bars[23] = replace(bars[23], open=100, high=102, low=98, close=100)
    h1[1] = replace(h1[1], low=97)
    bars[24] = replace(bars[24], open=96, high=105, low=96, close=103)
    bars.append(
        replace(bars[24], open_time=bars[24].close_time, open=103, high=110, low=98, close=108)
    )
    out = scan(bars, h1, contexts, SPEC, ExtremeRule(1, "breakout"))
    assert len(out["setups"]) == 1 and out["setups"][0].sweep_time == bars[24].close_time
    assert any(d["reason"] == "new_sweep_supersedes" for d in out["decisions"])


def test_ambiguous_and_opposing_sweeps_cancel_pending():
    for ambiguous in (False, True):
        bars, h1, contexts = sample()
        h1[1] = replace(h1[1], low=97, high=105)
        bars[23] = replace(bars[23], open=100, high=102, low=98, close=100)
        bars[24] = replace(bars[24], open=102, high=106, low=96 if ambiguous else 98, close=100)
        out = scan(bars, h1, contexts, SPEC, ExtremeRule(1, "breakout"))
        assert out["setups"] == []
        assert any(
            d["reason"] == ("ambiguous_two_sided_sweep" if ambiguous else "opposing_sweep")
            for d in out["decisions"]
        )
