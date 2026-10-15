from dataclasses import replace
from datetime import timedelta

import pytest
from test_protected_additions_account import SPEC, fixture

from indicators.domain import Candle
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.s04_refinement import (
    CampaignLedger,
    broader_context,
    protect_setup,
    range_break_sources,
)
from indicators.s04_refinement_account import simulate


def campaign_setup(setup, *, identity="a", sweep=None, context="h1", low=97, high=99):
    return replace(
        setup,
        setup_id=identity,
        details=setup.details
        | dict(
            sweep=dict(known_at=sweep or setup.inversion_time),
            h1_structure=dict(h1_fvg=dict(id=context)),
            campaign_region=dict(low=low, high=high),
            stop_regions=setup.details["stop_regions"]
            | dict(regional=dict(low=low, high=high, known_at=setup.inversion_time)),
        ),
    )


def test_consumed_region_persists_after_exit_and_new_sweep_does_not_unlock_same_structure():
    setup, _ = fixture()
    first = campaign_setup(setup)
    ledger = CampaignLedger()
    assert ledger.check(first) is None
    ledger.consume(first)
    later = campaign_setup(
        replace(setup, inversion_time=setup.inversion_time + timedelta(minutes=30)),
        identity="later",
        sweep=setup.inversion_time + timedelta(minutes=25),
    )
    assert ledger.check(later) == "consumed_region"
    assert ledger.check(replace(later, direction="short")) is None


def test_distinct_region_is_allowed_but_reusing_same_sweep_is_blocked():
    setup, _ = fixture()
    ledger = CampaignLedger()
    ledger.consume(campaign_setup(setup))
    separated = campaign_setup(setup, identity="new", low=104, high=106)
    assert ledger.check(separated) == "consumed_sweep"
    fresh = campaign_setup(
        replace(setup, inversion_time=setup.inversion_time + timedelta(minutes=10)),
        sweep=setup.inversion_time + timedelta(minutes=5),
        low=104,
        high=106,
    )
    assert ledger.check(fresh) is None


def test_new_h1_structure_needs_a_new_sweep_to_reuse_old_price_region():
    setup, _ = fixture()
    ledger = CampaignLedger()
    ledger.consume(campaign_setup(setup))
    different_h1 = campaign_setup(setup, identity="new", context="next-h1")
    assert ledger.check(different_h1) == "consumed_sweep"
    new = campaign_setup(
        replace(setup, inversion_time=setup.inversion_time + timedelta(minutes=10)),
        context="next-h1",
        sweep=setup.inversion_time + timedelta(minutes=5),
    )
    assert ledger.check(new) is None


@pytest.mark.parametrize("short", [False, True])
def test_full_sweep_leg_protection_uses_completed_bars_and_mirrors_directions(short):
    setup, series = fixture()
    start = series.bars[0].open_time
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=i * 5), 100, 103, lo, 101)
        for i, lo in enumerate([98, 94, 98, 98, 98])
    ]
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    setup = replace(
        setup,
        direction="short" if short else "long",
        inversion_time=bars[2].close_time,
        details=setup.details
        | dict(
            sweep=dict(known_at=bars[0].close_time),
            stop_regions=dict(regional=dict(low=98, high=102, known_at=bars[2].close_time)),
            regional_evidence=dict(components=[], original_atr=2),
        ),
    )
    protected = protect_setup(setup, bars, SPEC, include_pivot=False)
    region = protected.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (106 if short else 94)
    assert protected.details["atr_inversion"] == setup.details["atr_inversion"]
    future = replace(bars[-1], high=150, low=50)
    assert protect_setup(setup, bars[:-1] + [future], SPEC, include_pivot=False) == protected


def test_stop_protection_rejects_discontinuous_sweep_leg():
    setup, series = fixture()
    bars = list(series.bars)
    setup = replace(
        setup,
        inversion_time=bars[2].close_time,
        details=setup.details | dict(sweep=dict(known_at=bars[0].close_time)),
    )
    bars[1] = replace(bars[1], open_time=bars[1].open_time + timedelta(minutes=1))
    with pytest.raises(ValueError, match="contiguous"):
        protect_setup(setup, bars, SPEC)


def test_campaign_control_is_exact_and_lock_survives_take_profit_exit():
    setup, series = fixture()
    args = dict(
        maximum_positions=6, minimum_extension_r=1, be_mode="liquidity", stop_mode="regional"
    )
    from indicators.recent_ict_capacity import simulate as original

    assert simulate([setup], series, SPEC, Costs(), None, **args) == original(
        [setup], series, SPEC, Costs(), None, **args
    )
    bars = list(series.bars)
    bars[1] = replace(bars[1], high=110, close=109)
    first = campaign_setup(setup)
    second = campaign_setup(replace(setup, inversion_time=bars[2].open_time), identity="second")
    result = simulate(
        [first, second], CandleSeries(bars), SPEC, Costs(), None, campaign=True, **args
    )
    assert result["trades"][0]["exit_time"] == bars[1].close_time
    assert result["trade_count"] == 1
    assert result["entry_decisions"][1]["reason"] == "consumed_region"


def test_financial_rejection_does_not_consume_region():
    setup, series = fixture()
    first = campaign_setup(setup)
    later = campaign_setup(
        replace(setup, inversion_time=series.bars[2].open_time), identity="later"
    )
    # Too much margin at first open; next open permits the same unconsumed zone.
    bars = list(series.bars)
    bars[1] = replace(bars[1], open=10000, high=10001, low=9999, close=10000)
    expensive = replace(
        first,
        details=first.details
        | dict(
            stop_regions=dict(regional=dict(low=9998, high=10000, known_at=first.inversion_time))
        ),
    )
    out = simulate(
        [expensive, later],
        CandleSeries(bars),
        SPEC,
        Costs(),
        None,
        campaign=True,
        maximum_positions=6,
        minimum_extension_r=1,
        be_mode="liquidity",
        stop_mode="regional",
        margin_rate=1,
    )
    assert out["entry_decisions"][0]["reason"] == "insufficient_margin"
    assert out["entry_decisions"][1]["allowed"]


@pytest.mark.parametrize("short", [False, True])
def test_range_break_requires_completed_sweep_context_and_is_prefix_causal(short):
    setup, old = fixture()
    start = old.bars[0].open_time.replace(minute=0)
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), 100, 101, 99.5, 100)
        for i in range(24)
    ]
    bars[17] = replace(bars[17], low=98, close=100.2)
    bars[20] = replace(bars[20], high=104, close=103)
    contexts = [
        dict(
            observed_at=start + timedelta(hours=i),
            structure_known_at=start,
            direction="short" if short else "long",
        )
        for i in range(3)
    ]
    level = dict(
        id="day-extreme",
        side="high" if short else "low",
        price=101 if short else 99,
        known_at=bars[17].open_time,
        valid_until=bars[-1].close_time + timedelta(hours=1),
    )
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    signals = range_break_sources(bars, contexts, SPEC, [level])
    assert len(signals) == 1
    assert signals[0].inversion_time == bars[20].close_time
    assert signals[0].details["sweep"]["known_at"] == bars[17].close_time
    assert range_break_sources(bars[:21], contexts, SPEC, [level]) == signals
    future = replace(bars[-1], high=150, low=50)
    assert range_break_sources(bars[:-1] + [future], contexts, SPEC, [level]) == signals
    assert range_break_sources(bars, [], SPEC, [level]) == []
    assert range_break_sources(bars, contexts, SPEC, []) == []


def test_win_metric_treats_rounding_dust_as_breakeven_and_excludes_partial_month():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path("scripts").resolve()))
    from run_s04_refinement import summarize

    month = dict(
        partial_month=False,
        month="2025-01",
        net_account_r=1,
        observed_weekdays=1,
        zero_entry_days=0,
        entries=3,
        floor_breach=False,
        risk_violations=0,
        campaign_violations=0,
        margin_breach_bars=0,
    )
    monthly = [
        month,
        month | dict(month="2026-01"),
        month | dict(partial_month=True, month="2026-10"),
    ]
    base = dict(
        partial_month=False,
        exit_time="exit",
        risk_budget_money=100,
        quality_setup_flags=0,
        quality_holding_flags=0,
    )
    trades = [base | dict(pnl_money=pnl) for pnl in (100, -100, 1e-12)]
    trades.append(base | dict(pnl_money=100, partial_month=True))
    assert summarize("S04", monthly, trades)["net_win_rate"] == pytest.approx(1 / 3)


def test_confirmed_support_pivot_extends_sl_only_after_confirmation_and_not_across_gap():
    setup, old = fixture()
    start = old.bars[0].open_time
    bars = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), 100, 102, low, 101)
        for i, low in enumerate((99, 98, 94, 98, 99, 100, 98))
    ]

    def at(index, sweep_index):
        return replace(
            setup,
            inversion_time=bars[index].close_time,
            details=setup.details
            | dict(
                sweep=dict(known_at=bars[sweep_index].close_time),
                stop_regions=dict(regional=dict(low=98, high=102, known_at=bars[index].close_time)),
                regional_evidence=dict(components=[]),
            ),
        )

    before = protect_setup(at(3, 3), bars, SPEC)
    assert not any(
        c["name"] == "confirmed_m5_pivot" for c in before.details["regional_evidence"]["components"]
    )
    confirmed = protect_setup(at(6, 5), bars, SPEC)
    assert confirmed.details["stop_regions"]["regional"]["low"] == 94
    broken = bars[:5] + [replace(b, open_time=b.open_time + timedelta(hours=1)) for b in bars[5:]]
    updated = replace(
        at(6, 5),
        inversion_time=broken[6].close_time,
        details=at(6, 5).details | dict(sweep=dict(known_at=broken[5].close_time)),
    )
    assert protect_setup(updated, broken, SPEC).details["stop_regions"]["regional"]["low"] == 98


def test_fallback_h1_uses_confirmed_break_only_and_never_overrides_original_context():
    _, old = fixture()
    start = old.bars[0].open_time.replace(hour=0, minute=0)
    prices = [
        (100, 101, 98, 100),
        (100, 104, 99, 101),
        (101, 102, 96, 100),
        (100, 103, 99, 102),
        (102, 106, 100, 105),
        (105, 107, 101, 106),
    ]
    bars = [
        Candle("NAS100", "H1", start + timedelta(hours=i), *ohlc) for i, ohlc in enumerate(prices)
    ]
    original = [
        dict(observed_at=b.close_time, direction=None, structure_known_at=None) for b in bars
    ]
    broader = broader_context(bars, original, SPEC)
    assert all(c["direction"] is None for c in broader[:4])
    assert broader[4]["direction"] == "long"
    assert broader[4]["protected_level"] == 96
    assert broader_context(bars[:5], original[:5], SPEC) == broader[:5]
    original[4] = original[4] | dict(direction="short", structure_known_at=bars[4].close_time)
    assert broader_context(bars, original, SPEC)[4] == original[4]
