import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from run_session_liquidity_monthly import configurations, monthly_account, regionalize
from test_h1_m5_account import SPEC
from test_session_liquidity import sample

from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.session_liquidity import scan
from indicators.session_liquidity_journal import cycle_journal


def test_grid_covers_structural_confirmation_room_tp_and_addition_without_relaxing_goals():
    configs = configurations()
    assert len(configs) == 16
    assert {c["confirmation"] for c in configs} == {"reclaim", "breakout"}
    assert {c["require_room"] for c in configs} == {False, True}
    assert {c["addition_policy"] for c in configs} == {"control", "protected_same_direction"}
    assert all(
        c["maximum_positions"] == 3
        and c["target_r"] > 2
        and not c["trailing"]
        and c["be_mode"] == "liquidity"
        for c in configs
    )


def test_real_session_trade_journal_has_no_invented_fvg_and_exact_one_percent_budget():
    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, confirmation="reclaim")["setups"][0]
    setup = regionalize(parent, SPEC)
    assert setup.details["parent_setup_id"] == parent.setup_id
    assert setup.details["execution_priority"] == parent.details["execution_priority"]
    cfg = configurations()[0]
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([setup], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
    month, public = cycle_journal(result, cfg, window)
    assert len(public) == 1 and month["entered_trades"] == 1
    assert public[0]["risk_budget_money"] == 100
    assert "phiên london" in public[0]["entry_reason"]
    assert "FVG" not in public[0]["entry_reason"]
    assert "MSS" not in public[0]["entry_reason"]
