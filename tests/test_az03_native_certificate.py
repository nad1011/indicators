"""Read-only release evidence regression tests; fixture bytes are not native proof."""

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from az03_native.certificate import certify

ROOT = Path(__file__).parents[1]
CLI = ROOT / "scripts/verify_az03_native_release.py"


def artifact(path):
    return {
        "path": str(path.resolve()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size": path.stat().st_size,
    }


@pytest.fixture
def release(tmp_path):
    from test_az03_native_runner import _native_evidence_fixture

    from az03_native.fixtures import native_sources

    evidence, workspace, started = _native_evidence_fixture(tmp_path, "smoke")
    files = {
        name: hashlib.sha256((workspace / name).read_bytes()).hexdigest()
        for name in native_sources(workspace)
    }
    closure = "\n".join(name + "=" + files[name] for name in sorted(files))
    manifest = {
        "schema": "az03-release-v1",
        "workspace": str(workspace),
        "files": files,
        "build_hash": hashlib.sha256(closure.encode()).hexdigest(),
        "not_before_utc": started.isoformat(),
        "binding": {
            "login": "123",
            "server": "fixture-demo",
            "symbol": "NAS100",
            "currency": "USD",
        },
    }
    path = tmp_path / "run/provenance.json"
    path.write_text(json.dumps(evidence), encoding="utf-8")
    result = {
        "kind": "native",
        "suite": "smoke",
        "nonce": evidence["nonce"],
        "provenance": artifact(path),
    }
    return manifest, [result], {}, evidence, path


def test_original_truthy_report_exploit_cannot_certify():
    result = certify(
        {},
        {"native_report": True},
        {
            "complete_server_trading_days": 2,
            "rollover_observed": True,
            "accepted_setup_observed": True,
        },
    )
    assert result["live_activation_allowed"] is False
    assert result["status"] == "failed"


@pytest.mark.parametrize("bad", [False, 1, "yes", None, {"native_report": True}])
def test_non_list_results_fail_instead_of_crashing(bad):
    result = certify({}, bad, {})
    assert result["status"] == "failed"
    assert "results must be an array" in result["blockers"]


@pytest.mark.parametrize("bad", [False, 1, "yes", [], None])
def test_non_object_manifest_fails_instead_of_crashing(bad):
    assert certify(bad, [], {})["status"] == "failed"


def test_absent_evidence_is_pending_and_lists_spec_sections():
    result = certify({}, [], {})
    assert result["status"] == "pending"
    assert set(result["spec_coverage"]) == {str(n) for n in range(1, 13)}
    assert result["coverage"]["native:execution"]["status"] == "pending"
    assert result["coverage"]["native:migration"]["status"] == "pending"
    assert result["coverage"]["observation"]["status"] == "pending"


def test_real_file_fixture_native_provenance_is_revalidated_but_not_release(release):
    manifest, results, observation, _, _ = release
    result = certify(manifest, results, observation)
    assert result["coverage"]["native:smoke"]["status"] == "passed"
    assert result["coverage"]["sources"]["status"] == "passed"
    assert result["status"] == "pending"
    assert result["live_activation_allowed"] is False
    assert result["artifact_bindings"]["native_runs"]["smoke"]["nonce"] == results[0]["nonce"]


@pytest.mark.parametrize("change", ["source", "hash", "nonce", "summary", "time", "count"])
def test_retained_native_corruption_or_binding_contradiction_fails(release, change):
    manifest, results, observation, evidence, provenance = release
    if change == "source":
        (Path(manifest["workspace"]) / "mt5/Tests/AZ03/Assert.mqh").write_text("corrupt")
    elif change == "hash":
        results[0]["provenance"]["sha256"] = "0" * 64
    elif change == "nonce":
        results[0]["nonce"] = "b" * 32
    elif change == "time":
        manifest["not_before_utc"] = "2099-01-01T00:00:00+00:00"
    else:
        path = Path(evidence["artifacts"]["summary"]["path"])
        summary = json.loads(path.read_text())
        summary["case_count" if change == "count" else "failed"] = 0 if change == "count" else 1
        path.write_text(json.dumps(summary))
        evidence["artifacts"]["summary"] = artifact(path)
        provenance.write_text(json.dumps(evidence))
        results[0]["provenance"] = artifact(provenance)
    result = certify(manifest, results, observation)
    assert result["status"] == "failed"
    assert result["live_activation_allowed"] is False


@pytest.mark.parametrize("change", ["missing", "extra", "build", "bool_count"])
def test_source_inventory_and_registry_cannot_silently_downgrade(release, change):
    manifest, results, observation, _, _ = release
    if change == "missing":
        manifest["files"].pop("mt5/Tests/AZ03/Assert.mqh")
    elif change == "extra":
        manifest["files"]["outside.mqh"] = "0" * 64
    elif change == "build":
        manifest["build_hash"] = "0" * 64
    else:
        path = Path(manifest["workspace"]) / "mt5/Tests/AZ03/suites.json"
        registry = json.loads(path.read_text())
        registry["execution"]["case_count"] = True
        path.write_text(json.dumps(registry))
        manifest["files"]["mt5/Tests/AZ03/suites.json"] = artifact(path)["sha256"]
        closure = "\n".join(k + "=" + v for k, v in sorted(manifest["files"].items()))
        manifest["build_hash"] = hashlib.sha256(closure.encode()).hexdigest()
    assert certify(manifest, results, observation)["status"] == "failed"


@pytest.mark.parametrize(
    "key,value", [("binary", True), ("binary", {}), ("reference_manifest", {"path": "missing"})]
)
def test_malformed_artifact_is_failed_not_missing(release, key, value):
    manifest, results, observation, _, _ = release
    manifest[key] = value
    assert certify(manifest, results, observation)["status"] == "failed"


def test_binary_file_cannot_be_substituted_for_controller_bound_ea(release, tmp_path):
    manifest, results, observation, _, _ = release
    binary = tmp_path / "arbitrary.ex5"
    binary.write_bytes(b"arbitrary bytes, not a compiled EA")
    manifest["binary"] = artifact(binary)
    manifest["binary_hash"] = artifact(binary)["sha256"]
    result = certify(manifest, results, observation)
    assert result["coverage"]["binary"]["status"] == "pending"
    assert result["live_activation_allowed"] is False


def test_duplicate_suite_or_nonce_is_failed(release):
    manifest, results, observation, _, _ = release
    assert certify(manifest, results * 2, observation)["status"] == "failed"


@pytest.mark.parametrize(
    "observation",
    [
        True,
        [],
        {
            "complete_server_trading_days": 2,
            "rollover_observed": True,
            "accepted_setup_observed": True,
        },
        {"synthetic_rollover_only": True},
        {"restart_gaps": ["gap"]},
    ],
)
def test_summary_flags_never_satisfy_observation(release, observation):
    manifest, results, _, _, _ = release
    certificate = certify(manifest, results, observation)
    assert certificate["status"] == "failed"
    assert certificate["coverage"]["observation"]["status"] == "failed"


def test_inputs_and_retained_files_are_unchanged(release):
    manifest, results, observation, _, provenance = release
    before = copy.deepcopy((manifest, results, observation))
    retained = {p: p.read_bytes() for p in provenance.parent.rglob("*") if p.is_file()}
    certify(manifest, results, observation)
    assert (manifest, results, observation) == before
    assert all(p.read_bytes() == data for p, data in retained.items())


@pytest.mark.parametrize(
    "payload,diagnostic",
    [
        ("{", "manifest: invalid JSON"),
        ('{"a":1,"a":2}', "manifest: duplicate JSON key: a"),
        ('{"a":NaN}', "manifest: nonfinite JSON value: NaN"),
        ("[]", "manifest must be an object"),
    ],
)
def test_cli_malformed_json_has_concise_exact_diagnostic(tmp_path, payload, diagnostic):
    path = tmp_path / "bad.json"
    path.write_text(payload)
    completed = subprocess.run(
        [
            sys.executable,
            str(CLI),
            "--manifest",
            str(path),
            "--results",
            str(path),
            "--observation",
            str(path),
        ],
        text=True,
        capture_output=True,
    )
    assert completed.returncode == 1
    assert completed.stderr.strip() == diagnostic
    assert "Traceback" not in completed.stderr


@pytest.mark.parametrize(
    "bad", [{}, True, {"kind": "native"}, {"kind": "browser", "passed": True}, {"kind": "unknown"}]
)
def test_malformed_result_records_fail_closed(release, bad):
    manifest, results, observation, _, _ = release
    assert certify(manifest, [*results, bad], observation)["status"] == "failed"


def browser_result(tmp_path, workspace, suffix="", *, skipped=False):
    report = tmp_path / "browser.xml"
    rows = "".join(
        '<testcase classname="tests.test_az03_native_monitor_browser" '
        f'name="test_real_browser_readonly_monitor_csp_positions_filters_and_blockers[{w}]">'
        + ("<skipped/>" if skipped else "")
        + "</testcase>"
        for w in (1280, 390)
    )
    report.write_text(
        f'<testsuites><testsuite tests="2" failures="0" errors="0" '
        f'skipped="{2 if skipped else 0}">{rows}{suffix}</testsuite></testsuites>'
    )
    names = [
        "src/az03_native/monitor_web.py",
        "src/az03_native/ui/monitor.html",
        "src/az03_native/monitor_service.py",
        "src/az03_native/telemetry.py",
        "tests/test_az03_native_monitor_browser.py",
    ]
    sources = {}
    for name in names:
        path = workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
        sources[name] = artifact(path)["sha256"]
    return {"kind": "browser_junit", "report": artifact(report), "source_hashes": sources}


def test_junit_browser_requires_actual_expected_cases_with_no_skips(release, tmp_path):
    manifest, results, observation, _, _ = release
    browser = browser_result(tmp_path, Path(manifest["workspace"]))
    result = certify(manifest, [*results, browser], observation)
    assert result["coverage"]["browser"]["status"] == "passed"
    assert result["coverage"]["monitor_native_integration"]["status"] == "pending"
    assert result["live_activation_allowed"] is False


@pytest.mark.parametrize("violation", ["skip", "count", "failure", "missing", "source", "xml"])
def test_browser_report_corruption_or_skips_fail(release, tmp_path, violation):
    manifest, results, observation, _, _ = release
    browser = browser_result(tmp_path, Path(manifest["workspace"]), skipped=violation == "skip")
    path = Path(browser["report"]["path"])
    if violation == "count":
        path.write_text(path.read_text().replace('tests="2"', 'tests="999"'))
    elif violation == "failure":
        path.write_text(path.read_text().replace("</testcase>", "<failure/></testcase>", 1))
    elif violation == "missing":
        path.write_text(path.read_text().replace("[390]", "[999]"))
    elif violation == "source":
        browser["source_hashes"]["src/az03_native/monitor_web.py"] = "0" * 64
    elif violation == "xml":
        path.write_text('<!DOCTYPE a [<!ENTITY x "oops">]><testsuites/>')
    browser["report"] = artifact(path)
    result = certify(manifest, [*results, browser], observation)
    assert result["coverage"]["browser"]["status"] == "failed"
    assert result["live_activation_allowed"] is False


def test_supplied_replay_boolean_is_not_evidence(release):
    manifest, results, observation, _, _ = release
    result = certify(manifest, [*results, {"kind": "parity", "passed": True}], observation)
    assert result["status"] == "failed"


@pytest.mark.parametrize(
    "field,value",
    [("compile_errors", False), ("compile_warnings", True), ("protected_before", "0" * 64)],
)
def test_typed_counts_and_protected_guard_cannot_be_overridden(release, field, value):
    manifest, results, observation, evidence, provenance = release
    evidence[field] = value
    provenance.write_text(json.dumps(evidence))
    results[0]["provenance"] = artifact(provenance)
    certificate = certify(manifest, results, observation)
    assert certificate["coverage"]["native:smoke"]["status"] == "failed"


def test_later_valid_record_does_not_erase_earlier_failed_gate(release):
    manifest, results, observation, _, _ = release
    broken = {"kind": "native", "suite": "smoke"}
    certificate = certify(manifest, [broken, *results], observation)
    assert certificate["status"] == "failed"


def test_corrupt_replay_manifest_is_failed_even_without_native_replay(release, tmp_path):
    manifest, results, observation, _, _ = release
    path = tmp_path / "parity.json"
    path.write_text("not JSON")
    certificate = certify(
        manifest, [*results, {"kind": "parity", "manifest": artifact(path)}], observation
    )
    assert certificate["coverage"]["parity"]["status"] == "failed"


def test_utf16_junit_dtd_is_rejected(release, tmp_path):
    manifest, results, observation, _, _ = release
    browser = browser_result(tmp_path, Path(manifest["workspace"]))
    path = Path(browser["report"]["path"])
    path.write_bytes(("<!DOCTYPE testsuites>" + path.read_text()).encode("utf-16"))
    browser["report"] = artifact(path)
    assert certify(manifest, [*results, browser], observation)["status"] == "failed"


def test_cli_nonfinite_exponent_is_rejected(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"a":1e999}')
    completed = subprocess.run(
        [
            sys.executable,
            str(CLI),
            "--manifest",
            str(path),
            "--results",
            str(path),
            "--observation",
            str(path),
        ],
        text=True,
        capture_output=True,
    )
    assert completed.returncode == 1
    assert completed.stderr.strip() == "manifest: nonfinite JSON value: 1e999"


@pytest.mark.parametrize(
    "payload",
    [
        {"version": "az03-replay-v1", "files": {}},
        {"version": "az03-replay-v1", "files": {}, "closes": True},
    ],
)
def test_incomplete_typed_comparison_manifest_is_failed(release, tmp_path, payload):
    manifest, results, observation, _, _ = release
    path = tmp_path / "parity.json"
    path.write_text(json.dumps(payload))
    result = certify(
        manifest, [*results, {"kind": "parity", "manifest": artifact(path)}], observation
    )
    assert result["coverage"]["parity"]["status"] == "failed"


def test_synthetic_trace_comparison_is_readonly_and_rejects_changed_decision(tmp_path):
    from test_az03_native_compare import journals, write_trace

    from az03_native.certificate import _trace_pair

    root, rows, config = journals.__wrapped__(tmp_path)
    config.update(native_nonce="a" * 32, input_manifest_sha256="b" * 64)
    native = copy.deepcopy(rows)
    native[0].update(
        nonce=config["native_nonce"], input_manifest_sha256=config["input_manifest_sha256"]
    )
    reference_path, native_path = root / "reference.jsonl", root / "native.jsonl"
    write_trace(reference_path, rows)
    write_trace(native_path, native)
    before = {p: p.read_bytes() for p in root.iterdir()}
    _trace_pair(reference_path, native_path, config)
    assert before == {p: p.read_bytes() for p in root.iterdir()}
    native[1]["stages"]["setups"][0]["stop"] = 999
    write_trace(native_path, native)
    with pytest.raises(ValueError, match="synthetic replay mismatch"):
        _trace_pair(reference_path, native_path, config)
