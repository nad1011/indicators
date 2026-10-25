"""Frozen oracle export and actual native H1 gate; no financial execution."""

import hashlib
import json
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FROZEN = ROOT / ".tmp/az03-native-reference-final"


def test_h1_export_uses_frozen_timeline_and_preserves_prefix(tmp_path):
    # Missing closure counters, future context, and altered EMA seeding must fail parity.
    from az03_native.fixtures import export_h1_vectors

    result = export_h1_vectors(FROZEN, tmp_path / "vectors")
    cases = result["cases"]
    closures = cases["recurring_closure"]["context_events"]
    assert [e["h1_closure"]["recognized"] for e in closures if e["h1_closure"]] == [
        False, False, True,
    ]
    trend = cases["h1_warmup"]["trend"]
    assert trend[98]["dual_direction"] is None
    assert trend[99]["dual_direction"] == "long"
    assert trend[99]["observed_hours"] == 100
    assert cases["continuity_prefix"]["context_events"] == (
        cases["continuity_long"]["context_events"][:20]
    )
    reasons = {d["reason"] for case in cases.values() for d in case["decisions"]}
    assert {"first_touch_respected", "first_touch_failed_respect",
            "formation_age_expired", "first_respect_deadline_expired",
            "opposite_qualified_fvg", "protected_fvg_far_close_broken",
            "keep_respected_protection_pending_same_direction"} <= reasons
    for name, expected in result["reference_files"].items():
        assert hashlib.sha256((FROZEN / "bytes" / name).read_bytes()).hexdigest() == expected
        if name.startswith(("src/indicators/", "src/az03_mt5/")):
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    assert json.loads((tmp_path / "vectors/h1-vectors.json").read_text()) == result
    assert (tmp_path / "vectors/H1ExpectedVectors.mqh").read_bytes() == (
        ROOT / "mt5/Tests/AZ03/H1ExpectedVectors.mqh"
    ).read_bytes()
    for exact, below in (("touch_tick_exact", "touch_tick_below"),
                         ("body_half_atr_exact", "body_half_atr_below"),
                         ("gap_tick_exact", "gap_tick_below")):
        stage = "first_touch" if exact.startswith("touch") else "formation"
        assert any(d["allowed"] for d in cases[exact]["decisions"] if d["stage"] == stage)
        assert not any(d["allowed"] for d in cases[below]["decisions"] if d["stage"] == stage)


def test_h1_export_rejects_write_inside_frozen_reference(tmp_path):
    from az03_native.fixtures import export_h1_vectors

    frozen = tmp_path / "reference"
    frozen.mkdir()
    (frozen / "manifest.json").write_text('{"files": {}}')
    with pytest.raises(ValueError, match="outside frozen reference"):
        export_h1_vectors(frozen, frozen / "derived")


def test_h1_export_rejects_changed_frozen_source(tmp_path):
    from az03_native.fixtures import export_h1_vectors

    frozen = tmp_path / "reference"
    (frozen / "bytes").mkdir(parents=True)
    (frozen / "bytes/source.py").write_bytes(b"changed")
    (frozen / "manifest.json").write_text(json.dumps({
        "files": {"source.py": {"sha256": "0" * 64}},
    }))
    with pytest.raises(ValueError, match="frozen reference hash mismatch"):
        export_h1_vectors(frozen, tmp_path / "out")


def test_h1_export_rejects_incomplete_frozen_sources(tmp_path):
    from az03_native.fixtures import export_h1_vectors

    frozen = tmp_path / "reference"
    frozen.mkdir()
    (frozen / "manifest.json").write_text('{"files": {}}')
    with pytest.raises(ValueError, match="frozen H1 source required"):
        export_h1_vectors(frozen, tmp_path / "out")


def test_h1_checkpoint_contract_keeps_exact_lineage_and_rejects_missing_fields():
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    common = event()
    value = {k: common[k] for k in ("version", "binding", "utc", "time_basis")}
    checkpoint = dict(
        configured=True, symbol="NAS100", tick_size=0.1, decimal_places=14,
        segment_hours=15, atr_observed_hours=15, ranges=["9007199254740993"] * 14,
        range_places=[14] * 14, prior_atr_sum="9007199254740993", prior_atr_places=14,
        prior_atr_ready=True, previous=[], closures=[dict(signature="daily:18:00:00:00:21600",
                                                        count="3")],
        context=dict(active=None, pending=None, closure=None, observed_at=common["utc"],
                     observed_hours=100, ema20=100.0, ema50=99.0, direction=None,
                     dual_direction="long", slope_direction="long"),
    )
    value.update(kind="state", id="checkpoint", positions=[], consumed_regions=[], attempts=[],
                 intents=[], last_event_id=None, h1=checkpoint)
    assert validate_record(value, "state")["h1"]["ranges"][0] == "9007199254740993"
    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())
    pattern = schema["$defs"]["h1_checkpoint"]["properties"]["prior_atr_sum"]["pattern"]
    # JSON Schema pattern searches; it must not accept an embedded integer substring.
    for invalid in ("bad1", "1bad", "123\n"):
        assert re.search(pattern, invalid) is None
    checkpoint.pop("range_places")
    with pytest.raises(ValueError):
        validate_record(value, "state")
    checkpoint["range_places"] = [14] * 14
    checkpoint["prior_atr_sum"] = 9007199254740993
    with pytest.raises(ValueError):
        validate_record(value, "state")


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in authorized private DEMO native test")
def test_native_h1_timelines_and_midpoint_restart():
    from test_az03_native_runner import _run_fresh_native

    _run_fresh_native("h1")
    evidence = json.loads((ROOT / ".tmp/az03-native-tests/latest-h1.json").read_text(
        encoding="utf-8-sig"
    ))
    summary = json.loads(Path(evidence["artifacts"]["summary"]["path"]).read_text(
        encoding="utf-8-sig"
    ))
    assert summary["cases"]["recurring_closure"]["recognized"] == [False, False, True]
    assert summary["cases"]["h1_warmup"]["eligible_at_observed_hours"] == 100
    assert summary["cases"]["h1_restart"]["events"] == (
        summary["cases"]["h1_continuous"]["events"]
    )
