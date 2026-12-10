from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_trend_structure import contexts


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [
        (100, 101, 97, 100),
        (100, 101, 99, 100),
        (100, 101, 99, 100),
        (98, 100.5, 96, 100),
        (100, 102, 98, 101.5),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_confirmed_pivot_sweep_needs_later_hold_break_and_protects_full_leg(short):
    from indicators.sweep_reversal import ReversalRule, scan

    bars = sample(short)
    result = scan(bars, contexts(short), SPEC, ReversalRule())
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.direction == ("short" if short else "long")
    assert s.inversion_time == bars[-1].close_time
    assert scan(bars[:-1], contexts(short), SPEC, ReversalRule())["setups"] == []
    region = s.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (104 if short else 96)
    sweep = s.details["sweep"]
    assert sweep["pivot"]["known_at"] <= bars[-2].open_time
    assert sweep["pivot"]["pivot_time"] == bars[14].close_time
    assert s.details["m5_structure"]["protected"]["formed_at"] == bars[-2].close_time


def test_prefix_and_future_extremes_do_not_rewrite_setup_or_dispositions():
    from indicators.sweep_reversal import ReversalRule, scan

    bars = sample()
    future = candles([(101.5, 999, 1, 102)], "M5", start=bars[-1].close_time)
    prefix = scan(bars, contexts(), SPEC, ReversalRule())
    full = scan(bars + future, contexts(), SPEC, ReversalRule())
    assert prefix["setups"] == full["setups"]
    assert prefix["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


@pytest.mark.parametrize("mode", ["gap", "breach", "expiry", "trend"])
def test_pending_reversal_cancellation_never_retries_consumed_pivot(mode):
    from indicators.sweep_reversal import ReversalRule, scan

    bars = sample()
    ctx = contexts()
    if mode == "gap":
        bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    elif mode == "breach":
        bars[-1] = replace(bars[-1], low=95)
    elif mode == "expiry":
        bars = bars[:-1] + candles(
            [(100, 100.5, 98, 100)] * 3 + [(100, 102, 98, 101.5)], "M5", start=bars[-1].open_time
        )
    else:
        ctx += [dict(ctx[-1], observed_at=bars[-1].close_time, slope_direction="short")]
        ctx.sort(key=lambda c: c["observed_at"])
    assert scan(bars, ctx, SPEC, ReversalRule())["setups"] == []


def test_weak_first_penetration_consumes_pivot_and_two_sided_sweep_rejected():
    from indicators.sweep_reversal import ReversalRule, scan

    bars = sample()
    bars[-2] = replace(bars[-2], open=99.9)
    follow = candles([(98, 100.5, 96, 100), (100, 102, 98, 101.5)], "M5", start=bars[-1].close_time)
    assert scan(bars + follow, contexts(), SPEC, ReversalRule())["setups"] == []
    both = sample()
    both[14] = replace(both[14], high=103)
    both[-2] = replace(both[-2], high=104)
    result = scan(both, contexts(), SPEC, ReversalRule())
    assert result["setups"] == []
    assert any(d["reason"] == "two_sided_penetration" for d in result["decisions"])


def test_location_and_declared_context_modes():
    from indicators.sweep_reversal import ReversalRule, scan

    bars = sample()
    assert scan(bars, contexts(), SPEC, ReversalRule("slope", True))["setups"]
    far = [c | dict(ema20=90) for c in contexts()]
    assert not scan(bars, far, SPEC, ReversalRule("slope", True))["setups"]
    wrong = [c | dict(dual_direction="short") for c in contexts()]
    assert not scan(bars, wrong, SPEC, ReversalRule("dual"))["setups"]
    fvg = [c | dict(direction="long") for c in contexts()]
    assert scan(bars, fvg, SPEC, ReversalRule("fvg"))["setups"]
    with pytest.raises(ValueError):
        ReversalRule("unknown")


def test_reentry_needs_new_reversal_extrema_after_previous_fill():
    from indicators.structure_campaign import StructureCampaignLedger
    from indicators.sweep_reversal import ReversalRule, scan

    first = scan(sample(), contexts(), SPEC, ReversalRule())["setups"][0]
    ledger = StructureCampaignLedger()
    ledger.consume(first)
    later = replace(
        first, inversion_time=first.inversion_time + timedelta(hours=1), setup_id="later"
    )
    assert ledger.check(later) == "consumed_evidence"
    event = first.details["m5_structure"]
    clock = later.inversion_time - timedelta(minutes=5)
    new = event | dict(
        id="new",
        known_at=later.inversion_time,
        protected=dict(formed_at=clock),
        broken=dict(formed_at=clock),
    )
    later = replace(
        later,
        details=later.details
        | dict(m5_structure=new, campaign_evidence=dict(id="new-pivot", known_at=clock)),
    )
    assert ledger.check(later) is None
    assert ledger.check_live(later, [dict(setup=first)]) == "live_region_overlap"
