from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_sweep_reversal import sample

from indicators.domain import canonical_json


def fixture(short=False):
    bars = sample()[:-1]
    bars[-1] = replace(bars[-1], open=98.8, high=100.5, low=96, close=100)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


def context(bars, short=False, **fields):
    return [
        dict(
            observed_at=bars[-1].close_time.replace(minute=0, second=0, microsecond=0),
            structure_known_at=bars[-1].close_time.replace(minute=0, second=0, microsecond=0),
            observed_hours=100,
            direction="short" if short else "long",
            slope_direction="short" if short else "long",
            **fields,
        )
    ]


@pytest.mark.parametrize("short", [False, True])
def test_immediate_known_pivot_rejection_needs_no_prior_extreme_break_and_protects_sl(short):
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture(short)
    out = scan(bars, [], SPEC, WickRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.direction == ("short" if short else "long")
    assert s.details["sweep"]["pivot"]["known_at"] == bars[-2].close_time
    assert s.details["m5_structure"]["broken"]["formed_at"] == bars[14].close_time
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[-1].close_time
    r = s.details["stop_regions"]["regional"]
    assert r == s.details["campaign_region"]
    assert (r["low"], r["high"]) == ((99, 104) if short else (96, 101))
    sign = -1 if short else 1
    assert sign * (s.stop_loss - (r["high"] if short else r["low"])) < 0
    assert s.actual_rr == 2.25 and s.details["region_buffer_atr"] == 0.25
    assert not scan(bars[:-1], [], SPEC, WickRule())["setups"]


@pytest.mark.parametrize("bad", ["wick", "quarter", "body", "reclaim", "two_sides"])
def test_failed_first_penetration_consumes_physical_pivot_without_later_retry(bad):
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    if bad == "wick":
        bars[-1] = replace(bars[-1], open=97.2)
    elif bad == "quarter":
        bars[-1] = replace(bars[-1], high=105)
    elif bad == "body":
        bars[-1] = replace(bars[-1], open=100)
    elif bad == "reclaim":
        bars[-1] = replace(bars[-1], open=96.5, close=96.9)
    else:
        bars[14] = replace(bars[14], high=103)
        bars[-1] = replace(bars[-1], high=104)
    later = candles([(98.8, 100.5, 96, 100)], "M5", start=bars[-1].close_time)
    out = scan(bars + later, [], SPEC, WickRule())
    assert not out["setups"]


def test_exact_wick_two_body_equality_and_favorable_quarter_equality_accepted():
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    # Body1.3, wick2.6; close99.9 at exactly75% of96..101.2.
    bars[-1] = replace(bars[-1], open=98.6, high=101.2, close=99.9)
    assert scan(bars, [], SPEC, WickRule())["setups"]
    bars[-1] = replace(bars[-1], open=98.59)
    assert not scan(bars, [], SPEC, WickRule())["setups"]


def test_exact_tick_penetration_accepts_decimal_boundary_but_subtick_does_not_consume():
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    bars[-1] = replace(bars[-1], open=98.0, high=98.3, low=96.9, close=98.2)
    assert scan(bars, [], SPEC, WickRule())["setups"]
    bars[-1] = replace(bars[-1], low=96.91)
    assert not scan(bars, [], SPEC, WickRule())["setups"]
    later = candles([(98.0, 98.3, 96.9, 98.2)], "M5", start=bars[-1].close_time)
    assert (
        scan(bars + later, [], SPEC, WickRule())["setups"][0].inversion_time == later[0].close_time
    )


def test_gap_discards_old_pivot_and_h1_gap_context_cannot_license():
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    gap = bars[:-1] + [replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))]
    assert not scan(gap, [], SPEC, WickRule())["setups"]
    # After fourteen fresh M5 bars and a new confirmed pivot, the actual current
    # H1 observation is later than this earlier gap, so the source can recover.
    bars = [replace(b, open_time=b.open_time - timedelta(minutes=1)) for b in bars[:1]] + bars[1:]
    assert scan(bars, [], SPEC, WickRule())["setups"]
    assert context(bars)[0]["observed_at"] > bars[1].open_time
    assert scan(bars, context(bars), SPEC, WickRule(context="slope"))["setups"]


def test_expired_pivot_and_unwarmed_atr_never_emit():
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    assert not scan(bars[10:], [], SPEC, WickRule())["setups"]
    old = bars[:-1]
    flat = candles([(100, 101, 99, 100)] * 73, "M5", start=old[-1].close_time)
    later = candles([(98.8, 100.5, 96, 100)], "M5", start=flat[-1].close_time)
    assert not scan(old + flat + later, [], SPEC, WickRule())["setups"]


@pytest.mark.parametrize("kind", ["slope", "fvg"])
def test_future_stale_opposite_or_underwarm_context_consumes_rejection(kind):
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    rule = WickRule(context=kind)
    assert scan(bars, context(bars), SPEC, rule)["setups"]
    ctx = context(bars)
    for fields in (
        dict(observed_at=bars[-1].close_time + timedelta(hours=1)),
        dict(observed_at=ctx[0]["observed_at"] - timedelta(hours=1)),
        dict(direction="short", slope_direction="short"),
        dict(observed_hours=99)
        if kind == "slope"
        else dict(structure_known_at=bars[-1].close_time - timedelta(hours=25)),
    ):
        assert not scan(bars, [ctx[0] | fields], SPEC, rule)["setups"]


def test_cash_source_filter_and_future_prefix_exact():
    from indicators.pivot_wick_rejection import WickRule, scan

    bars = fixture()
    assert not scan(bars, [], SPEC, WickRule(cash_only=True))["setups"]
    future = candles([(100, 150, 50, 120)], "M5", start=bars[-1].close_time)
    rule = WickRule(context="slope")
    future_context = context(bars) + [
        context(bars)[0] | dict(observed_at=future[-1].close_time, slope_direction="short")
    ]
    prefix = scan(bars, future_context, SPEC, rule)
    full = scan(bars + future, future_context, SPEC, rule)
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert prefix["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


def test_rule_rejects_unsupported_target_context_and_untyped_cash():
    from indicators.pivot_wick_rejection import WickRule

    assert WickRule().target_r == 2.25
    with pytest.raises(ValueError):
        WickRule(context="fit")
    with pytest.raises(ValueError):
        WickRule(cash_only=1)
