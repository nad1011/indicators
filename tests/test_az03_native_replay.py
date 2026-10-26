"""Offline pack and frozen observation contract; no financial/account runs."""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.fixture
def prepared_replay_inputs():
    """Historical artifacts are optional offline inputs, never a native run."""
    if os.environ.get("AZ03_REPLAY_INTEGRATION") != "1":
        pytest.skip("set AZ03_REPLAY_INTEGRATION=1 for prepared historical/frozen replay inputs")
    required = (
        ".tmp/task8-common-raw/manifest.json",
        ".tmp/task8-common-raw/tables/candles.jsonl",
        ".tmp/task8-common-raw/tables/metadata.jsonl",
        ".tmp/task8-preflight/input-evidence/quality-rowid-map.json",
        ".tmp/task8-preflight/input-evidence/recent-bar-quality.jsonl.gz",
        ".tmp/task8-preflight/input-evidence/recent-cache-manifest.json",
        ".tmp/task8-source-checkpoint/derivation.json",
        ".tmp/task8-preflight/recent-history-check.json",
        ".tmp/az03-native-reference-final/manifest.json",
        ".tmp/az03-native-reference-final/bytes",
    )
    missing = [name for name in required if not (ROOT / name).exists()]
    if missing:
        pytest.skip("prepared replay inputs missing: " + ", ".join(missing))


@pytest.mark.usefixtures("prepared_replay_inputs")
def test_complete_pack_preserves_all_rows_quality_and_original_clock(tmp_path):
    from az03_native.replay_pack import build_pack

    manifest = build_pack(
        ROOT / ".tmp/task8-common-raw",
        ROOT / ".tmp/task8-preflight/input-evidence",
        ROOT / ".tmp/task8-source-checkpoint/derivation.json",
        ROOT / ".tmp/task8-preflight/recent-history-check.json",
        ROOT / ".tmp/az03-native-reference-final",
        tmp_path / "pack",
    )
    assert manifest["closes"] == 129092
    assert manifest["h1_consumed"] == manifest["h1_rows"] == 10887
    assert manifest["quality_counts"] == {"M5": 40, "H1": 958}
    assert manifest["binding"]["source_sha256"] == (
        "5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9"
    )
    assert manifest["binding"]["clock_certified"] is False
    assert manifest["ranges"]["M5"][0] == "2024-12-02T01:05:00+00:00"
    with (tmp_path / "pack/m5.tsv").open() as stream:
        first = stream.readline().split("\t")
    assert first[:2] == ["1", "1733101500"]
    assert first[-2] == "2024-12-02T01:05:00+00:00"
    assert manifest["files"]["evidence/recent-bar-quality.jsonl.gz"]["sha256"] == (
        "0979de29d54b2d3374f9b21db4219311ee207c28fe9cadd21741bc7b57da7452"
    )


@pytest.mark.usefixtures("prepared_replay_inputs")
def test_quality_join_rejects_orphan_duplicate_or_changed_original(tmp_path):
    from az03_native.replay_pack import quality_bindings

    evidence = ROOT / ".tmp/task8-preflight/input-evidence"
    mapping = json.loads((evidence / "quality-rowid-map.json").read_text())
    mapping["records"][0]["original_rowid"] = "orphan"
    with pytest.raises(ValueError, match="quality"):
        quality_bindings(evidence, mapping=mapping)


@pytest.mark.usefixtures("prepared_replay_inputs")
def test_frozen_observer_captures_real_batch_and_prefix_causality(tmp_path):
    from az03_native.replay_reference import export_synthetic

    result = export_synthetic(ROOT / ".tmp/az03-native-reference-final", tmp_path)
    assert result["prefix_checks"] > 0
    assert result["loaded_reference_files"]
    assert result["synthetic_cases"] == 29
    assert result["algorithm"] == "untouched frozen az03_mt5.strategy.scan"
    assert result["stage_fields"][-4:] == [
        "h1_decisions",
        "daily_decisions",
        "ifvg_decisions",
        "block_decisions",
    ]


def test_test_codec_covers_complete_reviewed_save_closure():
    from az03_native.replay_codec import codec_source, save_closure

    types = (ROOT / "mt5/Include/AZ03/Types.mqh").read_text()
    closure = save_closure(types)
    assert len(closure) == 34
    assert sum(len(fields) for fields in closure.values()) == 305
    assert sum(array == "" for fields in closure.values() for _, _, array in fields) == 31
    assert {
        (kind, name, size)
        for kind, fields in closure.items()
        for _, name, size in fields
        if size not in (None, "")
    } == {("AZOpeningCheckpoint", "windows", "3"), ("AZH1Zone", "formation_bars", "3")}
    generated = codec_source(types)
    # Independent reviewer inventory, rather than a common filtered encoder list.
    documented = json.loads(
        (ROOT / "tests/fixtures/az03_native_pure_checkpoint_fields.json").read_text()
    )
    assert set(documented) == set(closure)
    for kind, fields in closure.items():
        assert [
            name + ("[" + size + "]" if size is not None else "") for _, name, size in fields
        ] == documented[kind]
    assert (ROOT / "mt5/Tests/AZ03/ReplayCodec.mqh").read_text() == generated
