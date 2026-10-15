import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_config_grid_only_changes_h1_context_and_preserves_execution():
    from run_fvg_sweep_optional_monthly import configurations as baseline
    from run_h1_fvg_delivery_monthly import configurations

    configs = configurations()
    assert len(configs) == 8
    for c, old in zip(configs, baseline(), strict=True):
        assert c["context_model"] in ("fresh", "respected")
        assert c["source"] == f"{c['context_model']}_{c['entry_depth']}_{c['sweep_policy']}"
        assert {k: v for k, v in c.items() if k not in ("source", "context_model")} == {
            k: v for k, v in old.items() if k not in ("source", "context_model")
        }


@pytest.mark.parametrize("mode", ["fresh", "respected"])
def test_h1_fvg_journal_keeps_all_money_and_explains_actual_context(mode):
    from run_fvg_sweep_optional_monthly import configurations, monthly_account, regionalize
    from run_monthly_reset_journal import cycle_journal as original
    from test_fvg_sweep_optional import sample
    from test_h1_m5_account import SPEC

    from indicators.domain import canonical_json
    from indicators.fvg_sweep_optional import FvgRule, scan
    from indicators.h1_fvg_delivery import DeliveryRule
    from indicators.h1_fvg_delivery_journal import cycle_journal
    from indicators.research import Costs
    from indicators.research_search import CandleSeries

    bars, contexts = sample()
    parent = scan(bars, contexts, SPEC, FvgRule())["setups"][0]
    bars.append(
        replace(bars[-1], open_time=bars[-1].close_time, open=104, high=105, low=103, close=104)
    )
    child = regionalize(parent, bars, SPEC)
    state = child.details["h1_structure"] | dict(
        h1_fvg=dict(
            rule=DeliveryRule(mode),
            low=95,
            high=99,
            far_edge=95,
            near_edge=99,
            formation_known_at=contexts[0]["observed_at"],
            respect_known_at=contexts[0]["observed_at"] if mode == "respected" else None,
        )
    )
    child = replace(child, details=child.details | dict(h1_structure=state))
    cfg = configurations()[0] | dict(context_model=mode)
    window = dict(
        start=bars[0].open_time, end=bars[-1].close_time, month="2026-01", partial_month=True
    )
    result = monthly_account([child], CandleSeries(bars), SPEC, Costs(), window, cfg, swap=None)
    month, public = cycle_journal(result, cfg, window)
    old_month, old_public = original(result, cfg, window)
    assert len(public) == 1 and canonical_json(month) == canonical_json(old_month)
    assert {k: v for k, v in public[0].items() if k != "entry_reason"} == {
        k: v for k, v in old_public[0].items() if k != "entry_reason"
    }
    reason = public[0]["entry_reason"]
    assert "FVG H1" in reason and "95" in reason and "99" in reason
    assert ("lần hồi đầu tiên" in reason) == (mode == "respected")
    assert "swing" not in reason and "CISD" not in reason
