from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False):
    rows = [(100 + 0.2 * i, 100.4 + 0.2 * i, 99.6 + 0.2 * i, 100.1 + 0.2 * i) for i in range(100)]
    ema = rows[0][3]
    for r in rows[1:]:
        ema += 2 / 21 * (r[3] - ema)
    rows.extend(
        [(ema + 0.2, ema + 0.5, ema - 0.2, ema + 0.1), (ema + 0.1, ema + 1.5, ema - 0.1, ema + 1.3)]
    )
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
    return bars, (300 - ema if short else ema)


@pytest.mark.parametrize("short", [False, True])
def test_frozen_prior_m5_trend_recovery_protects_whole_leg_and_actual_clocks(short):
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, ema = sample(short)
    out = scan(bars, [], SPEC, ValuePullbackRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("short" if short else "long")
    e = s.details["trend_pullback"]
    assert e["ema20"] == pytest.approx(ema)
    assert e["atr"] == pytest.approx(0.8)
    assert e["reference_last_close"] == bars[-2].open_time
    r = s.details["stop_regions"]["regional"]
    assert r["high" if short else "low"] == pytest.approx(ema + 0.2 if short else ema - 0.2)
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[-2].close_time
    assert s.actual_rr == 2.25 and s.stop_loss != s.entry * 0.99
    future = candles([(120, 150, 100, 125)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, [], SPEC, ValuePullbackRule())
    assert out["setups"] == [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    assert out["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


@pytest.mark.parametrize("kind", ["weak", "location", "slow_invalid"])
def test_first_invalid_recovery_never_upgrades_later(kind):
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, ema = sample()
    if kind == "weak":
        bars[-1] = replace(bars[-1], open=ema + 1.1)
    elif kind == "location":
        bars[-1] = replace(bars[-1], high=ema + 5)
    else:
        bars[-2] = replace(bars[-2], low=ema - 5, close=ema - 4)
    future = candles(
        [(ema + 0.1, ema + 1.5, ema - 0.1, ema + 1.3)] * 3, "M5", start=bars[-1].close_time
    )
    out = scan(bars + future, [], SPEC, ValuePullbackRule())
    assert not out["setups"]
    reason = {
        "weak": "weak_recovery_body",
        "location": "poor_recovery_close_location",
        "slow_invalid": "frozen_slow_ema_invalidated",
    }[kind]
    assert any(d["reason"] == reason for d in out["decisions"])


def test_missing_interval_restarts_one_hundred_bar_warmup_and_future_h1_cannot_align():
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, _ = sample()
    broken = bars.copy()
    broken[-1] = replace(broken[-1], open_time=broken[-1].open_time + timedelta(minutes=5))
    assert not scan(broken, [], SPEC, ValuePullbackRule())["setups"]
    contexts = [
        dict(observed_at=bars[-1].close_time + timedelta(minutes=5), slope_direction="long")
    ]
    assert not scan(bars, contexts, SPEC, ValuePullbackRule(h1_slope=True))["setups"]
    contexts[0]["observed_at"] = bars[-1].close_time.replace(minute=0)
    assert scan(bars, contexts, SPEC, ValuePullbackRule(h1_slope=True))["setups"]
    assert not scan(sample(True)[0], [], SPEC, ValuePullbackRule(long_only=True))["setups"]


@pytest.mark.parametrize("month,hour", [(1, 12), (7, 11)])
def test_cash_source_and_actual_fixed_account_contract(month, hour):
    from indicators.fixed_structure_account import simulate
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, _ = sample()
    delta = datetime(2026, month, 5 if month == 1 else 6, hour, 0, tzinfo=UTC) - bars[0].open_time
    bars = [replace(b, open_time=b.open_time + delta) for b in bars]
    setup = scan(bars, [], SPEC, ValuePullbackRule(cash_only=True))["setups"][0]
    future = candles(
        [(setup.entry, setup.entry + 20, setup.entry - 0.1, setup.entry + 10)],
        "M5",
        start=setup.inversion_time,
    )
    out = simulate(
        [setup],
        CandleSeries(bars + future),
        SPEC,
        Costs(spread_points=1.52),
        None,
        campaign=True,
        maximum_positions=6,
    )
    t = out["trades"][0]
    assert t["active_target"] == t["initial_target"] and t["initial_gross_rr"] >= 2.25
    assert t["planned_risk_money"] <= 100 and t["initial_stop"] < setup.entry


def test_no_same_touch_bar_entry_and_first_prior_extreme_clock_is_real():
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, _ = sample()
    assert not scan(bars[:-1], [], SPEC, ValuePullbackRule())["setups"]
    s = scan(bars, [], SPEC, ValuePullbackRule())["setups"][0]
    assert s.details["m5_structure"]["broken"]["formed_at"] == bars[99].close_time


def test_third_later_bar_allowed_fourth_expires_and_new_references_are_entirely_fresh():
    from indicators.trend_value_pullback import ValuePullbackRule, scan

    bars, ema = sample()
    wait = candles(
        [(ema + 0.1, ema + 0.5, ema - 0.1, ema + 0.2)] * 2, "M5", start=bars[-2].close_time
    )
    confirmation = candles(
        [(ema + 0.1, ema + 1.5, ema - 0.1, ema + 1.3)], "M5", start=wait[-1].close_time
    )
    third = scan(bars[:-1] + wait + confirmation, [], SPEC, ValuePullbackRule())
    assert len(third["setups"]) == 1
    assert third["setups"][0].inversion_time == confirmation[-1].close_time
    later = candles(
        [(ema + 0.1, ema + 0.5, ema - 0.1, ema + 0.2)] * 3, "M5", start=bars[-2].close_time
    )
    confirmation = candles(
        [(ema + 0.1, ema + 1.5, ema - 0.1, ema + 1.3)], "M5", start=later[-1].close_time
    )
    base = bars[:-1] + later + confirmation
    out = scan(base, [], SPEC, ValuePullbackRule())
    assert not out["setups"]
    expired = [d for d in out["decisions"] if d["reason"] == "pullback_confirmation_expired"]
    assert len(expired) == 1 and expired[0]["known_at"] == confirmation[0].close_time
    future = candles(
        [(ema + 1, ema + 1.4, ema - 1, ema + 1.1)] * 8, "M5", start=base[-1].close_time
    )
    full = scan(base + future, [], SPEC, ValuePullbackRule())
    touches = [d for d in full["decisions"] if d["reason"] == "trend_value_touch"]
    assert len(touches) == 2
    assert touches[1]["known_at"] == expired[0]["known_at"] + timedelta(minutes=40)
