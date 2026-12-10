"""ROUND8 Stage 2: triage of the six ROUND6 follow-ups.

Every key, record, attestation, and verifier tree built here is an
explicitly labelled TEST FIXTURE. No fixture key is production
trust (production ``TRUSTED_REVIEW_KEYS`` stays empty), no test
attaches an EA, enables Live/AlgoTrading, commits a migration, or
presents fixture evidence as real Observe evidence.

Items covered, one section each:

(a) Activation reader vs a stamped ``review_max_age_days=None``:
    refused (never silently accepted); a missing, looser, boolean,
    or non-integer stamp is likewise refused; a stricter stamp
    (<= 90 days) passes.
(b) Bare-string ``revoked_key_ids``: refused outright, even when
    the string equals the review's key id or contains it.
(c) Pin-parser ``AnnAssign`` coverage: annotated assignments
    parse like plain ones; annotation-only declarations do not
    count; mixed/duplicate/non-dict annotated forms refuse.
(d) Lock-vs-import audit: the real tree's imports are exactly
    ``{cryptography}`` and match the lock; an unlisted import,
    a stale lock entry, an unparseable verifier file, and a
    comment-only import mention are all covered.
(e) Startup kind vs actual fenced/legacy state: fresh-install
    requires an unfenced home and refuses on a fenced home;
    running-EA migration passes on both (first fence and resume);
    ``apply_observe`` enforces the cross-check before fencing.
(f) Non-dict startup attestation: direct validation and the
    startup-file parser both refuse with a message naming the
    Observe startup self-attach procedure and the actual type.
"""

import base64
import copy
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from az03_native import migration as m
from az03_native import observe as observe_module
from az03_native import trust_record as tr
from az03_native.observe import evaluate_review

NOW = datetime(2026, 10, 28, 10, tzinfo=UTC)
FILES = {"a.mqh": "a" * 64, "b.mqh": "b" * 64}
TARGET_A = "a" * 64
BINDING = dict(server="s", login="1", symbol="NAS100", magic="9713")
REPO = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- (a)


def _lock():
    return {
        "schema": tr.DEPENDENCY_LOCK_SCHEMA,
        "packages": [
            {
                "name": "cryptography",
                "pinned": "==50.0.2",
                "required_for": "Ed25519",
                "declared_in": "pyproject.toml",
            },
        ],
    }


def _verifier_tree(tmp_path):
    root = tmp_path / "verifier"
    (root / "src" / "az03_native").mkdir(parents=True)
    (root / "src" / "az03_native" / "observe.py").write_text("x = 1\n", encoding="utf-8")
    (root / "src" / "az03_native" / "trust_record.py").write_text("y = 2\n", encoding="utf-8")
    (root / "scripts").mkdir()
    (root / "scripts" / "verify_az03_native_release.py").write_text("z = 3\n", encoding="utf-8")
    return root


def _activation(tmp_path, monkeypatch, *, stamp, label="v"):
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    root = _verifier_tree(tmp_path / label)
    record = tr.build_trust_record(root)
    certificate = {"status": "passed", "live_activation_allowed": True}
    if stamp is not _MISSING:
        certificate["review_max_age_days"] = stamp
    return tr.check_activation_inputs(
        certificate, record, root, dependency_lock=_lock(), installed={"cryptography": "50.0.2"}
    )


class _Missing:
    pass


_MISSING = _Missing()


def test_activation_reader_refuses_none_stamped_certificate(tmp_path, monkeypatch):
    result = _activation(tmp_path, monkeypatch, stamp=None)
    assert result["status"] == "failed"
    assert any("review_max_age_days" in reason for reason in result["reasons"])
    assert any("None" in reason or "disabled" in reason for reason in result["reasons"])


def test_activation_reader_refuses_missing_loose_bool_and_text_stamps(
    tmp_path, monkeypatch
):
    for index, stamp in enumerate((_MISSING, 91, 365, True, "90", 90.0)):
        result = _activation(tmp_path, monkeypatch, stamp=stamp, label=f"v{index}")
        assert result["status"] == "failed", stamp
        assert any("review_max_age_days" in reason for reason in result["reasons"])


def test_activation_reader_accepts_production_90_and_stricter_stamps(
    tmp_path, monkeypatch
):
    for index, stamp in enumerate((90, 30, 0)):
        result = _activation(tmp_path, monkeypatch, stamp=stamp, label=f"v{index}")
        assert result["status"] == "passed", stamp


# ---------------------------------------------------------------- (b)


def _signed_review(private_key, *, date="2026-10-28", key_id="stage2-key-1"):
    document = {
        "schema": "az03-final-review-v1",
        "reviewer": "stage2-reviewer-fixture",
        "date": date,
        "scope": "Stage 2 follow-up review",
        "verdict": "approved",
        "signature_algorithm": "ed25519",
        "key_id": key_id,
        "source_hashes": dict(FILES),
        "observation_identity_sha256": TARGET_A,
    }
    signed = (
        b"az03-final-review-v1\n"
        + json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    )
    document["signature"] = base64.b64encode(private_key.sign(signed)).decode("ascii")
    return document


def _pin(monkeypatch, private_key):
    monkeypatch.setattr(
        observe_module,
        "TRUSTED_REVIEW_KEYS",
        {"stage2-key-1": ("stage2-reviewer-fixture", private_key.public_key().public_bytes_raw())},
    )


def _review_result(monkeypatch, *, revoked):
    key = Ed25519PrivateKey.generate()
    _pin(monkeypatch, key)
    return evaluate_review(
        _signed_review(key),
        FILES,
        now=NOW,
        expected_identity_sha256=TARGET_A,
        revoked_key_ids=revoked,
    )


def test_bare_string_revoked_id_refused_even_when_equal_to_key_id(monkeypatch):
    result = _review_result(monkeypatch, revoked="stage2-key-1")
    assert result["status"] == "failed"
    assert any("bare string" in reason for reason in result["reasons"])


def test_bare_string_containing_key_id_refused_not_substring_revoked(monkeypatch):
    # Old substring semantics would have revoked here (key id is a
    # substring of the bare string); the new code must refuse on
    # type, not revoke by substring.
    result = _review_result(monkeypatch, revoked="xx-stage2-key-1-yy")
    assert result["status"] == "failed"
    assert any("bare string" in reason for reason in result["reasons"])
    assert not any("revoked" in reason and "bare" not in reason for reason in result["reasons"])


def test_revoked_list_tuple_and_set_still_revoke_and_other_passes(monkeypatch):
    for revoked in (["stage2-key-1"], ("stage2-key-1",), {"stage2-key-1"}):
        result = _review_result(monkeypatch, revoked=revoked)
        assert result["status"] == "failed"
        assert any("revoked" in reason for reason in result["reasons"])
    assert _review_result(monkeypatch, revoked=["some-other-key"])["status"] == "passed"
    assert _review_result(monkeypatch, revoked=())["status"] == "passed"


@pytest.mark.parametrize(
    "revoked", [b"stage2-key-1", 42, {"stage2-key-1": True}, ["stage2-key-1", 7], [""]]
)
def test_non_collection_or_bad_element_revoked_ids_refuse(monkeypatch, revoked):
    result = _review_result(monkeypatch, revoked=revoked)
    assert result["status"] == "failed"


# ---------------------------------------------------------------- (c)


def test_annassign_dict_and_mapping_proxy_pins_parse():
    source = "TRUSTED_REVIEW_KEYS: dict = {'b': 1, 'a': 2}\n"
    assert tr.parse_review_key_ids_from_source(source) == ["a", "b"]
    assert (
        tr.parse_review_key_ids_from_source(
            "from types import MappingProxyType\n"
            "TRUSTED_REVIEW_KEYS: object = MappingProxyType({'z': 1, 'a': 2})\n"
        )
        == ["a", "z"]
    )
    assert tr.parse_review_key_ids_from_source("TRUSTED_REVIEW_KEYS = {'a': 1}\n") == ["a"]


def test_annassign_annotation_only_is_not_an_assignment():
    assert tr.parse_review_key_ids_from_source("TRUSTED_REVIEW_KEYS: dict\n") is None


@pytest.mark.parametrize(
    "text",
    [
        "TRUSTED_REVIEW_KEYS: dict = {'a': 1}\nTRUSTED_REVIEW_KEYS = {'b': 2}\n",
        "TRUSTED_REVIEW_KEYS = {'a': 1}\nTRUSTED_REVIEW_KEYS: dict = {'b': 2}\n",
        "TRUSTED_REVIEW_KEYS: dict = SOME_OTHER_PIN\n",
        "TRUSTED_REVIEW_KEYS: dict = {**{'a': 1}}\n",
        "TRUSTED_REVIEW_KEYS: dict = {1: 'a'}\n",
        "TRUSTED_REVIEW_KEYS: dict = {'': 1}\n",
    ],
)
def test_annassign_bad_forms_fail_closed(text):
    with pytest.raises(ValueError):
        tr.parse_review_key_ids_from_source(text)


def test_tree_annassign_pin_cross_checks_imported_pin(tmp_path, monkeypatch):
    root = tmp_path / "verifier"
    (root / "src" / "az03_native").mkdir(parents=True)
    (root / "src" / "az03_native" / "observe.py").write_text(
        "TRUSTED_REVIEW_KEYS: dict = {'tree-key': 1}\n", encoding="utf-8"
    )
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {"tree-key": ("r", b"x" * 32)})
    assert tr.tree_review_key_ids(root) == ["tree-key"]
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    with pytest.raises(ValueError, match="differs from imported verifier pin"):
        tr.build_trust_record(root)


# ---------------------------------------------------------------- (d)


def test_real_tree_lock_matches_ast_imports():
    lock = tr.load_dependency_lock(REPO / "contracts" / "az03-verifier-dependencies.json")
    assert tr.verifier_third_party_imports(REPO) == ["cryptography"]
    result = tr.audit_verifier_dependencies(lock, REPO)
    assert result["status"] == "passed"
    assert result["details"]["third_party_imports"] == ["cryptography"]


def _audit_tree(tmp_path, files):
    root = tmp_path / "audit"
    (root / "src" / "az03_native").mkdir(parents=True)
    for name, text in files.items():
        path = root / "src" / "az03_native" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def test_lock_audit_fails_on_unlisted_import_drift(tmp_path):
    root = _audit_tree(tmp_path, {"observe.py": "import cryptography\nimport requests\n"})
    result = tr.audit_verifier_dependencies(_lock(), root)
    assert result["status"] == "failed"
    assert any("requests" in reason for reason in result["reasons"])


def test_lock_audit_fails_on_stale_lock_entry(tmp_path):
    root = _audit_tree(tmp_path, {"observe.py": "import cryptography\n"})
    stale = copy.deepcopy(_lock())
    stale["packages"].append(
        {
            "name": "requests",
            "pinned": "==2.0.0",
            "required_for": "nothing imports this",
            "declared_in": "pyproject.toml",
        }
    )
    result = tr.audit_verifier_dependencies(stale, root)
    assert result["status"] == "failed"
    assert any("requests" in reason for reason in result["reasons"])


def test_lock_audit_ignores_comment_and_docstring_mentions_and_fails_on_unparseable(tmp_path):
    root = _audit_tree(
        tmp_path,
        {
            "observe.py": (
                '"""Docstring mentioning import requests."""\n'
                "# import requests\n"
                "import cryptography\n"
                'TEXT = "import requests"\n'
            )
        },
    )
    assert tr.audit_verifier_dependencies(_lock(), root)["status"] == "passed"
    root2 = _audit_tree(tmp_path / "bad", {"observe.py": "import cryptography\ndef broken(:\n"})
    result = tr.audit_verifier_dependencies(_lock(), root2)
    assert result["status"] == "failed"
    assert any("not parseable" in reason for reason in result["reasons"])


# ---------------------------------------------------------------- (e)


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


def test_fenced_state_markers(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    assert m._is_fenced_legacy_home(home) is False
    (home / "migration-handoff.json").write_text("{}", encoding="utf-8")
    assert m._is_fenced_legacy_home(home) is True
    (home / "migration-handoff.json").unlink()
    (home / "migration-transaction.json").write_text("{}", encoding="utf-8")
    assert m._is_fenced_legacy_home(home) is True
    (home / "migration-transaction.json").unlink()
    (home / "migration-backups").mkdir()
    assert m._is_fenced_legacy_home(home) is True
    (home / "migration-backups").rmdir()
    (home / "config.json").write_text(
        json.dumps({"execution_owner": "handoff_pending"}), encoding="utf-8"
    )
    assert m._is_fenced_legacy_home(home) is True
    (home / "config.json").write_text(
        json.dumps({"execution_owner": "python"}), encoding="utf-8"
    )
    assert m._is_fenced_legacy_home(home) is False
    (home / "config.json").write_text("not json", encoding="utf-8")
    assert m._is_fenced_legacy_home(home) is True


def test_fresh_kind_passes_unfenced_and_refuses_fenced(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    assert m._validate_observe_startup(startup(), BINDING, now=NOW, home=home) == BINDING
    (home / "migration-handoff.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError) as caught:
        m._validate_observe_startup(startup(), BINDING, now=NOW, home=home)
    assert "observe startup refused" in str(caught.value)
    assert "already fenced" in str(caught.value)
    assert "running_ea_migration" in str(caught.value)


def test_running_kind_passes_unfenced_first_fence_and_fenced_resume(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    # First fence for an already-running EA: home not yet fenced.
    assert (
        m._validate_observe_startup(
            startup(startup_kind="running_ea_migration"), BINDING, now=NOW, home=home
        )
        == BINDING
    )
    # Resume of an interrupted fence: home fenced.
    (home / "migration-handoff.json").write_text("{}", encoding="utf-8")
    assert (
        m._validate_observe_startup(
            startup(startup_kind="running_ea_migration"), BINDING, now=NOW, home=home
        )
        == BINDING
    )
    assert m._check_startup_kind_against_fenced_state(home, "running_ea_migration") is True


def test_apply_observe_enforces_kind_cross_check_before_fencing(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    (home / "migration-handoff.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError) as caught:
        m.apply_observe(home, dict(binding=dict(BINDING)), {}, now=NOW, observe_startup=startup())
    assert "observe startup refused" in str(caught.value)
    assert "already fenced" in str(caught.value)
    # The handoff file is untouched by the refusal.
    assert (home / "migration-handoff.json").read_text(encoding="utf-8") == "{}"
    # Same fenced home with the resume kind passes the startup gate
    # and refuses only on the later dummy-artifact gate.
    with pytest.raises(ValueError) as caught2:
        m.apply_observe(
            home,
            dict(binding=dict(BINDING)),
            {},
            now=NOW,
            observe_startup=startup(startup_kind="running_ea_migration"),
        )
    assert "observe startup refused" not in str(caught2.value)
    assert "already fenced" not in str(caught2.value)


# ---------------------------------------------------------------- (f)


@pytest.mark.parametrize("bad", [[], "attestation", 42, 3.5, True])
def test_non_dict_attestation_refuses_naming_procedure_and_type(bad):
    with pytest.raises(ValueError) as caught:
        m._validate_observe_startup(bad, BINDING, now=NOW)
    message = str(caught.value)
    assert "observe startup refused" in message
    assert "Observe startup self-attach procedure" in message
    assert "docs/az03-mql5-ea.md" in message
    assert type(bad).__name__ in message


@pytest.mark.parametrize(
    "raw",
    [b"[1, 2]", b'"attestation"', b"42", b"null", b"{bad json", b'{"a": 1, "a": 2}'],
)
def test_startup_file_parser_refuses_non_object_with_procedure_message(raw):
    with pytest.raises(ValueError) as caught:
        m.parse_observe_startup(raw)
    message = str(caught.value)
    assert "observe startup refused" in message
    assert "Observe startup self-attach procedure" in message


def test_startup_file_parser_returns_valid_object():
    parsed = m.parse_observe_startup(json.dumps(startup()).encode("utf-8"))
    assert parsed["startup_kind"] == "fresh_install_self_attach"
    assert m._validate_observe_startup(parsed, BINDING, now=NOW) == BINDING


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_startup_parser_preserves_strict_nonfinite_json_refusal(value):
    document = startup()
    document["binding"]["operator_note"] = value
    raw = json.dumps(document).encode("utf-8")
    with pytest.raises(ValueError, match="nonfinite JSON") as caught:
        m.parse_observe_startup(raw)
    assert "Observe startup self-attach procedure" in str(caught.value)
