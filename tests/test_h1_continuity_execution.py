import sys
from pathlib import Path

from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles, higher, lower

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_only_base_cost_paths_can_be_launched_after_user_removed_stress():
    from run_h1_continuity_execution_monthly import COSTS, configurations

    assert len({c["source"] for c in configurations()}) == 2
    assert [c.name for c in COSTS] == ["the5ers_historical_spread"]
    assert COSTS[0].use_historical_spread


def test_baseline_capacity_and_liquidity_month_preserves_full_raw_account():
    from run_h1_continuity_execution_monthly import configurations, monthly_account
    from run_h1_fvg_continuity_monthly import monthly_account as original

    from indicators.domain import canonical_json
    from indicators.h1_fvg_ifvg import scan
    from indicators.h1_session_continuity import SignalRule, structure_timeline
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars = lower() + candles(
        [(100.1, 100.3, 99.9, 100.2), (100.2, 104, 100, 103)], "M5", lower()[-1].close_time
    )
    setup = scan(bars, structure_timeline(higher(), SPEC, 1), SPEC, SignalRule(h1_hours=24))[
        "setups"
    ][0]
    child = transform(setup, bars, SPEC, RegionalRule())
    config = next(
        c
        for c in configurations()
        if c["source"] == "continuity_ifvg_external"
        and c["maximum_positions"] == 3
        and c["be_mode"] == "liquidity"
    )
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    a = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    b = original([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    assert len(a["trades"]) == 1
    assert canonical_json(a) == canonical_json(b)
