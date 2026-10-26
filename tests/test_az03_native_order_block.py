"""Frozen OB and S04 source-stage parity, never financial research."""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FROZEN = ROOT / ".tmp/az03-native-reference-final"


def test_order_block_frozen_vectors(tmp_path):
    from az03_native.order_block_vectors import export_order_block_vectors

    result = export_order_block_vectors(FROZEN, tmp_path / "vectors")
    cases = result["cases"]
    assert cases["ob_union"]["setups"]
    assert cases["ob_short"]["setups"]
    assert cases["ob_cancelled"]["setups"] == []
    assert any(d["reason"] == "block_already_used" for d in cases["ob_used"]["block_decisions"])
    assert cases["ob_no_external_sweep"]["raw"]
    assert cases["ob_no_external_sweep"]["setups"] == []
    assert cases["ob_retest_12"]["setups"]
    assert cases["ob_retest_13"]["setups"] == []
    assert cases["ob_gap_context_retained"]["setups"]
    parent = cases["ob_union"]["setups"][0]
    wide = cases["ob_union"]["widened"][0]
    assert [r["name"] for r in wide["regional"]["components"]] == ["block", "origin", "sweep"]
    assert wide["stop"] == parent["stop"] and wide["target"] == parent["target"]
    assert wide["structure"] is None
    assert cases["ob_union"]["annotated"][0]["structure"]
    assert (tmp_path / "vectors/OrderBlockExpectedVectors.mqh").read_bytes() == (
        ROOT / "mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh"
    ).read_bytes()


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1", reason="opt-in private DEMO native gate"
)
def test_native_order_block_stages_and_restart(tmp_path):
    from test_az03_native_runner import _run_fresh_native

    from az03_native.order_block_vectors import export_order_block_vectors

    _run_fresh_native("order_block")
    evidence = json.loads(
        (ROOT / ".tmp/az03-native-tests/latest-order_block.json").read_text(encoding="utf-8-sig")
    )
    summary = json.loads(
        Path(evidence["artifacts"]["summary"]["path"]).read_text(encoding="utf-8-sig")
    )
    expected = export_order_block_vectors(FROZEN, tmp_path / "vectors")
    for name, case in expected["cases"].items():
        for field in (
            "raw",
            "block_decisions",
            "decisions",
            "setups",
            "regional",
            "widened",
            "annotated",
            "merged_ids",
            "ifvg",
            "diagnostic_stops",
            "collision_ids",
        ):
            assert summary["cases"][name][field] == case[field]
    assert summary["cases"]["ob_restart"]["matches"] is True
    assert summary["cases"]["ob_guards"]["passed"] is True
    fixed = summary["cases"]["ob_fix1_checkpoint_evidence"]
    assert fixed["passed"] is True
    assert len(fixed["observations"]) == 8
    for observation in fixed["observations"]:
        assert all(observation[k] for k in ("same_double", "rejected", "unchanged", "continued"))
        assert observation["setups"] == expected["cases"]["ob_union"]["setups"]
    assert len(fixed["valid_observations"]) == 4
    for observation in fixed["valid_observations"]:
        assert all(observation[k] for k in ("restored", "preserved", "continued"))
        assert observation["actual_atr_text"] == observation["input_atr_text"]


def test_ob_s04_real_source_evidence_is_wire_representable(tmp_path):
    import copy

    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record
    from az03_native.order_block_vectors import export_order_block_vectors

    frozen = export_order_block_vectors(FROZEN, tmp_path / "vectors")
    case = frozen["cases"]["ob_union"]
    original, wide = case["setups"][0], case["annotated"][0]
    common = event()
    ob = copy.deepcopy(original["ob"])
    ob["raw_sweep"] = case["raw"][0]["ob"]["sweep"]
    ob["index"] = 18
    s04 = dict(
        parent_id=wide["parent"],
        original_regional_id=wide["regional"]["original_regional_setup_id"],
        components=wide["regional"]["components"],
        regional=wide["regions"]["regional"],
        buffer_atr=0.25,
        tick_size=0.1,
        structure=wide["structure"],
        campaign_region=wide["campaign_region"],
        campaign_evidence=wide["campaign_evidence"],
        campaign_policy=wide["campaign_policy"],
    )
    value = {k: common[k] for k in ("version", "binding", "utc", "time_basis")}
    value.update(
        kind="setup",
        id=wide["id"],
        source="order_block",
        family="order-block-v1",
        parent_ids=[wide["parent"]],
        priority=wide["priority"],
        direction=wide["direction"],
        original_times=[wide["mss_time"]],
        inversion_time=wide["inversion_time"],
        fvg_time=None,
        h1_evidence=[],
        sweep_evidence=[],
        region_evidence=[],
        protection_evidence=[],
        atr=wide["atr"],
        entry=wide["entry"],
        stop=wide["stop"],
        target=wide["target"],
        structure_id=wide["structure"]["id"],
        region_ids=[wide["regions"]["regional"]["id"]],
        ob=ob,
        s04=s04,
    )
    assert validate_record(json.loads(json.dumps(value)), "setup")["ob"]["raw_sweep"] != ob["sweep"]
    raw = copy.deepcopy(value)
    raw.update(
        id=case["raw"][0]["id"],
        source="order_block_raw",
        priority=None,
        structure_id=None,
        region_ids=[],
        parent_ids=[],
    )
    raw.pop("s04")
    raw["ob"]["sweep"] = case["raw"][0]["sweep"]
    assert validate_record(json.loads(json.dumps(raw)), "setup")["priority"] is None
    assert validate_record(raw, "setup")["structure_id"] is None
    assert value["structure_id"] == wide["structure"]["id"]
    assert value["priority"] == wide["priority"] and value["priority"]
    import re

    from az03_native.contracts import SCHEMA

    # JSON Schema pattern uses substring search. The offline validator's
    # fullmatch is stronger; the published contract must also stand alone.
    pattern = json.loads(SCHEMA.read_text())["$defs"]["ob_evidence"]["properties"][
        "displacement_atr_exact"
    ]["pattern"]
    text = ob["displacement_atr_exact"]
    for valid in (
        text,
        "2.0",
        "2.107142857142857142857142857E+0",
        "2.000000000000000000000000000E-7",
    ):
        candidate = copy.deepcopy(value)
        candidate["ob"]["displacement_atr_exact"] = valid
        assert validate_record(candidate, "setup")["ob"]["displacement_atr_exact"] == valid
        assert re.search(pattern, valid) is not None
    for invalid in (
        " " + text,
        "\t" + text,
        text + "junk",
        text + " ",
        text + "\n",
        "+" + text,
        text + "E+0x",
    ):
        candidate = copy.deepcopy(value)
        candidate["ob"]["displacement_atr_exact"] = invalid
        with pytest.raises(ValueError):
            validate_record(candidate, "setup")
        assert re.search(pattern, invalid) is None
    for branch, field in (
        ("ob", "displacement_atr_exact"),
        ("ob", "raw_sweep"),
        ("s04", "components"),
        ("s04", "structure"),
    ):
        broken = copy.deepcopy(value)
        del broken[branch][field]
        with pytest.raises(ValueError):
            validate_record(broken, "setup")
    broken = copy.deepcopy(value)
    broken["s04"]["structure"]["broken"]["formed_at"] = 1767225600
    with pytest.raises(ValueError):
        validate_record(broken, "setup")
