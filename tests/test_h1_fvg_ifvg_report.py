import sys
from pathlib import Path

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles, higher, lower

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_ifvg_grid_covers_h1_context_entry_and_sweep_without_changing_account_rules():
    from run_h1_fvg_ifvg_monthly import configurations

    configs = configurations()
    assert len(configs) == 8
    assert {(c["context_model"], c["entry_policy"], c["sweep_policy"]) for c in configs} == {
        (h, e, s)
        for h in ("fresh", "respected")
        for e in ("inversion", "retest")
        for s in ("advisory", "required")
    }
    for c in configs:
        assert c["target_r"] == 2.25 and c["maximum_positions"] == 3
        assert c["addition_policy"] == "control" and c["stop_mode"] == "regional"
        assert c["be_mode"] == "liquidity" and c["support_mode"] == "none" and not c["trailing"]


@pytest.mark.parametrize("mode", ["inversion", "retest"])
def test_ifvg_journal_explains_confirmation_and_preserves_every_money_field(mode):
    from run_fvg_sweep_optional_monthly import monthly_account
    from run_h1_fvg_ifvg_monthly import configurations
    from run_monthly_reset_journal import cycle_journal as baseline

    from indicators.h1_fvg_delivery import DeliveryRule
    from indicators.h1_fvg_ifvg import scan
    from indicators.h1_fvg_ifvg_journal import cycle_journal
    from indicators.h1_session_continuity import SignalRule, structure_timeline
    from indicators.regional_stop import RegionalRule, transform
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars = lower() + candles(
        [(100.1, 100.3, 99.9, 100.2), (100.2, 101, 99.8, 100.5)], "M5", lower()[-1].close_time
    )
    context = structure_timeline(higher(), SPEC, 1)
    context = [
        c
        | dict(
            h1_fvg=dict(
                rule=DeliveryRule("fresh"),
                low=95,
                high=99,
                far_edge=95,
                formation_known_at=context[-1]["observed_at"],
                respect_known_at=None,
            )
        )
        for c in context
    ]
    parent = scan(bars, context, SPEC, SignalRule(h1_hours=24, entry_mode=mode))["setups"][0]
    child = transform(parent, bars, SPEC, RegionalRule())
    cfg = next(
        c
        for c in configurations()
        if c["context_model"] == "fresh"
        and c["entry_policy"] == mode
        and c["sweep_policy"] == "advisory"
    )
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
    month, trades = cycle_journal(result, cfg, window)
    old_month, old_trades = baseline(result, cfg, window)
    assert len(trades) == 1 and month == old_month
    assert {k: v for k, v in trades[0].items() if k != "entry_reason"} == {
        k: v for k, v in old_trades[0].items() if k != "entry_reason"
    }
    reason = trades[0]["entry_reason"]
    assert "IFVG M5" in reason and "FVG H1" in reason
    assert ("hồi" in reason) == (mode == "retest")
    assert "Swing bảo vệ H1" not in reason and "CISD" not in reason
