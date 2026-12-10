import sys
from pathlib import Path

from test_cisd import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_cisd_monthly import configurations, cycle_journal, monthly_account
from run_h1_motion_monthly import configurations as prior_configs

from indicators.cisd import CisdRule, regionalize, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_declared_eight_cisd_configs_and_exact_controls():
    configs = configurations()
    assert len(configs) == 10 and configs[:2] == prior_configs()[2:4]
    assert {(c["pattern_rule"], c["support_mode"]) for c in configs[2:]} == {
        (CisdRule(entry, sweep), support)
        for entry in ("direct", "retest")
        for sweep in (False, True)
        for support in ("none", "breakout")
    }
    assert all(
        c["regional_mode"] == "delivery"
        and c["lookback"] is None
        and c["target_r"] == 2.25
        and c["be_mode"] == "liquidity"
        and not c["trailing"]
        for c in configs[2:]
    )


def test_real_cisd_next_open_budget_tp_and_public_evidence():
    bars, contexts = sample()
    for cfg in configurations()[2:]:
        signal = scan(bars, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
        child = regionalize(signal, bars, SPEC)
        window = dict(
            month="2026-01", partial_month=True, start=bars[18].open_time, end=bars[-1].close_time
        )
        raw = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
        assert len(raw["trades"]) == 1
        t = raw["trades"][0]
        j = 19 if cfg["pattern_rule"].entry == "direct" else 20
        assert t["entry_time"] == bars[j].open_time and t["entry_price"] == bars[j].open
        assert t["planned_risk_money"] <= 0.01 * t["entry_equity"]
        assert t["initial_gross_rr"] > 2 and t["financing_reserve_days"] == 0
        assert t["setup"].fvg_time is None and t["setup"].mss_time is None
        month, public = cycle_journal(raw, cfg, window)
        note = public[0]
        assert month["balance_start"] == 10000
        assert "CISD" in note["entry_reason"] and "IFVG" not in note["entry_reason"]
        assert "Sweep là" in note["entry_reason"] and "delivery" in note["sl_reason"]
        assert note["sl"] == t["initial_stop"] and note["tp"] == t["initial_target"]
        assert not t["partial_fills"] and note["profit_money"] is None
