"""Frozen source vectors and native IFVG observations; no financial runs."""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FROZEN = ROOT / ".tmp/az03-native-reference-final"


def test_ifvg_frozen_source_vectors(tmp_path):
    from az03_native.ifvg_vectors import export_ifvg_vectors

    result = export_ifvg_vectors(FROZEN, tmp_path / "vectors")
    cases = result["cases"]
    assert cases["ifvg_long"]["setups"]
    assert cases["ifvg_short"]["setups"]
    assert cases["ifvg_without_sweep"]["setups"] == []
    assert cases["no_valid_h1"]["setups"] == []
    assert cases["first_partial_ny_day"]["daily"]["levels"] == []
    assert cases["sweep_age_12"]["setups"]
    assert cases["sweep_age_13"]["setups"] == []
    assert cases["zone_age_30"]["setups"]
    assert cases["zone_age_31"]["setups"] == []
    assert cases["gap_repeated_old_context"]["setups"] == []
    assert cases["gap_context_at_reopen"]["setups"]
    assert cases["gap_context_inside_missing"]["setups"] == []
    assert cases["simultaneous_opposite_sweeps"]["decisions"][0]["reasons"] == [
        "ambiguous_two_sided_sweep",
        "missing_recent_sweep",
    ]
    pivots = cases["multiple_pivots"]
    assert pivots["ifvg_sweeps"][-1]["sweeps"]["long"]["level"]["index"] == 18
    assert pivots["ob_sweeps"][-1]["sweeps"]["long"]["level"]["index"] == 15
    assert cases["pivot_age_72"]["ob_sweeps"][-1]["sweeps"]
    assert cases["pivot_age_73"]["ob_sweeps"][-1]["sweeps"] == {}
    assert "origin" not in cases["origin_absent_small_body"]["setups"][0]["details"]["stop_regions"]
    assert cases["atr_buffer_above_tick"]["setups"][0]["details"]["atr_inversion"] * 0.05 > 0.1
    assert (tmp_path / "vectors/IfvgExpectedVectors.mqh").read_bytes() == (
        ROOT / "mt5/Tests/AZ03/IfvgExpectedVectors.mqh"
    ).read_bytes()
    assert "src/indicators/ob_pdh_ifvg_scan.py" in result["loaded_reference_files"]


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1", reason="opt-in private DEMO native gate"
)
def test_native_ifvg_source_and_restart(tmp_path):
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("ifvg")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-ifvg.json").read_text(encoding="utf-8-sig")
    )
    summary = json.loads(
        Path(evidence["artifacts"]["summary"]["path"]).read_text(encoding="utf-8-sig")
    )
    cases = summary["cases"]
    assert cases["ifvg_long"]["setups"]
    assert cases["ifvg_short"]["setups"]
    assert cases["ifvg_without_sweep"]["setups"] == []
    assert cases["first_partial_ny_day"]["published_levels"] == []
    assert cases["ifvg_restart"]["matches"] is True
    context_fix = cases["ifvg_fix1_context_restore"]
    assert all(
        context_fix[field] for field in ("rejected", "unchanged", "step_rejected", "continued")
    )
    assert len(context_fix["observations"]) == 5
    assert all(row["actual_parent_count"] == 1 for row in context_fix["observations"])
    daily_fix = cases["ifvg_fix1_daily_restore"]
    assert all(daily_fix[field] for field in ("rejected", "unchanged", "continued"))
    assert len(daily_fix["observations"]) == 8
    for row in daily_fix["observations"]:
        assert [level["price"] for level in row["published_levels"]] == [99.0, 101.0]
    boundary = cases["ifvg_fix1_crossing_boundary"]
    assert boundary["restored"] is True and boundary["continued"] is True
    assert boundary["open_time"] == "2026-01-06T21:57:00+00:00"
    assert boundary["day_end"] == "2026-01-06T22:00:00+00:00"
    assert boundary["close_time"] == "2026-01-06T22:02:00+00:00"
    from az03_native.ifvg_vectors import export_ifvg_vectors

    frozen = export_ifvg_vectors(FROZEN, tmp_path / "vectors")
    for name, expected in frozen["cases"].items():
        actual = cases[name]
        for field in ("setups", "decisions", "ob_sweeps", "ifvg_sweeps"):
            assert actual[field] == expected[field]
        assert actual["published_levels"] == expected["daily"]["levels"]
        assert actual["daily_decisions"] == expected["daily"]["decisions"]


def test_ifvg_checkpoint_schema_retains_gap_floor_and_rejects_missing_evidence():
    import copy

    from az03_native_state_vectors import state_wire_fixture
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    common = event()
    value = state_wire_fixture(common)
    context = dict(
        active=None,
        pending=None,
        closure=None,
        observed_at=common["utc"],
        observed_hours=0,
        ema20=0.0,
        ema50=0.0,
        direction=None,
        dual_direction=None,
        slope_direction=None,
    )
    checkpoint = dict(
        configured=True,
        symbol="NAS100",
        tick_size=0.1,
        index=1,
        segment=1,
        context_floor=common["utc"],
        previous=[],
        ranges=[2.0],
        zones=[],
        context=context,
    )
    value.update(
        kind="state",
        id="ifvg-checkpoint",
        positions=[],
        consumed_regions=[],
        attempts=[],
        intents=[],
        last_event_id=None,
        ifvg=checkpoint,
    )
    assert validate_record(value, "state")["ifvg"]["context_floor"] == common["utc"]
    for field in ("context_floor", "ranges", "zones", "context"):
        broken = copy.deepcopy(value)
        del broken["ifvg"][field]
        with pytest.raises(ValueError):
            validate_record(broken, "state")
    broken = copy.deepcopy(value)
    broken["ifvg"]["context_floor"] = 1767225600
    with pytest.raises(ValueError):
        validate_record(broken, "state")
