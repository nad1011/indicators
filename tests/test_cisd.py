from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles

from indicators.cisd import CisdRule, entry_reason, regionalize, scan


def sample(short=False):
    rows = [(100, 101, 99, 100)] * 16
    rows += [
        (100, 100.5, 98.8, 99),
        (99, 99.5, 97.5, 98),
        (98, 100.8, 97.4, 100.5),
        (99.9, 101, 99.6, 100.3),
        (100.3, 105, 100, 104),
    ]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    contexts = [
        dict(
            direction="short" if short else "long",
            observed_at=START + timedelta(hours=i),
            structure_known_at=START - timedelta(hours=1),
            protected_level=110 if short else 90,
        )
        for i in range(5)
    ]
    return bars, contexts


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("entry", ["direct", "retest"])
@pytest.mark.parametrize("required", [False, True])
def test_true_run_open_close_then_actual_signal(short, entry, required):
    bars, contexts = sample(short)
    result = scan(bars, contexts, SPEC, CisdRule(entry, required))
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    ev = s.details["cisd"]
    assert ev["delivery_run"]["first_close"] == bars[16].close_time
    assert ev["delivery_run"]["last_close"] == bars[17].close_time
    assert ev["delivery_run"]["level"] == 100
    assert ev["delivery_run"]["known_at"] == bars[17].close_time
    assert ev["confirmation_known_at"] == bars[18].close_time
    assert s.inversion_time == bars[18 if entry == "direct" else 19].close_time
    assert s.fvg_time is None and s.mss_time is None
    assert ev["region"]["known_at"] == bars[18].close_time
    assert s.details["atr_inversion"] == pytest.approx(27.7 / 14)
    child = regionalize(s, bars, SPEC)
    assert child.setup_id != s.setup_id
    assert child.stop_loss > 102.6 if short else child.stop_loss < 97.4
    assert child.details["regional_evidence"]["components"][0]["name"] == "delivery"
    text = entry_reason(child, 101.25)
    assert "CISD" in text and "101.25" in text and "open M5" in text
    assert "IFVG" not in text and "MSS" not in text
    assert ("bắt buộc" if required else "tham khảo") in text


def test_cisd_can_confirm_before_range_break_and_wick_alone_is_insufficient():
    bars, contexts = sample()
    assert bars[18].close < max(b.high for b in bars[12:18])
    assert len(scan(bars[:19], contexts, SPEC, CisdRule())["setups"]) == 1
    bars[18] = replace(bars[18], close=99.9)
    assert scan(bars[:19], contexts, SPEC, CisdRule())["setups"] == []


def test_run_is_first_open_not_last_opposing_open():
    bars, contexts = sample()
    bars[18] = replace(bars[18], close=99.9)
    assert bars[18].close > bars[17].open
    assert scan(bars[:19], contexts, SPEC, CisdRule())["setups"] == []


@pytest.mark.parametrize("closing,allowed", [(100.1, True), (100.099999, False)])
def test_exact_one_tick_close(closing, allowed):
    bars, contexts = sample()
    bars[18] = replace(bars[18], close=closing)
    assert bool(scan(bars[:19], contexts, SPEC, CisdRule())["setups"]) is allowed


def test_sweep_required_records_absence_and_rejects_direct():
    bars, contexts = sample()
    bars[18] = replace(bars[18], low=97.6)
    advisory = scan(bars[:19], contexts, SPEC, CisdRule())
    assert len(advisory["setups"]) == 1
    assert advisory["setups"][0].details["cisd"]["sweep"] is None
    assert "Không có sweep đủ gần" in entry_reason(advisory["setups"][0], 100.5)
    result = scan(bars[:19], contexts, SPEC, CisdRule("direct", True))
    assert not result["setups"]
    assert any(d["reason"] == "missing_recent_sweep" for d in result["decisions"])


def test_required_retest_can_wait_for_later_sweep():
    bars, contexts = sample()
    bars[18] = replace(bars[18], low=97.6)
    bars[20] = replace(bars[20], open=99.8, low=97.4, high=101, close=100.3)
    result = scan(bars, contexts, SPEC, CisdRule("retest", True))
    assert len(result["setups"]) == 1 and result["setups"][0].inversion_time == bars[20].close_time
    assert any(d["reason"] == "missing_recent_sweep" for d in result["decisions"])


def test_retest_cannot_use_confirmation_bar_and_future_never_changes_run():
    bars, contexts = sample()
    rule = CisdRule("retest")
    assert scan(bars[:19], contexts, SPEC, rule)["setups"] == []
    first = scan(bars[:20], contexts, SPEC, rule)["setups"]
    bars[-1] = replace(bars[-1], high=190, low=2, close=5)
    assert scan(bars, contexts, SPEC, rule)["setups"] == first


@pytest.mark.parametrize("delay,allowed", [(12, True), (13, False)])
def test_retest_expiry_is_twelve_bars(delay, allowed):
    bars, contexts = sample()
    rows = [(100.8, 101, 100.6, 100.8)] * (delay - 1) + [(99.9, 101, 99.6, 100.3)]
    bars = bars[:19] + candles(rows, "M5", bars[18].close_time)
    assert bool(scan(bars, contexts, SPEC, CisdRule("retest"))["setups"]) is allowed


def test_gap_cancels_retest_and_h1_opposed_or_stale_rejects():
    bars, contexts = sample()
    moved = bars[:19] + [
        replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[19:]
    ]
    result = scan(moved, contexts, SPEC, CisdRule("retest"))
    assert not result["setups"] and any(d["reason"] == "m5_gap" for d in result["decisions"])
    for state in ("opposed", "stale", "missing"):
        ctx = (
            [c | dict(direction="short") for c in contexts]
            if state == "opposed"
            else [c | dict(structure_known_at=START - timedelta(hours=25)) for c in contexts]
            if state == "stale"
            else contexts[:1]
        )
        assert scan(bars, ctx, SPEC, CisdRule())["setups"] == []


def test_prefix_setups_and_decisions_exact():
    bars, contexts = sample()
    rule = CisdRule("retest", True)
    full = scan(bars, contexts, SPEC, rule)
    for n in range(1, len(bars) + 1):
        got = scan(bars[:n], contexts, SPEC, rule)
        assert got["setups"] == [
            s for s in full["setups"] if s.inversion_time <= bars[n - 1].close_time
        ]
        assert got["decisions"] == [
            d for d in full["decisions"] if d["known_at"] <= bars[n - 1].close_time
        ]


def test_long_run_cannot_be_clipped_to_artificial_level():
    rows = [(120, 121, 119, 120)] * 16
    rows += [(120 - i, 121 - i, 118 - i, 119 - i) for i in range(13)]
    rows += [(107, 122, 106, 121)]
    bars = candles(rows, "M5")
    _, contexts = sample()
    result = scan(bars, contexts, SPEC, CisdRule())
    assert not result["setups"]
    assert any(d["reason"] == "delivery_run_too_long" for d in result["decisions"])


def test_invalid_rules_and_future_region_rejected():
    for args in [("limit", False), ("direct", 1)]:
        with pytest.raises(ValueError):
            CisdRule(*args)
    bars, contexts = sample()
    with pytest.raises(ValueError):
        scan(bars, contexts[::-1], SPEC, CisdRule())
    s = scan(bars, contexts, SPEC, CisdRule())["setups"][0]
    region = s.details["stop_regions"]["delivery"] | dict(known_at=bars[-1].close_time)
    s = replace(s, details=s.details | dict(stop_regions=dict(delivery=region)))
    with pytest.raises(ValueError):
        regionalize(s, bars, SPEC)


def test_two_sided_new_sweep_does_not_create_required_evidence():
    bars, contexts = sample()
    bars[18] = replace(bars[18], high=102)
    required = scan(bars[:19], contexts, SPEC, CisdRule("direct", True))
    assert not required["setups"]
    assert any(d["reason"] == "ambiguous_two_sided_sweep" for d in required["decisions"])
    advisory = scan(bars[:19], contexts, SPEC, CisdRule())
    assert len(advisory["setups"]) == 1 and advisory["setups"][0].details["cisd"]["sweep"] is None


def test_used_run_cannot_emit_again_after_direct_sweep_rejection():
    bars, contexts = sample()
    bars[18] = replace(bars[18], low=97.6)
    bars[19] = replace(bars[19], open=99.9, close=99.9)
    bars[20] = replace(bars[20], open=99.9, low=97.4, close=101.2)
    result = scan(bars, contexts, SPEC, CisdRule("direct", True))
    assert not result["setups"]
    assert any(d["reason"] == "delivery_run_already_used" for d in result["decisions"])


def test_doji_ends_run_and_retest_close_through_origin_cancels():
    bars, contexts = sample()
    bars[16] = replace(bars[16], close=100)
    s = scan(bars[:19], contexts, SPEC, CisdRule())["setups"][0]
    assert s.details["cisd"]["delivery_run"]["length"] == 1
    assert s.details["cisd"]["delivery_run"]["level"] == 99
    bars, contexts = sample()
    bars[19] = replace(bars[19], low=97, close=97.3)
    result = scan(bars[:20], contexts, SPEC, CisdRule("retest"))
    assert not result["setups"]
    assert any(d["reason"] == "delivery_close_invalidated" for d in result["decisions"])
