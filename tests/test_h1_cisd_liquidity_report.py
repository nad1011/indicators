import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from test_h1_m5_account import SPEC
from test_liquidity_reclaim import sample

from indicators.domain import canonical_json
from indicators.liquidity_reclaim import ReclaimRule, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_grid_changes_entry_architecture_preserving_account_and_tp_requirements():
    from run_h1_cisd_liquidity_monthly import configurations

    configs = configurations()
    assert len(configs) == 16
    assert {c["context_model"] for c in configs} == {"swing", "delivery"}
    assert {c["level_source"] for c in configs} == {"pivot", "range"}
    assert {c["confirmation"] for c in configs} == {"reclaim", "breakout"}
    assert all(
        c["target_r"] > 2
        and c["maximum_positions"] == 3
        and c["addition_policy"] == "control"
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        for c in configs
    )


def test_journal_keeps_actual_sweep_and_h1_delivery_evidence_without_money_changes():
    from run_h1_cisd_liquidity_monthly import configurations, monthly_account, regionalize

    from indicators.h1_cisd_liquidity_journal import cycle_journal
    from indicators.liquidity_trade_journal import cycle_journal as original

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, ReclaimRule("pivot", "reclaim"))["setups"][0]
    parent.details["h1_structure"]["h1_delivery"] = dict(
        level=98,
        run_length=2,
        level_known_at=contexts[0]["structure_known_at"],
        confirmation_known_at=contexts[0]["structure_known_at"],
    )
    child = regionalize(parent, bars, SPEC)
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    config = configurations()[0]
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    month, public = cycle_journal(result, config, window)
    om, op = original(result, config, window)
    assert len(public) == 1 and public[0]["risk_budget_money"] == 100
    assert "CISD H1" in public[0]["entry_reason"]
    assert "Liquidity reclaim" in public[0]["entry_reason"]
    assert "96" in public[0]["entry_reason"]
    assert "Swing bảo vệ H1" not in public[0]["entry_reason"]
    assert month == om
    assert canonical_json(
        {k: v for k, v in public[0].items() if k != "entry_reason"}
    ) == canonical_json({k: v for k, v in op[0].items() if k != "entry_reason"})
    assert (
        child.details["execution_priority"]
        == regionalize(parent, bars, SPEC).details["execution_priority"]
    )
