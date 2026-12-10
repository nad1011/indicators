"""ROUND6 Stage 4: Observe startup fence for apply-observe.

Audit result (see the Stage 4 report): before this stage, apply-observe
had NO fence distinguishing a fresh install from a running-EA
migration -- it checked only the artifact, the broker envelope, the
legacy binding, and the legacy owner. docs/az03-mql5-ea.md Step 6
told the operator to stop before apply-observe on a fresh install,
but code did not enforce it, so a fresh-install operator could fence
the legacy owner and then wait, unfenced, for an undocumented EA
startup step. This file tests the fence that now enforces that stop.

Every attestation here is an explicitly labelled TEST FIXTURE. An
attestation is a fresh operator statement that the bound EA is
already running in Observe, not MT5 liveness proof: an offline
script cannot query MT5 (see migration._validate_observe_startup).
No test here presents fixture evidence as real Observe evidence,
and no test attaches an EA, enables Live/AlgoTrading, or commits a
migration.

These tests deliberately do NOT need the provisioned frozen reference
(.tmp/az03-native-reference-final/): validator tests call the fence
directly, and apply-level tests assert refusal happens before any
fencing/staging, so a dummy artifact is enough to prove the fence
fires first. A valid startup plus a dummy artifact must refuse on
the artifact gate, not on the startup gate, proving the fence passed
without weakening any later gate.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from az03_native import migration as m

BINDING = dict(server="s", login="1", symbol="NAS100", magic="9713")
NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[1]


def startup(**overrides):
    value = dict(
        schema=m.OBSERVE_STARTUP_SCHEMA,
        binding=dict(BINDING),
        mode="Observe",
        observe_running=True,
        startup_kind="fresh_install_self_attach",
        confirmed_utc=NOW.isoformat(),
        procedure_ref=m.OBSERVE_STARTUP_PROCEDURE_REF,
    )
    value.update(overrides)
    return value


def test_valid_attestation_passes_for_both_startup_kinds():
    for kind in ("fresh_install_self_attach", "running_ea_migration"):
        assert m._validate_observe_startup(startup(startup_kind=kind), BINDING, now=NOW) == BINDING


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.update(schema="other"),
        lambda s: s.update(mode="Live"),
        lambda s: s.update(mode="observe"),
        lambda s: s.update(observe_running=1),
        lambda s: s.update(observe_running=False),
        lambda s: s.update(observe_running="yes"),
        lambda s: s.update(startup_kind="fresh_install"),
        lambda s: s.update(startup_kind=""),
        lambda s: s.update(startup_kind="running"),
        lambda s: s.update(procedure_ref="some other procedure"),
        lambda s: s.update(binding=dict(BINDING, login="2")),
        lambda s: s.update(binding=dict(BINDING, server="other")),
        lambda s: s.update(confirmed_utc="2026-10-28T10:00:00"),
        lambda s: s.update(confirmed_utc="not a timestamp"),
        lambda s: s.update(extra="undeclared"),
        lambda s: s.pop("mode"),
        lambda s: s.pop("startup_kind"),
        lambda s: s.pop("confirmed_utc"),
    ],
)
def test_ambiguous_or_mismatched_attestation_refuses(change):
    value = startup()
    change(value)
    with pytest.raises(ValueError, match="observe startup refused"):
        m._validate_observe_startup(value, BINDING, now=NOW)


def test_missing_attestation_refuses_and_names_the_procedure():
    with pytest.raises(ValueError, match="observe startup refused") as caught:
        m._validate_observe_startup(None, BINDING, now=NOW)
    assert "Observe startup self-attach procedure" in str(caught.value)
    assert "docs/az03-mql5-ea.md" in str(caught.value)
    with pytest.raises(ValueError, match="observe startup refused"):
        m._validate_observe_startup("not an object", BINDING, now=NOW)


def test_future_and_stale_confirmations_refuse_and_boundary_passes():
    with pytest.raises(ValueError, match="observe startup refused"):
        m._validate_observe_startup(
            startup(confirmed_utc=(NOW + timedelta(seconds=1)).isoformat()),
            BINDING,
            now=NOW,
        )
    with pytest.raises(ValueError, match="observe startup refused"):
        m._validate_observe_startup(
            startup(confirmed_utc=(NOW - timedelta(hours=1, seconds=1)).isoformat()),
            BINDING,
            now=NOW,
        )
    # Exactly one hour old is still fresh (the bound is >, not >=).
    assert (
        m._validate_observe_startup(
            startup(confirmed_utc=(NOW - timedelta(hours=1)).isoformat()),
            BINDING,
            now=NOW,
        )
        == BINDING
    )


def test_apply_refuses_before_fencing_without_attestation(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    artifact = dict(binding=dict(BINDING))
    # If the fence were after the guard, this guard would be entered.
    monkeypatch.setattr(
        m,
        "native_cutover_guard",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("guard entered")),
    )
    with pytest.raises(ValueError, match="observe startup refused"):
        m.apply_observe(home, artifact, {}, now=NOW)
    assert not (home / "migration-handoff.json").exists()
    assert not (home / "config.json").exists()
    with pytest.raises(ValueError, match="observe startup refused"):
        m.apply_observe(
            home, artifact, {}, now=NOW, observe_startup=startup(startup_kind="ambiguous")
        )
    assert not (home / "migration-handoff.json").exists()


def test_apply_with_valid_startup_refuses_on_the_later_artifact_gate(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    with pytest.raises(ValueError) as caught:
        m.apply_observe(
            home,
            dict(binding=dict(BINDING)),
            {},
            now=NOW,
            observe_startup=startup(),
        )
    # The startup gate passed (its message is absent); the artifact /
    # broker gate is what refused, and nothing was fenced.
    assert "observe startup refused" not in str(caught.value)
    assert not (home / "migration-handoff.json").exists()


def fresh_startup(**overrides):
    """Attestation confirmed at the real current time, for CLI runs
    where apply_observe uses system UTC (the fixed NOW fixture is
    more than an hour old by the time a CLI subprocess runs)."""
    value = startup(confirmed_utc=datetime.now(UTC).isoformat())
    value.update(overrides)
    return value


def _cli(tmp_path, *args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "migrate_az03_native.py"), *args],
        capture_output=True,
        text=True,
        timeout=20,
        env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
    )


def test_cli_apply_observe_refuses_without_startup_file(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    artifact = tmp_path / "artifact.json"
    artifact.write_text(json.dumps(dict(binding=dict(BINDING))))
    broker = tmp_path / "broker.json"
    broker.write_text(json.dumps({}))
    result = _cli(
        tmp_path,
        "apply-observe",
        "--home",
        str(home),
        "--artifact",
        str(artifact),
        "--broker",
        str(broker),
    )
    assert result.returncode != 0
    assert "observe startup refused" in result.stdout
    assert "Observe startup self-attach procedure" in result.stdout
    assert not (home / "migration-handoff.json").exists()


def test_cli_apply_observe_refuses_malformed_startup_and_passes_gate_on_valid(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    artifact = tmp_path / "artifact.json"
    artifact.write_text(json.dumps(dict(binding=dict(BINDING))))
    broker = tmp_path / "broker.json"
    broker.write_text(json.dumps({}))
    bad = tmp_path / "bad-startup.json"
    bad.write_text(json.dumps(fresh_startup(mode="Live")))
    result = _cli(
        tmp_path,
        "apply-observe",
        "--home",
        str(home),
        "--artifact",
        str(artifact),
        "--broker",
        str(broker),
        "--observe-startup",
        str(bad),
    )
    assert result.returncode != 0
    assert "observe startup refused" in result.stdout
    assert not (home / "migration-handoff.json").exists()
    good = tmp_path / "good-startup.json"
    good.write_text(json.dumps(fresh_startup()))
    result = _cli(
        tmp_path,
        "apply-observe",
        "--home",
        str(home),
        "--artifact",
        str(artifact),
        "--broker",
        str(broker),
        "--observe-startup",
        str(good),
    )
    assert result.returncode != 0
    # The startup gate passed (its refusal is absent); the later
    # refusal is the dummy artifact gate, and nothing was fenced.
    assert "observe startup refused" not in result.stdout
    assert not (home / "migration-handoff.json").exists()


# ROUND8 fix stage: Stage 2 (f) CLI wiring. The apply-observe CLI
# loads --observe-startup through migration.parse_observe_startup(),
# so a non-dict startup FILE refuses with the procedure-named
# message, not the generic "migration object required" loader
# message. Artifact/broker loads stay on _document. A valid
# attestation still passes the startup gate (with the dummy
# artifact used here the later artifact gate is what refuses,
# and nothing is fenced -- full staging needs the provisioned
# frozen reference, which is absent on Linux, so gate-pass is
# the observable staging progression here, not a staged handoff).
@pytest.mark.parametrize(
    "value, type_name",
    [
        ([1, 2], "list"),
        ("not an object", "str"),
        (42, "int"),
    ],
)
def test_cli_apply_observe_refuses_non_dict_startup_file_with_procedure_message(
    tmp_path, value, type_name
):
    home = tmp_path / "home"
    home.mkdir()
    artifact = tmp_path / "artifact.json"
    artifact.write_text(json.dumps(dict(binding=dict(BINDING))))
    broker = tmp_path / "broker.json"
    broker.write_text(json.dumps({}))
    startup_file = tmp_path / "startup.json"
    startup_file.write_text(json.dumps(value))
    result = _cli(
        tmp_path,
        "apply-observe",
        "--home",
        str(home),
        "--artifact",
        str(artifact),
        "--broker",
        str(broker),
        "--observe-startup",
        str(startup_file),
    )
    assert result.returncode == 1
    assert "refused: observe startup refused" in result.stdout
    assert "Observe startup self-attach procedure" in result.stdout
    assert "docs/az03-mql5-ea.md" in result.stdout
    assert "startup attestation must be a JSON object" in result.stdout
    assert f"got {type_name}" in result.stdout
    assert "migration object required" not in result.stdout
    # Refusal happens before any fencing: the home stays unfenced.
    assert not (home / "migration-handoff.json").exists()
    assert not (home / "migration-transaction.json").exists()
    assert list(home.iterdir()) == []


def test_cli_apply_observe_valid_startup_still_passes_startup_gate(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    artifact = tmp_path / "artifact.json"
    artifact.write_text(json.dumps(dict(binding=dict(BINDING))))
    broker = tmp_path / "broker.json"
    broker.write_text(json.dumps({}))
    good = tmp_path / "good-startup.json"
    good.write_text(json.dumps(fresh_startup()))
    result = _cli(
        tmp_path,
        "apply-observe",
        "--home",
        str(home),
        "--artifact",
        str(artifact),
        "--broker",
        str(broker),
        "--observe-startup",
        str(good),
    )
    assert result.returncode == 1
    # The startup gate passed; only the later dummy-artifact gate
    # refused, and nothing was fenced.
    assert "observe startup refused" not in result.stdout
    assert "migration object required" not in result.stdout
    assert not (home / "migration-handoff.json").exists()


def test_cli_nonfinite_startup_refuses_with_procedure_before_any_fence(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    artifact = tmp_path / "artifact.json"
    artifact.write_text(json.dumps(dict(binding=dict(BINDING))))
    broker = tmp_path / "broker.json"
    broker.write_text("{}")
    document = fresh_startup()
    document["binding"]["operator_note"] = float("nan")
    attestation = tmp_path / "startup.json"
    attestation.write_text(json.dumps(document))
    result = _cli(tmp_path, "apply-observe", "--home", str(home),
                  "--artifact", str(artifact), "--broker", str(broker),
                  "--observe-startup", str(attestation))
    assert result.returncode == 1
    assert "nonfinite JSON" in result.stdout
    assert "Observe startup self-attach procedure" in result.stdout
    assert not result.stderr
    assert list(home.iterdir()) == []
