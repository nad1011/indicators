import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from test_fvg_sweep_optional import sample
from test_h1_m5_account import SPEC

from indicators.domain import canonical_json
from indicators.fvg_sweep_optional import FvgRule, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_fvg_journal_preserves_raw_money_and_documents_actual_ordinary_retest():
    from run_fvg_sweep_optional_monthly import configurations, monthly_account, regionalize

    from indicators.fvg_sweep_optional_journal import cycle_journal
    from indicators.trade_journal_report import trade_note

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, FvgRule())["setups"][0]
    from dataclasses import replace

    bars.append(
        replace(bars[-1], open_time=bars[-1].close_time, open=104, high=105, low=103, close=104)
    )
    child = regionalize(parent, bars, SPEC)
    config = configurations()[0]
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    month, public = cycle_journal(result, config, window)
    assert len(public) == 1 and public[0]["risk_budget_money"] == 100
    assert "FVG tiếp diễn" in public[0]["entry_reason"]
    assert "Không ghi nhận sweep" in public[0]["entry_reason"]
    assert "IFVG" not in public[0]["entry_reason"]
    old = trade_note(result["trades"][0], config)
    assert canonical_json(
        {k: v for k, v in public[0].items() if k not in ("entry_reason", "cycle_month")}
    ) == canonical_json({k: v for k, v in old.items() if k != "entry_reason"})
    assert month["balance_end"] == result["balance"]
    assert month["equity_end"] == result["equity"]
    assert (
        child.details["execution_priority"]
        == regionalize(parent, bars, SPEC).details["execution_priority"]
    )
