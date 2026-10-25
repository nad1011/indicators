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
    return {"mt5/Experts/AZ03Harness.mq5", "mt5/Tests/AZ03/suites.json",
            "scripts/test_az03_mql5.ps1"} | {
        p.relative_to(root).as_posix() for directory in ("mt5/Include/AZ03", "mt5/Tests/AZ03")
        for p in (root / directory).glob("*.mqh")}


def _compile_closure(log, compiled_inputs, required):
    allowed = {str(Path(item["path"]).resolve()).casefold()
               for item in compiled_inputs.values()}
    included = {str(Path(path.strip()).resolve()).casefold()
                for path in re.findall(r"information: including (.+)", log)}
    needed = {str(Path(compiled_inputs[name]["path"]).resolve()).casefold()
              for name in required}
    return needed <= included <= allowed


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
        if not validate_native_summary(summary, invocation_nonce,
            expected_failures=registry[suite]["expected_failures"],
            expected_cases=registry[suite]["case_count"])["accepted"]:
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
        if evidence.get("input_pack"):
            for item in evidence["input_pack"].values():
                if hashlib.sha256(Path(item["path"]).read_bytes()).hexdigest() != item["sha256"]:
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
            if (bootstrap["nonce"] != invocation_nonce or bootstrap["trade_mode"] != 0
                    or bootstrap["failed"] != 0 or bootstrap["rates"] != 4320
                    or bootstrap["ticks"] != 17280 or bootstrap["symbol"] != "AZ03-FIXTURE"):
                return {"accepted": False}
        return {"accepted": True}
    except (OSError, KeyError, TypeError, ValueError):
        return {"accepted": False}
