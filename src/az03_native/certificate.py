"""Fail-closed, read-only verification of retained AZ03 release evidence.

Release v1 verifies retained Observe calendar-day records and common native
identity. Broker/symbol trading-day/session evidence is verified by the
broker_sessions adapter (native writer plus recomputing verifier); the
broker_trading_days gate stays pending when that evidence is missing and
fails when it is invalid. Calendar-day heartbeats and caller flags alone
cannot satisfy it. This verifier cannot activate an EA and never executes
a runner or an account API.

Correction (ROUND6 Stage 3, fixing an old documentation error): the
installer run and a real Telegram send are OUT-OF-BAND release-record
checks, not gates in ``certify()``. There is no Telegram or installer
gate in this module, and a ``certify()`` exit 0 / ``status == "passed"``
does NOT verify either one. The release reviewer must check those
records separately (see docs/az03-mql5-ea.md, replacement condition
step 2), and activation trust additionally requires the separate
verifier-source trust-record check in ``az03_native.trust_record``.
"""

import copy
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from decimal import Decimal
from itertools import zip_longest
from pathlib import Path

from az03_native.broker_sessions import evaluate_broker_sessions
from az03_native.compare import _difference, _rows, compare_journals, load_json, verify_files
from az03_native.fixtures import native_sources, native_suites, validate_native_evidence
from az03_native.observe import (
    REVIEW_MAX_AGE_DAYS,
    evaluate_calendar,
    evaluate_clock,
    evaluate_migration,
    evaluate_monitor,
    evaluate_observe,
    evaluate_review,
)
from az03_native.observe import (
    SCHEMA as OBSERVE_SCHEMA,
)

SCHEMA = "az03-release-v1"
REFERENCE_HASH = "84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a"
# Minimum counts prevent a changed registry from silently weakening accepted gates.
MINIMUM_CASES = {
    "smoke": 1,
    "smoke-red": 1,
    "contracts": 132,
    "feed": 72,
    "h1": 118,
    "ifvg": 253,
    "strategy": 578,
    "order_block": 431,
    "state": 75,
    "risk": 110,
    "replay": 13,
    "execution": 197,
    "execution_tester": 64,
    "controller": 165,
    "management": 403,
    "services": 115,
}
BROWSER_SOURCES = {
    "src/az03_native/monitor_web.py",
    "src/az03_native/ui/monitor.html",
    "src/az03_native/monitor_service.py",
    "src/az03_native/telemetry.py",
    "tests/test_az03_native_monitor_browser.py",
}
SPEC_GATES = {
    "1": ("sources", "reference", "parity", "final_review"),
    "2": ("parity", "monitor_native_integration"),
    "3": ("binary", "isolation", "native:services", "browser", "monitor_native_integration"),
    "4": ("native:controller", "native:execution", "observation"),
    "5": (
        "reference",
        "native:contracts",
        "native:feed",
        "native:h1",
        "native:ifvg",
        "native:strategy",
        "native:order_block",
        "native:state",
        "parity",
    ),
    "6": ("native:risk", "native:execution", "native:execution_tester"),
    "7": (
        "native:feed",
        "native:execution",
        "native:services",
        "current_time_calendar",
        "observation",
        "broker_trading_days",
    ),
    "8": ("native:management", "parity"),
    "9": ("native:state", "native:execution", "native:management", "isolation"),
    "10": ("browser", "monitor_native_integration", "native:controller", "native:services"),
    "11": (
        "sources",
        "binary",
        "parity",
        "browser",
        "native:services",
        "observation",
        "broker_trading_days",
        "final_review",
    ),
    "12": ("native:migration", "migration_audit", "launcher", "observation"),
}
UNIMPLEMENTED = {
    "native:migration": "native migration suite/validator is not implemented",
    "migration_audit": "bound audited migration/cutover producer is not implemented",
    "launcher": "retained validated launcher/handoff evidence adapter is not implemented",
    "monitor_native_integration": "native-producer/browser integration evidence is missing",
    "current_time_calendar": "fresh bound broker clock/calendar evidence adapter "
    "is not implemented",
    "final_review": "independent final review acceptance adapter is not implemented",
    "observation": "bound continuous Observe producer is not implemented; need two complete "
    "server trading days, real rollover and accepted setup",
}
MALFORMED = (
    OSError,
    ValueError,
    TypeError,
    KeyError,
    AttributeError,
    IndexError,
    OverflowError,
    UnicodeError,
    RecursionError,
)


def _object(value, name):
    if not isinstance(value, dict):
        raise ValueError(name + " must be an object")
    return value


def read_json(path):
    """Strict JSON loader shared with the CLI (duplicates/nonfinite are errors)."""

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result

    def finite(value):
        raise ValueError("nonfinite JSON value: " + value)

    def number(value):
        result = float(value)
        if not math.isfinite(result):
            finite(value)
        return result

    if str(path).startswith(("\\\\", "//")):
        raise ValueError("network paths are forbidden")
    return json.loads(
        _path(str(Path(path).absolute())).read_text(encoding="utf-8-sig"),
        object_pairs_hook=unique,
        parse_constant=finite,
        parse_float=number,
    )


def _digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _path(value):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("artifact path must be a local absolute path")
    path = Path(value)
    if not path.is_absolute() or value.startswith(("\\\\", "//")):
        raise ValueError("artifact path must be a local absolute path")
    for item in (path, *path.parents):
        if item.is_symlink() or (
            item.exists() and getattr(item.lstat(), "st_file_attributes", 0) & 0x400
        ):
            raise ValueError("reparse/symlink artifact path")
    return path


def _artifact(value):
    _object(value, "artifact")
    if set(value) != {"path", "sha256", "size"} or not _digest(value.get("sha256")):
        raise ValueError("artifact requires path, sha256 and size")
    if type(value["size"]) is not int or value["size"] < 0:
        raise ValueError("artifact size must be a nonnegative integer")
    path = _path(value["path"])
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.stat().st_size != value["size"] or digest != value["sha256"]:
        raise ValueError("artifact hash/size mismatch")
    return path


def _stamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be an explicit UTC string")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
        raise ValueError("timestamp must be explicit UTC")
    if stamp > datetime.now(UTC):
        raise ValueError("timestamp is in the future")
    return stamp


def _sources(manifest):
    if manifest.get("schema") != SCHEMA:
        raise ValueError("unsupported release manifest schema")
    root = _path(manifest["workspace"])
    files = _object(manifest["files"], "source inventory")
    if set(files) != native_sources(root):
        raise ValueError("source inventory is not the complete current native closure")
    for name, digest in files.items():
        path = _path(str(root / name))
        if not _digest(digest) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("source hash mismatch: " + name)
    closure = "\n".join(name + "=" + files[name] for name in sorted(files, key=str.casefold))
    if hashlib.sha256(closure.encode()).hexdigest() != manifest["build_hash"]:
        raise ValueError("build hash does not bind current source closure")
    floor = _stamp(manifest["not_before_utc"])
    binding = _object(manifest["binding"], "account binding")
    if (
        set(binding) != {"login", "server", "symbol", "currency"}
        or not all(isinstance(v, str) and v.strip() for v in binding.values())
        or not binding["login"].isascii()
        or not binding["login"].isdigit()
    ):
        raise ValueError("incomplete typed account binding")
    registry = _object(read_json(root / "mt5/Tests/AZ03/suites.json"), "native suite registry")
    if not MINIMUM_CASES.keys() <= registry.keys():
        raise ValueError("required native suites missing from registry")
    for name, spec in registry.items():
        _object(spec, "native suite")
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]*(?:-red)?", name)
            or type(spec.get("case_count")) is not int
            or spec["case_count"] < MINIMUM_CASES.get(name, 1)
            or type(spec.get("expected_failures")) is not int
            or spec["expected_failures"] != int(name == "smoke-red")
        ):
            raise ValueError("invalid/downgraded native suite registry")
    return root, floor, registry


def _reference(manifest):
    path = _artifact(manifest["reference_manifest"])
    if (
        manifest["reference_hash"] != REFERENCE_HASH
        or manifest["reference_manifest"]["sha256"] != REFERENCE_HASH
    ):
        raise ValueError("reference is not the approved frozen source")
    config = _object(read_json(path), "frozen reference")
    files = _object(config["files"], "frozen reference files")
    if not files or not set(config["loaded_project_files"]) <= files.keys():
        raise ValueError("incomplete frozen reference import closure")
    for name in files:
        _path(str(path.parent / "bytes" / name))
    verify_files({"files": files}, path.parent / "bytes")
    return {"manifest": dict(manifest["reference_manifest"]), "files": len(files)}


def _observation_identity(manifest):
    """Read a retained declared target; actual native evidence must corroborate it."""
    target = _object(read_json(_artifact(manifest["observation_identity"])), "observation target")
    if (
        set(target)
        != {
            "schema",
            "binding",
            "build_hash",
            "reference_hash",
            "config_id",
            "config_version",
        }
        or target["schema"] != "az03-certification-identity-v1"
    ):
        raise ValueError("strict observation target schema required")
    binding = _object(target["binding"], "target binding")
    if (
        set(binding) != {"server", "login", "symbol", "magic"}
        or any(not isinstance(v, str) or not v.strip() for v in binding.values())
        or any(re.fullmatch(r"[0-9]+", binding[k]) is None for k in ("login", "magic"))
    ):
        raise ValueError("complete typed observation target binding required")
    if any(binding[k] != manifest["binding"][k] for k in ("server", "login", "symbol")):
        raise ValueError("observation target differs from release account binding")
    if (
        target["build_hash"] != manifest["build_hash"]
        or target["reference_hash"] != manifest["reference_hash"]
    ):
        raise ValueError("observation target differs from release source/reference closure")
    if any(
        not isinstance(target[k], str) or not target[k].strip()
        for k in ("config_id", "config_version")
    ):
        raise ValueError("observation target configuration identity required")
    return {k: v for k, v in target.items() if k != "schema"}


def _native(record, root, floor, manifest):
    if set(record) != {"kind", "suite", "nonce", "provenance"}:
        raise ValueError("native record requires suite, nonce and provenance artifact")
    suite, nonce = record["suite"], record["nonce"]
    if not isinstance(nonce, str) or not re.fullmatch(r"[0-9a-f]{32}", nonce):
        raise ValueError("invalid invocation nonce")
    path = _artifact(record["provenance"])
    evidence = _object(read_json(path), "native provenance")
    _stamp(evidence["started_utc"])
    if evidence.get("accepted") is False:
        raise ValueError("native provenance was explicitly rejected")
    if any(type(evidence.get(key)) is not int for key in ("compile_errors", "compile_warnings")):
        raise ValueError("native compile counts must be integers")
    if {"protected_before", "protected_after"} & evidence.keys() and (
        not _digest(evidence.get("protected_before"))
        or evidence.get("protected_before") != evidence.get("protected_after")
    ):
        raise ValueError("native protected-root guard is incomplete or contradictory")
    for group in (
        "artifacts",
        "compiled_inputs",
        "input_pack",
        "execution_artifacts",
        "state_artifacts",
        "replay_artifacts",
    ):
        if group in evidence and evidence[group] is not None:
            for item in _object(evidence[group], "retained native artifact group").values():
                _object(item, "retained native artifact")
                _path(item["path"])
                if not _digest(item["sha256"]):
                    raise ValueError("invalid retained native artifact hash")
    rejected = path.parent / "rejected.json"
    if rejected.exists() and suite != "smoke-red":
        raise ValueError("retained runner rejection exists")
    if evidence["source_hashes"] != manifest["files"]:
        raise ValueError("native run used a different source closure")
    # The runner validator hashes actual compiled files, logs, summaries, toolchain,
    # protected state and suite-specific execution/replay artifacts. No booleans
    # supplied by the certificate caller substitute for this verification.
    if not validate_native_evidence(
        evidence, root, suite=suite, invocation_nonce=nonce, not_before=floor
    )["accepted"]:
        raise ValueError("retained native provenance was not accepted")
    summary = _object(read_json(evidence["artifacts"]["summary"]["path"]), "native summary")
    if any(type(summary.get(name)) is not int for name in ("case_count", "failed")):
        raise ValueError("native summary counts must be integers")
    return evidence


def _browser(record, root):
    if set(record) != {"kind", "report", "source_hashes"}:
        raise ValueError("browser record requires retained JUnit and source hashes")
    sources = _object(record["source_hashes"], "browser source hashes")
    if set(sources) != BROWSER_SOURCES:
        raise ValueError("incomplete browser source closure")
    for name, digest in sources.items():
        if (
            not _digest(digest)
            or hashlib.sha256(_path(str(root / name)).read_bytes()).hexdigest() != digest
        ):
            raise ValueError("browser source hash mismatch: " + name)
    raw = _artifact(record["report"]).read_bytes()
    declarations = raw.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in declarations or b"<!ENTITY" in declarations:
        raise ValueError("DTD/entities are forbidden in JUnit")
    try:
        tree = ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError("invalid JUnit XML") from error
    if tree.tag not in ("testsuites", "testsuite"):
        raise ValueError("invalid JUnit root")
    suites = [tree] if tree.tag == "testsuite" else list(tree)
    names = set()
    for suite in suites:
        cases = list(suite.findall("testcase"))
        if (
            suite.tag != "testsuite"
            or not cases
            or int(suite.attrib["tests"]) != len(cases)
            or any(int(suite.attrib[key]) != 0 for key in ("failures", "errors", "skipped"))
        ):
            raise ValueError("incomplete/failed/skipped JUnit suite")
        for case in cases:
            if any(case.find(key) is not None for key in ("failure", "error", "skipped")):
                raise ValueError("failed/skipped browser case")
            identity = (case.attrib["classname"], case.attrib["name"])
            if identity in names:
                raise ValueError("duplicate browser case")
            names.add(identity)
    for width in (1280, 390):
        required = (
            "test_real_browser_readonly_monitor_csp_positions_filters_and_blockers["
            + str(width)
            + "]"
        )
        if not any(
            cls.split(".")[-1] == "test_az03_native_monitor_browser" and name == required
            for cls, name in names
        ):
            raise ValueError("missing real desktop/mobile browser case")
    return {"report": dict(record["report"]), "source_hashes": dict(sources), "cases": len(names)}


def _trace_pair(reference, native, config):
    tolerances = {
        key: Decimal(value) for key, value in config.get("raw_float_tolerances", {}).items()
    }
    for left, right in zip_longest(_rows(reference, config), _rows(native, config, native=True)):
        if left is None or right is None or _difference(left, right, tolerances):
            raise ValueError("synthetic replay mismatch/incomplete trace")


def _comparison(record):
    if set(record) != {"kind", "manifest"}:
        raise ValueError("parity record requires a retained comparison manifest")
    path = _artifact(record["manifest"])
    config = _object(load_json(path.read_text(encoding="utf-8-sig")), "comparison manifest")
    if config.get("version") != "az03-replay-v1":
        raise ValueError("unsupported comparison schema")
    root = path.parent
    from az03_native.replay_pack import QUALITY, SOURCE, STAGE_FIELDS

    files = _object(config["files"], "comparison file inventory")
    if (
        not files
        or config["stage_fields"] != STAGE_FIELDS
        or type(config["closes"]) is not int
        or config["closes"] != 129092
        or type(config["h1_consumed"]) is not int
        or config["h1_consumed"] != 10887
        or config["quality_counts"] != {"M5": 40, "H1": 958}
        or config["checkpoints"] != [200, 64546, 120000]
        or not isinstance(config["native_nonce"], str)
        or not re.fullmatch(r"[0-9a-f]{32}", config["native_nonce"])
        or not _digest(config["input_manifest_sha256"])
        or not isinstance(config["restarts"], list)
    ):
        raise ValueError("incomplete approved replay scope/stage/quality/count binding")
    binding = _object(config["binding"], "replay input binding")
    if (
        binding["source_sha256"] != SOURCE
        or binding["quality_archive_sha256"] != QUALITY
        or binding["frozen_manifest_sha256"] != REFERENCE_HASH
        or binding["clock_certified"] is not False
    ):
        raise ValueError("comparison source/quality/reference/clock claim mismatch")
    required = {
        "reference.jsonl",
        "replay-baseline.jsonl",
        "input-manifest.json",
        "synthetic/synthetic-observation.json",
        "replay-timing.json",
    }
    if not required <= files.keys():
        raise ValueError("incomplete retained comparison inventory")
    for name in files:
        _path(str(root / name))
    verify_files(config, root)
    return path, config


def _parity(record, evidence):
    path, config = _comparison(record)
    root = path.parent
    if (
        config["native_nonce"] != evidence["nonce"]
        or config["input_manifest_sha256"] != evidence["input_pack"]["manifest.json"]["sha256"]
        or config["binding"]["frozen_manifest_sha256"] != REFERENCE_HASH
    ):
        raise ValueError("replay provenance/input/reference binding mismatch")
    for name, item in evidence["input_pack"].items():
        copied = "input-manifest.json" if name == "manifest.json" else name
        if config["files"][copied]["sha256"] != item["sha256"]:
            raise ValueError("replay input pack is not retained losslessly")
    for name, item in evidence["replay_artifacts"].items():
        if config["files"][name]["sha256"] != item["sha256"]:
            raise ValueError("comparison trace differs from retained native runner")
    if (
        config["closes"] != 129092
        or config["h1_consumed"] != 10887
        or config["quality_counts"] != {"M5": 40, "H1": 958}
        or config["checkpoints"] != [200, 64546, 120000]
    ):
        raise ValueError("comparison does not cover the entire approved recent input window")
    expected_restarts = [{"path": "replay-incremental.jsonl", "next_sequence": 0}] + [
        {"path": f"replay-restored-{point}.jsonl", "next_sequence": point}
        for point in config["checkpoints"]
    ]
    if config["restarts"] != expected_restarts:
        raise ValueError("missing batch/incremental/restart comparison")
    result = compare_journals(root / "reference.jsonl", root / "replay-baseline.jsonl", path)
    if result["passed"] is not True:
        raise ValueError("unresolved parity mismatch: " + result.get("error", "incomplete replay"))
    synthetic = _object(read_json(root / "synthetic/synthetic-observation.json"), "synthetic cases")
    from az03_native.strategy_vectors import input_cases

    if set(synthetic["cases"]) != set(input_cases()):
        raise ValueError("incomplete declared synthetic replay matrix")
    for name, case in synthetic["cases"].items():
        reference = root / "synthetic" / (name + ".jsonl")
        with reference.open(encoding="utf-8-sig") as stream:
            footer = None
            for line in stream:
                footer = load_json(line)
        local = {
            **config,
            "binding": {},
            "closes": case["closes"],
            "h1_consumed": footer["h1_consumed"],
        }
        _trace_pair(reference, root / f"replay-synthetic-{name}-baseline.jsonl", local)
        _trace_pair(reference, root / f"replay-synthetic-{name}-restored.jsonl", local)
    timing = _object(read_json(root / "replay-timing.json"), "replay timing")
    if (
        type(timing["count"]) is not int
        or timing["count"] != config["closes"]
        or type(timing["eligible_setups"]) is not int
        or timing["eligible_setups"] <= 0
        or any(
            type(timing[key]) not in (int, float) or not 0 <= timing[key] <= 15000000
            for key in ("eligible_max_delay_us", "step_max_us")
        )
    ):
        raise ValueError("native processing timing gate failed")
    return {
        "manifest": dict(record["manifest"]),
        "compared_closes": result["compared_closes"],
        "synthetic_cases": len(synthetic["cases"]),
        "input_binding": dict(config["binding"]),
    }


def certify(
    manifest,
    results,
    observation,
    *,
    now=None,
    review_max_age_days=REVIEW_MAX_AGE_DAYS,
    revoked_review_key_ids=(),
):
    """Verify retained artifacts only; missing gates stay pending, contradictions fail.

    ``results`` is an array of typed records, not the old truthy summary object.
    ``observation`` is either ``{}`` (pending), or a Task 15
    ``az03-observe-v1`` bundle whose clock, calendar, migration, monitor,
    and final-review adapters are consulted directly -- never operator
    summary flags. This function is pure and read-only: it never mutates
    account/config/EA mode and never activates Live by itself. A
    separate explicit activation step (see ``observe.request_activation``)
    is required after a passed certificate, and the native Controller
    Tester-only guard still refuses production Live until its replacement
    evidence path is verified on Windows/MT5.
    """
    coverage = {
        name: {"status": "pending", "reasons": [reason]}
        for name, reason in {
            **{f"native:{suite}": "missing retained native report" for suite in MINIMUM_CASES},
            "sources": "missing release manifest",
            "reference": "missing frozen reference artifact",
            "binary": "missing retained EA binary",
            "parity": "missing native differential replay",
            "browser": "missing retained desktop/mobile browser JUnit",
            "isolation": "missing complete isolated toolchain/protected-root proof",
            **UNIMPLEMENTED,
        }.items()
    }
    # The broker_trading_days gate has a real adapter (see broker_sessions);
    # it is pending only while its evidence is missing, never a bare flag.
    coverage["broker_trading_days"] = {
        "status": "pending",
        "reasons": [
            "missing bound native broker/symbol trading-day/session evidence; "
            "calendar-day heartbeats do not prove trading days",
        ],
    }
    bindings = {"native_runs": {}}

    def fail(gate, reason):
        coverage[gate] = {"status": "failed", "reasons": [str(reason)]}

    def passed(gate):
        if coverage.get(gate, {}).get("status") != "failed":
            coverage[gate] = {"status": "passed", "reasons": []}

    root = floor = None
    registry = MINIMUM_CASES
    if not isinstance(manifest, dict):
        fail("sources", "manifest must be an object")
        manifest = {}
    elif manifest:
        try:
            root, floor, registry = _sources(manifest)
            bindings.update(
                build_hash=manifest["build_hash"],
                files=dict(manifest["files"]),
                binding=dict(manifest["binding"]),
            )
            passed("sources")
        except MALFORMED as error:
            fail("sources", "invalid release manifest: " + str(error))
    for suite in registry:
        coverage.setdefault(
            "native:" + suite, {"status": "pending", "reasons": ["missing retained native report"]}
        )
    if "reference_manifest" in manifest:
        try:
            bindings["reference"] = _reference(manifest)
            passed("reference")
        except MALFORMED as error:
            fail("reference", "invalid frozen reference: " + str(error))
    if "binary" in manifest:
        try:
            _artifact(manifest["binary"])
            if manifest["binary_hash"] != manifest["binary"]["sha256"]:
                raise ValueError("binary hash mismatch")
            bindings["binary"] = dict(manifest["binary"])
            coverage["binary"]["reasons"] = ["EA binary lacks accepted controller-build provenance"]
        except MALFORMED as error:
            fail("binary", "invalid EA binary: " + str(error))
    if not isinstance(results, list):
        fail("results", "results must be an array")
        results = []
    accepted, nonces, seen = {}, set(), set()
    parity = None
    for index, record in enumerate(results):
        gate = "result:" + str(index)
        try:
            _object(record, "result")
            kind = record.get("kind")
            if kind == "native":
                suite = record["suite"]
                if not isinstance(suite, str) or suite not in registry:
                    raise ValueError("unregistered native suite")
                if suite not in MINIMUM_CASES:
                    raise ValueError("native suite has no release coverage adapter")
                gate = "native:" + suite
                nonce = record["nonce"]
                if gate in seen or not isinstance(nonce, str) or nonce in nonces:
                    raise ValueError("duplicate native suite/invocation nonce")
                seen.add(gate)
                nonces.add(nonce)
                if root is None:
                    raise ValueError("native provenance requires a valid release source manifest")
                evidence = _native(record, root, floor, manifest)
                accepted[suite] = evidence
                bindings["native_runs"][suite] = {
                    "nonce": nonce,
                    "provenance": dict(record["provenance"]),
                    "case_count": native_suites(root)[suite]["case_count"],
                }
                passed(gate)
            elif kind == "browser_junit":
                gate = "browser"
                if gate in seen:
                    raise ValueError("duplicate browser report")
                seen.add(gate)
                if root is None:
                    raise ValueError("browser report requires a valid release source manifest")
                bindings["browser"] = _browser(record, root)
                passed(gate)
            elif kind == "parity":
                gate = "parity"
                if parity is not None or set(record) != {"kind", "manifest"}:
                    raise ValueError("parity record requires one retained comparison manifest")
                _comparison(record)
                parity = record
            else:
                raise ValueError("unsupported evidence kind; summary flags are not evidence")
        except MALFORMED as error:
            fail(gate, "invalid result: " + str(error))
    if parity is not None and coverage["parity"]["status"] != "failed":
        if "replay" not in accepted:
            coverage["parity"]["reasons"] = [
                "comparison requires accepted retained native replay provenance"
            ]
        else:
            try:
                bindings["parity"] = _parity(parity, accepted["replay"])
                passed("parity")
            except MALFORMED as error:
                fail("parity", "invalid replay comparison: " + str(error))
    if "controller" in accepted and "binary" in bindings:
        actual = accepted["controller"]["artifacts"]
        if (
            actual["ea_binary"]["sha256"] != bindings["binary"]["sha256"]
            or actual["ea_source_closure"]["sha256"] != manifest["build_hash"]
            or actual["reference_manifest"]["sha256"] != manifest.get("reference_hash")
        ):
            fail("binary", "EA binary/build/reference does not match accepted controller run")
        elif coverage["binary"]["status"] != "failed":
            passed("binary")
    if accepted:
        isolated = True
        for evidence in accepted.values():
            required = (
                "private_demo",
                "protected_before",
                "protected_after",
                "evaluation_data_roots",
                "invoked_private_terminal_pids",
                "remaining_private_agent_count",
            )
            if not all(key in evidence for key in required):
                isolated = False
            elif (
                evidence["private_demo"] is not True
                or not evidence["protected_before"]
                or evidence["protected_before"] != evidence["protected_after"]
                or not isinstance(evidence["evaluation_data_roots"], dict)
                or not evidence["evaluation_data_roots"]
                or type(evidence["remaining_private_agent_count"]) is not int
                or evidence["remaining_private_agent_count"] != 0
                or not isinstance(evidence["invoked_private_terminal_pids"], list)
                or not evidence["invoked_private_terminal_pids"]
            ):
                isolated = False
                fail("isolation", "native isolation/protected-root proof is contradictory")
        if isolated:
            passed("isolation")
    # Stage 4: the certification time actually used, for audit. It is set
    # only inside the observation branch below, from certify(now=...) or
    # system UTC -- never from the bundle's caller now_utc (a conflicting
    # bundle value fails the calendar gate instead). None when no
    # observation bundle was supplied at all.
    certification_utc = None
    if not isinstance(observation, dict):
        fail(
            "observation",
            "unsupported observation evidence; summary counts/flags cannot prove "
            "continuous same-broker trading days, rollover or accepted setup",
        )
    elif observation and observation.get("schema") != OBSERVE_SCHEMA:
        fail(
            "observation",
            "unsupported observation evidence; summary counts/flags cannot prove "
            "continuous same-broker trading days, rollover or accepted setup",
        )
    elif observation:
        # Task 15 genuine-adapter bundle. Missing or refused adapter input
        # fails its gate; no adapter input is a bare Boolean declaration.
        # The bundle MUST carry an integer now_server: without it the
        # clock gate could not check proof expiry at certification
        # time, so an absent/non-integer value fails the clock gate
        # outright instead of silently passing an expired proof.
        cert_now = now or datetime.now(UTC)
        cert_utc = int(cert_now.timestamp())
        certification_utc = cert_utc
        bundle = observation
        expected = bundle.get("expected")
        observe_result = evaluate_observe(bundle.get("observe_root"), expected)
        if type(bundle.get("now_server")) is not int:
            clock_result = {
                "status": "failed",
                "reasons": ["clock now_server must be an integer server epoch"],
                "details": {},
            }
        else:
            clock_result = evaluate_clock(
                bundle.get("clock"),
                now_server=bundle.get("now_server"),
                now_utc=cert_utc,
            )
        calendar_result = evaluate_calendar(bundle.get("calendar"), now_utc=cert_utc)
        if "now_utc" in bundle and (
            type(bundle["now_utc"]) is not int or bundle["now_utc"] != cert_utc
        ):
            calendar_result["status"] = "failed"
            calendar_result["reasons"].append(
                "caller now_utc differs from actual certification UTC",
            )
        migration_input = bundle.get("migration") or {}
        if not isinstance(migration_input, dict):
            migration_input = {}
        migration_result = evaluate_migration(
            migration_input.get("root"),
            migration_input.get("artifact"),
            now=cert_now,
            observe_root=bundle.get("observe_root"),
            expected_migration=expected.get("migration") if isinstance(expected, dict) else None,
        )
        monitor_input = bundle.get("monitor") or {}
        if not isinstance(monitor_input, dict):
            monitor_input = {}
        monitor_result = evaluate_monitor(
            monitor_input.get("root"), monitor_input.get("binding"), now=cert_now
        )
        sources_passed = coverage["sources"]["status"] == "passed"
        expected_files = manifest.get("files") if sources_passed else None
        identity_hash = (
            (manifest.get("observation_identity") or {}).get("sha256")
            if isinstance(manifest.get("observation_identity"), dict)
            else None
        )
        # ROUND6 Stage 3: the production certification path enforces
        # the review max-age rule (default 90 days, FAIL not pending)
        # and any out-of-band revocation list the caller supplies.
        # Passing review_max_age_days=None disables the age rule
        # (test/deterministic callers only); a revoked key fails even
        # when its signature verifies and it is still pinned here.
        # ROUND6 Stage 4 (H1): whichever policy was applied is
        # stamped into the certificate output as
        # "review_max_age_days" below, so a None certificate is
        # auditable and cannot be mistaken for a 90-day one.
        # No Telegram/installer gate is added here: those remain
        # out-of-band release-record checks, and certify() exit 0
        # does NOT verify them. No field is added to the strict
        # current schema by this policy.
        review_result = evaluate_review(
            bundle.get("review"),
            expected_files,
            now=cert_now,
            expected_identity_sha256=identity_hash,
            max_age_days=review_max_age_days,
            revoked_key_ids=revoked_review_key_ids,
        )
        # Broker session evidence is a separate bundle root, not a flag:
        # a "broker_trading_days": {"verified": true} caller value is
        # ignored and leaves the gate pending. Only a real sessions
        # root is evaluated, against the same expected identity and
        # the same certification server epoch as the clock gate.
        broker_result = None
        if "broker_sessions_root" in bundle:
            if type(bundle.get("now_server")) is not int:
                broker_result = {
                    "status": "failed",
                    "reasons": ["broker sessions now_server must be an integer server epoch"],
                    "details": {},
                }
            else:
                broker_result = evaluate_broker_sessions(
                    bundle.get("broker_sessions_root"),
                    bundle.get("observe_root"),
                    expected,
                    now_server=bundle["now_server"],
                )
        if not _digest(identity_hash):
            review_result["status"] = "failed"
            review_result["reasons"].append("review requires retained release target identity hash")
        # Stage 4 (F1): a review that passed against a descriptor hash must
        # not keep passing when the descriptor does not name a valid
        # retained target artifact (hash/size mismatch, unparsable target,
        # or target binding/build/reference differing from the release).
        # The common-identity block below already fails the certificate
        # overall in that case, but the final_review gate itself must not
        # report a pass on an unverified target hash. This check is a
        # no-op when the target artifact validates, and it does not change
        # the review outcome when the target is valid but the Observe /
        # migration / monitor adapters disagree with it (those legs fail
        # on their own while a genuinely anchored review still passes).
        if review_result["status"] == "passed":
            try:
                _observation_identity(manifest)
            except MALFORMED as error:
                review_result["status"] = "failed"
                review_result["reasons"].append(
                    "review target artifact invalid: " + str(error),
                )
        # The release target is only available once sources/reference
        # pass and the target artifact parses; until then the broker
        # adapter result stands on its own (its adapter already checks
        # the bundle against caller expected identity), and the
        # overall certificate still fails/pends on the release
        # evidence. When the target IS available, anchor the broker
        # leg to it as well (see below).
        target = None
        try:
            if not sources_passed or coverage["reference"]["status"] != "passed":
                raise ValueError(
                    "common identity requires passed release sources and frozen reference",
                )
            target = _observation_identity(manifest)
            if not all(
                r["status"] == "passed"
                for r in (
                    observe_result,
                    migration_result,
                    monitor_result,
                )
            ):
                raise ValueError(
                    "common identity requires accepted Observe/migration/monitor evidence",
                )
            actual = observe_result["details"]["identity"]
            if {k: actual[k] for k in target} != target:
                raise ValueError("actual Observe identity differs from retained release target")
            receipt = migration_result["details"]["current_receipt"]
            if (
                receipt["binding"] != target["binding"]
                or receipt["build_hash"] != target["build_hash"]
                or receipt["reference_sha256"] != target["reference_hash"]
            ):
                raise ValueError("actual migration identity differs from retained release target")
            monitor = monitor_result["details"]
            if monitor["identity"] != target:
                raise ValueError("actual monitor identity differs from retained release target")
            monitor_root = _path(monitor_input["root"]).resolve()
            migration_root = _path(migration_input["root"]).resolve()
            if (
                monitor_input.get("binding") != target["binding"]
                or monitor_root != migration_root
                or monitor["owner_generation"] != receipt["owner_generation"]
                or monitor["sequence"] < receipt["journal_sequence"]
            ):
                raise ValueError("monitor is not the current migration owner/root/sequence")
            if monitor["currency"] != manifest["binding"]["currency"]:
                raise ValueError("actual monitor account currency differs from release binding")
            bindings["certification_identity"] = {
                "target": copy.deepcopy(target),
                "artifact": dict(manifest["observation_identity"]),
            }
        except MALFORMED as error:
            for result in (observe_result, migration_result, monitor_result):
                result["status"] = "failed"
                result["reasons"].append("common identity refused: " + str(error))
        # Broker anchoring: the broker adapter verifies sessions
        # against caller expected identity only, so a bundle whose
        # Observe/sessions agree with each other (and with expected)
        # but differ from the retained release target would otherwise
        # leave broker_trading_days "passed" while the common
        # identity refusal fails the certificate through the other
        # legs. That cannot pass the certificate (overall status is
        # still failed), but the broker gate itself must not report
        # a pass on an identity the release target does not carry.
        # When the target is available, a passing broker result whose
        # binding/build/config/reference differs from it fails here.
        # (When observe/migration/monitor all pass, their common
        # identity check already forces expected == target, so a
        # passing broker result matches the target by construction
        # and this check is a no-op; it bites only in the refusal
        # path above, where the target was assigned before the raise.)
        if broker_result is not None and broker_result["status"] == "passed" and target is not None:
            broker_identity = broker_result["details"].get("identity") or {}
            if {key: broker_identity.get(key) for key in target} != target:
                broker_result["status"] = "failed"
                broker_result["reasons"].append(
                    "common identity refused: broker session identity "
                    "differs from retained release target",
                )
        adapters = {
            "observation": observe_result,
            "clock": clock_result,
            "calendar": calendar_result,
            "migration": migration_result,
            "monitor": monitor_result,
            "review": review_result,
        }
        if broker_result is not None:
            adapters["broker_trading_days"] = broker_result
        bindings["observation"] = {
            # Copied, not stored by reference: later mutation of the
            # caller's bundle must not rewrite certified bindings.
            "expected": copy.deepcopy(expected),
            "adapters": adapters,
        }
        for gate, result in (
            ("migration_audit", migration_result),
            ("monitor_native_integration", monitor_result),
            ("final_review", review_result),
        ):
            if result["status"] == "passed":
                passed(gate)
            else:
                fail(gate, "; ".join(result["reasons"]) or "adapter refused evidence")
        if broker_result is not None:
            if broker_result["status"] == "passed":
                passed("broker_trading_days")
            else:
                fail(
                    "broker_trading_days",
                    "; ".join(broker_result["reasons"]) or "adapter refused evidence",
                )
        # Observation means two complete server TRADING days, not two
        # calendar days: raw calendar coverage passes only together
        # with verified broker session evidence. Calendar coverage
        # without session evidence stays pending (never a pass on
        # calendar days alone); session evidence that fails fails
        # the observation claim with it.
        if observe_result["status"] == "passed":
            if broker_result is None:
                coverage["observation"] = {
                    "status": "pending",
                    "reasons": [
                        "raw server calendar-day coverage verified; broker trading-day/session "
                        "evidence missing",
                    ],
                }
            elif broker_result["status"] == "passed":
                passed("observation")
            else:
                fail(
                    "observation",
                    "; ".join(broker_result["reasons"])
                    or "broker session adapter refused evidence",
                )
        else:
            fail(
                "observation",
                "; ".join(observe_result["reasons"]) or "adapter refused evidence",
            )
        if clock_result["status"] == "passed" and calendar_result["status"] == "passed":
            passed("current_time_calendar")
        else:
            fail(
                "current_time_calendar",
                "; ".join(clock_result["reasons"] + calendar_result["reasons"])
                or "clock/calendar adapter refused evidence",
            )
    blockers = [
        reason
        for row in coverage.values()
        if row["status"] == "failed"
        for reason in row["reasons"]
    ]
    pending = [
        gate + ": " + reason
        for gate, row in coverage.items()
        if row["status"] == "pending"
        for reason in row["reasons"]
    ]
    spec = {}
    for section, gates in SPEC_GATES.items():
        states = [coverage[gate]["status"] for gate in gates]
        spec[section] = {
            "status": "failed"
            if "failed" in states
            else "pending"
            if "pending" in states
            else "passed",
            "gates": list(gates),
        }
    status = "failed" if blockers else "pending" if pending else "passed"
    return {
        "schema": SCHEMA,
        "status": status,
        "passed": status == "passed",
        "pending": status == "pending",
        "failed": status == "failed",
        "blockers": blockers,
        "pending_reasons": pending,
        "artifact_bindings": bindings,
        "certification_utc": certification_utc,
        # ROUND6 Stage 4 (H1): the review max-age policy actually
        # applied by this certificate, stamped so a None call is
        # auditable. None means the age rule was disabled for this
        # certificate (test/deterministic callers only); it must
        # never be presented as a 90-day certificate. The production
        # verify script passes no review_max_age_days, so it stamps
        # the 90-day default (REVIEW_MAX_AGE_DAYS, unchanged). No
        # field is added to the strict release schema by this stamp:
        # it is a certificate-output audit field, not a bundle field.
        "review_max_age_days": review_max_age_days,
        "coverage": coverage,
        "spec_coverage": spec,
        # True only when every gate passed, including all Task 15 adapters.
        # It is still not an activation: the operator must invoke the
        # separate explicit activation step, and the native Controller
        # Tester-only guard still refuses production Live on its own.
        "live_activation_allowed": status == "passed",
        "limitations": [
            "Pine/TradingView feed parity is unverified",
            "historical broker clock and market-data truth are not certified by native replay",
        ],
    }
