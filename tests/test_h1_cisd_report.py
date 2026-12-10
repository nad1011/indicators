import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from test_cisd import sample
from test_h1_m5_account import SPEC

from indicators.cisd import CisdRule, scan
from indicators.domain import canonical_json
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_declared_grid_keeps_account_constraints_and_two_contexts():
    from run_h1_cisd_monthly import configurations

    configs = configurations()
    assert len(configs) == 16
    assert {c["context_model"] for c in configs} == {"swing", "delivery"}
    assert all(
        c["target_r"] > 2
        and c["maximum_positions"] == 3
        and c["addition_policy"] == "control"
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        for c in configs
    )


def test_delivery_journal_describes_actual_h1_pattern_preserving_all_financial_fields():
    from run_h1_cisd_monthly import configurations, monthly_account, regionalize

    from indicators.cisd_trade_journal import cycle_journal as original
    from indicators.h1_cisd_trade_journal import cycle_journal

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, CisdRule())["setups"][0]
    parent.details["h1_structure"].update(
        h1_delivery=dict(
            level=98,
            run_length=2,
            level_known_at=contexts[0]["observed_at"],
            confirmation_known_at=contexts[0]["observed_at"],
        )
    )
    child = regionalize(parent, bars, SPEC)
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account(
        [child], CandleSeries(bars), SPEC, Costs(), window, configurations()[0], swap=None
    )
    month, public = cycle_journal(result, configurations()[0], window)
    om, op = original(result, configurations()[0], window)
    assert len(public) == 1 and public[0]["risk_budget_money"] == 100
    assert "CISD H1" in public[0]["entry_reason"]
    assert "Swing bảo vệ H1" not in public[0]["entry_reason"]
    assert month == om
    assert canonical_json(
        {k: v for k, v in public[0].items() if k != "entry_reason"}
    ) == canonical_json({k: v for k, v in op[0].items() if k != "entry_reason"})
    assert (
        child.details["execution_priority"]
        == regionalize(parent, bars, SPEC).details["execution_priority"]
    )
