from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles

from indicators.domain import canonical_json


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows[10] = (100, 103, 99, 100)
    rows += [
        (100, 101, 97, 100),
        (100, 101, 99, 100),
        (100, 101, 99, 100),
        (98, 100.5, 96, 100),
        (100, 104, 99, 103.5),
        (103.4, 104.2, 102.8, 104),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


def context(bars, direction="long", **fields):
    return [
        dict(
            observed_at=bars[17].close_time.replace(minute=0, second=0, microsecond=0),
            observed_hours=100,
            slope_direction=direction,
            **fields,
        )
    ]


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("entry", ["break", "retest"])
def test_sweep_then_preknown_opposing_pivot_break_and_optional_first_retest(short, entry):
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample(short)
    result = scan(bars, [], SPEC, RetestRule(entry=entry))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    index = 18 if entry == "break" else 19
    assert s.inversion_time == bars[index].close_time
    assert s.direction == ("short" if short else "long")
    e = s.details["m5_structure"]
    assert e["broken"]["pivot_time"] == bars[10].close_time
    assert e["protected"]["pivot_time"] == bars[14].close_time
    assert e["broken"]["known_at"] <= bars[17].open_time
    assert e["protected"]["known_at"] <= bars[17].open_time
    assert e["known_at"] == bars[18].close_time
    r = s.details["stop_regions"]["regional"]
    assert r == s.details["campaign_region"]
    assert r["first_open"] == bars[17].open_time
    assert (r["low"], r["high"]) == (
        (96 if not short else bars[index].low),
        (bars[index].high if not short else 104),
    )
    sign = -1 if short else 1
    assert sign * (s.stop_loss - (r["high"] if short else r["low"])) < 0
    assert s.actual_rr == 2.25 and s.details["region_buffer_atr"] == 0.25
    assert not scan(bars[:index], [], SPEC, RetestRule(entry=entry))["setups"]
    assert not scan(bars[:18], [], SPEC, RetestRule())["setups"]


@pytest.mark.parametrize(
    "failure",
    ["weak_break", "weak_touch", "failed_hold", "extreme", "gap", "two_sides", "no_opposite"],
)
def test_first_failure_consumes_campaign_and_cannot_retry(failure):
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    if failure == "weak_break":
        bars[18] = replace(bars[18], open=103.1)
    elif failure == "weak_touch":
        bars[19] = replace(bars[19], open=103.9)
    elif failure == "failed_hold":
        bars[19] = replace(bars[19], open=102.8, close=103.0)
    elif failure == "extreme":
        bars[18] = replace(bars[18], low=95.9)
    elif failure == "gap":
        bars[18:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[18:]]
    elif failure == "two_sides":
        bars[17] = replace(bars[17], high=103.1)
    else:
        bars[10] = replace(bars[10], high=101)
    later = candles([(103.3, 104.5, 102.9, 104.2)], "M5", start=bars[-1].close_time)
    out = scan(bars + later, [], SPEC, RetestRule())
    assert not out["setups"]


@pytest.mark.parametrize("phase", ["break", "retest"])
def test_seventh_bar_expires_and_sixth_bar_is_allowed(phase):
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    prefix = bars[:18] if phase == "break" else bars[:19]
    flat = (100, 101, 99, 100) if phase == "break" else (103.5, 104, 103.2, 103.5)
    event = (100, 104, 99, 103.5) if phase == "break" else (103.4, 104.2, 102.8, 104)
    rule = RetestRule(entry="break" if phase == "break" else "retest")
    sixth = prefix + candles([flat] * 5 + [event], "M5", start=prefix[-1].close_time)
    seventh = prefix + candles([flat] * 6 + [event], "M5", start=prefix[-1].close_time)
    assert scan(sixth, [], SPEC, rule)["setups"]
    assert not scan(seventh, [], SPEC, rule)["setups"]


def test_tick_extreme_boundary_and_subtick_extension():
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    bars[18] = replace(bars[18], low=96 - 0.1)
    assert not scan(bars, [], SPEC, RetestRule())["setups"]
    bars[18] = replace(bars[18], low=95.91)
    s = scan(bars, [], SPEC, RetestRule())["setups"][0]
    assert s.details["campaign_region"]["low"] == 95.91


@pytest.mark.parametrize("bad", ["future", "stale", "warmup", "opposite", "loss"])
def test_h1_context_must_remain_completed_fresh_and_aligned(bad):
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    ctx = context(bars)
    if bad == "future":
        ctx[0]["observed_at"] = bars[-1].close_time + timedelta(hours=1)
    elif bad == "stale":
        ctx[0]["observed_at"] -= timedelta(hours=1)
    elif bad == "warmup":
        ctx[0]["observed_hours"] = 99
    elif bad == "opposite":
        ctx[0]["slope_direction"] = "short"
    else:
        ctx.append(dict(ctx[0], observed_at=bars[18].close_time, slope_direction="short"))
    assert not scan(bars, ctx, SPEC, RetestRule(h1_slope=True))["setups"]
    assert scan(bars, context(bars), SPEC, RetestRule(h1_slope=True))["setups"]


def test_future_context_and_extremes_do_not_rewrite_prefix():
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    future = candles([(104, 999, 1, 105)], "M5", start=bars[-1].close_time)
    ctx = context(bars) + [dict(context(bars)[0], observed_at=future[-1].close_time)]
    rule = RetestRule(h1_slope=True)
    prefix = scan(bars, ctx, SPEC, rule)
    full = scan(bars + future, ctx, SPEC, rule)
    assert canonical_json(prefix["setups"]) == canonical_json(full["setups"])
    assert prefix["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


def test_cash_phase_loss_consumes_attempt_without_retry():
    from zoneinfo import ZoneInfo

    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    # Sweep at15:50NY, break15:55NY, retest16:00NY: last phase forbidden.
    start = bars[0].open_time.astimezone(ZoneInfo("America/New_York")).replace(hour=14, minute=25)
    bars = candles([(b.open, b.high, b.low, b.close) for b in bars], "M5", start=start)
    assert scan(bars, [], SPEC, RetestRule())["setups"]
    result = scan(bars, [], SPEC, RetestRule(cash_only=True))
    assert not result["setups"]
    assert any(d["reason"] == "outside_cash_source_window" for d in result["decisions"])


def test_subtick_close_cross_does_not_consume_first_displacement():
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    bars[18] = replace(bars[18], high=103.09, close=103.09)
    # Next bar supplies the first true tick close crossing, then later retest.
    bars[19] = replace(bars[19], open=100, low=99, close=104)
    later = candles([(103.4, 104.2, 102.8, 104)], "M5", start=bars[-1].close_time)
    s = scan(bars + later, [], SPEC, RetestRule())["setups"][0]
    assert s.mss_time == bars[19].close_time


def test_pending_hits_consumed_and_original_atr_frozen_through_later_large_bar():
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()
    bars[18] = replace(bars[18], high=130)
    result = scan(bars, [], SPEC, RetestRule())
    s = result["setups"][0]
    assert s.details["atr_inversion"] == pytest.approx(32 / 14)
    assert s.details["m5_structure"]["broken"]["pivot_time"] == bars[10].close_time
    assert any(d["reason"] == "pending_campaign_busy" for d in result["decisions"])
    assert s.details["campaign_region"]["high"] == 130


def test_pivot_age_expired_and_gap_atr_warmup():
    from indicators.sweep_break_retest import RetestRule, scan

    bars = sample()[:17]
    extension = candles(
        [(100, 101, 99, 100)] * 73
        + [(98, 100.5, 96, 100), (100, 104, 99, 103.5), (103.4, 104.2, 102.8, 104)],
        "M5",
        start=bars[-1].close_time,
    )
    result = scan(bars + extension, [], SPEC, RetestRule())
    assert not result["setups"]
    assert any(d["reason"] == "pivot_expired" for d in result["decisions"])
    full = sample()
    # A gap before low-pivot formation leaves too few fresh ranges at sweep.
    full[14:] = [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in full[14:]]
    assert not scan(full, [], SPEC, RetestRule())["setups"]
