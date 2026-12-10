"""Real offline migration behavior with synthetic, credential-free sources."""

import base64
import copy
import hashlib
import json
import os
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from az03_native import migration as m

BINDING = dict(server="s", login="1", symbol="NAS100", magic="9713")
NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
REFERENCE = Path(__file__).parents[1] / ".tmp/az03-native-reference-final/manifest.json"


@pytest.fixture
def book(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "config.json").write_text(
        json.dumps({**BINDING, "mode": "live", "live_authorized": True})
    )
    state = dict(
        version=1,
        # Copy: tests mutate envelopes/state, and a shared binding reference
        # would leak an "undeclared" field into every later fixture.
        binding=dict(BINDING),
        halt=None,
        intent=None,
        amendment=None,
        position=None,
        consumed=[
            dict(
                id="region-original",
                setup_id="setup-original",
                evidence="evidence-original",
                structure=None,
                low=10.25,
                high=12.75,
                entered={"__datetime__": "2026-10-27T10:00:00+00:00"},
                extension={"exact": "é"},
            )
        ],
        attempts=["attempt-original"],
        last_close={"__datetime__": "2026-10-27T10:05:00+00:00"},
        offset=10800,
        bootstrap={"preserve": True},
    )
    (home / "state.json").write_bytes((json.dumps(state, indent=3) + "\r\n").encode())
    clock = dict(
        id="explicit-test-map",
        segments=[dict(utc_start=1793001600, utc_end=1793232000, offset=10800)],
    )
    return home, state, clock


def envelope():
    return dict(
        schema=m.BROKER_SCHEMA,
        # Copy, not the shared BINDING reference: the unknown-field test
        # mutates broker["binding"], and that mutation must stay in the
        # test envelope instead of polluting later fixtures. The assertion
        # itself is unchanged: the mutated copy must still be refused.
        binding=dict(BINDING),
        positions=[],
        orders=[],
        amendments=[],
        halt=None,
        connected=True,
        history_complete=True,
        observed_utc=NOW.isoformat(),
        server_day="2026-10-28",
        clock=dict(
            verified=True,
            utc=NOW.isoformat(),
            server_epoch=int(NOW.timestamp()) + 10800,
            offset=10800,
            source="isolated-fixture",
        ),
        daily=dict(
            binding={**BINDING, "program": "high_stakes"},
            server_day="2026-10-28",
            captured_utc=NOW.isoformat(),
            expires_utc=(NOW + timedelta(hours=2)).isoformat(),
            ledger_sha256="a" * 64,
            history_complete=True,
        ),
    )


_REAL_GUARD = m.native_cutover_guard


@contextmanager
def _staging_guard(home, binding, **kw):
    """Real guard, explicit staged root (Linux has no CommonFiles)."""
    root = Path(home).parent / "AZ03-Native" / m.binding_directory_hash(binding)
    with _REAL_GUARD(home, binding, staged_root=root, **kw) as staged:
        yield staged


def build(book, tmp_path):
    home, _, clock = book
    return m.build_migration(home, REFERENCE, tmp_path / "artifact.json", clock_map=clock)


def startup(*, kind="fresh_install_self_attach", confirmed=NOW, **overrides):
    """TEST FIXTURE Observe startup attestation for the strict binding.

    The attestation is a fresh operator statement that the bound EA
    is already running in Observe, not MT5 liveness proof (see
    migration._validate_observe_startup). Callers override fields
    to exercise fence refusals.
    """
    value = dict(
        schema=m.OBSERVE_STARTUP_SCHEMA,
        binding=dict(BINDING),
        mode="Observe",
        observe_running=True,
        startup_kind=kind,
        confirmed_utc=confirmed.isoformat(),
        procedure_ref=m.OBSERVE_STARTUP_PROCEDURE_REF,
    )
    value.update(overrides)
    return value


def test_exact_archive_and_nonempty_projection(book, tmp_path):
    home, state, _ = book
    before = {p.name: p.read_bytes() for p in home.iterdir()}
    a = build(book, tmp_path)
    assert not (tmp_path / "artifact.json").exists()
    assert {p.name: p.read_bytes() for p in home.iterdir()} == before
    for name, raw in before.items():
        assert base64.b64decode(a["sources"][name]["bytes_b64"]) == raw
        assert a["sources"][name]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert a["legacy_state"] == state
    assert a["projection"]["consumed"][0] == dict(
        region_id="region-original",
        setup_id="setup-original",
        evidence_id="evidence-original",
        structure_id="",
        structure_was_null=True,
        low=10.25,
        high=12.75,
        entered_utc=1793095200,
        entered_utc_text="2026-10-27T10:00:00+00:00",
    )
    assert a["projection"]["attempts"] == [
        dict(id="attempt-original", setup_id="attempt-original", utc="", status="legacy_recorded")
    ]
    assert a["projection"]["last_close"]["server_epoch"] == 1793106300
    assert a["projection"]["mode"] == "Observe"
    assert m.verify_migration(a, envelope(), now=NOW) == (True, [])


@pytest.mark.parametrize(
    "change",
    [
        lambda s: s.update(attempts=["duplicate", "duplicate"]),
        lambda s: s["consumed"][0].update(entered={"__datetime__": "2026-10-27T10:00:00.5+00:00"}),
        lambda s: s["consumed"][0].update(entered={"__datetime__": "2026-10-27T10:00:00"}),
        lambda s: s["consumed"][0].update(low=float("nan")),
        lambda s: s.update(binding={**BINDING, "magic": "1"}),
        lambda s: s.pop("attempts"),
    ],
)
def test_unsupported_projection_refuses_without_rewriting(book, tmp_path, change):
    home, state, _ = book
    change(state)
    raw = json.dumps(state).encode()
    (home / "state.json").write_bytes(raw)
    with pytest.raises(ValueError):
        build(book, tmp_path)
    assert (home / "state.json").read_bytes() == raw


def test_missing_source_reference_and_ambiguous_clock_refuse(book, tmp_path):
    home, _, clock = book
    with pytest.raises(ValueError):
        m.build_migration(home, "frozen-reference", tmp_path / "a", clock_map=clock)
    clock["segments"].append(clock["segments"][0].copy())
    with pytest.raises(ValueError, match="unique"):
        build(book, tmp_path)
    (home / "state.json").unlink()
    with pytest.raises(ValueError):
        build(book, tmp_path)


@pytest.mark.parametrize(
    "field",
    [
        "positions",
        "orders",
        "amendments",
        "halt",
        "daily",
        "clock",
        "observed_utc",
        "history_complete",
        "connected",
        "server_day",
    ],
)
def test_incomplete_envelope_is_unknown_not_flat(book, tmp_path, field):
    a, b = build(book, tmp_path), envelope()
    b.pop(field)
    assert not m.verify_migration(a, b, now=NOW)[0]


@pytest.mark.parametrize(
    "change",
    [
        lambda b: b.update(positions=None),
        lambda b: b.update(orders=""),
        lambda b: b.update(connected=False),
        lambda b: b.update(halt="unknown"),
        lambda b: b.update(observed_utc=(NOW - timedelta(minutes=2)).isoformat()),
        lambda b: b.update(observed_utc=(NOW + timedelta(seconds=2)).isoformat()),
        lambda b: b["daily"].update(server_day="2026-10-27"),
        lambda b: b["daily"].update(expires_utc=NOW.isoformat()),
        lambda b: b["clock"].update(verified=False),
        lambda b: b["clock"].update(offset=7200),
        lambda b: b.update(binding={**BINDING, "login": "2"}),
    ],
)
def test_stale_malformed_and_dayroll_refuse(book, tmp_path, change):
    a, b = build(book, tmp_path), envelope()
    change(b)
    assert not m.verify_migration(a, b, now=NOW)[0]


def test_old_artifact_and_rehashed_projection_tampering_refuse(book, tmp_path):
    a = build(book, tmp_path)
    for field in ("sources", "projection_version", "projection_bytes_b64"):
        altered = copy.deepcopy(a)
        altered.pop(field)
        altered["hash"] = m._hash({k: v for k, v in altered.items() if k != "hash"})
        assert not m.verify_migration(altered, envelope(), now=NOW)[0]
    altered = copy.deepcopy(a)
    altered["projection"]["attempts"][0]["setup_id"] = "rewritten"
    altered["hash"] = m._hash({k: v for k, v in altered.items() if k != "hash"})
    assert not m.verify_migration(altered, envelope(), now=NOW)[0]


def test_guard_refuses_wrong_staged_root(book, tmp_path):
    home, _, _ = book
    with pytest.raises(ValueError, match="bound AZ03-Native"):
        with m.native_cutover_guard(home, BINDING, staged_root=tmp_path / "elsewhere"):
            pass


@pytest.mark.skipif(os.name == "nt", reason="Windows derives a real CommonFiles root")
def test_apply_refuses_without_explicit_staged_root_on_other_platforms(book, tmp_path):
    home, _, _ = book
    with pytest.raises(ValueError, match="CommonFiles"):
        m.apply_observe(home, build(book, tmp_path), envelope(), now=NOW, observe_startup=startup())
    assert not (home / "migration-handoff.json").exists()


def test_apply_rechecks_sources_and_stopped_runner(book, tmp_path, monkeypatch):
    from az03_mt5.state import ProcessLock

    home, _, _ = book
    a = build(book, tmp_path)
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    with ProcessLock(home / "bot.lock"), pytest.raises(RuntimeError):
        m.apply_observe(home, a, envelope(), now=NOW, observe_startup=startup())
    with (home / "state.json").open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(ValueError, match="source changed"):
        m.apply_observe(home, a, envelope(), now=NOW, observe_startup=startup())
    assert json.loads((home / "config.json").read_text()).get("execution_owner") is None


def test_crash_after_fence_resumes_with_durable_backup(book, tmp_path, monkeypatch):
    home, _, _ = book
    a = build(book, tmp_path)
    original = (home / "config.json").read_bytes()
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    write = m._atomic_bytes

    def crash(path, raw):
        if Path(path).name == "migration-handoff.json" and b'"staged"' in raw:
            raise OSError("isolated crash")
        write(path, raw)

    monkeypatch.setattr(m, "_atomic_bytes", crash)
    with pytest.raises(OSError, match="isolated crash"):
        m.apply_observe(home, a, envelope(), now=NOW, observe_startup=startup())
    assert json.loads((home / "config.json").read_text())["execution_owner"] == "handoff_pending"
    monkeypatch.setattr(m, "_atomic_bytes", write)
    # The interrupted first call already fenced the home. Re-check the
    # running Observe EA and use the resume kind, never a fresh-install claim.
    handoff = m.apply_observe(
        home, a, envelope(), now=NOW,
        observe_startup=startup(kind="running_ea_migration"),
    )
    assert handoff["state"] == "staged"
    assert Path(handoff["artifact_path"]).is_file()
    assert Path(handoff["projection_path"]).read_bytes() == base64.b64decode(
        a["projection_bytes_b64"]
    )
    assert (home / "migration-backups" / a["hash"] / "config.json").read_bytes() == original
    assert m.apply_observe(
        home, a, envelope(), now=NOW,
        observe_startup=startup(kind="running_ea_migration"),
    ) == handoff
    assert json.loads((home / "config.json").read_text())["live_authorized"] is False


def test_original_halt_remains_archived_and_blocks(book, tmp_path):
    home, state, _ = book
    state["halt"] = "original unknown execution"
    (home / "state.json").write_text(json.dumps(state))
    a = build(book, tmp_path)
    assert a["legacy_state"]["halt"] == "original unknown execution"
    assert not m.verify_migration(a, envelope(), now=NOW)[0]


@pytest.mark.parametrize("boundary", ["writeahead", "fenced", "staged"])
def test_every_owner_record_interruption_resumes_fenced(book, tmp_path, monkeypatch, boundary):
    from az03_mt5.ownership import require_python

    home, _, _ = book
    a = build(book, tmp_path)
    monkeypatch.setattr(m, "native_cutover_guard", _staging_guard)
    write = m._atomic_bytes
    hit = []

    def crash(path, raw):
        write(path, raw)
        match = (
            (
                boundary == "writeahead"
                and Path(path).name == "migration-handoff.json"
                and b'"fenced"' in raw
            )
            or (boundary == "fenced" and Path(path) == home / "config.json")
            or (
                boundary == "staged"
                and Path(path).name == "migration-handoff.json"
                and b'"staged"' in raw
            )
        )
        if match and not hit:
            hit.append(True)
            raise OSError("isolated durable-write crash")

    monkeypatch.setattr(m, "_atomic_bytes", crash)
    with pytest.raises(OSError):
        m.apply_observe(home, a, envelope(), now=NOW, observe_startup=startup())
    with pytest.raises(ValueError):
        require_python(home)
    monkeypatch.setattr(m, "_atomic_bytes", write)
    assert (
        m.apply_observe(
            home, a, envelope(), now=NOW,
            observe_startup=startup(kind="running_ea_migration"),
        )["state"]
        == "staged"
    )


def test_duplicate_json_and_zero_region_bounds_refuse(book, tmp_path):
    home, state, _ = book
    (home / "state.json").write_bytes(b'{"version":1,"version":1}')
    with pytest.raises(ValueError, match="JSON"):
        build(book, tmp_path)
    state["consumed"][0]["low"] = 0
    (home / "state.json").write_text(json.dumps(state))
    with pytest.raises(ValueError, match="bounds"):
        build(book, tmp_path)


@pytest.mark.parametrize("where", ["root", "clock", "daily", "binding"])
def test_unknown_broker_envelope_fields_are_not_silently_accepted(book, tmp_path, where):
    a, broker = build(book, tmp_path), envelope()
    (broker if where == "root" else broker[where])["undeclared"] = True
    assert not m.verify_migration(a, broker, now=NOW)[0]


def test_manual_consent_is_archived_without_importing_permission(book, tmp_path):
    home, _, _ = book
    manual = dict(version=1, binding={k:BINDING[k] for k in ("server", "login", "magic")},
        records={"50:500":dict(status="watching", amendment=None, initial_sl=90)},
        commands=[dict(action="adopt", confirmed=True)], events=[dict(kind="old_consent")])
    (home / "manual-be.json").write_text(json.dumps(manual))
    a = build(book, tmp_path)
    assert json.loads(base64.b64decode(a["sources"]["manual-be.json"]["bytes_b64"])) == manual
    assert "manual" not in a["projection"]
    assert m.verify_migration(a, envelope(), now=NOW)[0]
    manual["records"]["50:500"]["amendment"] = dict(phase="sending")
    (home / "manual-be.json").write_text(json.dumps(manual))
    assert not m.verify_migration(build(book, tmp_path), envelope(), now=NOW)[0]
