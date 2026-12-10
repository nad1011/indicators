"""Exact native Task7 decisions, original evidence, and transactional restart."""

import copy
import json
import os
from pathlib import Path

import pytest

from az03_native.strategy_vectors import FIELDS, export_strategy_vectors

ROOT = Path(__file__).parents[1]
FROZEN = ROOT / ".tmp/az03-native-reference-final"


@pytest.fixture(scope="module")
def vectors(tmp_path_factory):
    output = tmp_path_factory.mktemp("strategy") / "vectors"
    return export_strategy_vectors(FROZEN, output), output


def test_frozen_exact_strategy_vectors_cover_actual_composition(vectors):
    result, output = vectors
    assert result["reference_manifest_sha256"] == (
        "84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a"
    )
    assert len(result["reference_files"]) == 121
    assert "src/az03_mt5/strategy.py" in result["loaded_reference_files"]
    cases = result["cases"]
    for name in ("opening_0300", "opening_0930", "opening_1400", "opening_short"):
        assert len(cases[name]["setups"]) == 1
    assert cases["opening_rejected_first_break"]["setups"] == []
    assert [d["reason"] for d in cases["opening_rejected_first_break"]["opening_decisions"]].count(
        "first_break_missing_completed_h1_trend"
    ) == 1
    assert cases["opening_99_h1"]["opening"] == []
    assert len(cases["opening_dual_rejected"]["opening"]) == 1
    assert cases["opening_dual_rejected"]["setups"] == []
    assert len(cases["s04_required_without_pivot"]["s04"]) == 1
    assert cases["s04_required_without_pivot"]["setups"] == []
    assert cases["s04_before_100_h1"]["trend_decisions"][0]["gate_enabled"] is False
    assert cases["s04_before_100_h1"]["trend_decisions"][0]["h1_context"]["observed_hours"] < 100
    assert len(cases["s04_before_100_h1"]["setups"]) == 1
    optional = cases["opening_optional_without_pivot"]
    assert optional["setups"][0]["id"] == optional["prepared"][0]["id"]
    assert optional["setups"][0]["protection"] is None
    for name in ("s04_protected", "s04_short_protected", "s04_before_100_h1"):
        case = cases[name]
        final, prepared, required = (case[key][0] for key in ("setups", "prepared", "required"))
        assert final["id"] != required["id"]
        assert case["optional_protection"][0]["parent_setup_id"] == prepared["id"]
        for field in ("atr", "structure", "campaign_evidence", "priority", "shared_parent"):
            assert final[field] == prepared[field]
    trap = cases["collision_required_s04_rejected_0930"]
    assert len(trap["prepared"]) == 2
    assert trap["trend_merge"][0]["source_family"] == "s04"
    assert trap["trend_merge"][0]["allowed"] is True
    assert len(trap["setups"]) == 1 and trap["setups"][0]["source_family"] == "opening"
    assert any(
        not d["allowed"] and d["source_family"] == "s04" for d in trap["required_protection"]
    )
    assert cases["opening_below_tick"]["setups"] == []
    assert len(cases["opening_exact_tick"]["setups"]) == 1
    assert any(
        d["reason"] == "m5_protective_age_expired"
        for d in cases["protection_age"]["protection_timeline"]
    )
    assert any(
        d["reason"] == "m5_protection_gap_reset"
        for d in cases["protection_gap"]["protection_timeline"]
    )
    assert (output / "StrategyExpectedVectors.mqh").read_bytes() == (
        ROOT / "mt5/Tests/AZ03/StrategyExpectedVectors.mqh"
    ).read_bytes()


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1", reason="opt-in private DEMO native gate"
)
def test_native_strategy_full_stage_parity_and_transactional_restart(vectors):
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("strategy")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-strategy.json").read_text(encoding="utf-8-sig")
    )
    summary = json.loads(
        Path(evidence["artifacts"]["summary"]["path"]).read_text(encoding="utf-8-sig")
    )
    for name, case in vectors[0]["cases"].items():
        for field in FIELDS:
            assert summary["cases"][name][field] == case[field], (name, field)
    assert summary["cases"]["strategy_restart"]["matches"] is True
    guards = summary["cases"]["strategy_guards"]
    assert guards["passed"] is True
    assert len(guards["steps"]) == 7 and len(guards["restores"]) == 17
    for observation in guards["steps"] + guards["restores"]:
        assert all(observation[k] for k in ("rejected", "unchanged", "continued"))
    lifecycle = summary["cases"]["strategy_lifecycle"]
    assert lifecycle["passed"] is True
    assert len(lifecycle["forged"]) == 4 and len(lifecycle["valid"]) == 7
    for observation in lifecycle["forged"]:
        assert all(observation[k] for k in ("setup", "rejected", "unchanged", "continued"))
        assert observation["actual_openings"] == observation["expected_openings"]
    for observation in lifecycle["valid"]:
        assert all(observation[k] for k in ("restored", "preserved", "continued"))


def test_real_opening_and_native_m5_protection_are_wire_representable(vectors):
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    final = vectors[0]["cases"]["opening_whole_pivot_leg"]["setups"][0]
    common = event()
    record = {key: common[key] for key in ("version", "binding", "utc", "time_basis")}
    record.update(
        kind="setup",
        id=final["id"],
        source="opening_range",
        family=final["version"],
        parent_ids=[final["shared_parent"]],
        priority=final["priority"],
        direction=final["direction"],
        original_times=[final["mss_time"]],
        inversion_time=final["inversion_time"],
        fvg_time=None,
        h1_evidence=[],
        sweep_evidence=[],
        region_evidence=[],
        protection_evidence=[],
        atr=final["atr"],
        entry=final["entry"],
        stop=final["stop"],
        target=final["target"],
        structure_id=final["structure"]["id"],
        region_ids=[final["regions"]["regional"]["id"]],
        opening=dict(
            range=final["opening"],
            structure=final["structure"],
            trend=final["h1"],
            regional=final["regions"]["regional"],
            campaign_evidence=final["campaign_evidence"],
        ),
        shared=dict(
            source_family=final["source_family"],
            shared_parent_setup_id=final["shared_parent"],
            regional_mode=final["regional"]["mode"],
            m5_protection=final["protection"],
        ),
    )
    assert (
        validate_record(json.loads(json.dumps(record)), "setup")["shared"]["m5_protection"]
        == final["protection"]
    )
    for branch, field in (
        ("opening", "range"),
        ("opening", "structure"),
        ("shared", "shared_parent_setup_id"),
    ):
        broken = copy.deepcopy(record)
        del broken[branch][field]
        with pytest.raises(ValueError):
            validate_record(broken, "setup")
    broken = copy.deepcopy(record)
    broken["shared"]["m5_protection"]["pivot"]["formed_at"] = 1767225600
    with pytest.raises(ValueError):
        validate_record(broken, "setup")
