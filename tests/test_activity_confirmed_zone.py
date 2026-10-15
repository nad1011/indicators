from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_h1_trend_zone import hours
from test_m15_context_source import source_bars

from indicators.domain import canonical_json
from indicators.h1_trend_zone import TrendZoneRule, scan


def fixture(short=False):
    core = source_bars()
    before = candles([(100, 101, 99, 100)] * 8, "M5", core[0].open_time - timedelta(minutes=40))
    bars = [replace(b, volume=100) for b in before + core]
    bars[-1] = replace(bars[-1], volume=150)
    if short:
        bars = [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in bars
        ]
    parents = scan(
        bars, hours(bars, "short" if short else "long"), SPEC, TrendZoneRule(full_sweep=True)
    )["setups"]
    assert parents
    return bars, parents


@pytest.mark.parametrize("short", [False, True])
def test_exact_activity_boundary_excludes_current_and_preserves_original_protection(short):
    from indicators.activity_confirmed_zone import ActivityRule, filter_source

    bars, parents = fixture(short)
    out = filter_source(parents, bars, SPEC, ActivityRule())
    assert len(out["setups"]) == 1
    s = out["setups"][0]
    p = parents[-1]
    assert s.direction == p.direction and s.inversion_time == p.inversion_time
    assert s.stop_loss == p.stop_loss and s.take_profit == p.take_profit and s.actual_rr == 2.25
    for field in (
        "m5_structure",
        "campaign_evidence",
        "campaign_region",
        "stop_regions",
        "atr_inversion",
        "execution_priority",
    ):
        assert s.details[field] == p.details[field]
    e = s.details["activity_evidence"]
    assert e["prior_mean"] == 100 and e["current_count"] == 150
    assert e["window_last_close"] == bars[-2].close_time
    bars[-1] = replace(bars[-1], volume=149.999)
    assert not filter_source(parents, bars, SPEC, ActivityRule())["setups"]


@pytest.mark.parametrize(
    "bad", ["gap", "zero_prior", "zero_current", "insufficient", "missing_signal"]
)
def test_invalid_activity_window_rejects_without_inference(bad):
    from indicators.activity_confirmed_zone import ActivityRule, filter_source

    bars, parents = fixture()
    if bad == "gap":
        bars = bars[:10] + bars[11:]
    elif bad == "zero_prior":
        bars[10] = replace(bars[10], volume=0)
    elif bad == "zero_current":
        bars[-1] = replace(bars[-1], volume=0)
    elif bad == "insufficient":
        bars = bars[-20:]
    else:
        bars = bars[:-1]
    assert not filter_source(parents, bars, SPEC, ActivityRule())["setups"]


def test_control_returns_original_parents_and_activity_rejection_is_journaled():
    from indicators.activity_confirmed_zone import ActivityRule, filter_source

    bars, parents = fixture()
    bars[-1] = replace(bars[-1], volume=140)
    out = filter_source(parents, bars, SPEC, ActivityRule(control=True))
    assert out["setups"] == parents
    rejected = filter_source(parents, bars, SPEC, ActivityRule())
    assert len(rejected["decisions"]) == len(parents)
    assert rejected["decisions"][-1]["reason"] == "below_declared_activity"


def test_ifvg_only_and_cash_source_filters_are_explicit():
    from indicators.activity_confirmed_zone import ActivityRule, filter_source

    bars, parents = fixture()
    blocked = [replace(p, details=p.details | dict(source_kind="order_block")) for p in parents]
    assert not filter_source(blocked, bars, SPEC, ActivityRule(ifvg_only=True))["setups"]
    assert filter_source(parents, bars, SPEC, ActivityRule(ifvg_only=True))["setups"]
    # Fixture source occurs outside NYcash; sourcecash is independent of nextopen.
    assert not filter_source(parents, bars, SPEC, ActivityRule(cash_only=True))["setups"]


def test_future_volume_cannot_change_past_gate():
    from indicators.activity_confirmed_zone import ActivityRule, filter_source

    bars, parents = fixture()
    future = [
        replace(b, volume=999999)
        for b in candles([(100.2, 101, 99, 100.5)], "M5", bars[-1].close_time)
    ]
    a = filter_source(parents, bars, SPEC, ActivityRule())
    b = filter_source(parents, bars + future, SPEC, ActivityRule())
    assert canonical_json(a) == canonical_json(b)
