import sys
from pathlib import Path

from test_h1_m5_account import SPEC
from test_order_block import sample

sys.path.insert(0, str(Path("scripts").resolve()))
from run_h1_motion_monthly import configurations as prior_configs
from run_order_block_monthly import configurations, cycle_journal, monthly_account

from indicators.order_block import BlockRule, regionalize, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_grid_eight_new_and_exact_controls():
    configs = configurations()
    assert len(configs) == 10 and configs[:2] == prior_configs()[2:4]
    assert {(c["pattern_rule"], c["regional_mode"], c["support_mode"]) for c in configs[2:]} == {
        (BlockRule(entry), mode, support)
        for entry in ("near", "midpoint")
        for mode in ("block", "origin")
        for support in ("none", "breakout")
    }
    assert all(
        c["target_r"] == 2.25
        and c["maximum_positions"] == 3
        and c["be_mode"] == "liquidity"
        and c["stop_mode"] == "regional"
        and not c["trailing"]
        for c in configs[2:]
    )


def test_real_next_open_regional_stop_budget_and_explanation():
    bars, contexts = sample()
    signal = scan(bars, contexts, SPEC, BlockRule())["setups"][0]
    for cfg in configurations()[2:6]:
        child = regionalize(signal, bars, SPEC, cfg["regional_mode"])
        window = dict(
            month="2026-01", partial_month=True, start=bars[18].open_time, end=bars[-1].close_time
        )
        result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
        assert len(result["trades"]) == 1
        t = result["trades"][0]
        assert t["entry_time"] == bars[20].open_time and t["entry_price"] == bars[20].open
        assert t["planned_risk_money"] <= 0.01 * t["entry_equity"]
        assert t["initial_gross_rr"] > 2 and not t["partial_fills"]
        assert t["setup"].fvg_time is None
        month, public = cycle_journal(result, cfg, window)
        note = public[0]
        assert month["balance_start"] == 10000
        assert "order block" in note["entry_reason"] and "IFVG" not in note["entry_reason"]
        assert "Sweep là tham khảo" in note["entry_reason"]
        assert cfg["regional_mode"] in note["sl_reason"]
        assert note["sl"] == t["initial_stop"] and note["tp"] == t["initial_target"]
        assert note["profit_money"] is None and note["outcome"] == "open"
