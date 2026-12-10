import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from run_recent_ict_capacity_monthly import END, START, configurations, monthly_account
from test_protected_additions_account import SPEC, fixture

from indicators.monthly_reset import month_windows
from indicators.research import Costs


def test_declared_recent_grid_keeps_requirements_and_every_recent_month():
    configs = configurations()
    assert len(configs) == 24
    assert len({c["source"] for c in configs}) == 3
    assert {(c["addition_policy"], c["maximum_positions"]) for c in configs} == {
        ("single", 1),
        ("control", 3),
        ("protected_same_direction", 3),
        ("control", 6),
    }
    assert all(
        c["target_r"] > 2 and not c["trailing"] and c["be_mode"] == "liquidity" for c in configs
    )
    windows = month_windows(START, END)
    assert len(windows) == 22
    assert sum(not w["partial_month"] for w in windows) == 21
    assert windows[0]["month"] == "2025-01"
    assert windows[-1]["month"] == "2026-10"


def test_recent_monthly_wrapper_resets_and_keeps_open_positions_without_fake_exit():
    from dataclasses import replace

    setup, series = fixture()
    series.bars = [replace(b, high=100.1, low=99.9, close=100, open=100) for b in series.bars]
    window = dict(start=datetime(2026, 1, 1, tzinfo=UTC), end=datetime(2026, 2, 1, tzinfo=UTC))
    config = configurations()[0]
    config["stop_mode"] = "ifvg"
    result = monthly_account([setup], series, SPEC, Costs(), window, config, swap=None)
    assert result["initial_equity"] == 10000
    assert result["balance"] == 10000
    assert result["unresolved_open_positions"] == 1
    assert result["trades"][0]["exit_time"] is None
    assert result["trades"][0]["entry_risk_budget_money"] == 100
