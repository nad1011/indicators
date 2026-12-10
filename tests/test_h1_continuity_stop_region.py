import sys
from dataclasses import replace
from pathlib import Path

import pytest
from test_h1_m5_account import SPEC, candles, signal

from indicators.ob_pdh_ifvg import regionalize
from indicators.recent_ict_capacity import initialize
from indicators.research import Costs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def fixture(direction="long"):
    bars = candles([(100, 102 + i, 98 - i, 100) for i in range(12)], "M5")
    setup = replace(signal(), direction=direction, inversion_time=bars[-1].close_time)
    return regionalize(setup, bars, SPEC), bars


def test_original_union_point_zero_five_is_exact_control():
    from run_h1_continuity_stop_region_monthly import region_child

    setup, bars = fixture()
    assert region_child(setup, bars, SPEC, "union", 0.05) is setup


@pytest.mark.parametrize("direction", ["long", "short"])
def test_extremes_only_widen_known_region_and_preserve_signal_and_manager_atr(direction):
    from run_h1_continuity_stop_region_monthly import region_child

    setup, bars = fixture(direction)
    future = [replace(bars[-1], open_time=setup.inversion_time, low=1, high=1000)]
    child = region_child(setup, bars + future, SPEC, "union_m5_6", 0.25)
    region = child.details["stop_regions"]["regional"]
    assert region["low"] == 87 and region["high"] == 113
    assert child.inversion_time == setup.inversion_time
    assert child.details["execution_priority"] == setup.details["execution_priority"]
    assert child.details["parent_setup_id"] == setup.details["parent_setup_id"]
    assert child.details["atr_inversion"] == setup.details["atr_inversion"]
    first = replace(bars[-1], open_time=setup.inversion_time)
    state = initialize(child, first, SPEC, Costs(), None, stop_mode="regional")
    assert state["setup"] is child
    assert state["buffer"] == pytest.approx(0.25 * setup.details["atr_inversion"])
    assert state["initial_stop"] < 87 if direction == "long" else state["initial_stop"] > 113
    assert region_child(setup, bars, SPEC, "union_m5_6", 0.25) == child


def test_extremes_require_contiguous_completed_bars_and_validate_configuration():
    from run_h1_continuity_stop_region_monthly import COSTS, configurations, region_child

    setup, bars = fixture()
    with pytest.raises(ValueError, match="contiguous"):
        region_child(setup, bars[:8] + bars[9:], SPEC, "union_m5_6", 0.5)
    with pytest.raises(ValueError, match="region"):
        region_child(setup, bars, SPEC, "future", 0.25)
    with pytest.raises(ValueError, match="buffer"):
        region_child(setup, bars, SPEC, "union", 0.01)
    assert len(configurations()) == 18
    assert [c.name for c in COSTS] == ["the5ers_historical_spread"]


def test_order_block_components_are_preserved_in_widened_region():
    from run_h1_continuity_stop_region_monthly import region_child

    setup, bars = fixture()
    # The physical block can be wider than the most recent M5 extrema.
    components = setup.details["regional_evidence"]["components"] + [
        dict(name="order_block", low=80, high=120, known_at=bars[0].close_time)
    ]
    setup = replace(
        setup,
        details=setup.details
        | dict(
            regional_evidence=setup.details["regional_evidence"] | dict(components=components),
            stop_regions=setup.details["stop_regions"]
            | dict(
                regional=dict(low=80, high=120, known_at=setup.inversion_time, id="block-union")
            ),
        ),
    )
    child = region_child(setup, bars, SPEC, "union_m5_12", 0.5)
    assert child.details["stop_regions"]["regional"]["low"] == 80
    assert child.details["stop_regions"]["regional"]["high"] == 120
    assert child.details["regional_evidence"]["components"][:-1] == components
