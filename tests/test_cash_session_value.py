from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles

from indicators.domain import canonical_json


def sample(short=False):
    # PriorATR14=2. Cash begins exactly09:30NY in January.
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (100, 102, 99.8, 101),
        (101, 102.4, 100.8, 102),
        (102, 103.2, 101.8, 103),
        (103, 104.2, 102.5, 104),
        (104, 106, 103.8, 105),
        (105, 105.5, 102.3, 105),
        (105, 105.4, 104, 105),
        (105, 105.6, 104.1, 105.2),
        (105.2, 105.8, 104.2, 105.5),
        (104.6, 105.8, 103.8, 105.4),
        (105.4, 106.4, 105, 106),
    ]
    start = datetime(2025, 1, 6, 13, 20, tzinfo=UTC)
    bars = candles(rows, "M5", start=start)
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


def ctx(bars, direction="long"):
    return [
        dict(
            observed_at=bars[14].open_time.replace(minute=0, second=0, microsecond=0),
            observed_hours=100,
            slope_direction=direction,
        ),
        dict(
            observed_at=bars[20].open_time.replace(minute=0, second=0, microsecond=0),
            observed_hours=101,
            slope_direction=direction,
        ),
    ]


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("hold", [False, True])
def test_frozen_cash_mean_recovery_and_exact_next_hold_with_structural_sl(short, hold):
    from indicators.cash_session_value import SessionRule, scan

    bars = sample(short)
    out = scan(bars, [], SPEC, SessionRule(hold=hold))
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    index = 24 if hold else 23
    assert s.direction == ("short" if short else "long")
    assert s.inversion_time == bars[index].close_time
    e = s.details["session_value_evidence"]
    assert e["opening_known"] == bars[19].close_time
    assert e["arm_known"] == bars[22].close_time
    assert e["recovery_known"] == bars[23].close_time
    assert e["frozen_mean"] == pytest.approx(sum(b.close for b in bars[14:23]) / 9)
    r = s.details["campaign_region"]
    assert r == s.details["stop_regions"]["regional"]
    piv = s.details["m5_structure"]["protected"]
    assert piv["pivot_time"] == bars[19].close_time
    assert piv["known_at"] <= bars[22].open_time
    assert r["first_open"] == bars[17].open_time
    sign = -1 if short else 1
    assert sign * (s.stop_loss - (r["high"] if short else r["low"])) < 0
    assert s.actual_rr == 2.25 and s.details["region_buffer_atr"] == 0.25
    assert not scan(bars[:index], [], SPEC, SessionRule(hold=hold))["setups"]


@pytest.mark.parametrize(
    "failure", ["weak", "failed_reclaim", "gap", "partial_opening", "neutral", "hold"]
)
def test_failed_first_touch_or_incomplete_session_cannot_emit(failure):
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()
    rule = SessionRule(hold=failure == "hold")
    if failure == "weak":
        bars[23] = replace(bars[23], open=105.3)
    elif failure == "failed_reclaim":
        bars[23] = replace(bars[23], open=103.8, close=104)
    elif failure == "gap":
        bars = bars[:21] + bars[22:]
    elif failure == "partial_opening":
        bars = bars[:14] + bars[15:]
    elif failure == "neutral":
        bars[19] = replace(bars[19], high=105.5, low=99.9, close=100)
    else:
        bars[24] = replace(bars[24], open=106, close=105.9)
    assert not scan(bars, [], SPEC, rule)["setups"]


def test_first_touch_failure_cannot_rearm_on_terminal_bar():
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()
    bars[23] = replace(bars[23], open=105.3)
    out = scan(bars, [], SPEC, SessionRule())
    assert not out["setups"]
    assert any(d["reason"] == "failed_first_mean_touch" for d in out["decisions"])


@pytest.mark.parametrize("bad", ["future", "stale", "warmup", "opposite", "loss"])
def test_completed_h1_slope_is_required_through_pending(bad):
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()
    contexts = ctx(bars)
    if bad == "future":
        contexts = [dict(contexts[-1], observed_at=bars[-1].close_time + timedelta(hours=1))]
    elif bad == "stale":
        contexts = contexts[:1]
    elif bad == "warmup":
        contexts = [dict(c, observed_hours=99) for c in contexts]
    elif bad == "opposite":
        contexts = [dict(c, slope_direction="short") for c in contexts]
    else:
        contexts.append(
            dict(contexts[-1], observed_at=bars[23].close_time, slope_direction="short")
        )
    assert not scan(bars, contexts, SPEC, SessionRule(h1_slope=True))["setups"]
    assert scan(bars, ctx(bars), SPEC, SessionRule(h1_slope=True))["setups"]


def test_long_only_rejects_short_and_future_cannot_rewrite_prefix():
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()
    assert not scan(sample(True), [], SPEC, SessionRule(long_only=True))["setups"]
    later = candles([(106, 999, 1, 107)], "M5", start=bars[-1].close_time)
    prefix = scan(bars, [], SPEC, SessionRule())
    full = scan(bars + later, [], SPEC, SessionRule())
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    )
    assert prefix["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


def test_sixth_touch_allowed_seventh_expired_and_original_mean_atr_frozen():
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()[:23]
    flat = (105.5, 130, 105, 105.5)
    touch = (104.6, 105.8, 103.8, 105.4)
    sixth = bars + candles([flat] * 5 + [touch], "M5", start=bars[-1].close_time)
    seventh = bars + candles([flat] * 6 + [touch], "M5", start=bars[-1].close_time)
    s = scan(sixth, [], SPEC, SessionRule())["setups"][0]
    assert not scan(seventh, [], SPEC, SessionRule())["setups"]
    e = s.details["session_value_evidence"]
    assert e["frozen_mean"] == pytest.approx(sum(b.close for b in bars[14:]) / 9)
    assert e["frozen_atr"] < 3
    assert s.details["campaign_region"]["high"] == 130


def test_protective_pivot_wick_can_extend_observed_union_without_fresh_tokens():
    from indicators.cash_session_value import SessionRule, scan

    bars = sample()
    bars[23] = replace(bars[23], low=101)
    s = scan(bars, [], SPEC, SessionRule())["setups"][0]
    assert s.details["campaign_region"]["low"] == 101
    assert s.details["m5_structure"]["protected"]["pivot_time"] == bars[19].close_time


def test_summer_cash_anchor_follows_new_york_dst():
    from indicators.cash_session_value import SessionRule, scan

    original = sample()
    bars = candles(
        [(b.open, b.high, b.low, b.close) for b in original],
        "M5",
        start=original[0].open_time.replace(month=7, day=7, hour=12),
    )
    assert scan(bars, [], SPEC, SessionRule())["setups"]
    # Shifting UTC by an hour without NY correction loses actual firstcashbars.
    missing = [replace(b, open_time=b.open_time + timedelta(hours=1)) for b in bars]
    assert not scan(missing, [], SPEC, SessionRule())["setups"]
