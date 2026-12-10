from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_opening_range import sample

from indicators.domain import canonical_json
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as parents_scan


def fixture(short=False, origin=False):
    bars, _ = sample(short)
    extra = [(102.9, 104.2, 100.8, 102.7)] if origin else []
    extra += [(102, 104, 101.5, 103), (103, 105, 101.5, 104)]
    later = candles(extra, "M5", start=bars[-1].close_time)
    if short:
        later = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in later
        ]
    bars += later
    parents = parents_scan(bars, [], SPEC, RangeRule(entry="retest"))
    assert len(parents["setups"]) == 1
    return bars, parents


@pytest.mark.parametrize("short", [False, True])
def test_local_union_does_not_include_old_opposite_range_but_retains_tokens(short):
    from indicators.opening_local_protection import LocalRule, scan

    bars, parents = fixture(short)
    parent = parents["setups"][0]
    out = scan(parents["setups"], parents["decisions"], bars, [], SPEC, LocalRule())
    child = out["setups"][0]
    region = child.details["stop_regions"]["regional"]
    assert region["low"] == (96 if short else 101.5)
    assert region["high"] == (98.5 if short else 104)
    assert child.details["m5_structure"] == parent.details["m5_structure"]
    assert child.details["atr_inversion"] == parent.details["atr_inversion"]
    assert child.details["campaign_evidence"]["id"] == parent.details["campaign_evidence"]["id"]
    assert child.setup_id != parent.setup_id


@pytest.mark.parametrize("short", [False, True])
def test_origin_and_exact_one_hold_wick_equality_original_atr_tokens(short):
    from indicators.opening_local_protection import LocalRule, scan

    bars, parents = fixture(short, True)
    parent = parents["setups"][0]
    out = scan(parents["setups"], parents["decisions"], bars, [], SPEC, LocalRule(hold=True))
    child = out["setups"][0]
    assert child.inversion_time == bars[-1].close_time
    region = child.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (99.2 if short else 100.8)
    assert child.details["local_protection"]["origin"]["known_at"] == bars[-3].close_time
    assert child.details["atr_inversion"] == parent.details["atr_inversion"]
    assert child.details["m5_structure"] == parent.details["m5_structure"]
    changed = bars.copy()
    changed[-1] = replace(bars[-1], high=98.6) if short else replace(bars[-1], low=101.4)
    assert not scan(
        parents["setups"], parents["decisions"], changed, [], SPEC, LocalRule(hold=True)
    )["setups"]
    prefix = scan(
        parents["setups"], parents["decisions"], bars[:-1], [], SPEC, LocalRule(hold=True)
    )
    assert not prefix["setups"]
    assert canonical_json(prefix["decisions"]) == canonical_json(
        [d for d in out["decisions"] if d["known_at"] <= bars[-2].close_time]
    )


def test_weak_hold_no_retry_gap_and_closed_h1():
    from indicators.opening_local_protection import LocalRule, scan

    bars, parents = fixture()
    rule = LocalRule(hold=True, h1=True)
    context = dict(
        observed_at=bars[-1].close_time.replace(minute=0, second=0, microsecond=0),
        slope_direction="long",
    )
    out = scan(parents["setups"], parents["decisions"], bars, [context], SPEC, rule)
    assert out["setups"]
    future = dict(observed_at=bars[-1].close_time + timedelta(hours=1), slope_direction="short")
    assert canonical_json(out) == canonical_json(
        scan(parents["setups"], parents["decisions"], bars, [context, future], SPEC, rule)
    )
    assert not scan(parents["setups"], parents["decisions"], bars, [future], SPEC, rule)["setups"]
    weak = bars.copy()
    weak[-1] = replace(weak[-1], open=104, close=104)
    strong = candles([(104, 107, 103, 106)], "M5", start=weak[-1].close_time)
    assert not scan(
        parents["setups"], parents["decisions"], weak + strong, [], SPEC, LocalRule(hold=True)
    )["setups"]
    gapped = bars.copy()
    gapped[-1] = replace(gapped[-1], open_time=gapped[-1].open_time + timedelta(minutes=5))
    assert not scan(
        parents["setups"], parents["decisions"], gapped, [], SPEC, LocalRule(hold=True)
    )["setups"]


def test_policy_validation():
    from indicators.opening_local_protection import LocalRule

    assert LocalRule().target_r == 2.25 and LocalRule().cash_only is False
    with pytest.raises(ValueError):
        LocalRule(h1=True)
    with pytest.raises(ValueError):
        LocalRule(hold=1)
