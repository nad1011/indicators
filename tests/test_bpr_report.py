import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from test_balanced_price_range import sample
from test_h1_m5_account import SPEC

from indicators.balanced_price_range import scan
from indicators.domain import canonical_json
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_bpr_journal_actual_month_risk_entry_and_regional_stop():
    from run_bpr_monthly import configurations, monthly_account, regionalize

    from indicators.bpr_trade_journal import cycle_journal

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, depth="near", require_sweep=False)["setups"][0]
    child = regionalize(parent, SPEC)
    config = configurations()[0]
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    month, trades = cycle_journal(result, config, window)
    assert len(trades) == month["entered_trades"] == 1
    trade = trades[0]
    assert trade["risk_budget_money"] == 100
    assert trade["planned_risk_money"] <= 100
    assert trade["entry"] == bars[20].open
    assert trade["region"]["low"] == 97
    assert "BPR là giao" in trade["entry_reason"]
    assert "Chưa có sweep" in trade["entry_reason"]
    assert trade["profit_money"] is None
    assert month["balance_end"] == 10000
    assert month["equity_end"] != month["balance_end"]
    assert canonical_json(result)


def test_bpr_grid_keeps_money_constraints_and_physical_priority():
    from run_bpr_monthly import configurations, regionalize

    configs = configurations()
    assert len(configs) == 8
    assert all(
        c["maximum_positions"] == 3
        and c["target_r"] > 2
        and not c["trailing"]
        and c["addition_policy"] == "control"
        and c["be_mode"] == "liquidity"
        for c in configs
    )
    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, depth="near", require_sweep=False)["setups"][0]
    child = regionalize(parent, SPEC)
    assert child.details["execution_priority"] == parent.details["execution_priority"]
