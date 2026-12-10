from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [(100, 100.5, 99.5, 100)] * 5
    rows += [(100, 102, 99.8, 101.8)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_frozen_box_first_break_complete_stop_true_tokens_and_prefix(short):
    from indicators.compression_break import CompressionRule, scan

    bars = sample(short)
    out = scan(bars, SPEC, CompressionRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.direction == ("short" if short else "long")
    # Initial box freezes at bar14, from bars8..13, not later compact bars.
    e = s.details["compression_box"]
    assert (e["low"], e["high"], e["atr"]) == (99, 101, 2)
    assert e["first_open"] == bars[8].open_time
    assert s.stop_loss == pytest.approx(101.5 if short else 98.5)
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == bars[8].close_time
    assert event["protected"]["formed_at"] == bars[8].close_time
    future = candles([(102, 110, 96, 105)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, SPEC, CompressionRule())
    assert out["setups"] == [s for s in full["setups"] if s.inversion_time <= bars[-1].close_time]
    assert out["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


@pytest.mark.parametrize(
    "changes,reason",
    [
        (dict(open=101), "weak_break_body"),
        (dict(high=104), "poor_break_close_location"),
        (dict(low=98.8), "two_sided_box_penetration"),
        (dict(open=101.2), "open_outside_frozen_box"),
    ],
)
def test_first_invalid_break_consumes_box_without_upgrade(changes, reason):
    from indicators.compression_break import CompressionRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], **changes)
    future = candles([(100, 102, 99.8, 101.8)] * 3, "M5", start=bars[-1].close_time)
    out = scan(bars + future, SPEC, CompressionRule())
    assert not out["setups"]
    assert sum(d["reason"] == reason for d in out["decisions"]) == 1


def test_expiration_bar_cannot_form_new_box_then_six_references_must_be_fully_fresh():
    from indicators.compression_break import CompressionRule, scan

    bars = sample()[:-1]
    future = candles([(100, 100.5, 99.5, 100)] * 10, "M5", start=bars[-1].close_time)
    out = scan(bars + future, SPEC, CompressionRule())
    expire = [d for d in out["decisions"] if d["reason"] == "box_expired"]
    formed = [d for d in out["decisions"] if d["reason"] == "box_observed"]
    assert len(expire) == 1 and len(formed) == 2
    assert formed[1]["known_at"] == expire[0]["known_at"] + timedelta(minutes=40)
    assert not out["setups"]


def test_confirmation_sixth_bar_allowed_seventh_expired_gap_rewarms_and_long_only():
    from indicators.compression_break import CompressionRule, scan

    bars = sample()
    delayed = bars[:-1] + candles(
        [(100, 100.5, 99.5, 100), (100, 102, 99.8, 101.8)],
        "M5",
        start=bars[-1].open_time,
    )
    assert not scan(delayed, SPEC, CompressionRule())["setups"]
    assert not scan(sample(True), SPEC, CompressionRule(long_only=True))["setups"]
    bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars, SPEC, CompressionRule())["setups"]


def test_actual_account_matches_reviewed_economics_without_value_room_gate():
    from indicators.compression_break import CompressionRule, scan
    from indicators.compression_break_account import simulate
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.value_reversion_account import simulate as previous

    bars = sample()
    setup = scan(bars, SPEC, CompressionRule())["setups"][0]
    setup = replace(
        setup,
        details=setup.details | dict(value_rule=CompressionRule(), value_stretch=dict(mean=1000)),
    )
    future = candles([(101.8, 120, 101.5, 115)], "M5", start=setup.inversion_time)
    series = CandleSeries(bars + future)
    args = dict(campaign=True, target_r=2.25, stop_mode="regional", maximum_positions=6)
    out = simulate([setup], series, SPEC, Costs(spread_points=1.52), None, **args)
    assert out == previous([setup], series, SPEC, Costs(spread_points=1.52), None, **args)
    assert out["trades"][0]["entry_price"] == pytest.approx(103.32)
    assert out["trades"][0]["planned_risk_money"] <= 100
    assert out["trades"][0]["exit_reason"] == "take_profit"
    # An actual compression entry has no value-room contract.
    clean = replace(
        setup, details={k: v for k, v in setup.details.items() if not k.startswith("value_")}
    )
    actual = simulate([clean], series, SPEC, Costs(spread_points=1.52), None, **args)
    assert actual["balance"] == out["balance"]


@pytest.mark.parametrize("month,start_hour", [(1, 13), (7, 12)])
def test_cash_source_dst_and_actual_cash_close_admission(month, start_hour):
    from indicators.compression_break import CompressionRule, scan
    from indicators.compression_break_account import simulate
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars = sample()
    start = datetime(2026, month, 5 if month == 1 else 6, start_hour, 20, tzinfo=UTC)
    delta = start - bars[0].open_time
    shifted = [replace(b, open_time=b.open_time + delta) for b in bars]
    assert scan(shifted, SPEC, CompressionRule(cash_only=True))["setups"]
    early = [replace(b, open_time=b.open_time - timedelta(hours=2)) for b in shifted]
    assert not scan(early, SPEC, CompressionRule(cash_only=True))["setups"]
    # Signal closes at cash16:00; the actual entry open is outside admission.
    late = [replace(b, open_time=b.open_time + timedelta(hours=6)) for b in shifted]
    setup = scan(late, SPEC, CompressionRule(cash_only=True))["setups"][0]
    future = candles([(101.8, 102, 101.5, 101.8)], "M5", start=setup.inversion_time)
    out = simulate(
        [setup],
        CandleSeries(late + future),
        SPEC,
        Costs(),
        None,
        campaign=True,
        stop_mode="regional",
        maximum_positions=6,
    )
    assert not out["trades"]
    assert out["entry_decisions"][0]["reason"] == "outside_cash_entry_window"


def test_zero_width_reference_bars_never_form_box():
    from indicators.compression_break import CompressionRule, scan

    bars = candles([(100, 100, 100, 100)] * 20 + [(100, 102, 99.8, 101.8)], "M5")
    assert not scan(bars, SPEC, CompressionRule())["setups"]
