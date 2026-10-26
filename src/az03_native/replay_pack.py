"""Prepare separately hashed offline replay inputs without altering raw archives."""

import gzip
import hashlib
import json
import shutil
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from az03_native.compare import VERSION, sha256, verify_files

STAGE_FIELDS = [
    "s04",
    "opening",
    "prepared",
    "trend",
    "required",
    "setups",
    "opening_decisions",
    "protection_timeline",
    "trend_decisions",
    "trend_merge",
    "required_protection",
    "required_merge",
    "optional_protection",
    "optional_merge",
    "h1_decisions",
    "daily_decisions",
    "ifvg_decisions",
    "block_decisions",
]
SOURCE = "5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9"
QUALITY = "0979de29d54b2d3374f9b21db4219311ee207c28fe9cadd21741bc7b57da7452"


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def inventory(root):
    return {
        path.relative_to(root).as_posix(): {"sha256": sha256(path), "size": path.stat().st_size}
        for path in sorted(root.rglob("*"))
        if path.is_file() and path != root / "manifest.json"
    }


def quality_bindings(evidence, *, mapping=None):
    evidence = Path(evidence)
    if sha256(evidence / "recent-bar-quality.jsonl.gz") != QUALITY:
        raise ValueError("quality archive hash mismatch")
    mapping = mapping or json.loads((evidence / "quality-rowid-map.json").read_text())
    for name, info in mapping["input_files"].items():
        if sha256(evidence / name) != info["sha256"]:
            raise ValueError("quality input hash mismatch")
    with gzip.open(evidence / "recent-bar-quality.jsonl.gz", "rb") as stream:
        lines = list(stream)
    result, identities = {}, set()
    for record in mapping["records"]:
        index = record["quality_index"]
        rowid, label = record["original_rowid"], record["original_candle_open"]
        if (
            not isinstance(rowid, str)
            or not rowid.isdecimal()
            or rowid in result
            or index in identities
            or not 0 <= index < len(lines)
            or hashlib.sha256(lines[index].replace(b"\r\n", b"\n")).hexdigest()
            != record["quality_line_sha256"]
            or json.loads(lines[index])["timeframe"] != record["timeframe"]
            or json.loads(lines[index])["time"] != record["original_quality_epoch"]
            or int(datetime.fromisoformat(label).timestamp()) != record["original_quality_epoch"]
        ):
            raise ValueError("quality mapping duplicate/orphan/original identity mismatch")
        result[rowid] = record
        identities.add(index)
    if len(result) != len(lines) or Counter(r["timeframe"] for r in result.values()) != {
        "M5": 40,
        "H1": 958,
    }:
        raise ValueError("quality count mismatch")
    return result


def _clock(first, until):
    start = first - first % 86400 - 86400
    end = until + 2 * 86400
    ny, rows = ZoneInfo("America/New_York"), []
    cursor, offset = start, None
    for stamp in range(start, end + 3600, 3600):
        current = int(datetime.fromtimestamp(stamp, UTC).astimezone(ny).utcoffset().total_seconds())
        if offset is not None and current != offset:
            rows.append([cursor, stamp, offset])
            cursor = stamp
        offset = current
    rows.append([cursor, end + 3600, offset])
    return {
        "version": "archive-label-as-UTC-test-v1",
        "certified_broker_history": False,
        "assumption": (
            "original archive labels preserved; synthetic server=label epoch, UTC=label epoch"
        ),
        "server_rows": [[start, end + 3600, start, end + 3600, 0]],
        "ny_rows": rows,
        "ny_source": "Python zoneinfo America/New_York dated test rows",
    }


def build_pack(raw, evidence, derivation, integrity, frozen, output):
    """Bind the predeclared entire common window, all original rows and998flags."""
    raw, evidence, derivation, integrity, frozen, output = map(
        Path, (raw, evidence, derivation, integrity, frozen, output)
    )
    raw_manifest = json.loads((raw / "manifest.json").read_text())
    verify_files(raw_manifest, raw)
    proof = json.loads(derivation.read_text())
    if (
        proof["original_copy_sha256"] != SOURCE
        or proof["source_files"][Path(proof["source"]).name]["sha256"] != SOURCE
        or proof["checkpoint_sha256"] != raw_manifest["source_sha256"]
        or proof["all_schemas_rowids_values_equal"] is not True
    ):
        raise ValueError("original/derived source identity proof mismatch")
    quality = quality_bindings(evidence)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(raw, output / "raw")
    shutil.copytree(evidence, output / "evidence")
    shutil.copyfile(derivation, output / "evidence/derivation.json")
    shutil.copyfile(integrity, output / "evidence/history-integrity.json")
    with (raw / "tables/metadata.jsonl").open(encoding="utf-8") as stream:
        metadata = json.loads(next(stream))
    spec = json.loads(metadata["values"][1])
    dump(output / "spec.json", spec)
    counts, ranges, matched, epochs = Counter(), {}, set(), {}
    streams = {
        tf: (output / (tf.lower() + ".tsv")).open("w", encoding="utf-8", newline="\n")
        for tf in ("M5", "H1")
    }
    try:
        with (raw / "tables/candles.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                symbol, tf, label, payload = row["values"]
                bar = json.loads(payload)
                rowid, epoch = str(row["rowid"]), int(datetime.fromisoformat(label).timestamp())
                if (
                    symbol != "NAS100"
                    or tf not in streams
                    or bar["open_time"] != label
                    or epoch <= epochs.get(tf, 0)
                ):
                    raise ValueError("raw candle identity/order mismatch")
                flag = quality.get(rowid)
                if flag:
                    if flag["timeframe"] != tf or flag["original_candle_open"] != label:
                        raise ValueError("quality original row binding mismatch")
                    matched.add(rowid)
                values = [
                    rowid,
                    epoch,
                    *(repr(bar[k]) for k in ("open", "high", "low", "close", "volume")),
                    "null" if bar["spread"] is None else repr(bar["spread"]),
                    label,
                    "" if flag is None else str(flag["quality_index"]),
                ]
                streams[tf].write("\t".join(map(str, values)) + "\n")
                counts[tf] += 1
                ranges.setdefault(tf, [label, label])[1] = label
                epochs[tf] = epoch
    finally:
        for stream in streams.values():
            stream.close()
    if counts != {"M5": 129092, "H1": 10887} or matched != set(quality):
        raise ValueError("incomplete common window/quality binding")
    if ranges != {
        "M5": ["2024-12-02T01:05:00+00:00", "2026-10-06T17:15:00+00:00"],
        "H1": ["2024-12-02T01:00:00+00:00", "2026-10-06T16:00:00+00:00"],
    }:
        raise ValueError("unexpected complete window ranges")
    clock = _clock(int(datetime.fromisoformat(ranges["H1"][0]).timestamp()), epochs["M5"] + 300)
    dump(output / "clock.json", clock)
    with (output / "clock.tsv").open("w", encoding="ascii", newline="\n") as stream:
        for row in clock["server_rows"]:
            stream.write("server\t" + "\t".join(map(str, row)) + "\n")
        for row in clock["ny_rows"]:
            stream.write("ny\t" + "\t".join(map(str, row)) + "\n")
    # Native parses only exact numeric/spec and clock adapter data; raw evidence remains bound.
    (output / "spec.tsv").write_text(
        "\t".join(
            str(spec[k])
            for k in (
                "tick_size",
                "tick_value",
                "point",
                "digits",
                "volume_min",
                "volume_max",
                "volume_step",
            )
        )
        + "\n"
    )
    manifest = {
        "version": VERSION,
        "closes": counts["M5"],
        "h1_rows": counts["H1"],
        "h1_consumed": counts["H1"],
        "ranges": ranges,
        "quality_counts": {"M5": 40, "H1": 958},
        "stage_fields": STAGE_FIELDS,
        "raw_float_tolerances": {
            "stages.*.*.atr": "0.00000001",
            "stages.*.*.h1_context.ema20": "0.00000001",
            "stages.*.*.h1_context.ema50": "0.00000001",
        },
        "checkpoints": [200, 64546, 120000],
        "binding": {
            "source_sha256": SOURCE,
            "derived_sha256": raw_manifest["source_sha256"],
            "derivation_sha256": sha256(derivation),
            "raw_manifest_sha256": sha256(raw / "manifest.json"),
            "quality_archive_sha256": QUALITY,
            "quality_map_sha256": sha256(evidence / "quality-rowid-map.json"),
            "spec_sha256": sha256(output / "spec.json"),
            "clock_sha256": sha256(output / "clock.json"),
            "clock_certified": False,
            "frozen_manifest_sha256": sha256(frozen / "manifest.json"),
            "m5_sha256": sha256(output / "m5.tsv"),
            "h1_sha256": sha256(output / "h1.tsv"),
        },
    }
    dump(output / "binding.json", manifest["binding"])
    (output / "control.tsv").write_text("129092\t10887\t200\t64546\t120000\n")
    manifest["files"] = inventory(output)
    dump(output / "manifest.json", manifest)
    return manifest
