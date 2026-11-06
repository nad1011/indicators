"""Exercise the real runner boundary without touching an account terminal."""

import hashlib
import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
RUNNER = ROOT / "scripts/test_az03_mql5.ps1"


def test_runner_rejects_production_data_path_and_stale_nonce(tmp_path):
    from az03_native.fixtures import validate_native_summary

    production = tmp_path / "AZ03-Native"
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
         "-Suite", "smoke", "-RunRoot", str(production)], capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "RunRoot must be inside" in result.stderr
    assert not production.exists()
    valid = {"nonce": "fresh", "failed": 0, "case_count": 1,
             "binding": "AZ03-Test/fresh/", "execution_context": "tester",
             "cases": {"actual_native_version": 6230}}
    assert validate_native_summary(valid, "fresh")["accepted"] is True
    stale_nonce_result = validate_native_summary({**valid, "nonce": "old"}, "fresh")
    assert stale_nonce_result["accepted"] is False
    assert validate_native_summary({**valid, "failed": 1}, "fresh")["accepted"] is False
    assert validate_native_summary({**valid, "binding": "AZ03-Native/"}, "fresh")[
        "accepted"
    ] is False
    assert validate_native_summary({**valid, "execution_context": "python"}, "fresh")[
        "accepted"
    ] is False


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="opt-in native gate BLOCKED: isolated MT5 Tester requires account authorization",
)
def test_native_smoke_has_fresh_real_assertions():
    _run_fresh_native("smoke")


@pytest.mark.parametrize(
    "suite", ["smoke", "clock_provisioning", "clock_producer", "clock_integration"]
)
def test_runner_accepts_guarded_worktree_name_before_checking_tools(suite):
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
         "-Suite", suite, "-RunRoot", str(ROOT / ".tmp/az03-native-tests"),
         "-Terminal", str(ROOT / ".tmp/missing-terminal.exe")],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Native MetaEditor and Terminal prerequisites are missing" in result.stderr


def test_runner_rejects_production_component_inside_guard():
    root = ROOT / ".tmp/production-guard-test/AZ03-Native/run"
    result = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(RUNNER), "-Suite", "smoke",
         "-RunRoot", str(root)], capture_output=True, text=True,
    )
    assert result.returncode != 0 and "outside production data paths" in result.stderr
    assert not root.exists()


def test_runner_rejects_unapproved_private_root_without_starting_it(tmp_path):
    manifest = tmp_path / "binding.json"
    manifest.write_text(json.dumps({"data_path": str(tmp_path), "demo_binding": {
        "login": "1", "server": "demo", "currency": "USD", "trade_mode": 0},
        "forbidden_evaluation_binding": {"login": "2", "server": "real"}}))
    result = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(RUNNER), "-Suite", "smoke",
         "-RunRoot", str(ROOT / ".tmp/az03-native-tests"),
         "-PrivateDemoBinding", str(manifest)], capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Private demo root is not the authorized isolated root" in result.stderr


def _native_evidence_fixture(tmp_path, suite):
    nonce = "a" * 32
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    now = datetime.now(UTC)
    from az03_native.fixtures import native_sources, native_suites

    sources = sorted(native_sources(ROOT))
    evidence = {"nonce": nonce, "suite": suite, "started_utc": now.isoformat(),
                "compile_errors": 0, "compile_warnings": 0, "source_hashes": {},
                "artifacts": {}, "compiled_inputs": {}, "input_pack": None,
                "terminal_file_version": "5.0.0.6230", "compiler_file_version": "5.0.0.6230"}
    for name in sources:
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
        evidence["source_hashes"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    run = tmp_path / "run"
    run.mkdir()
    for name, content in {
        "summary": json.dumps({"nonce": nonce, "failed": int(suite == "smoke-red"),
            "binding": "AZ03-Test/" + nonce + "/", "execution_context": "tester",
            "case_count": native_suites(ROOT)[suite]["case_count"],
            "cases": {"actual_native_version": 6230}}),
        "journal": "AZ03 NATIVE COMPLETE nonce=" + nonce,
        "compile_log": "Result: 0 errors, 0 warnings",
        "binary": "fixture EX5 bytes",
        "terminal_binary": "fixture terminal binary",
        "compiler_binary": "fixture compiler binary",
    }.items():
        path = run / name
        path.write_text(content)
        evidence["artifacts"][name] = {"path": str(path),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    for name in sources:
        if not name.endswith((".mq5", ".mqh")):
            continue
        evidence["compiled_inputs"][name] = {"path": str(workspace / name),
            "sha256": evidence["source_hashes"][name]}
    header = run / "RunBinding.mqh"
    deliberate = "true" if suite == "smoke-red" else "false"
    service_header = "#define AZ03_SERVICES_SUITE\n" if suite == "services" else ""
    header.write_text(service_header + f'#define AZ03_RUN_NONCE "{nonce}"\n'
                      f'#define AZ03_DELIBERATE_FAILURE {deliberate}\n')
    evidence["compiled_inputs"]["RunBinding.mqh"] = {"path": str(header),
        "sha256": hashlib.sha256(header.read_bytes()).hexdigest()}
    compile_log = run / "compile_log"
    compile_log.write_text(compile_log.read_text() + "\n" + "\n".join(
        "information: including " + item["path"]
        for name, item in evidence["compiled_inputs"].items() if name.endswith(".mqh")))
    evidence["artifacts"]["compile_log"]["sha256"] = hashlib.sha256(
        compile_log.read_bytes()).hexdigest()
    if suite == "services":
        def artifact(path):
            return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

        summary_path = run / "summary"
        summary = json.loads(summary_path.read_text())
        summary["cases"].update({
            "utf8_transport": {"body_hex":
                "5669E1BB8774204E616D3A20424520C491C3A3206BC3AD636820686FE1BAA174"},
            "wrong_binding_credentials": {"loaded": False},
            "service_transport": {"passed": True},
        })
        summary_path.write_text(json.dumps(summary))
        evidence["artifacts"]["summary"] = artifact(summary_path)
        evidence["protected_before"] = evidence["protected_after"] = "same-protected-metadata"
        cursor = run / "delivery.cursor"
        cursor.write_bytes(b"cursor=17")
        evidence["execution_artifacts"] = {
            "native_summary.json": artifact(summary_path), "delivery.cursor": artifact(cursor),
        }
        for name in sources:
            if name.startswith("mt5/Include/AZ03/"):
                key = "service-include/" + name.removeprefix("mt5/Include/AZ03/")
                evidence["compiled_inputs"][key] = artifact(workspace / name)
        service_log = run / "service_compile_log"
        required = ("Types.mqh", "Services/Transport.mqh", "Services/Credentials.mqh",
                    "Services/Loop.mqh")
        service_log.write_text("Result: 0 errors, 0 warnings\n" + "\n".join(
            "information: including " + str(workspace / "mt5/Include/AZ03" / name)
            for name in required))
        evidence["artifacts"]["service_compile_log"] = artifact(service_log)
        binary = run / "service_binary"
        binary.write_bytes(b"synthetic validator unit-test binary, not native proof")
        evidence["artifacts"]["service_binary"] = artifact(binary)
    return evidence, workspace, now


@pytest.mark.parametrize("suite", ["clock_provisioning", "clock_producer", "clock_integration"])
@pytest.mark.parametrize("wrong_suite", [None, "smoke"])
def test_clock_evidence_requires_its_exact_compile_selector(tmp_path, suite, wrong_suite):
    from az03_native.fixtures import validate_native_evidence

    evidence, workspace, now = _native_evidence_fixture(tmp_path, suite)
    header = Path(evidence["compiled_inputs"]["RunBinding.mqh"]["path"])
    original = header.read_text()

    def accepted(selector):
        define = f"#define AZ03_{selector.upper()}_SUITE\n" if selector else ""
        header.write_text(original + define)
        evidence["compiled_inputs"]["RunBinding.mqh"]["sha256"] = hashlib.sha256(
            header.read_bytes()
        ).hexdigest()
        return validate_native_evidence(
            evidence, workspace, suite=suite, invocation_nonce=evidence["nonce"],
            not_before=now,
        )["accepted"]

    assert accepted(suite) is True
    assert accepted(wrong_suite) is False


@pytest.mark.parametrize(
    ("suite", "sources"),
    [("clock_provisioning", ("ClockProvisioningCases.mqh",)),
     ("clock_producer", ("ClockProducerCases.mqh", "ClockEmptySecondCases.mqh")),
     ("clock_integration", ("ClockIntegrationCases.mqh", "ClockCatchupCases.mqh"))],
)
def test_clock_registry_includes_common_runtime_assertion(suite, sources):
    from az03_native.fixtures import native_suites

    bodies = [(ROOT / "mt5/Tests/AZ03" / source).read_text() for source in sources]
    if len(sources) > 1:
        assert f'#include "{sources[1]}"' in bodies[0]
    if suite == "clock_producer":
        assert "AZClockEmptySecondCases();" in bodies[0]
        assert "AZClockEmptySecondRenewalCases();" in bodies[1]
    if suite == "clock_integration":
        assert "AZClockCatchupCases();" in bodies[0]
    body = "\n".join(bodies)
    harness = (ROOT / "mt5/Experts/AZ03Harness.mq5").read_text()
    assert harness.count('"actual_native_version"') == 1
    assert native_suites(ROOT)[suite]["case_count"] == body.count("AZAssert(") + 1


@pytest.mark.parametrize("suite", ["smoke", "smoke-red"])
def test_evidence_rejects_self_consistent_stale_and_changed_source(tmp_path, suite):
    from az03_native.fixtures import validate_native_evidence

    evidence, workspace, now = _native_evidence_fixture(tmp_path, suite)
    nonce = evidence["nonce"]
    compile_log = Path(evidence["artifacts"]["compile_log"]["path"])
    run = compile_log.parent
    def validate(floor):
        return validate_native_evidence(
            evidence, workspace, suite=suite, invocation_nonce=nonce, not_before=floor
        )
    assert validate(now - timedelta(seconds=1))["accepted"] is True
    assert validate(now + timedelta(seconds=1))["accepted"] is False
    for field, value in (("binding", "AZ03-Native/"), ("execution_context", "python"),
                         ("case_count", 0)):
        summary = run / "summary"
        saved = summary.read_text()
        payload = json.loads(saved)
        payload[field] = value
        summary.write_text(json.dumps(payload))
        evidence["artifacts"]["summary"]["sha256"] = hashlib.sha256(
            summary.read_bytes()
        ).hexdigest()
        assert validate(now - timedelta(seconds=1))["accepted"] is False
        summary.write_text(saved)
        evidence["artifacts"]["summary"]["sha256"] = hashlib.sha256(
            summary.read_bytes()
        ).hexdigest()
    compile_log = run / "compile_log"
    original_log = compile_log.read_text()
    compile_log.write_text(original_log + "\ninformation: including C:\\unbound\\Hidden.mqh")
    evidence["artifacts"]["compile_log"]["sha256"] = hashlib.sha256(
        compile_log.read_bytes()).hexdigest()
    assert validate(now - timedelta(seconds=1))["accepted"] is False
    compile_log.write_text(original_log)
    evidence["artifacts"]["compile_log"]["sha256"] = hashlib.sha256(
        compile_log.read_bytes()).hexdigest()
    (workspace / "mt5/Tests/AZ03/Assert.mqh").write_text("changed assertion implementation")
    assert validate(now - timedelta(seconds=1))["accepted"] is False


@pytest.mark.skipif(
    os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
    reason="opt-in native gate BLOCKED: genuine native deliberate assertion has not executed",
)
def test_native_deliberate_failure_reaches_python():
    _run_fresh_native("smoke-red")


def _run_fresh_native(suite):
    from az03_native.fixtures import validate_native_evidence

    not_before = datetime.now(UTC)
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(RUNNER),
         "-Suite", suite, "-RunRoot", str(ROOT / ".tmp/az03-native-tests"),
         "-PrivateDemoBinding", str(ROOT / ".superpowers/native-demo-binding.json")],
        capture_output=True, text=True, timeout=720 if suite == "controller" else 180,
    )
    if suite == "smoke-red":
        assert result.returncode != 0 and "Native assertion failure propagated: 1" in result.stderr
    else:
        assert result.returncode == 0, result.stdout + result.stderr
    evidence = json.loads((ROOT / f".tmp/az03-native-tests/latest-{suite}.json").read_text(
        encoding="utf-8-sig"
    ))
    assert validate_native_evidence(
        evidence, ROOT, suite=suite, invocation_nonce=evidence["nonce"], not_before=not_before
    )["accepted"] is True
    if suite == "smoke-red":
        # Sequential private-root reuse must not mutate retained GREEN proof.
        green = json.loads((ROOT / ".tmp/az03-native-tests/latest-smoke.json").read_text(
            encoding="utf-8-sig"
        ))
        assert validate_native_evidence(
            green, ROOT, suite="smoke", invocation_nonce=green["nonce"],
            not_before=datetime.fromisoformat(green["started_utc"]),
        )["accepted"] is True


@pytest.mark.parametrize("violation", ["protected_after", "cursor_hash", "missing_summary"])
def test_services_evidence_requires_unchanged_protection_and_retained_artifacts(
    tmp_path, violation,
):
    import copy

    from az03_native.fixtures import validate_native_evidence

    evidence, workspace, now = _native_evidence_fixture(tmp_path, "services")

    def accepted(candidate):
        return validate_native_evidence(candidate, workspace, suite="services",
                                        invocation_nonce=evidence["nonce"],
                                        not_before=now)["accepted"]

    assert accepted(evidence) is True
    changed = copy.deepcopy(evidence)
    if violation == "protected_after":
        changed["protected_after"] = "review-negative-guard-mismatch"
    elif violation == "cursor_hash":
        changed["execution_artifacts"]["delivery.cursor"]["sha256"] = "0" * 64
    else:
        del changed["execution_artifacts"]["native_summary.json"]
    assert accepted(changed) is False
    assert accepted(evidence) is True


def test_broker_session_native_artifacts_require_fixed_hash_bound_bytes(tmp_path):
    from test_az03_native_broker_sessions import two_trading_days, write_sessions

    from az03_native.fixtures import validate_broker_sessions_artifacts

    root = write_sessions(tmp_path / "state/broker-sessions-fixture", two_trading_days())
    artifacts = {name: {"path": str(root / name),
                        "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
                 for name in ("manifest.json", "manifest.commit.json", "records.jsonl")}
    evidence = {"artifacts": {"summary": {"path": str(root.parent / "native_summary.json")}},
                "broker_sessions_artifacts": artifacts}
    driver = write_sessions(root.parent / "broker-sessions-driver-fixture", two_trading_days())
    driver_artifacts = {name: {"path": str(driver / name),
                               "sha256": hashlib.sha256((driver / name).read_bytes()).hexdigest()}
                        for name in ("manifest.json", "manifest.commit.json", "records.jsonl")}
    evidence["broker_sessions_driver_artifacts"] = driver_artifacts
    assert validate_broker_sessions_artifacts(evidence)
    del evidence["broker_sessions_driver_artifacts"]
    assert not validate_broker_sessions_artifacts(evidence)
    evidence["broker_sessions_driver_artifacts"] = driver_artifacts
    driver_artifacts["records.jsonl"]["sha256"] = "0" * 64
    assert not validate_broker_sessions_artifacts(evidence)
    driver_artifacts["records.jsonl"]["sha256"] = hashlib.sha256(
        (driver / "records.jsonl").read_bytes()
    ).hexdigest()
    del artifacts["records.jsonl"]
    assert not validate_broker_sessions_artifacts(evidence)
    artifacts["records.jsonl"] = {"path": str(root / "records.jsonl"), "sha256": "0" * 64}
    assert not validate_broker_sessions_artifacts(evidence)
    artifacts["records.jsonl"]["sha256"] = hashlib.sha256(
        (root / "records.jsonl").read_bytes()
    ).hexdigest()
    outside = tmp_path / "records.jsonl"
    outside.write_bytes((root / "records.jsonl").read_bytes())
    artifacts["records.jsonl"]["path"] = str(outside)
    assert not validate_broker_sessions_artifacts(evidence)


def test_broker_sessions_validator_symmetry_commit_tamper_and_manifest_deletion(tmp_path):
    """ROUND8 Stage 3 review symmetry cells, in the runner/fixtures scope.

    No validator change: validate_broker_sessions_artifacts is read
    only here. For BOTH bundles (writer and driver), separately:
    (a) manifest.commit.json content tamper with the evidence hash
    updated to the tampered bytes is refused (the chain check
    finds the commit marker no longer matches the manifest digest);
    (b) manifest.json deletion from disk is refused (the hash read
    fails). After each refusal the bundle is restored and validates
    again, proving the other bundle was valid throughout and the
    tampered/deleted bundle alone caused the refusal.
    """
    from test_az03_native_broker_sessions import two_trading_days, write_sessions

    from az03_native import broker_sessions as bs
    from az03_native.fixtures import validate_broker_sessions_artifacts

    def artifacts_for(root):
        return {name: {"path": str(root / name),
                       "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
                for name in ("manifest.json", "manifest.commit.json", "records.jsonl")}

    writer = write_sessions(tmp_path / "state/broker-sessions-fixture", two_trading_days())
    driver = write_sessions(tmp_path / "state/broker-sessions-driver-fixture", two_trading_days())
    evidence = {"artifacts": {"summary": {"path": str(writer.parent / "native_summary.json")}},
                "broker_sessions_artifacts": artifacts_for(writer),
                "broker_sessions_driver_artifacts": artifacts_for(driver)}
    assert validate_broker_sessions_artifacts(evidence)
    for key, root in (("broker_sessions_artifacts", writer),
                      ("broker_sessions_driver_artifacts", driver)):
        bundle = evidence[key]
        # (a) Commit-marker content tamper, evidence hash updated.
        commit = root / "manifest.commit.json"
        original_commit = commit.read_bytes()
        marker = json.loads(original_commit)
        marker["sha256"] = "0" * 64
        commit.write_bytes(bs._canonical(marker))
        bundle["manifest.commit.json"]["sha256"] = hashlib.sha256(
            commit.read_bytes()).hexdigest()
        assert not validate_broker_sessions_artifacts(evidence)
        commit.write_bytes(original_commit)
        bundle["manifest.commit.json"]["sha256"] = hashlib.sha256(
            original_commit).hexdigest()
        assert validate_broker_sessions_artifacts(evidence)
        # (b) Manifest deletion from disk.
        manifest = root / "manifest.json"
        original_manifest = manifest.read_bytes()
        manifest.unlink()
        assert not validate_broker_sessions_artifacts(evidence)
        manifest.write_bytes(original_manifest)
        assert validate_broker_sessions_artifacts(evidence)


@pytest.mark.skipif(os.environ.get("AZ03_NATIVE_INTEGRATION") != "1",
                    reason="opt-in native broker-session gate requires isolated MT5")
def test_native_broker_sessions_literal_bytes():
    _run_fresh_native("broker_sessions")


@pytest.mark.parametrize("suite", ["smoke", "broker_sessions"])
def test_broker_session_suite_macro_is_exact(tmp_path, suite):
    from test_az03_native_broker_sessions import two_trading_days, write_sessions

    from az03_native.fixtures import validate_native_evidence

    evidence, workspace, now = _native_evidence_fixture(tmp_path, suite)
    header = Path(evidence["compiled_inputs"]["RunBinding.mqh"]["path"])
    if suite == "broker_sessions":
        header.write_text(header.read_text() + "#define AZ03_BROKER_SESSIONS_SUITE\n")
        summary = Path(evidence["artifacts"]["summary"]["path"])
        payload = json.loads(summary.read_text())
        payload["cases"]["broker_sessions_writer"] = {
            "synthetic_fixture": True, "retained": "broker-sessions-fixture", "passed": True,
        }
        payload["cases"]["broker_sessions_driver"] = {
            "synthetic_fixture": True, "retained": "broker-sessions-driver-fixture", "passed": True,
        }
        summary.write_text(json.dumps(payload))
        evidence["artifacts"]["summary"]["sha256"] = hashlib.sha256(
            summary.read_bytes()
        ).hexdigest()
        root = write_sessions(summary.parent / "broker-sessions-fixture", two_trading_days())
        evidence["broker_sessions_artifacts"] = {
            name: {"path": str(root / name),
                   "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
            for name in ("manifest.json", "manifest.commit.json", "records.jsonl")}
        root = write_sessions(summary.parent / "broker-sessions-driver-fixture", two_trading_days())
        evidence["broker_sessions_driver_artifacts"] = {
            name: {"path": str(root / name),
                   "sha256": hashlib.sha256((root / name).read_bytes()).hexdigest()}
            for name in ("manifest.json", "manifest.commit.json", "records.jsonl")}
        evidence["protected_before"] = evidence["protected_after"] = "synthetic-metadata-digest"

    def accepted():
        evidence["compiled_inputs"]["RunBinding.mqh"]["sha256"] = hashlib.sha256(
            header.read_bytes()
        ).hexdigest()
        return validate_native_evidence(evidence, workspace, suite=suite,
            invocation_nonce=evidence["nonce"], not_before=now-timedelta(seconds=1))["accepted"]

    assert accepted()
    if suite == "broker_sessions":
        header.write_text(header.read_text().replace("#define AZ03_BROKER_SESSIONS_SUITE\n", ""))
    else:
        header.write_text(header.read_text() + "#define AZ03_BROKER_SESSIONS_SUITE\n")
    assert not accepted()
def test_simple_runner_accepts_guard_before_tools():
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(RUNNER),
            "-Suite",
            "simple",
            "-RunRoot",
            str(ROOT / ".tmp/simple-runner-guard"),
            "-Terminal",
            str(ROOT / ".tmp/missing-terminal.exe"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Native MetaEditor and Terminal prerequisites are missing" in result.stderr


def test_simple_compile_requires_actual_source_and_full_include_closure(tmp_path):
    from az03_native.fixtures import native_sources, validate_simple_compile

    evidence, workspace, _ = _native_evidence_fixture(tmp_path, "smoke")

    def artifact(path):
        return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    inputs = evidence["compiled_inputs"]
    for name in native_sources(workspace):
        if name.startswith("mt5/Include/AZ03/"):
            inputs["simple-include/" + name.removeprefix("mt5/Include/AZ03/")] = artifact(
                workspace / name
            )
    log = tmp_path / "simple-compile.log"
    # Unit-test validator bytes only; never represent these as native compile evidence.
    included = [name for name in inputs if name.startswith("simple-include/")]
    log.write_text(
        "information: compiling "
        + inputs["mt5/Experts/AZ03Simple.mq5"]["path"]
        + "\nResult: 0 errors, 0 warnings\n"
        + "\n".join("information: including " + inputs[name]["path"] for name in included)
    )
    binary = tmp_path / "AZ03Simple.ex5"
    binary.write_bytes(b"synthetic validator fixture, not native evidence")
    evidence["artifacts"].update(simple_compile_log=artifact(log), simple_binary=artifact(binary))
    assert validate_simple_compile(evidence, native_sources(workspace)) is True
    original_log = log.read_text()
    log.write_text(original_log.replace("information: compiling ", "information: unrelated "))
    evidence["artifacts"]["simple_compile_log"] = artifact(log)
    assert validate_simple_compile(evidence, native_sources(workspace)) is False
    log.write_text(original_log)
    evidence["artifacts"]["simple_compile_log"] = artifact(log)
    source = "mt5/Experts/AZ03Simple.mq5"
    inputs[source]["sha256"] = "0" * 64
    assert validate_simple_compile(evidence, native_sources(workspace)) is False
    inputs[source] = artifact(workspace / source)
    log.write_text("Result: 0 errors, 0 warnings\n")
    evidence["artifacts"]["simple_compile_log"] = artifact(log)
    assert validate_simple_compile(evidence, native_sources(workspace)) is False


def test_simple_installer_rejects_unscoped_stage_before_writing(tmp_path):
    script = ROOT / "scripts/install_az03_simple.ps1"
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(script),
            "-StageOnly",
            "-TerminalDataPath",
            str(tmp_path / "terminal"),
            "-SourceHome",
            str(tmp_path / "legacy"),
            "-BindingPath",
            str(tmp_path / "private.json"),
            "-ProvenancePath",
            str(tmp_path / "proof.json"),
            "-StagePath",
            str(tmp_path / "stage"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "StagePath must be inside workspace .tmp" in result.stderr
    assert not (tmp_path / "stage").exists()


def test_simple_installer_missing_proof_never_touches_destination(tmp_path):
    script = ROOT / "scripts/install_az03_simple.ps1"
    stage = ROOT / ".tmp" / ("simple-install-test-" + tmp_path.name)
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(script),
            "-StageOnly",
            "-TerminalDataPath",
            str(tmp_path / "terminal"),
            "-SourceHome",
            str(tmp_path / "legacy"),
            "-BindingPath",
            str(tmp_path / "private.json"),
            "-ProvenancePath",
            str(tmp_path / "proof.json"),
            "-StagePath",
            str(stage),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Installer input is missing" in result.stderr
    assert not stage.exists()


def test_simple_interop_binds_python_pack_manifest_and_observed_assertions(tmp_path):
    from az03_native.fixtures import validate_simple_interop

    profile, state = tmp_path / "simple-profile.bin", tmp_path / "simple-state.bin"
    profile.write_bytes(b"unit validator profile bytes")
    state.write_bytes(b"unit validator state bytes")

    def artifact(path):
        return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "version": "az03-simple-interop-v1",
                "schema": 1,
                "binding": {
                    "server": "AZ03-Simple-Fixture",
                    "login": "10001",
                    "symbol": "NAS100",
                    "magic": "93401",
                },
                "files": {
                    p.name: {"sha256": artifact(p)["sha256"], "size": p.stat().st_size}
                    for p in (profile, state)
                },
            }
        )
    )
    pack = {p.name: artifact(p) for p in (profile, state, manifest)}
    header = '#define AZ03_SIMPLE_PACK_HASH "' + artifact(manifest)["sha256"] + '"\n'
    # Observed build6230 count: 268 existing plus 22 session recovery checks.
    cases = {"simple": {"assertions": 290, "passed": True}}
    assert validate_simple_interop(pack, header, cases) is True
    assert (
        validate_simple_interop(pack, header, {"simple": {"assertions": 289, "passed": True}})
        is False
    )
    assert (
        validate_simple_interop(pack, header, {"simple": {"assertions": 268, "passed": True}})
        is False
    )
    assert (
        validate_simple_interop(pack, header, {"simple": {"assertions": 290, "passed": False}})
        is False
    )
    assert (
        validate_simple_interop(pack, header.replace(artifact(manifest)["sha256"], "0" * 64), cases)
        is False
    )
    state.write_bytes(b"changed")
    assert validate_simple_interop(pack, header, cases) is False


def test_simple_file_transaction_rolls_back_all_replacements_on_failure(tmp_path):
    script = ROOT / "scripts/install_az03_simple.ps1"
    original = tmp_path / "a-existing.bin"
    original.write_bytes(b"newer lifecycle to retain")
    replacement = tmp_path / "replacement.bin"
    replacement.write_bytes(b"validated replacement")
    # Load only the transaction function through the PowerShell AST. No installer,
    # terminal, exporter, account/profile directory or runtime is invoked.
    probe = tmp_path / "probe.ps1"
    probe.write_text("""param($Installer,$Scratch)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Installer,[ref]$tokens,[ref]$errors)
$fn=$ast.Find({param($n)
 $n -is [Management.Automation.Language.FunctionDefinitionAst] -and
 $n.Name -eq 'Invoke-SimpleFileTransaction'
},$true)
if($null -eq $fn) { throw 'Transaction function missing' }
Invoke-Expression $fn.Extent.Text
$targets=@{}
$targets[(Join-Path $Scratch 'a-existing.bin')]=(Join-Path $Scratch 'replacement.bin')
$targets[(Join-Path $Scratch 'b-new.bin')]=(Join-Path $Scratch 'replacement.bin')
$targets[(Join-Path $Scratch 'z-fail.bin')]=(Join-Path $Scratch 'missing.bin')
try {
 Invoke-SimpleFileTransaction $targets (Join-Path $Scratch 'rollback')
 throw 'unexpected success'
}
catch {
 if($_.Exception.Message -eq 'unexpected success') { throw }
 Write-Output 'rollback exercised'
}
""")
    result = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(probe), str(script), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "rollback exercised" in result.stdout
    assert original.read_bytes() == b"newer lifecycle to retain"
    assert not (tmp_path / "b-new.bin").exists()
    assert not (tmp_path / "z-fail.bin").exists()


@pytest.mark.parametrize("prior", ["missing", "complete", "partial"])
def test_simple_staging_matches_exporter_existing_directory_contract(tmp_path, prior):
    legacy = tmp_path / "prior-simple"
    if prior != "missing":
        legacy.mkdir()
        (legacy / "profile.bin").write_bytes(b"profile")
        if prior == "complete":
            (legacy / "state.bin").write_bytes(b"newer state")
    stage = tmp_path / "stage-simple"
    probe = tmp_path / "stage-probe.ps1"
    probe.write_text("""param($Installer,$Prior,$Stage)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Installer,[ref]$tokens,[ref]$errors)
$fn=$ast.Find({param($n)
 $n -is [Management.Automation.Language.FunctionDefinitionAst] -and
 $n.Name -eq 'Stage-SimplePrior'
},$true)
if($null -eq $fn) { throw 'Staging function missing' }
Invoke-Expression $fn.Extent.Text
Stage-SimplePrior $Prior $Stage
""")
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(probe),
            str(ROOT / "scripts/install_az03_simple.ps1"),
            str(legacy),
            str(stage),
        ],
        capture_output=True,
        text=True,
    )
    if prior == "partial":
        assert (
            result.returncode != 0
            and "Existing Simple profile/state pair is incomplete" in result.stderr
        )
        assert not stage.exists()
    elif prior == "complete":
        assert result.returncode == 0, result.stderr
        assert (stage / "profile.bin").read_bytes() == b"profile"
        assert (stage / "state.bin").read_bytes() == b"newer state"
    else:
        assert result.returncode == 0, result.stderr
        assert not stage.exists()  # Exporter creates this directory atomically.


@pytest.mark.parametrize("repeat", [False, True])
def test_installer_stage_calls_real_exporter_and_preserves_newer_lifecycle(tmp_path, repeat):
    import importlib.util
    import sys

    from az03_native import simple_profile as sp

    spec = importlib.util.spec_from_file_location(
        "simple_transfer_fixtures", ROOT / "tests/test_az03_simple_profile.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    home, _ = module.source.__wrapped__(tmp_path)
    prior, staged = home / "simple", tmp_path / "install-stage/simple"
    expected = None
    if repeat:
        sp.export_simple_profile(home, prior, module.BINDING, now_utc=module.NOW)
        state = sp.decode_state((prior / "state.bin").read_bytes(), module.BINDING)
        state["generation"] = 19
        expected = sp.encode_state(state)
        (prior / "state.bin").write_bytes(expected)
    originals = {p.relative_to(home): p.read_bytes() for p in home.rglob("*") if p.is_file()}
    binding = tmp_path / "binding.json"
    binding.write_text(json.dumps(module.BINDING))
    probe = tmp_path / "export-probe.ps1"
    probe.write_text("""param($Installer,$Prior,$Stage,$Legacy,$Private,$Python,$Now)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Installer,[ref]$tokens,[ref]$errors)
foreach($name in @('Stage-SimplePrior','Stage-SimpleExport')) {
 $fn=$ast.Find({param($n)
  $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name
 },$true)
 if($null -eq $fn) { throw 'Export staging function missing' }
 Invoke-Expression $fn.Extent.Text
}
Stage-SimpleExport $Prior $Stage $Legacy $Private $Python ([long]$Now)
""")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(probe),
            str(ROOT / "scripts/install_az03_simple.ps1"),
            str(prior),
            str(staged),
            str(home),
            str(binding),
            sys.executable,
            str(module.NOW),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    state_bytes = (staged / "state.bin").read_bytes()
    assert sp.decode_state(state_bytes, module.BINDING)["profile_id"] == "fixture-profile"
    if repeat:
        assert state_bytes == expected
    assert {
        p.relative_to(home): p.read_bytes() for p in home.rglob("*") if p.is_file()
    } == originals
def test_installer_refuses_bound_archive_outside_actual_common_home(tmp_path):
    from az03_native.migration import binding_directory_hash

    binding = {
        "server": "AZ03-Simple-Fixture",
        "login": "10001",
        "symbol": "NAS100",
        "magic": "93401",
    }
    archive = tmp_path / "archive" / binding_directory_hash(binding)
    archive.mkdir(parents=True)
    (archive / "owner.bin").write_bytes(b"retained archive marker")
    private = tmp_path / "binding.json"
    private.write_text(json.dumps(binding))
    proof = tmp_path / "proof.json"
    proof.write_text("{}")
    terminal = tmp_path / "terminal"
    (terminal / "MQL5").mkdir(parents=True)
    stage = ROOT / ".tmp" / ("refuse-archive-" + tmp_path.name)
    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-File",
            str(ROOT / "scripts/install_az03_simple.ps1"),
            "-TerminalDataPath",
            str(terminal),
            "-SourceHome",
            str(archive),
            "-BindingPath",
            str(private),
            "-ProvenancePath",
            str(proof),
            "-StagePath",
            str(stage),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "SourceHome must match the canonical MT5 Common Files binding home" in result.stderr
    assert not stage.exists()
    assert not (archive / "simple").exists()
    assert list((terminal / "MQL5").iterdir()) == []
    assert (archive / "owner.bin").read_bytes() == b"retained archive marker"


@pytest.mark.parametrize("server", ["AZ03-Simple-Fixture", "AZ03-Fixture-Vi\u1ec7t"])
def test_installer_runtime_home_uses_actual_user_and_existing_binding_hash(tmp_path, server):
    import sys

    from az03_native.migration import binding_directory_hash

    binding = {"server": server, "login": "10001", "symbol": "NAS100", "magic": "93401"}
    private = tmp_path / "binding.json"
    private.write_text(json.dumps(binding), encoding="utf-8")
    expected = (
        Path(os.environ["APPDATA"])
        / "MetaQuotes/Terminal/Common/Files/AZ03-Native"
        / binding_directory_hash(binding)
    )
    probe = tmp_path / "runtime-home-probe.ps1"
    probe.write_text("""param($Installer,$Legacy,$Private,$Python)
$ErrorActionPreference='Stop'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($Installer,[ref]$tokens,[ref]$errors)
$fn=$ast.Find({param($n)
 $n -is [Management.Automation.Language.FunctionDefinitionAst] -and
 $n.Name -eq 'Assert-SimpleRuntimeHome'
},$true)
if($null -eq $fn) { throw 'Runtime home guard missing' }
Invoke-Expression $fn.Extent.Text
Assert-SimpleRuntimeHome $Legacy $Private $Python
""")
    args = [
        "powershell",
        "-NoProfile",
        "-File",
        str(probe),
        str(ROOT / "scripts/install_az03_simple.ps1"),
        str(expected),
        str(private),
        sys.executable,
    ]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    accepted = subprocess.run(args, capture_output=True, text=True, env=env)
    assert accepted.returncode == 0, accepted.stderr
    binding["magic"] = "93402"
    private.write_text(json.dumps(binding), encoding="utf-8")
    refused = subprocess.run(args, capture_output=True, text=True, env=env)
    assert refused.returncode != 0
    assert "SourceHome must match the canonical MT5 Common Files binding home" in refused.stderr
    assert not expected.exists()  # This fixed nonprivate test binding has no runtime deployment.
