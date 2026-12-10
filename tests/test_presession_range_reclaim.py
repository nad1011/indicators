from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles

from indicators.domain import canonical_json


def fixture(short=False, summer=False):
    opening = datetime(
        2026, 7 if summer else 1, 7 if summer else 5, 13 if summer else 14, 30, tzinfo=UTC
    )
    rows = [(100, 101, 99, 100)] * 20 + [(99, 100.8, 97.5, 100.3)]
    bars = candles(rows, "M5", start=opening - timedelta(minutes=100))
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars, opening


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("summer", [False, True])
def test_known_presession_range_and_protective_sweep_leg(short, summer):
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, opening = fixture(short, summer)
    out = scan(bars, [], SPEC, RangeReclaimRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.direction == ("short" if short else "long")
    assert s.inversion_time == bars[-1].close_time and s.actual_rr == 2.25
    e = s.details["presession_range"]
    assert e["known_at"] == opening and e["first_open"] == opening - timedelta(hours=1)
    event = s.details["m5_structure"]
    assert event["broken"]["formed_at"] == bars[8].close_time
    assert event["protected"]["formed_at"] == bars[-1].close_time
    assert "pivot_time" not in event["broken"]
    r = s.details["stop_regions"]["regional"]
    assert r == s.details["campaign_region"]
    assert (r["low"], r["high"]) == ((99.2, 102.5) if short else (97.5, 100.8))
    assert s.stop_loss > r["high"] if short else s.stop_loss < r["low"]
    assert not scan(bars[:-1], [], SPEC, RangeReclaimRule())["setups"]


@pytest.mark.parametrize("bad", ["body", "quarter", "no_reclaim", "outside_range", "two_sides"])
def test_failed_first_touch_consumes_whole_window(bad):
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    if bad == "body":
        bars[-1] = replace(bars[-1], open=100.2)
    elif bad == "quarter":
        bars[-1] = replace(bars[-1], high=101.5)
    elif bad == "no_reclaim":
        bars[-1] = replace(bars[-1], open=98, close=98.9)
    elif bad == "outside_range":
        bars[-1] = replace(bars[-1], high=101.5, close=101.2)
    else:
        bars[-1] = replace(bars[-1], high=101.1)
    later = candles([(99, 100.8, 97.5, 100.3)], "M5", start=bars[-1].close_time)
    assert not scan(bars + later, [], SPEC, RangeReclaimRule())["setups"]


def test_tick_boundary_and_subtick_does_not_consume():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    bars[-1] = replace(bars[-1], low=98.9, open=99, high=100, close=99.9)
    assert scan(bars, [], SPEC, RangeReclaimRule())["setups"]
    bars[-1] = replace(bars[-1], low=98.91)
    assert not scan(bars, [], SPEC, RangeReclaimRule())["setups"]
    later = candles([(99, 100, 98.9, 99.9)], "M5", start=bars[-1].close_time)
    assert scan(bars + later, [], SPEC, RangeReclaimRule())["setups"]


@pytest.mark.parametrize("bad", ["missing_reference", "reference_gap", "sweep_gap"])
def test_incomplete_or_gapped_reference_never_inferred(bad):
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    if bad == "missing_reference":
        bars = bars[:14] + bars[15:]
    elif bad == "reference_gap":
        bars = [replace(b, open_time=b.open_time - timedelta(minutes=1)) for b in bars[:15]] + bars[
            15:
        ]
    else:
        bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars, [], SPEC, RangeReclaimRule())["setups"]


def test_hold_exact_nextbar_extends_region_without_freshening_sweep_token():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    rule = RangeReclaimRule(hold=True)
    assert not scan(bars, [], SPEC, rule)["setups"]
    hold = candles([(100.3, 101.5, 97.4, 101.2)], "M5", start=bars[-1].close_time)
    out = scan(bars + hold, [], SPEC, rule)
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    assert s.inversion_time == hold[0].close_time
    assert s.details["stop_regions"]["regional"]["low"] == 97.4
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[-1].close_time
    assert s.details["m5_structure"]["protected"]["price"] == 97.5


@pytest.mark.parametrize("bad", ["gap", "weak", "lost_boundary", "no_break"])
def test_failed_hold_cannot_retry_or_reseed_same_window(bad):
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    row = (100.3, 101.5, 97.4, 101.2)
    if bad == "weak":
        row = (101.1, 101.5, 97.4, 101.2)
    elif bad == "lost_boundary":
        row = (98.5, 99, 97.4, 98.9)
    elif bad == "no_break":
        row = (99.5, 100.8, 97.4, 100.7)
    start = bars[-1].close_time + timedelta(minutes=5 if bad == "gap" else 0)
    extra = candles([row, (100.3, 101.5, 97.4, 101.2)], "M5", start=start)
    assert not scan(bars + extra, [], SPEC, RangeReclaimRule(hold=True))["setups"]


def test_h1_completed_clock_and_cash_filters():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    ctx = dict(
        observed_at=bars[-1].close_time.replace(minute=0),
        observed_hours=100,
        slope_direction="long",
    )
    rule = RangeReclaimRule(h1_slope=True)
    assert scan(bars, [ctx], SPEC, rule)["setups"]
    for change in (
        dict(observed_at=bars[-1].close_time + timedelta(hours=1)),
        dict(observed_at=ctx["observed_at"] - timedelta(hours=1)),
        dict(observed_hours=99),
        dict(slope_direction="short"),
    ):
        assert not scan(bars, [ctx | change], SPEC, rule)["setups"]
    assert scan(bars, [], SPEC, RangeReclaimRule(cash_only=True))["setups"]
    shifted = [replace(b, open_time=b.open_time - timedelta(hours=6, minutes=30)) for b in bars]
    assert scan(shifted, [], SPEC, RangeReclaimRule())["setups"]
    assert not scan(shifted, [], SPEC, RangeReclaimRule(cash_only=True))["setups"]


def test_future_prefix_cannot_change_completed_source_or_journal():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    future = candles([(100, 150, 50, 120)], "M5", start=bars[-1].close_time)
    a = scan(bars, [], SPEC, RangeReclaimRule())
    b = scan(bars + future, [], SPEC, RangeReclaimRule())
    assert canonical_json(a["setups"]) == canonical_json(b["setups"])
    assert a["decisions"] == [d for d in b["decisions"] if d["known_at"] <= bars[-1].close_time]


def test_rule_boolean_types_and_immutable_target():
    from indicators.presession_range_reclaim import RangeReclaimRule

    assert RangeReclaimRule().target_r == 2.25
    for field in ("hold", "h1_slope", "cash_only"):
        with pytest.raises(ValueError):
            RangeReclaimRule(**{field: 1})


def test_pending_at_window_end_expires_with_explicit_journal():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    untouched = candles([(100, 101, 99, 100)] * 17, "M5", start=bars[-1].open_time)
    sweep = replace(bars[-1], open_time=untouched[-1].close_time)
    late_hold = candles([(100.3, 101.5, 97.4, 101.2)], "M5", start=sweep.close_time)
    out = scan(bars[:-1] + untouched + [sweep] + late_hold, [], SPEC, RangeReclaimRule(hold=True))
    assert not out["setups"]
    assert out["decisions"][-1]["reason"] == "presession_window_expired"


def test_zero_atr_doji_never_becomes_directional_recovery():
    from indicators.presession_range_reclaim import RangeReclaimRule, scan

    bars, _ = fixture()
    bars = [replace(b, open=100, high=100, low=100, close=100) for b in bars[:-1]] + [
        replace(bars[-1], open=100, high=100, low=98, close=100)
    ]
    assert not scan(bars, [], SPEC, RangeReclaimRule())["setups"]
