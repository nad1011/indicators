from copy import deepcopy
from datetime import UTC, datetime

import pytest

from indicators.domain import Setup
from indicators.research import Costs
from indicators.trade_journal_report import journal, trade_note


def stamp(month, day=1, hour=10):
    return datetime(2026, month, day, hour, tzinfo=UTC)


def trade(ident, entered, exited, pnl, reason="take_profit"):
    return dict(
        setup=dict(
            setup_id=ident,
            direction="long",
            inversion_time=entered,
            zone_low=98.5,
            zone_high=99.5,
            sweep_time=None,
            details=dict(
                h1_structure=dict(direction="long", structure_known_at=entered),
                stop_regions=dict(ifvg=dict(low=98, high=99, known_at=entered)),
            ),
        ),
        entry_time=entered,
        exit_time=exited,
        entry_price=100,
        initial_stop=98,
        initial_target=104.5,
        active_stop=98,
        active_target=104.5,
        exit_price=104.5 if reason == "take_profit" else 98,
        exit_reason=reason if exited else None,
        pnl_money=pnl,
        net_r=pnl / 100 if pnl is not None else None,
        sign=1,
        lots=1,
        entry_equity=10000,
        entry_risk_budget_money=100,
        planned_risk_money=100,
        gross_risk_points=2,
        initial_gross_rr=2.25,
        stop_region=dict(low=98, high=99, known_at=entered),
        buffer=0.1,
        financing_points=0,
        financing_reserve_points=0,
        commission_points=0,
        costs=dict(slippage_points=0, use_historical_spread=True),
        management_updates=[],
        partial_fills=[],
        uncertain=False,
        path=[],
    )


def test_monthly_profit_uses_exit_month_and_keeps_zero_months_and_floating():
    trades = [
        trade("win", stamp(1, 30), stamp(2, 2), 100),
        trade("loss", stamp(1, 31), stamp(1, 31, 11), -50, "stop_loss"),
        trade("open", stamp(1, 31, 12), None, None),
    ]
    result = dict(
        initial_equity=10000,
        balance=10050,
        equity=10045,
        trades=trades,
        equity_book=[
            dict(time=stamp(1, 31, 23), balance=9950, equity=10020),
            dict(time=stamp(2, 28, 23), balance=10050, equity=10060),
            dict(time=stamp(3, 3), balance=10050, equity=10045),
        ],
    )
    # Reporting dates follow one explicit timezone; local January snapshot before February.
    result["equity_book"][0]["time"] = stamp(1, 31, 16)
    result["equity_book"][1]["time"] = stamp(2, 28, 16)
    out = journal(result, dict(stop_mode="ifvg"), stamp(1), stamp(4))
    jan, feb, mar, apr = out["months"]
    assert jan["entered_trades"] == 3 and jan["closed_trades"] == 1
    assert jan["profit_money"] == -50 and jan["balance_end"] == 9950
    assert jan["equity_end"] == 10020 and jan["floating_money"] == 70
    assert feb["entered_trades"] == 0 and feb["closed_trades"] == 1
    assert feb["profit_money"] == 100 and feb["balance_end"] == 10050
    assert mar["closed_trades"] == apr["closed_trades"] == 0
    assert mar["balance_end"] == apr["balance_end"] == 10050
    assert mar["equity_end"] == apr["equity_end"] == 10045
    assert out["summary"]["open_trades"] == 1
    assert sum(m["profit_money"] for m in out["months"]) == 50


def test_trade_details_use_actual_fill_and_facts_not_invented_market_causes():
    t = trade("loss", stamp(1), stamp(1, 2), -100, "stop_loss")
    t["setup"].update(entry=99, stop_loss=97, take_profit=106)
    result = trade_note(t, dict(stop_mode="ifvg"))
    assert result["entry"] == 100 and result["sl"] == 98 and result["tp"] == 104.5
    assert result["profit_money"] == -100
    assert "98" in result["outcome_reason"]
    assert "H1" in result["entry_reason"] and "IFVG" in result["entry_reason"]
    assert "chắc chắn" not in result["outcome_reason"].lower()
    unknown = deepcopy(t)
    unknown["uncertain"] = True
    assert trade_note(unknown, dict(stop_mode="ifvg"))["uncertain"] is True


def test_breakeven_can_lose_money_after_fees_and_open_trade_never_becomes_zero_profit():
    t = trade("be", stamp(1), stamp(1, 2), -2, "breakeven_stop")
    out = trade_note(t, dict(stop_mode="ifvg"))
    assert out["outcome"] == "loss" and "BE" in out["outcome_reason"]
    assert (
        trade_note(
            t | dict(exit_time=None, exit_reason=None, pnl_money=None), dict(stop_mode="ifvg")
        )["profit_money"]
        is None
    )


def test_bad_monthly_balance_is_rejected_instead_of_published():
    result = dict(
        initial_equity=10000,
        balance=10000,
        equity=10000,
        trades=[trade("win", stamp(1), stamp(1, 2), 100)],
        equity_book=[],
    )
    with pytest.raises(ValueError, match="balance"):
        journal(result, dict(stop_mode="ifvg"), stamp(1), stamp(2))


def test_management_analysis_matches_earlier_one_r_memory_and_gap_trailing_loss():
    t = trade("be", stamp(1), stamp(1, 2), 0, "breakeven_stop")
    t["management_updates"] = [
        dict(
            armed_at=stamp(1, 2),
            kind="breakeven_stop",
            stop=100,
            evidence=dict(liquidity_rejection=True, fvg_pullback=False),
        )
    ]
    out = trade_note(t, dict(stop_mode="ifvg"))
    assert "đã từng có nến" in out["management"][0]["note"]
    assert "nến trước đã đóng" not in out["management"][0]["note"]
    loss = trade("trailing-gap", stamp(1), stamp(1, 2), -100, "gap_trailing_stop")
    loss["active_stop"] = 104.5
    report = trade_note(loss, dict(stop_mode="ifvg"))
    assert report["outcome"] == "loss"
    assert "giữ phần lợi nhuận" not in report["outcome_reason"]
    assert "gap" in report["outcome_reason"] or "vượt stop" in report["outcome_reason"]


def test_loss_analysis_shows_profit_reversal_from_prior_completed_m5_marks():
    t = trade("reversal", stamp(1), stamp(1, 2), -100, "stop_loss")
    t["budget_points"] = 2
    t["path"] = [
        dict(exit=False, mark_points=0.4),
        dict(exit=False, mark_points=-0.2),
        dict(exit=True, mark_points=-2),
    ]
    report = trade_note(t, dict(stop_mode="ifvg"))
    assert "+20.00 USD" in report["outcome_reason"]
    assert "+0.20R" in report["outcome_reason"]
    assert "đã từng có lãi" in report["outcome_reason"]


def test_risk_report_separates_stop_exposure_reserve_and_actual_gap_loss():
    t = trade("gap", stamp(1), stamp(1, 2), -150, "gap_stop_loss")
    t.update(budget_points=10, gross_risk_points=2, financing_reserve_points=8)
    out = trade_note(t, dict(stop_mode="ifvg"))
    assert out["planned_risk_pct"] == 1
    assert out["initial_stop_risk_money"] == 20
    assert out["financing_reserve_money"] == 80
    assert out["profit_pct_entry_equity"] == -1.5
    assert out["loss_exceeds_budget"] is True
    assert "1.50%" in out["risk_reason"]
    opened = trade_note(t | dict(exit_time=None), dict(stop_mode="ifvg"))
    assert opened["profit_pct_entry_equity"] is None
    assert opened["loss_exceeds_budget"] is False


def test_zero_trade_month_explains_actual_floor_rejections():
    result = dict(
        initial_equity=10000,
        balance=9069,
        equity=9069,
        trades=[trade("loss", stamp(1, 2), stamp(1, 2, 11), -931, "gap_stop_loss")],
        equity_book=[dict(time=stamp(1, 2, 11), balance=9069, equity=9069)],
        entry_decisions=[
            dict(decision_time=stamp(2, 2), allowed=False, reason="initial_floor_admission"),
            dict(decision_time=stamp(2, 3), allowed=False, reason="initial_floor_admission"),
        ],
    )
    out = journal(result, dict(stop_mode="ifvg"), stamp(1), stamp(3))
    feb = out["months"][1]
    assert feb["entry_rejections"] == {"initial_floor_admission": 2}
    assert "sàn vốn" in feb["no_entry_reason"]
    assert out["summary"]["losses_exceeding_budget"] == 1
    assert out["months"][0]["no_entry_reason"] is None


def test_trade_note_accepts_live_simulator_domain_records():
    t = trade("live", stamp(1), stamp(1, 2), -100, "stop_loss")
    detail = t["setup"]["details"]
    t["setup"] = Setup(
        "live",
        "NAS100",
        "long",
        stamp(1),
        100,
        98,
        104.5,
        2.25,
        zone_low=98.5,
        zone_high=99.5,
        details=detail,
    )
    t["costs"] = Costs()
    out = trade_note(t, dict(stop_mode="ifvg"))
    assert out["id"] == "live" and out["profit_money"] == -100


def test_zero_reserve_and_confirmed_entry_explain_actual_policy():
    t = trade("reclaim", stamp(1, 2), stamp(1, 2, 11), -100, "stop_loss")
    t["financing_reserve_days"] = 0
    t["setup"]["details"].update(
        parent_inversion_time=stamp(1, 1),
        reclaim_evidence=dict(
            known_at=stamp(1, 2), reclaim_level=99.5, liquidity_sweep=True, liquidity_level=98.8
        ),
    )
    out = trade_note(t, dict(stop_mode="ifvg"))
    assert "chờ pullback" in out["entry_reason"]
    assert "98.8" in out["entry_reason"]
    assert "dự phòng 7 ngày" not in out["risk_reason"]
    assert "không dự phòng" in out["risk_reason"]


def test_regional_stop_explanation_lists_known_geometry_and_actual_buffer():
    t = trade("regional", stamp(1), stamp(1, 2), -100, "stop_loss")
    t["setup"]["details"]["regional_evidence"] = dict(
        mode="union",
        original_atr=4,
        buffer_atr=0.25,
        lookback=6,
        components=[dict(name="ifvg", low=98, high=99), dict(name="sweep", low=96, high=101)],
    )
    t["stop_region"].update(low=96, high=101)
    out = trade_note(t, dict(stop_mode="regional"))
    assert "sweep" in out["sl_reason"] and "96" in out["sl_reason"]
    assert "0.25" in out["sl_reason"]
