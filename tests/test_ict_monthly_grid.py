import itertools
from pathlib import Path


def test_declared_grid_keeps_all_ict_families_and_two_unchanged_controls(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_ict_sweep_fvg_monthly import configurations
    from run_local_invalidation_monthly import configurations as prior

    configs = configurations()
    assert len(configs) == 18
    assert configs[:2] == prior()[:2]
    assert {
        (
            c["pattern_rule"].sweep,
            c["pattern_rule"].window,
            c["invalidation_region"],
            c["support_mode"],
        )
        for c in configs[2:]
    } == set(
        itertools.product(
            ("pivot", "range"),
            ("all", "silver_bullet"),
            ("sweep", "pullback"),
            ("none", "breakout"),
        )
    )
    assert all(c["target_r"] == 2.25 and c["stop_mode"] == "regional" for c in configs)
    assert all(c["be_mode"] == "liquidity" and not c["trailing"] for c in configs)
    assert all(c["addition_policy"] == "protected_same_direction" for c in configs)


def test_actual_public_cycle_uses_ordinary_fvg_note_and_preserves_control_journal(monkeypatch):
    from test_h1_m5_account import SPEC, START
    from test_ict_sweep_fvg import fixture

    from indicators.ict_pattern_journal import regionalize
    from indicators.ict_sweep_fvg import PatternRule, scan
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_ict_sweep_fvg_monthly import configurations, cycle_journal, monthly_account
    from run_monthly_reset_journal import cycle_journal as original

    bars, context = fixture()
    parent = scan(bars, context, SPEC, PatternRule())["setups"][0]
    child = regionalize(parent, bars, SPEC, "sweep")
    config = configurations()[2]
    window = dict(month="2026-01", start=START, end=bars[-1].close_time, partial_month=True)
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    assert len(result["trades"]) == 1
    month, public = cycle_journal(result, config, window)
    assert len(public) == 1 and month["entered_trades"] == 1
    assert "ordinary FVG" in public[0]["entry_reason"]
    assert "MSS" in public[0]["entry_reason"]
    assert "IFVG" not in public[0]["entry_reason"]
    assert f"{result['trades'][0]['entry_price']:g}" in public[0]["entry_reason"]
    assert cycle_journal(result, configurations()[0], window) == original(
        result, configurations()[0], window
    )
