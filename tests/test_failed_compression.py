from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [(100, 100.5, 99.5, 100)] * 2
    rows += [(100, 100.2, 97.5, 98), (98, 100.4, 97.7, 100.2)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_frozen_prior_box_later_failure_entire_leg_stop_and_earliest_tokens(short):
    from indicators.failed_compression import FailureRule, scan

    bars = sample(short)
    out = scan(bars, [], SPEC, FailureRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("short" if short else "long")
    assert s.inversion_time == bars[-1].close_time
    assert s.actual_rr == 2.25
    assert s.stop_loss == pytest.approx(103 if short else 97)
    e = s.details["failed_box"]
    assert e["first_open"] == bars[8].open_time and e["atr"] == 2
    assert e["break_known"] == bars[-2].close_time
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == bars[8].close_time
    assert event["protected"]["formed_at"] == bars[-2].close_time
    future = candles([(100, 120, 95, 110)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, [], SPEC, FailureRule())
    assert out["setups"] == [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    assert out["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


@pytest.mark.parametrize(
    "changes,reason",
    [
        (dict(open=99, close=99.3), "weak_reclaim_body"),
        (dict(high=105), "poor_reclaim_close_location"),
        (dict(high=101.4, close=101.3), "reclaim_beyond_opposite_box_boundary"),
    ],
)
def test_first_weak_or_overshoot_reclaim_consumes_attempt(changes, reason):
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], **changes)
    future = candles([(98, 100.4, 97.7, 100.2)] * 3, "M5", start=bars[-1].close_time)
    out = scan(bars + future, [], SPEC, FailureRule())
    assert not out["setups"]
    assert sum(d["reason"] == reason for d in out["decisions"]) == 1


def test_ambiguous_initial_break_timeout_and_gap_never_retry():
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    both = bars.copy()
    both[-2] = replace(both[-2], high=101.2)
    assert not scan(both, [], SPEC, FailureRule())["setups"]
    wait = candles([(98, 98.8, 97.7, 98.1)] * 4, "M5", start=bars[-2].close_time)
    future = candles([(98, 100.4, 97.7, 100.2)], "M5", start=wait[-1].close_time)
    out = scan(bars[:-1] + wait + future, [], SPEC, FailureRule())
    assert not out["setups"]
    assert any(d["reason"] == "failure_confirmation_expired" for d in out["decisions"])
    bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars, [], SPEC, FailureRule())["setups"]


def test_two_sided_box_sweep_with_inside_close_consumes_before_later_break():
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    bars[14] = replace(bars[14], high=101.2, low=98.8, close=100)
    out = scan(bars, [], SPEC, FailureRule())
    assert not out["setups"]
    assert any(d["reason"] == "two_sided_box_penetration" for d in out["decisions"])


def test_earliest_extrema_ties_and_fully_fresh_box_after_attempt():
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], low=97.5)
    out = scan(bars, [], SPEC, FailureRule())
    assert out["setups"][0].details["m5_structure"]["protected"]["formed_at"] == bars[-2].close_time
    future = candles([(100, 100.5, 99.5, 100)] * 9, "M5", start=bars[-1].close_time)
    full = scan(bars + future, [], SPEC, FailureRule())
    formed = [d for d in full["decisions"] if d["reason"] == "box_observed"]
    assert len(formed) == 2
    assert formed[1]["known_at"] == bars[-1].close_time + timedelta(minutes=40)


@pytest.mark.parametrize("month,hour", [(1, 13), (7, 12)])
def test_cash_source_dst_and_long_only(month, hour):
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    delta = datetime(2026, month, 5 if month == 1 else 6, hour, 20, tzinfo=UTC) - bars[0].open_time
    shifted = [replace(b, open_time=b.open_time + delta) for b in bars]
    assert scan(shifted, [], SPEC, FailureRule(cash_only=True))["setups"]
    early = [replace(b, open_time=b.open_time - timedelta(hours=2)) for b in shifted]
    assert not scan(early, [], SPEC, FailureRule(cash_only=True))["setups"]
    assert not scan(sample(True), [], SPEC, FailureRule(long_only=True))["setups"]


def test_future_h1_context_never_aligns_earlier_confirmation():
    from indicators.failed_compression import FailureRule, scan

    bars = sample()
    contexts = [
        dict(observed_at=bars[-1].close_time + timedelta(minutes=5), slope_direction="long")
    ]
    assert not scan(bars, contexts, SPEC, FailureRule(h1_slope=True))["setups"]
    contexts[0]["observed_at"] = bars[-1].close_time.replace(minute=0)
    assert scan(bars, contexts, SPEC, FailureRule(h1_slope=True))["setups"]


def test_fixed_account_preserves_quote_structural_stop_risk_and_all_economics():
    from indicators.compression_break import CompressionRule
    from indicators.compression_break_account import simulate as reviewed
    from indicators.failed_compression import FailureRule, scan
    from indicators.fixed_structure_account import simulate
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars = sample()
    setup = scan(bars, [], SPEC, FailureRule())["setups"][0]
    setup = replace(setup, details=setup.details | dict(compression_rule=CompressionRule()))
    future = candles([(100.2, 115, 100, 110)], "M5", start=setup.inversion_time)
    series = CandleSeries(bars + future)
    args = dict(
        campaign=True,
        target_r=2.25,
        stop_mode="regional",
        maximum_positions=6,
        be_mode="liquidity",
        minimum_extension_r=1,
    )
    costs = Costs(spread_points=1.52)
    out = simulate([setup], series, SPEC, costs, None, **args)
    assert out == reviewed([setup], series, SPEC, costs, None, **args)
    t = out["trades"][0]
    assert t["entry_price"] == pytest.approx(101.72)
    assert t["initial_stop"] == 97
    assert t["initial_gross_rr"] >= 2.25
    assert t["active_target"] == t["initial_target"]
    assert t["planned_risk_money"] <= 100
    assert t["exit_reason"] == "take_profit"
    for extra in [
        dict(target_r=1.5),
        dict(target_r=4),
        dict(support_mode="breakout"),
        dict(trailing=True),
        dict(be_mode="fvg_pullback"),
    ]:
        with pytest.raises(ValueError):
            simulate([setup], series, SPEC, costs, None, **(args | extra))
    with pytest.raises(ValueError):
        simulate([setup], series, SPEC, costs, None, **(args | dict(campaign=False, target_r=4)))
