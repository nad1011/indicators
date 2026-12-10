import sys
from pathlib import Path

from test_breaker import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_breaker_confirmation_monthly import configurations, cycle_journal, monthly_account
from run_breaker_monthly import configurations as prior_configs

from indicators.breaker_confirmation import ConfirmationRule, regionalize, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_eight_profiles_plus_exact_original_origin_controls():
    configs = configurations()
    assert len(configs) == 10 and configs[:2] == prior_configs()[4:6]
    assert {(c["pattern_rule"], c["support_mode"]) for c in configs[2:]} == {
        (ConfirmationRule(timing, body), support)
        for timing in ("failure_and_entry", "entry_only")
        for body in (0, 0.5)
        for support in ("none", "breakout")
    }
    assert all(
        c["regional_mode"] == "origin"
        and c["lookback"] is None
        and c["target_r"] == 2.25
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        for c in configs[2:]
    )


def test_actual_monthly_execution_and_rule_explanation():
    for cfg in configurations()[2:]:
        for short in (False, True):
            bars, contexts = sample(short)
            s = scan(bars, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
            child = regionalize(s, bars, SPEC, "origin")
            window = dict(
                month="2026-01",
                partial_month=True,
                start=bars[18].open_time,
                end=bars[-1].close_time,
            )
            raw = monthly_account(
                [child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None
            )
            t = raw["trades"][0]
            assert t["entry_time"] == bars[21].open_time and t["entry_price"] == bars[21].open
            assert t["planned_risk_money"] <= 0.01 * t["entry_equity"] and t["initial_gross_rr"] > 2
            assert not t["partial_fills"] and t["financing_reserve_days"] == 0
            month, notes = cycle_journal(raw, cfg, window)
            assert month["balance_start"] == 10000 and notes[0]["profit_money"] is None
            assert "Breaker" in notes[0]["entry_reason"] and "IFVG" not in notes[0]["entry_reason"]
            assert cfg["pattern_rule"].h1_timing in notes[0]["entry_reason"]
            assert notes[0]["sl"] == t["initial_stop"] and notes[0]["tp"] == t["initial_target"]
