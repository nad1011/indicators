"""Frozen oracle export and actual native H1 gate; no financial execution."""

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FROZEN = ROOT / ".tmp/az03-native-reference-final"
# Task14 explicitly changes these operational entry points to fence the legacy
# sender. The reference bytes remain immutable; signal dependencies still must
# match the frozen source exactly. Ownership behavior has its own regressions.
MIGRATION_OPERATIONAL_FILES = {
    "src/az03_mt5/execution.py", "src/az03_mt5/runtime.py", "src/az03_mt5/web_service.py",
}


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
        if (name.startswith(("src/indicators/", "src/az03_mt5/"))
                and name not in MIGRATION_OPERATIONAL_FILES):
            current = (ROOT / name).read_bytes()
            if name == "src/az03_mt5/manual_be.py":
                # Task14's fourth legacy send boundary adds only the ownership
                # import and guard. Strip that exact overlay, then retain the
                # full frozen-byte comparison for every management decision.
                overlay = b"from .ownership import python_write_guard\n"
                wrapper = b"        with python_write_guard(self.home):\n"
                assert current.count(overlay) == current.count(wrapper) == 1
                current = current.replace(overlay, b"")
                start = current.index(wrapper)
                end = current.index(b"        observed = e.api.positions_get()\n", start)
                guarded = current[start + len(wrapper):end].splitlines(keepends=True)
                assert guarded and all(line.startswith(b"    ") for line in guarded)
                current = current[:start] + b"".join(line[4:] for line in guarded) + current[end:]
            assert hashlib.sha256(current).hexdigest() == expected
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
    from az03_native_state_vectors import state_wire_fixture
    from test_az03_native_contracts import event

    from az03_native.contracts import validate_record

    common = event()
    value = state_wire_fixture(common)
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


def test_warmup_formation_decision_contract_preserves_absent_atr_and_real_zero(tmp_path):
    # Requiring a numeric ATR string loses real atr_warmup evidence; coercing
    # absence to "0" invents a measured ATR. Exercise the complete wire record.
    from test_az03_native_contracts import broker_bar, event

    from az03_native.contracts import validate_record
    from az03_native.fixtures import export_h1_vectors

    vectors = export_h1_vectors(FROZEN, tmp_path / "vectors")
    frozen = next(d for case in vectors["cases"].values() for d in case["decisions"]
                  if d["reason"] == "atr_warmup")
    zone = dict(frozen["evidence"]["formation"])
    assert zone["middle_prior_atr_exact"] is None
    zone.pop("rule")  # Frozen rule metadata is not a typed zone wire field.
    bars = []
    for index, bar in enumerate(zone["formation_bars"]):
        bars.append({**broker_bar(), "id": f"warmup-source-{index}", "timeframe": "H1",
                     "time_basis": "utc", "utc": bar["close_time"],
                     "utc_open": bar["open_time"], "utc_close": bar["close_time"],
                     "server_open": int(datetime.fromisoformat(bar["open_time"]).timestamp()),
                     "server_close": int(datetime.fromisoformat(bar["close_time"]).timestamp()),
                     **{key: bar[key] for key in ("open", "high", "low", "close")}})
    zone.update(formation_bars=bars, respect_bar=None, middle_atr_sum="0",
                middle_atr_scale=1, middle_atr_places=0)
    record = {key: event()[key] for key in ("version", "binding", "time_basis")}
    record.update(kind="decision", id="warmup-decision", setup_id=zone["id"],
                  utc=frozen["known_at"], stage=frozen["stage"], allowed=frozen["allowed"],
                  reason=frozen["reason"], evidence=[],
                  h1=dict(active=None, pending=None, formation=zone, previous_active=None,
                          newest=None, closure=None, touch=None))
    actual = validate_record(json.loads(json.dumps(record)), "decision")
    assert actual["h1"]["formation"]["middle_prior_atr_exact"] is None
    assert actual["h1"]["formation"]["id"] == frozen["evidence"]["formation"]["id"]
    zone["middle_prior_atr_exact"] = "0"
    assert validate_record(record, "decision")["h1"]["formation"]["middle_prior_atr_exact"] == "0"
    for invalid in ("", "bad1", "1bad", "0\n", 0):
        zone["middle_prior_atr_exact"] = invalid
        with pytest.raises(ValueError):
            validate_record(record, "decision")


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
    assert summary["cases"]["h1_mixed_utc_restore"] == {
        "contiguous_restart_matches": True, "formation_restart_matches": True,
    }
