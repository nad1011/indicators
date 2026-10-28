"""Execute the actual Windows installer against synthetic build/temp data only."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "scripts/install_az03_native.ps1"


def artifact(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


@pytest.fixture
def installation(tmp_path):
    from test_az03_native_runner import _native_evidence_fixture

    from az03_native.fixtures import validate_native_evidence

    e, workspace, started = _native_evidence_fixture(tmp_path, "controller")
    run = tmp_path / "run"
    header = Path(e["compiled_inputs"]["RunBinding.mqh"]["path"])
    header.write_text("#define AZ03_CONTROLLER_SUITE\n" + header.read_text())
    e["compiled_inputs"]["RunBinding.mqh"] = artifact(header)
    closure = run / "ea-source-closure.txt"
    closure.write_bytes(
        "\n".join(k + "=" + v for k, v in sorted(e["source_hashes"].items())).encode()
    )
    reference = run / "reference-manifest.json"
    reference.write_bytes((ROOT / ".tmp/az03-native-reference-final/manifest.json").read_bytes())
    buildheader = run / "AZ03Build.mqh"
    buildheader.write_text(
        f'#define AZ03_BUILD_HASH "{artifact(closure)["sha256"]}"\n'
        f'#define AZ03_REFERENCE_HASH "{artifact(reference)["sha256"]}"\n'
    )
    e["compiled_inputs"]["ea-build-header"] = artifact(buildheader)
    for name in e["source_hashes"]:
        if name.startswith("mt5/Include/AZ03/"):
            e["compiled_inputs"]["ea-include/" + name.removeprefix("mt5/Include/AZ03/")] = artifact(
                workspace / name
            )
    ealog = run / "ea-compile.log"
    ealog.write_text(
        "Result: 0 errors, 0 warnings\n"
        + "\n".join(
            "information: including " + v["path"]
            for k, v in e["compiled_inputs"].items()
            if k.startswith("ea-")
        )
    )
    binary = run / "AZ03.ex5"
    binary.write_bytes(b"synthetic production EA bytes, never a harness")
    for key, p in dict(
        ea_binary=binary,
        ea_compile_log=ealog,
        ea_build_header=buildheader,
        reference_manifest=reference,
        ea_source_closure=closure,
    ).items():
        e["artifacts"][key] = artifact(p)
    log = Path(e["artifacts"]["compile_log"]["path"])
    log.write_text(
        "Result: 0 errors, 0 warnings\n"
        + "\n".join(
            "information: including " + v["path"]
            for k, v in e["compiled_inputs"].items()
            if k.endswith(".mqh") and not k.startswith("ea-")
        )
    )
    e["artifacts"]["compile_log"] = artifact(log)
    e["execution_artifacts"] = {"native_summary.json": e["artifacts"]["summary"]}
    e["protected_before"] = e["protected_after"] = "isolated fixture only"
    assert validate_native_evidence(
        e, workspace, suite="controller", invocation_nonce=e["nonce"], not_before=started
    )["accepted"]
    manifest = run / "provenance.json"
    manifest.write_text(json.dumps(e))
    terminal = tmp_path / "terminal/terminal64.exe"
    terminal.parent.mkdir()
    terminal.write_bytes(Path(e["artifacts"]["terminal_binary"]["path"]).read_bytes())
    data = tmp_path / "data"
    data.mkdir()
    (data / "origin.txt").write_text(str(terminal.parent))
    binding = tmp_path / "binding.json"
    binding.write_text(
        json.dumps(dict(server="fixture", login="123", symbol="NAS100", magic="9713"))
    )
    return dict(
        terminal=terminal,
        data=data,
        binding=binding,
        manifest=manifest,
        workspace=workspace,
        evidence=e,
    )


def invoke(fixture, apply=False):
    if os.name != "nt":
        pytest.skip("actual Windows installer")
    argv = [
        "powershell",
        "-NoProfile",
        "-File",
        str(SCRIPT),
        "-TerminalPath",
        str(fixture["terminal"]),
        "-DataPath",
        str(fixture["data"]),
        "-BindingConfig",
        str(fixture["binding"]),
        "-BuildManifest",
        str(fixture["manifest"]),
        "-SourceWorkspace",
        str(fixture["workspace"]),
        "-PythonExecutable",
        str(Path(sys.executable).resolve()),
    ]
    if apply:
        argv.append("-Apply")
    return subprocess.run(
        argv,
        capture_output=True,
        text=True,
        timeout=45,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_actual_preview_has_no_writes(installation):
    data = installation["data"]
    before = {str(p): p.read_bytes() for p in data.rglob("*") if p.is_file()}
    result = invoke(installation)
    assert result.returncode == 0, result.stderr
    assert "Preview" in result.stdout
    assert {str(p): p.read_bytes() for p in data.rglob("*") if p.is_file()} == before


def test_actual_apply_copies_production_binary_and_recursive_closure_with_backup(installation):
    data = installation["data"]
    target = data / "MQL5/Experts/AZ03.ex5"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"old EA retained in backup")
    result = invoke(installation, True)
    assert result.returncode == 0, result.stderr
    e = installation["evidence"]
    assert target.read_bytes() == Path(e["artifacts"]["ea_binary"]["path"]).read_bytes()
    assert (data / "MQL5/Experts/AZ03Build.mqh").read_bytes() == Path(
        e["artifacts"]["ea_build_header"]["path"]
    ).read_bytes()
    for k, v in e["compiled_inputs"].items():
        if k.startswith("ea-include/"):
            assert (
                data / "MQL5/Include/AZ03" / k.removeprefix("ea-include/")
            ).read_bytes() == Path(v["path"]).read_bytes()
    assert any(
        p.read_bytes() == b"old EA retained in backup" for p in data.rglob("*.ex5") if p != target
    )
    assert not list(data.rglob("AZ03Harness*"))
    assert json.loads(installation["binding"].read_text()).get("execution_owner") is None


@pytest.mark.parametrize("kind", ["binary", "header", "reference", "nested_include", "terminal"])
def test_modified_build_or_terminal_is_refused_without_target_writes(installation, kind):
    e = installation["evidence"]
    path = {
        "binary": Path(e["artifacts"]["ea_binary"]["path"]),
        "header": Path(e["artifacts"]["ea_build_header"]["path"]),
        "reference": Path(e["artifacts"]["reference_manifest"]["path"]),
        "nested_include": Path(e["compiled_inputs"]["ea-include/Services/Loop.mqh"]["path"]),
        "terminal": installation["terminal"],
    }[kind]
    path.write_bytes(path.read_bytes() + b"tamper")
    result = invoke(installation, True)
    assert result.returncode != 0
    assert "parameter cannot" not in result.stderr.lower()
    assert "Reparse paths" not in result.stderr
    assert not (installation["data"] / "MQL5").exists()
