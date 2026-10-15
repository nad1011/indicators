import sys
from pathlib import Path

from test_h1_extreme_reclaim import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_h1_extreme_monthly import configurations, cycle_journal, monthly_account

from indicators.h1_extreme_reclaim import ExtremeRule, scan
from indicators.ict_pattern_journal import regionalize
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_twelve_new_profiles_preserve_account_targets_and_two_archived_controls():
    configs = configurations()
    assert len(configs) == 14
    assert {(c["pattern_rule"], c["support_mode"]) for c in configs[2:]} == {
        (ExtremeRule(span, confirmation), support)
        for span in (1, 3, 6)
        for confirmation in ("reclaim", "breakout")
        for support in ("none", "breakout")
    }
    assert all(
        c["target_r"] == 2.25
        and c["be_mode"] == "liquidity"
        and c["maximum_positions"] == 3
        and not c["trailing"]
        for c in configs
    )


def test_actual_next_open_execution_uses_sweep_region_and_frozen_atr():
    cfg = configurations()[2]
    for short in (False, True):
        bars, h1, contexts = sample(short)
        s = scan(bars, h1, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
        child = regionalize(s, bars, SPEC, "sweep")
        window = dict(
            month="2026-01", partial_month=True, start=bars[20].open_time, end=bars[-1].close_time
        )
        result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
        t = result["trades"][0]
        assert t["entry_time"] == bars[23].open_time
        assert t["initial_stop"] == (106.2 if short else 93.8)
        assert t["planned_risk_money"] <= 0.01 * t["entry_equity"] and t["initial_gross_rr"] > 2
        assert not t["partial_fills"] and t["financing_reserve_days"] == 0
        month, journal = cycle_journal(result, cfg, window)
        assert month["balance_start"] == 10000
        assert "H1 extreme reclaim" in journal[0]["entry_reason"]
        assert "95" in journal[0]["entry_reason"] or "105" in journal[0]["entry_reason"]
        assert journal[0]["sl"] == t["initial_stop"] and journal[0]["tp"] == t["initial_target"]
