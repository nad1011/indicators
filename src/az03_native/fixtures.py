"""Lossless offline SQLite pack export and untrusted native-result validation."""

import base64
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path


def _json_value(value):
    return {"sqlite_blob_base64": base64.b64encode(value).decode()} if isinstance(
        value, bytes
    ) else value


def _reject_journal(source):
    with source.open("rb") as stream:
        header = stream.read(100)
    if header[:16] != b"SQLite format 3\x00":
        raise ValueError("not a SQLite archive")
    if header[18:20] != b"\x01\x01" or any(
        Path(str(source) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")
    ):
        raise ValueError("WAL/journal archive rejected; export a separately frozen checkpoint")


def export_pack(source: Path, output: Path, *, readonly: bool = True) -> dict:
    if not readonly:
        raise ValueError("archive export is always read-only")
    source, output = Path(source).resolve(), Path(output).resolve()
    _reject_journal(source)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    (output / "tables").mkdir()
    manifest = {"source_sha256": before, "files": {}, "tables": {},
                "time_basis": "unchanged; unknown epochs remain broker", "readonly": True}
    # Immutable mode cannot create/touch source-side locks, WAL or shared memory.
    # WAL/journal inputs are rejected before opening rather than silently ignored.
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        tables = db.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for index, (name, schema) in enumerate(tables):
            quoted = '"' + name.replace('"', '""') + '"'
            without_rowid = "WITHOUT ROWID" in schema.upper()
            query = f"SELECT * FROM {quoted}" if without_rowid else (
                f"SELECT rowid, * FROM {quoted} ORDER BY rowid"
            )
            cursor = db.execute(query)
            # Table names can contain path separators; use a safe stable fallback.
            safe = name if name.replace("_", "").isalnum() else f"table-{index}"
            target = output / "tables" / (safe + ".jsonl")
            count = 0
            with target.open("w", encoding="utf-8", newline="\n") as stream:
                for row in cursor:
                    values = row if without_rowid else row[1:]
                    stream.write(json.dumps({"rowid": None if without_rowid else row[0],
                                             "values": [_json_value(v) for v in values]}) + "\n")
                    count += 1
            manifest["tables"][name] = {"schema": schema, "columns": [column[0] for column
                in cursor.description][0 if without_rowid else 1:], "rows": count,
                "file": target.relative_to(output).as_posix()}
            cursor.close()
    for kind in ("spec", "clock", "quality"):
        sidecar = source.with_suffix(f".{kind}.json")
        if sidecar.is_file():
            (output / sidecar.name).write_bytes(sidecar.read_bytes())
    for path in sorted(output.rglob("*")):
        if path.is_file():
            payload = path.read_bytes()
            manifest["files"][path.relative_to(output).as_posix()] = {
                "sha256": hashlib.sha256(payload).hexdigest(), "size": len(payload),
            }
    _reject_journal(source)
    if hashlib.sha256(source.read_bytes()).hexdigest() != before:
        raise ValueError("archive changed during export")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def native_suites(workspace=None):
    root = Path(workspace) if workspace else Path(__file__).parents[2]
    return json.loads((root / "mt5/Tests/AZ03/suites.json").read_text())


def native_sources(workspace):
    root = Path(workspace)
    return {"mt5/Experts/AZ03Harness.mq5", "mt5/Experts/AZ03.mq5", "mt5/Experts/AZ03Simple.mq5",
            "mt5/Services/AZ03Network.mq5", "mt5/Tests/AZ03/suites.json",
            "scripts/test_az03_mql5.ps1", "scripts/StateLockHelper.ps1"} | {
        p.relative_to(root).as_posix() for directory in ("mt5/Include/AZ03", "mt5/Tests/AZ03")
        for p in (root / directory).rglob("*.mqh")}


def _compile_closure(log, compiled_inputs, required):
    allowed = {str(Path(item["path"]).resolve()).casefold()
               for item in compiled_inputs.values()}
    included = {str(Path(path.strip()).resolve()).casefold()
                for path in re.findall(r"information: including (.+)", log)}
    needed = {str(Path(compiled_inputs[name]["path"]).resolve()).casefold()
              for name in required}
    return needed <= included <= allowed


def validate_ea_compile(evidence, sources):
    """The harness compilation cannot stand in for compilation of the actual EA."""
    artifacts, inputs = evidence["artifacts"], evidence["compiled_inputs"]
    required = {"ea_compile_log", "ea_binary", "ea_build_header", "reference_manifest",
                "ea_source_closure"}
    if not required <= artifacts.keys():
        return False
    closure = Path(artifacts["ea_source_closure"]["path"]).read_bytes()
    pairs = [line.split("=", 1) for line in closure.decode().splitlines()]
    if len(pairs) != len(sources) or dict(pairs) != evidence["source_hashes"]:
        return False
    build = hashlib.sha256(closure).hexdigest()
    reference = artifacts["reference_manifest"]["sha256"]
    if reference != "84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a":
        return False
    if Path(inputs["ea-build-header"]["path"]).read_text() != (
        f'#define AZ03_BUILD_HASH "{build}"\n'
        f'#define AZ03_REFERENCE_HASH "{reference}"\n'
    ) or inputs["ea-build-header"] != artifacts["ea_build_header"]:
        return False
    for name in sources:
        if name.startswith("mt5/Include/AZ03/"):
            key = "ea-include/" + name.removeprefix("mt5/Include/AZ03/")
            if inputs[key]["sha256"] != evidence["source_hashes"][name]:
                return False
    raw = Path(artifacts["ea_compile_log"]["path"]).read_bytes()
    log = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode()
    if "Result: 0 errors, 0 warnings" not in log:
        return False
    ea_inputs = {k: v for k, v in inputs.items() if k.startswith("ea-")}
    return _compile_closure(log, ea_inputs, {"ea-build-header", "ea-include/Controller.mqh",
                                           "ea-include/Broker.mqh", "ea-include/Execution.mqh"})

def validate_simple_compile(evidence, sources):
    """Require the actual Simple EA and its concrete production include closure."""
    artifacts, inputs = evidence["artifacts"], evidence["compiled_inputs"]
    if not {"simple_compile_log", "simple_binary"} <= artifacts.keys():
        return False
    source = "mt5/Experts/AZ03Simple.mq5"
    if inputs[source]["sha256"] != evidence["source_hashes"][source]:
        return False
    includes = {name: item for name, item in inputs.items() if name.startswith("simple-include/")}
    for name in sources:
        if name.startswith("mt5/Include/AZ03/"):
            key = "simple-include/" + name.removeprefix("mt5/Include/AZ03/")
            if key not in includes or includes[key]["sha256"] != evidence["source_hashes"][name]:
                return False
    raw = Path(artifacts["simple_compile_log"]["path"]).read_bytes()
    log = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode()
    compiled = {
        str(Path(path.strip()).resolve()).casefold()
        for path in re.findall(r"information: compiling (.+)", log)
    }
    if compiled != {str(Path(inputs[source]["path"]).resolve()).casefold()}:
        return False
    needed = {
        "simple-include/Simple/" + name + ".mqh"
        for name in (
            "Controller",
            "Panel",
            "Store",
            "Market",
            "ClockCalendar",
            "Trading",
            "Broker",
            "Model",
        )
    }
    return "Result: 0 errors, 0 warnings" in log and _compile_closure(log, includes, needed)


def validate_simple_interop(pack, header, cases):
    """Bind native decode/byte assertions to the exact Python-emitted input bytes."""
    if not pack or set(pack) != {"manifest.json", "simple-profile.bin", "simple-state.bin"}:
        return False
    for item in pack.values():
        if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
            return False
    manifest = json.loads(Path(pack["manifest.json"]["path"]).read_text(encoding="utf-8-sig"))
    if (
        manifest.get("version") != "az03-simple-interop-v1"
        or manifest.get("schema") != 1
        or manifest.get("binding")
        != {"server": "AZ03-Simple-Fixture", "login": "10001", "symbol": "NAS100", "magic": "93401"}
        or set(manifest["files"]) != {"simple-profile.bin", "simple-state.bin"}
    ):
        return False
    for name, item in manifest["files"].items():
        if (
            item["sha256"] != pack[name]["sha256"]
            or item["size"] != Path(pack[name]["path"]).stat().st_size
        ):
            return False
    expected = '#define AZ03_SIMPLE_PACK_HASH "' + pack["manifest.json"]["sha256"] + '"'
    return expected in header.splitlines() and cases.get("simple") == {
        "assertions": 290,
        "passed": True,
    }

def validate_service_compile(evidence):
    """Actual standalone service build, independently bound from the harness."""
    artifacts, inputs = evidence["artifacts"], evidence["compiled_inputs"]
    if not {"service_compile_log", "service_binary"} <= artifacts.keys():
        return False
    includes = {name: item for name, item in inputs.items() if name.startswith("service-include/")}
    for name, item in includes.items():
        source = "mt5/Include/AZ03/" + name.removeprefix("service-include/")
        if item["sha256"] != evidence["source_hashes"][source]:
            return False
    raw = Path(artifacts["service_compile_log"]["path"]).read_bytes()
    log = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode()
    needed = {"service-include/Services/Transport.mqh", "service-include/Services/Credentials.mqh",
              "service-include/Services/Loop.mqh", "service-include/Types.mqh"}
    if "Result: 0 errors, 0 warnings" not in log or not _compile_closure(log, includes, needed):
        return False
    for path in re.findall(r"information: including (.+)", log):
        text = Path(path.strip()).read_text(encoding="utf-8-sig")
        if re.search(r"\b(OrderSend|OrderSendAsync|CAZBroker|CAZExecution)\b", text):
            return False
    return True


def validate_native_summary(summary: dict, nonce: str, *, expected_failures: int = 0,
                            expected_cases: int = 1) -> dict:
    cases = summary.get("cases", {})
    accepted = (summary.get("nonce") == nonce and summary.get("failed") == expected_failures
                and summary.get("case_count") == expected_cases
                and isinstance(cases.get("actual_native_version"), int)
                and cases["actual_native_version"] > 0
                and summary.get("execution_context") == "tester"
                and summary.get("binding") == "AZ03-Test/" + nonce + "/")
    return {"accepted": accepted}


def validate_state_cases(cases):
    """Require each named native observation; a zero exit/count alone is insufficient."""
    try:
        return (cases["ledger_restart"]["consumed"] == ["campaign-a", "campaign-b"]
                and cases["fresh_original_structure"]["allowed"] is True
                and cases["competing_owner"]["acquired"] is False
                and cases["full_state_roundtrip"]["equal"] is True
                and cases["state_faults"]["passed"] is True
                and cases["feed_handoff"]["passed"] is True)
    except (KeyError, TypeError):
        return False


def validate_risk_cases(cases):
    """Exact native money observations and independent operational guard groups."""
    try:
        return (cases["fifty_point_stop"] == {
                    "volume": 20.0, "price_stop_risk": 1000.0, "cost_reserve": 840.0}
                and type(cases["109_point_stop"]["volume"]) in (int, float)
                and cases["109_point_stop"]["volume"] == 9.17
                and all(cases[group]["passed"] is True for group in (
                    "aggregate_guards", "daily_ledger", "readiness_components",
                    "adapter_boundary")))
    except (KeyError, TypeError):
        return False


def validate_observe_artifacts(evidence):
    """Read the fixed run-local native fixture files, never caller-selected evidence roots."""
    from az03_native.observe import _canonical, _verify_chain

    try:
        names = {"manifest.json", "manifest.commit.json", "records.jsonl",
                 "migration.receipt.json", "migration.receipt.commit.json"}
        artifacts = evidence["observe_artifacts"]
        root = Path(evidence["artifacts"]["summary"]["path"]).resolve().parent / "observe-fixture"
        if set(artifacts) != names:
            return False
        for name, item in artifacts.items():
            path = Path(item["path"])
            if path.resolve() != root / name or path.is_symlink():
                return False
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                return False
        manifest, records = _verify_chain(root)
        return (root.joinpath("manifest.json").read_bytes() == _canonical(manifest)
                and root.joinpath("records.jsonl").read_bytes() == b"".join(
                    _canonical(record) + b"\n" for record in records))
    except (KeyError, OSError, TypeError, ValueError):
        return False



def validate_broker_sessions_artifacts(evidence):
    """Validate literal native fixture bytes at the nonce-bound retained paths.

    This proves a synthetic native writer invocation, never real Observe coverage.
    """
    from az03_native.broker_sessions import _canonical, _verify_sessions_chain

    try:
        names = {"manifest.json", "manifest.commit.json", "records.jsonl"}
        parent = Path(evidence["artifacts"]["summary"]["path"]).resolve().parent
        for key, folder in (("broker_sessions_artifacts", "broker-sessions-fixture"),
                            ("broker_sessions_driver_artifacts", "broker-sessions-driver-fixture")):
            artifacts = evidence[key]
            root = parent / folder
            if set(artifacts) != names:
                return False
            for name, item in artifacts.items():
                path = Path(item["path"])
                if path.is_symlink() or path.resolve() != root / name:
                    return False
                if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                    return False
            manifest, records = _verify_sessions_chain(root)
            if (root.joinpath("manifest.json").read_bytes() != _canonical(manifest)
                    or root.joinpath("records.jsonl").read_bytes() != b"".join(
                        _canonical(record) + b"\n" for record, _trade, _quote in records)):
                return False
        return True
    except (KeyError, OSError, TypeError, ValueError):
        return False

def validate_native_evidence(evidence, workspace, *, suite, invocation_nonce, not_before):
    """Bind a newly requested native invocation to current complete compiled sources."""
    try:
        started = datetime.fromisoformat(evidence["started_utc"].replace("Z", "+00:00"))
        registry = native_suites(workspace)
        if (suite not in registry or evidence["suite"] != suite
                or evidence["nonce"] != invocation_nonce or len(invocation_nonce) != 32
                or started < not_before or started > datetime.now(UTC)
                or evidence["compile_errors"] != 0 or evidence["compile_warnings"] != 0):
            return {"accepted": False}
        sources = native_sources(workspace)
        if set(evidence["source_hashes"]) != sources:
            return {"accepted": False}
        for name in sources:
            if hashlib.sha256((Path(workspace) / name).read_bytes()).hexdigest() != (
                evidence["source_hashes"][name]
            ):
                return {"accepted": False}
        for group in (evidence["artifacts"], evidence["compiled_inputs"]):
            for item in group.values():
                if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
                    return {"accepted": False}
        native_inputs = {name for name in sources if name.endswith((".mqh", ".mq5"))}
        permitted = native_inputs | {"RunBinding.mqh"}
        if evidence.get("private_demo"):
            permitted |= {"bootstrap-source", "bootstrap-assert", "bootstrap-binding"}
        if suite == "services":
            permitted |= {"service-include/" + name.removeprefix("mt5/Include/AZ03/")
                          for name in sources if name.startswith("mt5/Include/AZ03/")}
        if suite == "controller":
            permitted |= {"ea-build-header"} | {
                "ea-include/" + name.removeprefix("mt5/Include/AZ03/") for name in sources
                if name.startswith("mt5/Include/AZ03/")}
        if suite == "simple":
            permitted |= {"simple-include/" + name.removeprefix("mt5/Include/AZ03/")
                          for name in sources if name.startswith("mt5/Include/AZ03/")}
        if set(evidence["compiled_inputs"]) != permitted:
            return {"accepted": False}
        for name in native_inputs:
            if evidence["compiled_inputs"][name]["sha256"] != evidence["source_hashes"][name]:
                return {"accepted": False}
        header = Path(evidence["compiled_inputs"]["RunBinding.mqh"]["path"]).read_text()
        deliberate = "true" if suite == "smoke-red" else "false"
        if (f'#define AZ03_RUN_NONCE "{invocation_nonce}"' not in header.splitlines()
                or f"#define AZ03_DELIBERATE_FAILURE {deliberate}" not in header.splitlines()):
            return {"accepted": False}
        if ("#define AZ03_CONTRACT_SUITE" in header.splitlines()) != suite.startswith("contracts"):
            return {"accepted": False}
        if ("#define AZ03_FEED_SUITE" in header.splitlines()) != (suite == "feed"):
            return {"accepted": False}
        if ("#define AZ03_H1_SUITE" in header.splitlines()) != (suite == "h1"):
            return {"accepted": False}
        if ("#define AZ03_IFVG_SUITE" in header.splitlines()) != (suite == "ifvg"):
            return {"accepted": False}
        if ("#define AZ03_ORDER_BLOCK_SUITE" in header.splitlines()) != (suite == "order_block"):
            return {"accepted": False}
        if ("#define AZ03_STRATEGY_SUITE" in header.splitlines()) != (suite == "strategy"):
            return {"accepted": False}
        if ("#define AZ03_REPLAY_SUITE" in header.splitlines()) != (suite == "replay"):
            return {"accepted": False}
        if ("#define AZ03_STATE_SUITE" in header.splitlines()) != (suite == "state"):
            return {"accepted": False}
        if ("#define AZ03_RISK_SUITE" in header.splitlines()) != (suite == "risk"):
            return {"accepted": False}
        if ("#define AZ03_EXECUTION_SUITE" in header.splitlines()) != (suite == "execution"):
            return {"accepted": False}
        if ("#define AZ03_MANAGEMENT_SUITE" in header.splitlines()) != (suite == "management"):
            return {"accepted": False}
        if ("#define AZ03_CONTROLLER_SUITE" in header.splitlines()) != (suite == "controller"):
            return {"accepted": False}
        if ("#define AZ03_SIMPLE_SUITE" in header.splitlines()) != (suite == "simple"):
            return {"accepted": False}
        # ROUND18 Item 4: the standalone diagnostic run executes only
        # AZControllerLocalInputCases (13 literal asserts + 1 harness
        # assert = 14), never the full controller suite. The flag must
        # match the compile define exactly, and is controller-only.
        if evidence.get("p4_standalone") and suite != "controller":
            return {"accepted": False}
        if (("#define AZ03_P4_DIAG_STANDALONE" in header.splitlines())
                != bool(evidence.get("p4_standalone"))):
            return {"accepted": False}
        if ("#define AZ03_SERVICES_SUITE" in header.splitlines()) != (suite == "services"):
            return {"accepted": False}
        if ("#define AZ03_MIGRATION_SUITE" in header.splitlines()) != (suite == "migration"):
            return {"accepted": False}
        if ("#define AZ03_OBSERVE_SUITE" in header.splitlines()) != (suite == "observe"):
            return {"accepted": False}
        if ("#define AZ03_BROKER_SESSIONS_SUITE" in header.splitlines()) != (
            suite == "broker_sessions"
        ):
            return {"accepted": False}
        for clock_suite in ("clock_provisioning", "clock_producer", "clock_integration"):
            if (f"#define AZ03_{clock_suite.upper()}_SUITE" in header.splitlines()) != (
                suite == clock_suite
            ):
                return {"accepted": False}
        tester_lane = suite == "execution_tester"
        if ("#define AZ03_EXECUTION_TESTER" in header.splitlines()) != tester_lane:
            return {"accepted": False}
        artifacts = evidence["artifacts"]
        if (not {"summary", "journal", "compile_log", "binary", "terminal_binary",
                 "compiler_binary"}.issubset(artifacts)
                or int(evidence["terminal_file_version"].split(".")[-1]) <= 0
                or not evidence["compiler_file_version"]):
            return {"accepted": False}
        summary_path, journal_path = (Path(artifacts[name]["path"])
                                      for name in ("summary", "journal"))
        if any(path.stat().st_mtime < started.timestamp() for path in (
            summary_path, journal_path
        )):
            return {"accepted": False}
        summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
        expected_cases = 14 if evidence.get("p4_standalone") else registry[suite]["case_count"]
        if not validate_native_summary(summary, invocation_nonce,
            expected_failures=registry[suite]["expected_failures"],
            expected_cases=expected_cases)["accepted"]:
            return {"accepted": False}
        if summary["cases"]["actual_native_version"] != int(
            evidence["terminal_file_version"].split(".")[-1]
        ):
            return {"accepted": False}
        journal_bytes = journal_path.read_bytes()
        journal = journal_bytes.decode("utf-16") if journal_bytes.startswith(
            (b"\xff\xfe", b"\xfe\xff")
        ) else journal_bytes.decode("utf-8", errors="replace")
        if "AZ03 NATIVE COMPLETE nonce=" + invocation_nonce not in journal:
            return {"accepted": False}
        compile_bytes = Path(artifacts["compile_log"]["path"]).read_bytes()
        compile_text = compile_bytes.decode("utf-16") if compile_bytes.startswith(
            (b"\xff\xfe", b"\xfe\xff")
        ) else compile_bytes.decode("utf-8")
        if "Result: 0 errors, 0 warnings" not in compile_text:
            return {"accepted": False}
        required = {"RunBinding.mqh", "mt5/Tests/AZ03/Assert.mqh"}
        required |= {name for name in native_inputs if name.endswith(".mqh")}
        if not _compile_closure(compile_text, evidence["compiled_inputs"], required):
            return {"accepted": False}
        if suite == "services":
            if not validate_service_compile(evidence):
                return {"accepted": False}
            cases = summary["cases"]
            expected_hex = "5669E1BB8774204E616D3A20424520C491C3A3206BC3AD636820686FE1BAA174"
            if (cases["utf8_transport"]["body_hex"] != expected_hex
                    or cases["wrong_binding_credentials"]["loaded"] is not False
                    or cases["service_transport"]["passed"] is not True):
                return {"accepted": False}
        if suite == "controller":
            if not validate_ea_compile(evidence, sources):
                return {"accepted": False}
        if suite == "simple":
            if (not validate_simple_compile(evidence, sources)
                    or not validate_simple_interop(
                        evidence.get("input_pack"), header, summary["cases"])):
                return {"accepted": False}
        if suite == "observe":
            if (not validate_observe_artifacts(evidence)
                    or summary["cases"].get("observe_writer") != {
                        "synthetic_fixture": True, "retained": "observe-fixture", "passed": True,
                    } or evidence["protected_before"] != evidence["protected_after"]):
                return {"accepted": False}
        if suite == "broker_sessions":
            if (not validate_broker_sessions_artifacts(evidence)
                    or summary["cases"].get("broker_sessions_writer") != {
                        "synthetic_fixture": True,
                        "retained": "broker-sessions-fixture", "passed": True,
                    } or summary["cases"].get("broker_sessions_driver") != {
                        "synthetic_fixture": True,
                        "retained": "broker-sessions-driver-fixture", "passed": True,
                    } or evidence["protected_before"] != evidence["protected_after"]):
                return {"accepted": False}
        if evidence.get("input_pack"):
            for item in evidence["input_pack"].values():
                if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
                    return {"accepted": False}
        if suite == "risk" and not validate_risk_cases(summary["cases"]):
            return {"accepted": False}
        if suite == "state":
            state_artifacts = evidence["state_artifacts"]
            if (not validate_state_cases(summary["cases"])
                    or evidence["protected_before"] != evidence["protected_after"]
                    or not {"StateLockHelper.ps1", "native_summary.json",
                            "state-lock-helper-result.json"}.issubset(state_artifacts)):
                return {"accepted": False}
            for item in state_artifacts.values():
                if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
                    return {"accepted": False}
            if state_artifacts["StateLockHelper.ps1"]["sha256"] != evidence["source_hashes"][
                    "scripts/StateLockHelper.ps1"]:
                return {"accepted": False}
            helper = json.loads(Path(state_artifacts["state-lock-helper-result.json"][
                "path"]).read_text(encoding="utf-8-sig"))
            if (helper["nonce"] != invocation_nonce or helper["helper_refused"] is not True
                    or helper["helper_pid"] != evidence["state_helper_pid"]):
                return {"accepted": False}
        if suite in ("execution", "execution_tester", "management", "controller", "services"):
            execution_artifacts = evidence["execution_artifacts"]
            if ("native_summary.json" not in execution_artifacts
                    or evidence["protected_before"] != evidence["protected_after"]):
                return {"accepted": False}
            for item in execution_artifacts.values():
                if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
                    return {"accepted": False}
        if suite == "execution":
            observed = summary["cases"]
            if (observed["unknown_acceptance_restart"]["send_count"] != 1
                    or observed["equity_changed_during_save"]["send_count"] != 0
                    or observed["two_disjoint_fills"]["position_count"] != 2
                    or observed["execution_guards"]["passed"] is not True):
                return {"accepted": False}
        if suite == "management":
            observed = summary["cases"]
            if not validate_management_cases(observed):
                return {"accepted": False}
        if suite == "execution_tester":
            ticks = evidence["execution_artifacts"]["execution-ticks.bin"]
            if not validate_execution_ticks(Path(ticks["path"]).read_bytes()):
                return {"accepted": False}
            manifest = evidence["execution_manifest"]
            raw = Path(manifest["path"]).read_bytes()
            symbol = "AZ03-EXEC-" + invocation_nonce[:12]
            expected = (f"{invocation_nonce}|{symbol}|custom-real-ticks-v1|Model=4|4320|17280|"
                        "2025-12-30|four-ticks-15s-OHLC-v1|direct9401|executor9402|flat-Dec31|trade-Jan1-after00|CFD100|tick.01|vol.01-100-.01|executor-stop2-atr.5|tight-stop.02-margin-denied").encode()
            native_execution = dict(summary["cases"]["native_execution"])
            waits = native_execution.pop("history_waits")
            callbacks = native_execution.pop("executor_reconcile_callbacks")
            if (not 0 <= waits <= 2 or not 1 <= callbacks <= 4
                    or not evidence.get("private_demo")
                    or evidence["execution_mode"] != "custom-real-ticks-v1"
                    or evidence["tick_model"] != 4 or evidence["custom_symbol"] != symbol
                    or raw != expected
                    or hashlib.sha256(raw).hexdigest() != manifest["sha256"]
                    or f'#define AZ03_TEST_SYMBOL "{symbol}"' not in header.splitlines()
                    or (f'#define AZ03_EXECUTION_MANIFEST_HASH "{manifest["sha256"]}"'
                        not in header.splitlines())
                    or native_execution != {"passed": True, "completed_exits": 2,
                        "direct_api_calls": 12, "snapshot_probes": 8, "history_probes": 7,
                        "executor_positions": 1, "hedge_mode": 2, "executor_enter_count": 2,
                        "executor_margin_denials": 1}):
                return {"accepted": False}
            if summary["cases"]["native_sltp_guards"] != {
                    "checks": 4, "invalid_denied": 2, "valid_checks": 2,
                    "protection_unchanged": 2, "stops_level": 0, "freeze_level": 0}:
                return {"accepted": False}
            config = evidence["tester_config"]
            if hashlib.sha256(Path(config["path"]).read_bytes()).hexdigest() != config["sha256"]:
                return {"accepted": False}
            text = Path(config["path"]).read_text()
            if (f"Symbol={symbol}" not in text.splitlines() or "Model=4" not in text.splitlines()
                    or "FromDate=2025.12.31" not in text.splitlines()
                    or "ToDate=2026.01.02" not in text.splitlines()
                    or "Deposit=100000" not in text.splitlines()
                    or "Currency=USD" not in text.splitlines()):
                return {"accepted": False}
        if suite == "replay":
            from az03_native.compare import sha256
            from az03_native.strategy_vectors import input_cases

            if (not evidence.get("input_pack") or not summary["cases"].get("replay_complete")
                    or evidence.get("protected_before") != evidence.get("protected_after")
                    or not 60 <= evidence["replay_timeout_seconds"] <= 3600
                    or not evidence["machine"] or not evidence["cpu"] or not evidence["os"]):
                return {"accepted": False}
            replay = evidence["replay_artifacts"]
            required_replay = {"native_summary.json", "replay-baseline.jsonl",
                               "replay-incremental.jsonl", "replay-timing.json",
                               "replay-truncated.bin", "replay-wrong-version.bin",
                               "replay-io-probe.bin", "replay-io-negative.bin"}
            for point in (200, 64546, 120000):
                required_replay |= {f"replay-checkpoint-{point}.bin",
                                    f"replay-restored-{point}.jsonl"}
            for name in input_cases():
                required_replay |= {f"replay-synthetic-{name}.bin",
                                    f"replay-synthetic-{name}-baseline.jsonl",
                                    f"replay-synthetic-{name}-restored.jsonl"}
            if set(replay) != required_replay:
                return {"accepted": False}
            retained_root = summary_path.parent.resolve()
            for name, item in replay.items():
                path = Path(item["path"]).resolve()
                if (path.parent != retained_root or path.name != name or not path.is_file()
                        or sha256(path) != item["sha256"] or path.stat().st_size != item["size"]):
                    return {"accepted": False}
                if name.endswith(".jsonl"):
                    with path.open(encoding="utf-8-sig") as stream:
                        first = json.loads(next(stream))
                        last = None
                        for line in stream:
                            last = line
                    if (first.get("nonce") != invocation_nonce or
                            first.get("input_manifest_sha256") !=
                            evidence["input_pack"]["manifest.json"]["sha256"]
                            or last is None or not json.loads(last).get("complete")):
                        return {"accepted": False}
            timing = json.loads(Path(replay["replay-timing.json"]["path"]).read_text())
            if (timing != summary["cases"]["replay_timing"] or timing["count"] != 129092
                    or timing["eligible_setups"] <= 0 or
                    timing["eligible_max_delay_us"] > 15000000):
                return {"accepted": False}
        if evidence.get("private_demo"):
            if ("bootstrap_binary" not in artifacts or
                    "bootstrap_compile_log" not in artifacts or
                    evidence.get("remaining_private_agent_count") != 0):
                return {"accepted": False}
            bootstrap_log = Path(artifacts["bootstrap_compile_log"]["path"]).read_bytes()
            bootstrap_log = bootstrap_log.decode("utf-16") if bootstrap_log.startswith(
                (b"\xff\xfe", b"\xfe\xff")
            ) else bootstrap_log.decode("utf-8")
            if "Result: 0 errors, 0 warnings" not in bootstrap_log:
                return {"accepted": False}
            if not _compile_closure(bootstrap_log, evidence["compiled_inputs"],
                                    {"bootstrap-binding", "bootstrap-assert"}):
                return {"accepted": False}
            for compiled, original in (("bootstrap-source", "mt5/Experts/AZ03Harness.mq5"),
                                       ("bootstrap-assert", "mt5/Tests/AZ03/Assert.mqh")):
                if evidence["compiled_inputs"][compiled]["sha256"] != (
                    evidence["source_hashes"][original]
                ):
                    return {"accepted": False}
            if Path(evidence["compiled_inputs"]["bootstrap-binding"]["path"]).read_text() != (
                "#define AZ03_BOOTSTRAP\n" + header
            ):
                return {"accepted": False}
            bootstrap = json.loads(Path(artifacts["bootstrap"]["path"]).read_text())
            if tester_lane and bootstrap.get("execution_spec") != {
                    "volume_min": 0.01, "volume_max": 100, "volume_step": 0.01,
                    "contract_size": 100, "tick_size": 0.01, "calc_mode": 2,
                    "volume_setters_verified": True}:
                return {"accepted": False}
            if (bootstrap["nonce"] != invocation_nonce or bootstrap["trade_mode"] != 0
                    or bootstrap["failed"] != 0 or bootstrap["rates"] != 4320
                    or bootstrap["ticks"] != 17280
                    or bootstrap["symbol"] != ("AZ03-EXEC-"+invocation_nonce[:12]
                                                if tester_lane else "AZ03-FIXTURE")):
                return {"accepted": False}
        return {"accepted": True}
    except (OSError, KeyError, TypeError, ValueError, StopIteration):
        return {"accepted": False}


def _h1_input_cases():
    """Predeclared closed synthetic observations; expected behavior is never implemented here."""
    from datetime import timedelta

    start = datetime(2026, 1, 5, tzinfo=UTC)
    base = [(100, 101, 99, 100)] * 15 + [
        (100, 106, 99.5, 105), (105, 108, 104, 107), (103.5, 108, 103, 106),
    ]
    continued = base + [(106, 112, 105.5, 111), (111, 115, 110, 114),
                        (109, 115, 109, 113)]
    rows = {
        "continuity_long": continued,
        "continuity_short": [tuple(200 - v for v in (o, lo, hi, c))
                             for o, hi, lo, c in continued],
        "continuity_prefix": continued[:20],
        "first_touch_failed": base[:17] + [(105, 108, 103, 104), (104, 108, 103, 107)],
        "pending_failed_keeps_active": continued[:20] + [
            (114, 115, 109, 110), (110, 115, 109, 113)],
        "opposite_formation": base + [(106, 106, 101.5, 102), (102, 102.5, 101.5, 102)],
        "active_expiry": continued[:20] + [(114, 115, 113, 114)] * 25,
        "pending_expiry": base[:17] + [(107, 108, 105, 107)] * 14,
        "replacement_never_revives": continued + [(107, 109, 106, 107)],
        "active_break_cancels_pending": continued[:20] + [
            (102, 109, 100, 100.9), (109, 114, 109, 113)],
        "far_edge_exact": base + [(102, 105, 99, 101)],
        "far_edge_below": base + [(102, 105, 99, 100.99999999999999)],
        "touch_tick_exact": base[:17] + [(103, 105, 103, 104.1)],
        "touch_tick_below": base[:17] + [(103, 105, 103, 104.09999999999998)],
        "body_half_atr_exact": base[:15] + [(100, 106, 99.5, 101), base[16]],
        "body_half_atr_below": base[:15] + [(100, 106, 99.5, 100.99999999999999), base[16]],
        "gap_tick_exact": base[:15] + [base[15], (101.1, 108, 101.1, 107)],
        "gap_tick_below": base[:15] + [base[15], (101.09999999999998, 108,
                                                           101.09999999999998, 107)],
        "atr_warmup": base[13:],
        "h1_warmup": [(100 + i, 102 + i, 99 + i, 101 + i) for i in range(104)],
        "ema_flat": [(100, 101, 99, 100)] * 101,
    }
    result = {name: [[int((start + timedelta(hours=i)).timestamp()),
                     *map(float, row)] for i, row in enumerate(values)]
              for name, values in rows.items()}
    result["unknown_closure"] = result["continuity_prefix"] + [
        [int((start + timedelta(hours=21)).timestamp()), 113., 114., 112., 113.]]
    day = [list(row) for row in result["continuity_long"][:18]]
    day[0][1:] = [104., 105., 103., 104.]
    result["recurring_closure"] = [[row[0] + d * 86400, *row[1:]]
                                    for d in range(4) for row in day]
    result["weekly_recurring_closure"] = [[row[0] + d * 7 * 86400, *row[1:]]
                                           for d in range(4) for row in day]
    result["ema_gap_persistent"] = [[row[0] + (86400 if i >= 70 else 0), *row[1:]]
                                     for i, row in enumerate(result["h1_warmup"])]
    return result


def export_h1_vectors(frozen: Path, output: Path) -> dict:
    """Invoke the exact frozen functions in an isolated interpreter, read-only."""
    import subprocess
    import sys

    frozen, output = Path(frozen).resolve(), Path(output).resolve()
    if output.is_relative_to(frozen):
        raise ValueError("vector output must be outside frozen reference")
    manifest = json.loads((frozen / "manifest.json").read_text())
    reference_files = {}
    for name, info in manifest["files"].items():
        if not (frozen / "bytes" / name).resolve().is_relative_to(frozen / "bytes"):
            raise ValueError("frozen reference path escapes snapshot")
        payload = (frozen / "bytes" / name).read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != info["sha256"]:
            raise ValueError("frozen reference hash mismatch: " + name)
        reference_files[name] = digest
    required = {"src/indicators/__init__.py", "src/indicators/domain.py",
                "src/indicators/h1_fvg_continuity.py", "src/indicators/trend_structure.py"}
    if not required <= reference_files.keys():
        raise ValueError("complete frozen H1 source required")
    inputs = _h1_input_cases()
    code = '''
import json, sys
from pathlib import Path
from datetime import datetime, UTC
sys.path[:0] = [sys.argv[1]]
from indicators.domain import Candle, SymbolSpec, json_safe
from indicators.h1_fvg_continuity import timeline
from indicators.trend_structure import trend_timeline
result = {}
for name, rows in json.load(sys.stdin).items():
    bars = [Candle("NAS100", "H1", datetime.fromtimestamp(r[0], UTC), *r[1:]) for r in rows]
    result[name] = json_safe(dict(inputs=rows, **timeline(bars, SymbolSpec()),
                                 trend=trend_timeline(bars, SymbolSpec())))
root = Path(sys.argv[1]).resolve()
loaded = []
for name, module in list(sys.modules.items()):
    if name == "indicators" or name.startswith("indicators."):
        path = Path(module.__file__).resolve()
        if not path.is_relative_to(root):
            raise ValueError("oracle import outside frozen source: " + name)
        loaded.append(path.relative_to(root.parent).as_posix())
print(json.dumps(dict(cases=result, loaded=sorted(loaded))))
'''
    process = subprocess.run([sys.executable, "-I", "-B", "-c", code,
                              str(frozen / "bytes/src")], input=json.dumps(inputs),
                             text=True, capture_output=True, check=True)
    payload = json.loads(process.stdout)
    if not set(payload["loaded"]) <= reference_files.keys():
        raise ValueError("oracle import absent from frozen manifest")
    result = {"loaded_reference_files": payload["loaded"],
        "reference_manifest_sha256": hashlib.sha256(
            (frozen / "manifest.json").read_bytes()).hexdigest(),
        "reference_files": reference_files, "cases": payload["cases"]}
    output.mkdir(parents=True, exist_ok=False)
    (output / "h1-vectors.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = ["// Generated by readonly frozen h1_fvg_continuity/trend_timeline export.",
             "#ifndef AZ03_H1_EXPECTED_VECTORS_MQH", "#define AZ03_H1_EXPECTED_VECTORS_MQH",
             f"const int AZ_H1_FIXTURE_COUNT={len(inputs)};",
             'const string AZ_H1_ORACLE_MANIFEST_SHA256="' +
             result["reference_manifest_sha256"] + '";',
             "bool AZH1Vector(const int fixture,string &name,AZBar &bars[],string &events[],",
             "                string &decisions[],string &trends[],double &fast[],double &slow[])",
             "{"]
    def quote(value):
        return json.dumps(value, ensure_ascii=True)
    def serialized(value):
        return quote(json.dumps(value, sort_keys=True, separators=(",", ":")))
    for index, (name, case) in enumerate(result["cases"].items()):
        n = len(case["inputs"])
        lines += [f"   if(fixture=={index})", "   {", f"      name={quote(name)};",
                  f"      ArrayResize(bars,{n}); ArrayResize(events,{n});",
                  f"      ArrayResize(decisions,{n}); ArrayResize(trends,{n});",
                  f"      ArrayResize(fast,{n}); ArrayResize(slow,{n});"]
        for i, (row, event, trend) in enumerate(zip(case["inputs"], case["context_events"],
                                                 case["trend"], strict=True)):
            stamp, o, h, low, c = row
            clock = event["observed_at"]
            ds = [d for d in case["decisions"] if d["known_at"] == clock]
            trend = dict(trend)
            fast, slow = trend.pop("ema20"), trend.pop("ema50")
            lines += [f"      AZH1Input(bars[{i}],{stamp},{o!r},{h!r},{low!r},{c!r});",
                      f"      events[{i}]={serialized(event)};",
                      f"      decisions[{i}]={serialized(ds)};",
                      f"      trends[{i}]={serialized(trend)};",
                      f"      fast[{i}]={fast!r}; slow[{i}]={slow!r};"]
        lines += ["      return true;", "   }"]
    lines += ["   return false;", "}", "#endif", ""]
    (output / "H1ExpectedVectors.mqh").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return result


def validate_execution_ticks(data):
    """Check all runner-provisioned real ticks against declared deterministic OHLC.

    This decoder uses stdlib binary primitives, independently of MQL serializers.
    """
    import struct
    first = int(datetime(2025, 12, 30, tzinfo=UTC).timestamp())
    if len(data) != 17280 * 40:
        return False
    for index, row in enumerate(struct.iter_unpack("<qqddd", data)):
        minute, phase = divmod(index, 4)
        opening = 100.0 + (minute % 10) * 0.01
        bid = (opening, opening + 0.03, opening - 0.03, opening + 0.01)[phase]
        stamp = first + minute * 60 + phase * 15
        if row != (stamp, stamp * 1000, bid, bid + 0.02, bid):
            return False
    return True


def validate_management_cases(cases):
    try:
        return (cases["one_r_without_sweep"]["amendments"] == []
                and cases["two_position_be"]["amended_position_ids"] == ["901"]
                and cases["manual_be"]["request_actions"] == ["TRADE_ACTION_SLTP"]
                and cases["management_guards"]["passed"] is True)
    except (KeyError, TypeError):
        return False
