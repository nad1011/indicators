import sys
from dataclasses import replace
from pathlib import Path

from test_h1_continuation_fvg import fixture
from test_h1_m5_account import SPEC

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def test_body_displacement_can_qualify_without_range_break_but_keeps_sweep_and_h1():
    from indicators.h1_continuation_fvg import FvgRule as StrictRule
    from indicators.h1_continuation_fvg import scan as strict
    from indicators.h1_continuation_fvg_body import FvgRule, scan

    bars, contexts, levels = fixture()
    bars[18] = replace(bars[18], open=98, high=106, low=97.5, close=101)
    assert not strict(bars, contexts, SPEC, StrictRule(), levels)["setups"]
    result = scan(bars, contexts, SPEC, FvgRule(), levels)
    assert len(result["setups"]) == 1
    assert result["setups"][0].details["ordinary_fvg"]["range_break_required"] is False
    assert result["setups"][0].mss_time is None
    assert not scan(bars, contexts, SPEC, FvgRule(), [])["setups"]


def test_round3_filter_uses_only_completed_signal_bar_and_known_entry_clock():
    from run_final_two_rounds import configurations, filter_source

    from indicators.h1_continuation_fvg_body import FvgRule, scan

    bars, contexts, levels = fixture()
    bars[-1] = replace(bars[-1], open=103)
    setup = scan(bars, contexts, SPEC, FvgRule(), levels)["setups"][0]
    assert filter_source([setup], bars, "all")[0] == [setup]
    assert filter_source([setup], bars, "strong_confirmation")[0] == [setup]
    assert len(configurations()) == 18
    assert sum(c["round_number"] == 2 for c in configurations()) == 6
    assert sum(c["round_number"] == 3 for c in configurations()) == 12
    weaker = list(bars)
    weaker[-1] = replace(weaker[-1], open=104.9)
    assert filter_source([setup], weaker, "strong_confirmation")[0] == []
