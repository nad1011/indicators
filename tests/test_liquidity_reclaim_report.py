import sys
from pathlib import Path

from test_h1_m5_account import SPEC
from test_liquidity_reclaim import sample

sys.path.insert(0, str(Path("scripts").resolve()))

from run_fvg_continuation_monthly import configurations as prior_configs
from run_liquidity_reclaim_monthly import configurations, cycle_journal, monthly_account

from indicators.ict_pattern_journal import regionalize
from indicators.liquidity_reclaim import ReclaimRule, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_grid_has_eight_new_methods_and_exact_two_controls():
    configs = configurations()
    assert len(configs) == 10
    assert configs[:2] == prior_configs()[2:4]
    assert {c["pattern_rule"] for c in configs[2:]} == {
        ReclaimRule(s, e) for s in ("pivot", "range") for e in ("reclaim", "breakout")
    }
    assert all(
        c["invalidation_region"] == "sweep"
        and c["target_r"] == 2.25
        and c["maximum_positions"] == 3
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        for c in configs[2:]
    )
    assert {c["support_mode"] for c in configs[2:]} == {"none", "breakout"}


def test_real_account_next_open_and_plain_entry_reason_without_fabricated_fvg():
    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, ReclaimRule())["setups"][0]
    child = regionalize(parent, bars, SPEC, "sweep")
    cfg = configurations()[2]
    window = dict(
        start=bars[22].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
    assert len(result["trades"]) == 1
    trade = result["trades"][0]
    assert trade["entry_time"] == bars[23].open_time
    assert trade["entry_price"] == bars[23].open
    assert trade["initial_stop"] < bars[22].low
    assert trade["planned_risk_money"] <= trade["entry_risk_budget_money"] <= 100
    month, public = cycle_journal(result, cfg, window)
    assert month["balance_start"] == 10000
    assert "Liquidity reclaim" in public[0]["entry_reason"]
    assert "FVG" not in public[0]["entry_reason"] and "MSS" not in public[0]["entry_reason"]
