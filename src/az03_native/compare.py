"""Strict streaming comparison of immutable offline AZ03 decision journals."""

import fnmatch
import hashlib
import json
import shutil
from datetime import datetime
from decimal import Decimal, DecimalException
from itertools import zip_longest
from pathlib import Path

VERSION = "az03-replay-v1"
# Only raw, non-executable diagnostics can be relaxed. A caller cannot authorize
# tolerance for prices, priority, identity, decision outcomes or input values.
DIAGNOSTICS = {"atr", "ema20", "ema50", "slope", "body", "middle_prior_atr"}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_json(text):
    def bad_constant(value):
        raise ValueError("nonfinite JSON value: " + value)

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result

    return json.loads(
        text, parse_float=Decimal, parse_constant=bad_constant, object_pairs_hook=unique
    )


def verify_files(manifest, root):
    files = {}
    for name, info in manifest["files"].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError("missing/escaping bound artifact: " + name)
        if path.stat().st_size != info["size"] or sha256(path) != info["sha256"]:
            raise ValueError("artifact hash/size mismatch: " + name)
        files[path] = info
    return files


def _difference(a, b, tolerances, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return path + ": missing/extra fields"
        for key in a:
            diff = _difference(a[key], b[key], tolerances, path + "." + key if path else key)
            if diff:
                return diff
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return path + ": missing/extra ordered values"
        for index, (left, right) in enumerate(zip(a, b, strict=True)):
            diff = _difference(left, right, tolerances, path + "." + str(index))
            if diff:
                return diff
    elif (
        isinstance(a, (int, Decimal))
        and not isinstance(a, bool)
        and isinstance(b, (int, Decimal))
        and not isinstance(b, bool)
    ):
        if a != b:
            for pattern, tolerance in tolerances.items():
                if fnmatch.fnmatchcase(path, pattern) and abs(Decimal(a) - Decimal(b)) <= tolerance:
                    return None
            return path + f": numeric mismatch {a!s} != {b!s}"
    elif type(a) is not type(b) or a != b:
        return path + f": exact mismatch {a!r} != {b!r}"
    return None


def _rows(path, manifest, start=0, *, native=False):
    with path.open(encoding="utf-8-sig") as stream:
        first = stream.readline()
        if not first:
            raise ValueError("missing trace header")
        header = load_json(first)
        expected = {"kind": "header", "version": VERSION, "binding": manifest["binding"]}
        if native and "native_nonce" in manifest:
            expected.update(
                nonce=manifest["native_nonce"],
                input_manifest_sha256=manifest["input_manifest_sha256"],
            )
        if header != expected:
            raise ValueError("trace header/source/clock binding mismatch")
        sequence, cursor, last_close = start, 0, None
        for line in stream:
            row = load_json(line)
            if not isinstance(row, dict):
                raise ValueError("malformed trace row: object required")
            if row.get("kind") == "footer":
                if row != {
                    "kind": "footer",
                    "complete": True,
                    "closes": manifest["closes"],
                    "h1_consumed": manifest["h1_consumed"],
                }:
                    raise ValueError("incomplete/count-mismatched footer")
                if sequence != manifest["closes"] or cursor != manifest["h1_consumed"]:
                    raise ValueError("incomplete input consumption")
                if stream.read():
                    raise ValueError("records after completion footer")
                return
            if (
                row.get("kind") != "close"
                or row.get("sequence") != sequence
                or not isinstance(row.get("id"), str)
                or not row["id"]
                or not isinstance(row.get("open"), int)
                or row.get("close") != row["open"] + 300
                or (last_close is not None and row["open"] < last_close)
                or not isinstance(row.get("h1_cursor"), int)
                or row["h1_cursor"] < cursor
                or not isinstance(row.get("quality"), list)
                or set(row.get("stages", {})) != set(manifest["stage_fields"])
                or any(not isinstance(value, list) for value in row["stages"].values())
            ):
                raise ValueError("missing/duplicate/out-of-order/malformed close " + str(sequence))
            sequence, cursor, last_close = sequence + 1, row["h1_cursor"], row["close"]
            yield row
        raise ValueError("missing completion footer")


def compare_journals(reference: Path, native: Path, manifest: Path) -> dict:
    """Reject any missing row, changed decision, hash failure or restart suffix."""
    count = 0
    try:
        reference, native, manifest = map(
            lambda p: Path(p).resolve(), (reference, native, manifest)
        )
        config = load_json(manifest.read_text(encoding="utf-8-sig"))
        if config["version"] != VERSION:
            raise ValueError("unsupported replay schema")
        files = verify_files(config, manifest.parent)
        if reference not in files or native not in files:
            raise ValueError("unbound decision journal")
        tolerances = {}
        for pattern, value in config.get("raw_float_tolerances", {}).items():
            tolerance = Decimal(value)
            if (
                pattern.split(".")[-1] not in DIAGNOSTICS
                or not pattern.startswith("stages.")
                or not tolerance.is_finite()
                or not 0 <= tolerance <= Decimal("0.00000001")
            ):
                raise ValueError("unsafe raw diagnostic tolerance: " + pattern)
            tolerances[pattern] = tolerance
        for left, right in zip_longest(
            _rows(reference, config), _rows(native, config, native=True)
        ):
            if left is None or right is None:
                raise ValueError("missing/extra processed close")
            difference = _difference(left, right, tolerances)
            if difference:
                raise ValueError(f"close {count}: {difference}")
            count += 1
        for restart in config.get("restarts", []):
            path = (manifest.parent / restart["path"]).resolve()
            start = restart["next_sequence"]
            if path not in files or not isinstance(start, int) or not 0 <= start < count:
                raise ValueError("unbound/invalid restart artifact")
            baseline = (r for r in _rows(native, config, native=True) if r["sequence"] >= start)
            for left, right in zip_longest(baseline, _rows(path, config, start, native=True)):
                if left is None or right is None or _difference(left, right, tolerances):
                    raise ValueError("restart suffix mismatch")
        return {"passed": True, "compared_closes": count, "unexplained_mismatches": 0}
    except (OSError, ValueError, KeyError, TypeError, StopIteration, DecimalException) as error:
        return {"passed": False, "compared_closes": count, "error": str(error)}


def bind_native(pack: Path, native: Path, output: Path, workspace: Path) -> Path:
    """Build a new comparison bundle from an accepted immutable native run.

    The runner's original InputPack remains unchanged. An unaccepted run cannot
    acquire accepted provenance by copying its apparently successful trace.
    """
    from az03_native.fixtures import validate_native_evidence
    from az03_native.replay_pack import dump, inventory

    pack, native, output, workspace = (Path(p).resolve() for p in (pack, native, output, workspace))
    evidence_path = native.parent.parent / "provenance.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8-sig"))
    if not validate_native_evidence(
        evidence,
        workspace,
        suite="replay",
        invocation_nonce=evidence["nonce"],
        not_before=datetime.fromisoformat(evidence["started_utc"]),
    )["accepted"]:
        raise ValueError("native run lacks accepted current-source provenance")
    inputs = evidence["input_pack"]
    if sha256(pack / "manifest.json") != inputs["manifest.json"]["sha256"]:
        raise ValueError("native run used a different InputPack")
    config = json.loads((pack / "manifest.json").read_text())
    verify_files(config, pack)
    artifacts = evidence["replay_artifacts"]
    if native != Path(artifacts["replay-baseline.jsonl"]["path"]).resolve():
        raise ValueError("native argument must identify retained baseline journal")
    shutil.copytree(pack, output)
    shutil.copyfile(output / "manifest.json", output / "input-manifest.json")
    for name, info in artifacts.items():
        target = output / name
        shutil.copyfile(info["path"], target)
        if sha256(target) != info["sha256"] or target.stat().st_size != info["size"]:
            raise ValueError("retained replay artifact copy hash mismatch")
    shutil.copyfile(evidence_path, output / "native-provenance.json")
    for name in ("compare.py", "fixtures.py"):
        shutil.copyfile(Path(__file__).with_name(name), output / ("comparison-source-" + name))
    shutil.copyfile(workspace / "scripts/compare_az03_native.py", output / "comparison-cli.py")
    config["restarts"] = [{"path": "replay-incremental.jsonl", "next_sequence": 0}] + [
        {"path": f"replay-restored-{point}.jsonl", "next_sequence": point}
        for point in config["checkpoints"]
    ]
    config["native_nonce"] = evidence["nonce"]
    config["input_manifest_sha256"] = inputs["manifest.json"]["sha256"]
    config["files"] = inventory(output)
    dump(output / "manifest.json", config)
    return output / "manifest.json"


def compare_bundle(bundle: Path) -> dict:
    """Compare every full-window stream/suffix and every synthetic actual trace."""
    bundle = Path(bundle)
    result = compare_journals(
        bundle / "reference.jsonl", bundle / "replay-baseline.jsonl", bundle / "manifest.json"
    )
    if not result["passed"]:
        return result
    try:
        config = json.loads((bundle / "manifest.json").read_text())
        synthetic = json.loads((bundle / "synthetic/synthetic-observation.json").read_text())
        results = {}
        for name, case in synthetic["cases"].items():
            reference = bundle / "synthetic" / (name + ".jsonl")
            with reference.open(encoding="utf-8") as stream:
                footer = json.loads(list(stream)[-1])
            local = {
                **config,
                "binding": {},
                "closes": case["closes"],
                "h1_consumed": footer["h1_consumed"],
                "restarts": [
                    {"path": f"replay-synthetic-{name}-restored.jsonl", "next_sequence": 0}
                ],
            }
            path = bundle / ("synthetic-" + name + "-manifest.json")
            path.write_text(json.dumps(local), encoding="utf-8")
            results[name] = compare_journals(
                reference, bundle / f"replay-synthetic-{name}-baseline.jsonl", path
            )
            if not results[name]["passed"]:
                return {"passed": False, "synthetic_case": name, **results[name]}
        result["synthetic_cases"] = len(results)
        result["synthetic_closes"] = sum(r["compared_closes"] for r in results.values())
        result["timing"] = json.loads((bundle / "replay-timing.json").read_text())
        if (
            result["timing"]["count"] != config["closes"]
            or result["timing"]["eligible_setups"] <= 0
            or result["timing"]["eligible_max_delay_us"] > 15000000
            or result["timing"]["step_max_us"] > 15000000
        ):
            raise ValueError("native replay timing/eligibility gate failed")
        return result
    except (OSError, KeyError, ValueError, TypeError) as error:
        return {"passed": False, "error": str(error)}
