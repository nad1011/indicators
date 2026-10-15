import itertools
from pathlib import Path

from test_fvg_continuation import sample
from test_h1_m5_account import SPEC, START

from indicators.fvg_continuation import ContinuationRule, scan
from indicators.ict_pattern_journal import regionalize
from indicators.research import Costs
from indicators.research_search import CandleSeries


def test_all_four_continuation_sources_and_both_sl_tp_preserve_archived_controls(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_fvg_continuation_monthly import configurations
    from run_ict_sweep_fvg_monthly import configurations as original

    configs = configurations()
    assert configs[:2] == original()[10:12]
    assert len(configs) == 18
    assert {
        (
            c["pattern_rule"].sweep_timing,
            c["pattern_rule"].entry_depth,
            c["invalidation_region"],
            c["support_mode"],
        )
        for c in configs[2:]
    } == set(
        itertools.product(
            ("before_formation", "pullback"),
            ("near", "midpoint"),
            ("sweep", "pullback"),
            ("none", "breakout"),
        )
    )


def test_actual_account_public_journal_explains_continuation_without_fabricated_mss(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_fvg_continuation_monthly import configurations, cycle_journal
    from run_ict_sweep_fvg_monthly import monthly_account

    bars, context = sample()
    parent = scan(bars, context, SPEC, ContinuationRule())["setups"][0]
    child = regionalize(parent, bars, SPEC, "sweep")
    config = configurations()[2]
    window = dict(month="2026-01", start=START, end=bars[-1].close_time, partial_month=True)
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    assert len(result["trades"]) == 1
    month, public = cycle_journal(result, config, window)
    assert month["entered_trades"] == 1
    assert "FVG tiếp diễn" in public[0]["entry_reason"]
    assert "MSS" not in public[0]["entry_reason"] and "IFVG" not in public[0]["entry_reason"]
    assert str(result["trades"][0]["entry_price"]) in public[0]["entry_reason"]
