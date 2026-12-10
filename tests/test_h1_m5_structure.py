from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from indicators.domain import Candle, SymbolSpec
from indicators.h1_m5_structure import SignalRule, scan, structure_timeline

START = datetime(2026, 1, 5, tzinfo=UTC)
SPEC = SymbolSpec(tick_size=0.1)


def candles(rows, timeframe, start=START):
    step = timedelta(hours=1) if timeframe == "H1" else timedelta(minutes=5)
    return [Candle("NAS100", timeframe, start + i * step, *row) for i, row in enumerate(rows)]


def higher():
    return candles(
        [
            (95, 97, 93, 96),
            (96, 99, 92, 98),
            (98, 102, 90, 101),
            (101, 101.5, 94, 100),
            (100, 101, 95, 100),
            (100, 104, 99, 103),
        ],
        "H1",
    )


def lower():
    return candles(
        [(100.5, 101, 100, 100.5)] * 14 + [(99.4, 99.5, 98.5, 99), (99, 100.2, 98.9, 100.1)],
        "M5",
        START + timedelta(hours=6),
    )


def test_h1_confirmed_pivot_bos_and_protected_swing_are_causal():
    state = structure_timeline(higher(), SPEC)
    assert state[-2]["direction"] is None
    assert state[-1]["direction"] == "long"
    assert state[-1]["protected_level"] == 90
    assert state[-1]["structure_known_at"] == START + timedelta(hours=6)
    invalid = higher() + candles([(103, 104, 89, 89.5)], "H1", START + timedelta(hours=6))
    assert structure_timeline(invalid, SPEC)[-1]["direction"] == "short"


def test_future_h1_never_licenses_earlier_m5_and_future_prices_do_not_change_signals():
    data = lower()
    expected = scan(data, higher(), SPEC, SignalRule())
    assert len(expected["setups"]) == 1
    future = higher() + candles([(103, 1000, 1, 900)], "H1", START + timedelta(hours=8))
    assert scan(data, future, SPEC, SignalRule()) == expected
    missing_bos = scan(data, higher()[:-1], SPEC, SignalRule())
    assert missing_bos["setups"] == []
    setup = expected["setups"][0]
    assert setup.direction == "long" and setup.zone_low == 99.5 and setup.zone_high == 100
    assert setup.details["stop_regions"]["ifvg"]["low"] == 99.5
    assert setup.details["stop_regions"]["origin"]["low"] == 98.5


def test_h1_expiry_and_gap_do_not_forward_fill_direction():
    expired = [replace(b, open_time=b.open_time + timedelta(hours=9)) for b in lower()]
    assert scan(expired, higher(), SPEC, SignalRule(h1_hours=8))["setups"] == []
    gap = lower()[:14] + [
        replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in lower()[14:]
    ]
    assert scan(gap, higher(), SPEC, SignalRule())["setups"] == []


def test_sweep_can_be_recorded_without_becoming_mandatory_and_signals_are_not_tiered():
    raw = scan(lower(), higher(), SPEC, SignalRule(sweep_required=False))["setups"]
    assert len(raw) == 1 and raw[0].tier is None
    assert scan(lower(), higher(), SPEC, SignalRule(sweep_required=True))["setups"] == []


def test_multiple_live_fvg_zones_survive_and_do_not_reuse_inversions():
    data = lower()[:-1] + candles(
        [(98.6, 99, 98, 98.5), (98.5, 100.3, 98.4, 100.1), (100.1, 101, 99.9, 100.2)],
        "M5",
        lower()[-1].open_time,
    )
    signals = scan(data, higher(), SPEC, SignalRule())["setups"]
    assert len(signals) == 2
    assert len({s.details["stop_regions"]["ifvg"]["id"] for s in signals}) == 2
    assert len({s.inversion_time for s in signals}) == 1


def test_retest_waits_for_later_closed_reclaim_and_keeps_original_zone():
    tail = candles([(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time)
    result = scan(lower() + tail, higher(), SPEC, SignalRule(entry_mode="retest"))
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    assert setup.inversion_time == tail[0].close_time
    assert setup.details["original_inversion_time"] == lower()[-1].close_time
    assert setup.zone_low == 99.5 and setup.zone_high == 100


def test_pending_retest_cancels_when_structural_region_breaks():
    tail = candles([(100.1, 100.3, 99.2, 100.2)], "M5", lower()[-1].close_time)
    assert scan(lower() + tail, higher(), SPEC, SignalRule(entry_mode="retest"))["setups"] == []


def test_short_direction_matches_reflected_prices_without_future_level_access():
    def reflect(rows):
        return [
            replace(b, open=300 - b.open, high=300 - b.low, low=300 - b.high, close=300 - b.close)
            for b in rows
        ]

    long = scan(lower(), higher(), SPEC, SignalRule())["setups"][0]
    short = scan(reflect(lower()), reflect(higher()), SPEC, SignalRule())["setups"][0]
    assert short.direction == "short"
    assert short.zone_low == 300 - long.zone_high
    assert short.zone_high == 300 - long.zone_low
    assert short.entry == 300 - long.entry


def test_prefix_and_future_m5_perturbation_leave_earlier_decisions_unchanged():
    data = lower()
    expected = scan(data, higher(), SPEC, SignalRule())
    future = candles([(100.1, 1000, 1, 900)], "M5", data[-1].close_time)
    actual = scan(data + future, higher(), SPEC, SignalRule())
    assert actual["setups"][: len(expected["setups"])] == expected["setups"]
    assert actual["decisions"][: len(expected["decisions"])] == expected["decisions"]


def test_pending_retest_is_not_an_executable_decision():
    result = scan(lower(), higher(), SPEC, SignalRule(entry_mode="retest"))
    assert not any(d["allowed"] for d in result["decisions"])
    assert result["decisions"][-1]["stage"] == "waiting_retest"
    tail = candles([(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time)
    ready = scan(lower() + tail, higher(), SPEC, SignalRule(entry_mode="retest"))
    assert sum(d["allowed"] for d in ready["decisions"]) == 1
    assert ready["decisions"][-1]["stage"] == "entry"


@pytest.mark.parametrize("field,value", [("sweep_required", "false"), ("h1_hours", True)])
def test_rule_rejects_ambiguous_types(field, value):
    with pytest.raises(ValueError):
        SignalRule(**{field: value})


def test_wrong_timeframe_and_duplicate_bar_times_are_rejected():
    with pytest.raises(ValueError):
        scan(higher(), lower(), SPEC, SignalRule())
    with pytest.raises(ValueError):
        scan(lower() + [lower()[-1]], higher(), SPEC, SignalRule())


def test_gap_recovery_requires_a_new_completed_h1_observation():
    later = [replace(b, open_time=b.open_time + timedelta(hours=2)) for b in lower()]
    assert scan(lower()[:14] + later, higher(), SPEC, SignalRule())["setups"] == []


def test_gap_cancels_pending_retest_with_evidence():
    tail = candles(
        [(100.1, 100.3, 99.9, 100.2)], "M5", lower()[-1].close_time + timedelta(minutes=5)
    )
    result = scan(lower() + tail, higher(), SPEC, SignalRule(entry_mode="retest"))
    assert result["decisions"][-1]["reasons"] == ["m5_gap_retest_cancelled"]
    assert result["gap_events"][0]["observed_at"] == tail[0].open_time


def test_required_sweep_records_real_wick_and_two_sided_rejection_is_ambiguous():
    data = lower()
    data[2] = replace(data[2], high=103, low=98)
    data[7] = replace(data[7], low=97.8)
    result = scan(data, higher(), SPEC, SignalRule(sweep_required=True))
    assert len(result["setups"]) == 1
    assert result["setups"][0].details["stop_regions"]["sweep"]["low"] == 97.8
    ambiguous = data[:]
    # Ambiguity is recorded on the inversion bar; neither side licenses entry.
    ambiguous[-1] = replace(ambiguous[-1], high=103.2, low=97.7)
    result = scan(ambiguous, higher(), SPEC, SignalRule())
    assert result["setups"] == []
    assert "ambiguous_two_sided_sweep" in result["decisions"][-1]["reasons"]


@pytest.mark.parametrize("delay,expected", [(5, True), (6, False)])
def test_original_zone_expires_only_after_declared_boundary(delay, expected):
    data = lower()[:-1]
    data += candles(
        [(99, 99.5, 98.9, 99)] * delay + [(99, 100.2, 98.9, 100.1)], "M5", data[-1].close_time
    )
    result = scan(data, higher(), SPEC, SignalRule(zone_bars=6))
    assert any(s.fvg_time == lower()[14].close_time for s in result["setups"]) is expected


def test_exact_one_tick_bos_at_nas100_price_scale():
    from decimal import Decimal

    offset = Decimal("14900.2") - Decimal("102")

    def shifted(value):
        return float(Decimal(str(value)) + offset)

    data = [
        replace(
            b,
            open=shifted(b.open),
            high=shifted(b.high),
            low=shifted(b.low),
            close=shifted(b.close),
        )
        for b in higher()
    ]
    data[-1] = replace(data[-1], close=14900.3)
    assert structure_timeline(data, SPEC)[-1]["direction"] == "long"
