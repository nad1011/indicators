import sys
from pathlib import Path

from test_h1_m5_account import SPEC
from test_impulse_retracement import sample

sys.path.insert(0, str(Path("scripts").resolve()))
from run_h1_motion_monthly import configurations as prior_configs
from run_impulse_retracement_monthly import configurations, cycle_journal, monthly_account

from indicators.impulse_retracement import ImpulseRule, regionalize, scan
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_grid_eight_new_and_exact_two_controls():
    configs = configurations()
    assert len(configs) == 10 and configs[:2] == prior_configs()[2:4]
    assert {c["pattern_rule"] for c in configs[2:]} == {
        ImpulseRule(d, s) for d in (0.5, 0.618) for s in (False, True)
    }
    assert all(
        c["target_r"] == 2.25
        and c["maximum_positions"] == 3
        and c["be_mode"] == "liquidity"
        and c["stop_mode"] == "regional"
        and not c["trailing"]
        for c in configs[2:]
    )


def test_actual_account_waits_then_fills_and_explains_impulse_stop():
    parent, bars, contexts = sample()
    signal = scan([parent], CandleSeries(bars), contexts, SPEC, ImpulseRule())["setups"][0]
    child = regionalize(signal, bars, SPEC)
    cfg = configurations()[2]
    window = dict(
        month="2026-01", partial_month=True, start=bars[22].open_time, end=bars[-1].close_time
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
    assert len(result["trades"]) == 1
    t = result["trades"][0]
    assert t["entry_time"] == bars[24].open_time and t["entry_price"] == bars[24].open
    assert t["entry_price"] < parent.entry
    assert t["initial_stop"] < 96
    assert t["planned_risk_money"] <= 0.01 * t["entry_equity"]
    month, public = cycle_journal(result, cfg, window)
    assert month["balance_start"] == 10000
    assert "Giá hồi" in public[0]["entry_reason"]
    assert "Sweep là tham khảo" in public[0]["entry_reason"]
    assert "Không có sweep đủ gần" in public[0]["entry_reason"]
    assert "frozen_impulse_6" in public[0]["sl_reason"]
    assert public[0]["sl"] == t["initial_stop"] and public[0]["tp"] == t["initial_target"]
