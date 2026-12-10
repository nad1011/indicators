import sys
from pathlib import Path

from test_breaker import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_breaker_monthly import configurations, cycle_journal, monthly_account
from run_h1_motion_monthly import configurations as prior_configs

from indicators.breaker import BreakerRule, regionalize, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_declared_eight_breaker_profiles_and_exact_controls():
    configs = configurations()
    assert len(configs) == 10 and configs[:2] == prior_configs()[2:4]
    assert {(c["pattern_rule"], c["regional_mode"], c["support_mode"]) for c in configs[2:]} == {
        (BreakerRule(entry), region, support)
        for entry in ("near", "midpoint")
        for region in ("block", "origin")
        for support in ("none", "breakout")
    }
    assert all(
        c["target_r"] == 2.25
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        and c["lookback"] is None
        for c in configs[2:]
    )


def test_actual_next_open_monthly_money_and_failed_block_explanation():
    for short in (False, True):
        for cfg in configurations()[2:]:
            bars, contexts = sample(short, cfg["pattern_rule"].entry)
            s = scan(bars, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
            child = regionalize(s, bars, SPEC, cfg["regional_mode"])
            window = dict(
                month="2026-01",
                partial_month=True,
                start=bars[18].open_time,
                end=bars[-1].close_time,
            )
            raw = monthly_account(
                [child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None
            )
            assert len(raw["trades"]) == 1
            t = raw["trades"][0]
            assert t["entry_time"] == bars[21].open_time and t["entry_price"] == bars[21].open
            assert t["planned_risk_money"] <= 0.01 * t["entry_equity"] and t["initial_gross_rr"] > 2
            assert not t["partial_fills"] and t["financing_reserve_days"] == 0
            assert t["setup"].fvg_time is None and t["setup"].mss_time is None
            month, public = cycle_journal(raw, cfg, window)
            note = public[0]
            assert month["balance_start"] == 10000 and note["profit_money"] is None
            assert "Breaker" in note["entry_reason"] and "IFVG" not in note["entry_reason"]
            assert "đảo vai trò" in note["entry_reason"] and "open M5" in note["entry_reason"]
            assert note["sl"] == t["initial_stop"] and note["tp"] == t["initial_target"]
