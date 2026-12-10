import sys
from pathlib import Path

from test_h1_extreme_reclaim import sample
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path("scripts").resolve()))
from run_h1_entry_shape_monthly import configurations, cycle_journal, monthly_account
from run_h1_extreme_monthly import configurations as old_configurations
from run_h1_extreme_monthly import cycle_journal as old_journal
from run_h1_extreme_monthly import monthly_account as old_monthly

from indicators.h1_extreme_entry_shape import ShapeRule, scan
from indicators.h1_extreme_reclaim import scan as old_scan
from indicators.ict_pattern_journal import regionalize
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_controls_and_relaxed_shape_grid_preserve_risk_and_targets():
    configs = configurations()
    assert len(configs) == 8 and configs[:2] == old_configurations()[2:4]
    assert {(c["pattern_rule"], c["support_mode"]) for c in configs[2:]} == {
        (ShapeRule(shape=shape), support)
        for shape in ("half", "body", "none")
        for support in ("none", "breakout")
    }
    assert all(
        c["target_r"] == 2.25
        and c["be_mode"] == "liquidity"
        and c["addition_policy"] == "protected_same_direction"
        and c["maximum_positions"] == 3
        and not c["trailing"]
        for c in configs
    )


def test_relaxed_entry_really_executes_unfavorable_body_with_same_regional_risk():
    from dataclasses import replace

    configs = configurations()
    cfg = configs[-2]
    for short in (False, True):
        bars, h1, contexts = sample(short)
        bars[22] = replace(bars[22], open=99 if short else 101)
        s = scan(bars, h1, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
        child = regionalize(s, bars, SPEC, "sweep")
        window = dict(
            month="2026-01", partial_month=True, start=bars[20].open_time, end=bars[-1].close_time
        )
        raw = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
        t = raw["trades"][0]
        assert t["entry_time"] == bars[23].open_time
        assert t["initial_stop"] == (106.2 if short else 93.8)
        assert t["planned_risk_money"] <= 0.01 * t["entry_equity"]
        month, public = cycle_journal(raw, cfg, window)
        assert month["balance_start"] == 10000
        assert "Bộ lọc nến: none" in public[0]["entry_reason"]


def test_controls_preserve_every_raw_and_public_field():
    for cfg in configurations()[:2]:
        bars, h1, contexts = sample()
        parent = old_scan(bars, h1, contexts, SPEC, cfg["pattern_rule"])["setups"][0]
        child = regionalize(parent, bars, SPEC, "sweep")
        window = dict(
            month="2026-01", partial_month=True, start=bars[20].open_time, end=bars[-1].close_time
        )
        args = ([child], CandleSeries(bars), SPEC, Costs(), window, cfg)
        before = old_monthly(*args, swap=None)
        after = monthly_account(*args, swap=None)
        assert before == after
        assert old_journal(before, cfg, window) == cycle_journal(after, cfg, window)
