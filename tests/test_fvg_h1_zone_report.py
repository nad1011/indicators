import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_account_comparison_contains_all_continuation_sources_and_preserves_risk():
    from run_fvg_h1_zone_monthly import configurations

    configs = configurations()
    assert len(configs) == len({c["source"] for c in configs}) == 8
    for c in configs:
        assert c["source"].endswith("_continuation")
        assert c["h1_zone"] == "continuation"
        assert c["target_r"] == 2.25
        assert c["maximum_positions"] == 3
        assert c["support_mode"] == "none" and not c["trailing"]
        assert c["be_mode"] == "liquidity"


def test_zone_journal_preserves_money_and_explains_signal_price_separately_from_fill():
    from run_fvg_sweep_optional_monthly import configurations, monthly_account, regionalize
    from test_fvg_sweep_optional import sample
    from test_h1_m5_account import SPEC

    from indicators.domain import canonical_json
    from indicators.fvg_h1_zone_journal import cycle_journal
    from indicators.fvg_sweep_optional import FvgRule, scan
    from indicators.fvg_sweep_optional_journal import cycle_journal as original
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, FvgRule())["setups"][0]
    bars.append(
        replace(bars[-1], open_time=bars[-1].close_time, open=104, high=105, low=103, close=104)
    )
    child = regionalize(parent, bars, SPEC)
    child = replace(
        child,
        details=child.details
        | dict(
            h1_zone=dict(
                directional_location_exact="0.6", range_low=98, range_high=108, signal_bid=104
            ),
            zone_parent_setup_id=child.setup_id,
        ),
    )
    config = configurations()[0] | dict(h1_zone="continuation")
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, config, swap=None)
    month, trades = cycle_journal(result, config, window)
    old_month, old_trades = original(result, config, window)
    assert len(trades) == 1
    assert canonical_json(month) == canonical_json(old_month)
    assert canonical_json(
        {k: v for k, v in trades[0].items() if k != "entry_reason"}
    ) == canonical_json({k: v for k, v in old_trades[0].items() if k != "entry_reason"})
    assert "60.0%" in trades[0]["entry_reason"]
    assert "98" in trades[0]["entry_reason"] and "108" in trades[0]["entry_reason"]
    assert "104" in trades[0]["entry_reason"]
