from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_protected_additions_account import fixture
from test_structure_campaign import tagged

from indicators.domain import SymbolSpec
from indicators.minute_pullback import Minute
from indicators.research import Costs


def source(short=False):
    setup, m5 = fixture()
    setup = tagged(setup, setup.inversion_time)
    low, high = (101, 103) if short else (97, 99)
    region = dict(low=low, high=high, known_at=setup.inversion_time)
    return replace(
        setup,
        direction="short" if short else "long",
        details=setup.details
        | dict(
            region_buffer_atr=0.25,
            atr_inversion=1,
            pullback_price=101 if short else 99,
            stop_regions=dict(regional=region),
            campaign_region=region,
        ),
    ), m5


def minutes(rows, start):
    return [Minute("NAS100", start + timedelta(minutes=i), *r, 0) for i, r in enumerate(rows)]


def run(setups, bars, m5, **kwargs):
    from indicators.minute_pullback_account import simulate

    return simulate(
        setups,
        bars,
        m5,
        SPEC,
        Costs(),
        None,
        start=bars[0].open_time,
        end=bars[-1].close_time,
        **kwargs,
    )


@pytest.mark.parametrize("short", [False, True])
def test_wick_touch_does_not_fill_but_later_observed_open_does_with_actual_risk(short):
    setup, m5 = source(short)
    rows = [(100, 101, 98, 100), (98.8, 99.2, 98.4, 99)]
    if short:
        rows = [(200 - o, 200 - low, 200 - h, 200 - c) for o, h, low, c in rows]
    bars = minutes(rows, setup.inversion_time)
    out = run([setup], bars, m5)
    assert out["trade_count"] == 1
    t = out["trades"][0]
    assert t["entry_time"] == bars[1].open_time
    assert t["entry_price"] == (101.2 if short else 98.8)
    assert t["entry_risk_budget_money"] == 100
    assert t["planned_risk_money"] <= 100 + 1e-8
    assert t["entry_risk_budget_money"] == 0.01 * t["entry_equity"]
    assert out["entry_decisions"][-1]["allowed"]


def test_no_future_intraminute_price_or_profit_funds_this_open_admission():
    setup, m5 = source()
    first = minutes([(98.8, 99.2, 98.4, 99)], setup.inversion_time)
    low_case = run([setup], first, m5)["trades"][0]
    high_case = run([setup], [replace(first[0], high=999)], m5)["trades"][0]
    assert high_case["entry_equity"] == low_case["entry_equity"]
    assert high_case["lots"] == low_case["lots"]
    assert high_case["entry_price"] == low_case["entry_price"]


def test_one_pending_full_region_old_order_priority_and_no_retry_after_denial():
    setup, m5 = source()
    other = replace(setup, setup_id="other", details=setup.details | dict(execution_priority="zzz"))
    setup = replace(setup, details=setup.details | dict(execution_priority="aaa"))
    bars = minutes([(100, 101, 99.5, 100), (98.8, 99.2, 98.4, 99)], setup.inversion_time)
    out = run([setup, other], bars, m5)
    assert out["trade_count"] == 1
    assert out["trades"][0]["setup"].setup_id == setup.setup_id
    assert any(d["reason"] == "pending_region_overlap" for d in out["entry_decisions"])
    # Open beyond structural stop cancels the one order; later recovery cannot retry it.
    bad = minutes([(96, 99.5, 95, 98), (98.8, 99.2, 98.4, 99)], setup.inversion_time)
    out = run([setup], bad, m5)
    assert out["trade_count"] == 0
    assert len(out["entry_decisions"]) == 1


@pytest.mark.parametrize("kind", ["expiry", "gap"])
def test_exact_expiry_and_native_gap_cancel_pending_without_phantom_fills(kind):
    setup, m5 = source()
    bars = minutes([(100, 101, 99.5, 100)] * 30 + [(98.8, 99.2, 98.4, 99)], setup.inversion_time)
    if kind == "gap":
        bars = [bars[0], replace(bars[-1], open_time=bars[0].close_time + timedelta(minutes=1))]
    out = run([setup], bars, m5)
    assert out["trade_count"] == 0
    assert any(
        d["reason"] == ("order_expired" if kind == "expiry" else "native_minute_gap")
        for d in out["entry_decisions"]
    )


def test_stop_first_and_gap_loss_do_not_hide_budget_breach_or_floor():
    setup, m5 = source()
    both = minutes([(98.8, 120, 96, 100)], setup.inversion_time)
    out = run([setup], both, m5)
    assert out["trades"][0]["exit_reason"] == "stop_loss"
    assert out["balance"] < 10000
    gap = minutes([(98.8, 99, 98, 98.5), (90, 91, 89, 90)], setup.inversion_time)
    gap[1] = replace(gap[1], open_time=gap[1].open_time + timedelta(minutes=1))
    out = run([setup], gap, m5)
    assert out["trades"][0]["exit_reason"] == "gap_stop_loss"
    assert out["trades"][0]["pnl_money"] < -100
    assert out["realized_loss_budget_violations"] == 1
    assert out["equity_book"][-1]["time"] == gap[1].open_time
    assert out["equity_book"][-1]["kind"] == "open_gap_exit"
    assert out["equity_book"][-1]["equity"] == out["equity"]


def test_market_control_and_actual_closed_financing_and_cash_accounting():
    setup, m5 = source()
    bars = minutes([(100, 101, 99.5, 100), (100, 120, 99.5, 110)], setup.inversion_time)
    out = run([setup], bars, m5, mode="market", campaign=False)
    assert out["trades"][0]["entry_time"] == setup.inversion_time
    assert out["trades"][0]["exit_reason"] == "take_profit"
    assert abs(10000 + sum(t.get("pnl_money", 0) for t in out["trades"]) - out["balance"]) < 1e-8


def test_historical_spread_floor_controls_executable_threshold_and_fees_budget():
    from indicators.minute_pullback_account import simulate

    setup, m5 = source()
    spec = SymbolSpec(**{k: getattr(SPEC, k) for k in SPEC.__dataclass_fields__} | dict(point=0.01))
    costs = Costs(
        "the5ers_historical_spread",
        use_historical_spread=True,
        slippage_points=0.1,
        commission_per_lot=0.5,
    )
    bars = minutes([(98.8, 99, 98, 98.8), (97.2, 99, 97.1, 98)], setup.inversion_time)
    out = simulate(
        [setup], bars, m5, spec, costs, None, start=bars[0].open_time, end=bars[-1].close_time
    )
    t = out["trades"][0]
    assert t["entry_time"] == bars[1].open_time
    assert t["entry_price"] == pytest.approx(97.2 + 1.52 + 0.1)
    assert t["budget_points"] == pytest.approx(t["gross_risk_points"] + 0.1 + 0.5)
    assert t["planned_risk_money"] <= t["entry_risk_budget_money"] + 1e-8


def test_live_overlap_remains_blocked_and_delayed_fill_is_consumed_permanently():
    setup, m5 = source()
    bars = minutes([(98.8, 99.2, 98.4, 99), (98.8, 99.2, 98.4, 99)], setup.inversion_time)
    clock = bars[1].open_time
    event = dict(
        id="new", known_at=clock, broken=dict(formed_at=clock), protected=dict(formed_at=clock)
    )
    second = replace(
        setup,
        setup_id="second",
        inversion_time=clock,
        details=setup.details
        | dict(m5_structure=event, campaign_evidence=dict(id="fresh", known_at=clock)),
    )
    out = run([setup, second], bars, m5)
    assert out["trade_count"] == 1
    assert out["entry_decisions"][-1]["reason"] == "live_region_overlap"


def test_be_uses_actual_fill_and_prior_separate_close_and_never_backdates_delayed_observation():
    from test_h1_m5_account import candles

    from indicators.minute_pullback_account import manage_close
    from indicators.research_search import CandleSeries

    setup, _ = source()
    rows = [(101, 103, 100, 102)] * 6 + [(102, 104, 99, 100)]
    bars = candles(rows, "M5", start=setup.inversion_time)
    m5 = CandleSeries(bars)
    state = dict(
        setup=setup,
        sign=1,
        entry_time=setup.inversion_time,
        entry_price=98,
        initial_stop=96,
        active_stop=96,
        stop_kind="stop_loss",
        entry_index=0,
        costs=Costs(),
        commission_points=0,
        financing_points=0,
        financing_reserve_points=0,
        prior_closed_above_one_r=False,
        continuation_zones=[],
        management_updates=[],
        swap=None,
    )
    manage_close(state, m5, 6, SPEC)
    assert not state["prior_closed_above_one_r"]  # Actual close100 is exactly1R from98/96.
    assert state["active_stop"] == 96
    state["prior_closed_above_one_r"] = True
    observation = Minute(
        "NAS100", bars[-1].close_time + timedelta(minutes=2), 101, 102, 100, 101, 0
    )
    manage_close(state, m5, 6, SPEC, observation=observation)
    assert state["active_stop"] == 98
    assert state["management_updates"][-1]["armed_at"] == observation.open_time


def test_realized_gap_loss_blocks_new_entry_at_floor_and_is_never_erased():
    setup, m5 = source()
    bars = minutes([(98.8, 99, 98, 98.5), (60, 61, 59, 60)], setup.inversion_time)
    second = replace(
        setup,
        setup_id="second",
        inversion_time=bars[1].open_time,
        details=setup.details
        | dict(
            stop_regions=dict(regional=dict(low=58, high=60, known_at=bars[1].open_time)),
            pullback_price=61,
        ),
    )
    out = run([setup, second], bars, m5, campaign=False)
    assert out["trade_count"] == 1
    assert out["entry_decisions"][-1]["reason"] == "initial_floor_admission"
    assert out["minimum_equity_bound"] < 9000
    assert out["realized_loss_budget_violations"] == 1


def test_intraminute_profit_cannot_fund_another_entry_at_same_open():
    setup, m5 = source()
    second = replace(
        setup, setup_id="second", details=setup.details | dict(execution_priority="zzz")
    )
    bars = minutes([(98.8, 120, 98, 110)], setup.inversion_time)
    out = run([setup, second], bars, m5, campaign=False)
    assert out["trade_count"] == 1
    assert out["entry_decisions"][-1]["reason"] == "same_time_opportunity"
    assert out["trades"][0]["entry_equity"] == 10000


def test_closed_region_stays_consumed_until_both_new_extrema_form_after_actual_fill():
    setup, m5 = source()
    bars = minutes(
        [(100, 101, 99.5, 100), (98.8, 120, 98, 110), (98.8, 99.2, 98.4, 99)], setup.inversion_time
    )
    clock = bars[2].open_time
    event = dict(
        id="new",
        known_at=clock,
        broken=dict(formed_at=bars[1].open_time),
        protected=dict(formed_at=bars[1].open_time),
    )
    second = replace(
        setup,
        setup_id="second",
        inversion_time=clock,
        details=setup.details
        | dict(m5_structure=event, campaign_evidence=dict(id="new", known_at=clock)),
    )
    out = run([setup, second], bars, m5)
    assert out["trade_count"] == 1
    assert out["entry_decisions"][-1]["reason"] == "consumed_region"
    event = event | dict(broken=dict(formed_at=clock), protected=dict(formed_at=clock))
    second = replace(second, details=second.details | dict(m5_structure=event))
    assert run([setup, second], bars, m5)["trade_count"] == 2
