"""ROUND6 Stage 4 hardening: H1 (certify max-age stamp) and H2
(verifier-root tree pin cross-check).

H1: certify() keeps its 90-day default and its None affordance for
test/deterministic callers, but the policy actually applied is now
stamped into the certificate output, so a None certificate is
auditable and cannot be mistaken for a 90-day certificate. The
production verify script passes no review_max_age_days, so it
stamps 90. No strict-schema field is added by the stamp: it is a
certificate-output audit field, not a bundle field.

H2: trust-record key ids are no longer taken from the imported
module alone. When the verifier-root tree's observe.py contains a
parseable TRUSTED_REVIEW_KEYS assignment, build and verify
cross-check the imported pin and the record against the key ids
parsed from that tree's source text, and refuse on any disagreement.
When the tree has no parseable assignment (the existing fixture
trees with dummy observe.py text), the imported-pin check still
applies, as before -- that case is locked in by a test below, so
the hardening cannot silently break the fixture design.

All keys/records here are TEST FIXTURES; no fixture key is
production trust.
"""

import pytest

from az03_native import observe as observe_module
from az03_native import trust_record as tr
from az03_native.certificate import certify

# --- H1: max-age policy stamp ---


def test_certify_stamps_default_90_day_max_age():
    assert certify({}, [], {})["review_max_age_days"] == 90


def test_certify_stamps_none_when_age_rule_disabled():
    result = certify({}, [], {}, review_max_age_days=None)
    assert result["review_max_age_days"] is None


def test_certify_stamps_a_caller_supplied_max_age():
    assert certify({}, [], {}, review_max_age_days=30)["review_max_age_days"] == 30


# --- H2: parsing the tree pin ---


def test_parse_empty_mapping_proxy_pin():
    assert (
        tr.parse_review_key_ids_from_source(
            "from types import MappingProxyType\nTRUSTED_REVIEW_KEYS = MappingProxyType({})\n"
        )
        == []
    )


def test_parse_dict_and_mapping_proxy_pins_sorted():
    assert tr.parse_review_key_ids_from_source('TRUSTED_REVIEW_KEYS = {"b": 1, "a": 2}\n') == [
        "a",
        "b",
    ]
    assert tr.parse_review_key_ids_from_source(
        "from types import MappingProxyType\n"
        'TRUSTED_REVIEW_KEYS = MappingProxyType({"z": 1, "a": 2})\n'
    ) == ["a", "z"]


def test_parse_no_assignment_returns_none():
    assert tr.parse_review_key_ids_from_source("x = 1\n") is None


@pytest.mark.parametrize(
    "text",
    [
        "TRUSTED_REVIEW_KEYS = SOME_OTHER_PIN\n",
        "TRUSTED_REVIEW_KEYS = {'a': 1}\nTRUSTED_REVIEW_KEYS = {'b': 2}\n",
        "TRUSTED_REVIEW_KEYS = {'a': 1, 'a': 2}\n",
        "TRUSTED_REVIEW_KEYS = {**{'a': 1}}\n",
        "TRUSTED_REVIEW_KEYS = {1: 'a'}\n",
        "TRUSTED_REVIEW_KEYS = (\n",
    ],
)
def test_parse_unparseable_pin_fails_closed(text):
    with pytest.raises(ValueError):
        tr.parse_review_key_ids_from_source(text)


def _tree(tmp_path, observe_text):
    root = tmp_path / "verifier"
    (root / "src" / "az03_native").mkdir(parents=True)
    (root / "src" / "az03_native" / "observe.py").write_text(observe_text, encoding="utf-8")
    return root


def test_tree_pin_must_match_imported_pin_on_build(tmp_path, monkeypatch):
    root = _tree(tmp_path, "TRUSTED_REVIEW_KEYS = {'tree-key': 1}\n")
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    with pytest.raises(ValueError, match="differs from imported verifier pin"):
        tr.build_trust_record(root)
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {"tree-key": ("r", b"x" * 32)})
    record = tr.build_trust_record(root)
    assert record["review_key_ids"] == ["tree-key"]


def test_tree_pin_mismatch_fails_verify_even_when_record_matches_import(tmp_path, monkeypatch):
    root = _tree(tmp_path, "TRUSTED_REVIEW_KEYS = {'tree-key': 1}\n")
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {"tree-key": ("r", b"x" * 32)})
    record = tr.build_trust_record(root)
    # Imported pin changes after the record was built, while the
    # tree (and therefore its file hashes) stays the same: the old
    # imported-only check would compare record vs imported and
    # fail too, so also cover the record-vs-tree direction by
    # naming the tree key in neither record nor import below.
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    result = tr.verify_trust_record(record, root)
    assert result["status"] == "failed"
    # Record tampered to match the (changed) imported pin but not
    # the tree pin: only the tree cross-check can catch this.
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {"other-key": ("r", b"x" * 32)})
    tampered = dict(record, review_key_ids=["other-key"])
    result = tr.verify_trust_record(tampered, root)
    assert result["status"] == "failed"
    assert any("observe.py" in reason for reason in result["reasons"])


def test_dummy_tree_without_assignment_keeps_imported_pin_behaviour(tmp_path, monkeypatch):
    root = _tree(tmp_path, "x = 1\n")
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {})
    record = tr.build_trust_record(root)
    assert record["review_key_ids"] == []
    assert tr.verify_trust_record(record, root)["status"] == "passed"
    monkeypatch.setattr(observe_module, "TRUSTED_REVIEW_KEYS", {"stage-key": ("r", b"x" * 32)})
    record = tr.build_trust_record(root)
    assert record["review_key_ids"] == ["stage-key"]
    assert tr.verify_trust_record(record, root)["status"] == "passed"


def test_real_tree_pin_parses_and_matches_empty_production_pin(tmp_path):
    # The real production tree's observe.py pins nothing yet; its
    # parsed ids must be [] and must agree with the imported pin.
    import pathlib

    repo = pathlib.Path(__file__).resolve().parents[1]
    assert tr.tree_review_key_ids(repo) == []
    assert tr.current_review_key_ids() == []
