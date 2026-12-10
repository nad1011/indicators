from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC, candles


def sample(short=False, start=None):
    rows = [(100, 100.4, 99.6, 100 + (-0.2 if i % 2 else 0.2)) for i in range(20)]
    rows += [(97, 97.2, 96, 96.5), (96.5, 97.5, 96.2, 97.3)]
    bars = candles(rows, "M5", **(dict(start=start) if start else {}))
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


@pytest.mark.parametrize("short", [False, True])
def test_mirrored_stretch_frozen_reference_complete_stop_real_structure_and_prefix(short):
    from indicators.value_reversion import ValueRule, scan

    bars = sample(short)
    result = scan(bars, SPEC, ValueRule())
    assert len(result["setups"]) == 1
    setup = result["setups"][0]
    stretch = setup.details["value_stretch"]
    assert stretch["mean"] == pytest.approx(100)
    assert stretch["std"] == pytest.approx(0.2)
    assert setup.details["atr_inversion"] == pytest.approx(0.8)
    region = setup.details["stop_regions"]["regional"]
    assert (region["low"], region["high"]) == ((102.5, 104) if short else (96, 97.5))
    assert setup.stop_loss == pytest.approx(104.2 if short else 95.8)
    assert setup.details["m5_structure"]["protected"]["formed_at"] == bars[-2].close_time
    future = candles([(100, 110, 90, 100)], "M5", start=bars[-1].close_time)
    full = scan(bars + future, SPEC, ValueRule())
    assert result["setups"] == full["setups"][:1]
    assert result["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= bars[-1].close_time
    ]


def test_one_source_per_stretch_even_after_another_confirming_close():
    from indicators.value_reversion import ValueRule, scan

    bars = sample()
    future = candles(
        [(97.3, 97.8, 97.1, 97.7), (97.7, 98.2, 97.6, 98)], "M5", start=bars[-1].close_time
    )
    assert len(scan(bars + future, SPEC, ValueRule())["setups"]) == 1


def test_timeout_locks_episode_until_frozen_value_reached():
    from indicators.value_reversion import ValueRule, scan

    bars = sample()[:-1]
    later = candles(
        [(96.5, 97.2, 96.1, 96.6)] * 4 + [(96.6, 98, 96.4, 97.8), (97.8, 100.3, 97.7, 100.1)],
        "M5",
        start=bars[-1].close_time,
    )
    out = scan(bars + later, SPEC, ValueRule())
    assert not out["setups"]
    assert any(d["reason"] == "confirmation_expired" for d in out["decisions"])
    assert any(d["reason"] == "episode_value_reset" for d in out["decisions"])


def test_missing_bar_erases_reference_and_pending_episode():
    from indicators.value_reversion import ValueRule, scan

    bars = sample()
    bars[-1] = replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))
    assert not scan(bars, SPEC, ValueRule())["setups"]


@pytest.mark.parametrize(
    "clock", [datetime(2026, 1, 5, 12, 50, tzinfo=UTC), datetime(2026, 7, 6, 11, 50, tzinfo=UTC)]
)
def test_cash_clock_uses_new_york_dst_and_real_cash_bar(clock):
    from indicators.value_reversion import ValueRule, scan

    assert scan(sample(start=clock), SPEC, ValueRule(cash_only=True))["setups"]
    assert not scan(sample(start=clock - timedelta(hours=2)), SPEC, ValueRule(cash_only=True))[
        "setups"
    ]


def test_long_only_and_target_room_at_source_close_are_explicit_dispositions():
    from indicators.value_reversion import ValueRule, scan

    assert not scan(sample(True), SPEC, ValueRule(long_only=True))["setups"]
    out = scan(sample(), SPEC, ValueRule(target_r=2.25))
    assert not out["setups"]
    assert any(d["reason"] == "insufficient_reference_value_room" for d in out["decisions"])


def test_actual_open_must_have_room_for_entire_rounded_target():
    from indicators.research import Costs
    from indicators.value_reversion import ValueRule, scan
    from indicators.value_reversion_account import initialize

    setup = scan(sample(), SPEC, ValueRule())["setups"][0]
    first = candles([(97.1, 97.5, 97, 97.2)], "M5", start=setup.inversion_time)[0]
    allowed = initialize(setup, first, SPEC, Costs(), None, target_r=1.5, stop_mode="regional")
    assert allowed["initial_target"] <= setup.details["value_stretch"]["mean"]
    with pytest.raises(ValueError, match="insufficient_executable_value_room"):
        initialize(
            setup,
            replace(first, open=99, high=99.5, low=98, close=99),
            SPEC,
            Costs(),
            None,
            target_r=1.5,
            stop_mode="regional",
        )


def test_account_room_denial_is_explicit_and_has_no_retry_after_open_recovers():
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.value_reversion import ValueRule, scan
    from indicators.value_reversion_account import simulate

    bars = sample()
    setup = scan(bars, SPEC, ValueRule())["setups"][0]
    future = candles([(99, 99.5, 98, 99), (97.1, 99, 97, 98)], "M5", start=setup.inversion_time)
    out = simulate(
        [setup],
        CandleSeries(bars + future),
        SPEC,
        Costs(),
        None,
        campaign=True,
        target_r=1.5,
        stop_mode="regional",
        minimum_extension_r=1,
        be_mode="liquidity",
    )
    assert not out["trades"]
    assert len(out["entry_decisions"]) == 1
    assert out["entry_decisions"][0]["reason"] == "insufficient_executable_value_room"


def test_cash_entry_at_1600_is_denied_even_if_source_previously_confirmed():
    from indicators.research import Costs
    from indicators.value_reversion import ValueRule, scan
    from indicators.value_reversion_account import initialize

    setup = scan(sample(), SPEC, ValueRule())["setups"][0]
    setup = replace(setup, details=setup.details | dict(value_rule=ValueRule(cash_only=True)))
    first = candles([(97.1, 97.5, 97, 97.2)], "M5", start=datetime(2026, 1, 5, 21, tzinfo=UTC))[0]
    with pytest.raises(ValueError, match="outside_cash_entry_window"):
        initialize(setup, first, SPEC, Costs(), None, target_r=1.5, stop_mode="regional")


def test_value_wick_before_confirmation_consumes_attempt_until_close_reset():
    from indicators.value_reversion import ValueRule, scan

    bars = sample()[:-1]
    future = candles(
        [(96.5, 100.1, 96.2, 97.3), (97.3, 97.6, 97.1, 97.4)], "M5", start=bars[-1].close_time
    )
    out = scan(bars + future, SPEC, ValueRule())
    assert not out["setups"]
    assert any(d["reason"] == "value_touched_before_confirmation" for d in out["decisions"])


def test_cash_close_does_not_erase_unresolved_stretch_episode():
    from indicators.value_reversion import ValueRule, scan

    bars = sample(start=datetime(2026, 1, 5, 19, 15, tzinfo=UTC))[:-1]
    future = candles([(96.5, 97.2, 96.2, 96.6)] * 4, "M5", start=bars[-1].close_time)
    out = scan(bars + future, SPEC, ValueRule(cash_only=True))
    assert any(d["reason"] == "confirmation_expired" for d in out["decisions"])
    assert not any(d["reason"] == "cash_window_cleared_episode" for d in out["decisions"])


def test_intrabar_exited_position_still_counts_in_margin_bound():
    from indicators.research import Costs
    from indicators.research_search import CandleSeries
    from indicators.value_reversion import ValueRule, scan
    from indicators.value_reversion_account import simulate

    bars = sample()
    setup = scan(bars, SPEC, ValueRule())["setups"][0]
    future = candles([(97.1, 9999, 97, 99)], "M5", start=setup.inversion_time)
    out = simulate(
        [setup],
        CandleSeries(bars + future),
        SPEC,
        Costs(),
        None,
        campaign=True,
        target_r=1.5,
        stop_mode="regional",
        minimum_extension_r=1,
        be_mode="liquidity",
    )
    assert out["trades"][0]["exit_reason"] == "take_profit"
    assert out["margin_breach_bars"] == 1
    assert out["maximum_margin_money"] > out["equity"]
