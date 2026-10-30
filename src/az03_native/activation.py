"""ROUND13 Task 4 — dormant activation capability reader (Python mirror).

This module mirrors ``mt5/Include/AZ03/Activation.mqh`` field for field
and refusal code for refusal code, so the reader logic is executable on
Linux. It is NOT production authority:

* It verifies no Ed25519 signature. Signature verification lives in
  the Python verifier (``observe.evaluate_review`` /
  ``trust_record.check_activation_inputs``): a signed final review,
  a current approved trust record, and a passed certificate must all
  exist BEFORE an operator may issue a capability file. This reader
  is the second layer — it re-checks every binding field of an
  already-issued capability against live EA state.
* It reads no production trust pin. The caller supplies the approved
  verifier-source hash (the C5 record hash) as a parameter; an empty
  supplied hash refuses as ``activation_trust_missing``.
* It grants nothing. The native reader is not called by the
  Controller, ``InstallActivationEvidence`` still refuses production,
  and ``EffectiveLive`` is still Tester-only. Wiring this reader into
  a production path — and adding native signature verification — is
  a separately-reviewed future step, not something this module does.
* Capability format ``az03-activation-v1`` is a plain ``key=value``
  text record. It lives OUTSIDE Git, in the operator's private setup
  area, transported over a private channel; it is never committed,
  never contains a private key, and never contains account
  credentials — only the binding identifiers already present in the
  EA configuration, plus hashes and ids.

Refusal codes, in check order: ``activation_capability_missing``,
``activation_capability_version``, ``activation_capability_malformed``,
``activation_capability_missing_field``,
``activation_revoked_type``, ``activation_binding_invalid``,
``activation_binding_mismatch``, ``activation_config_mismatch``,
``activation_build_invalid``, ``activation_build_mismatch``,
``activation_reference_invalid``, ``activation_reference_mismatch``,
``activation_generation_invalid``, ``activation_generation_mismatch``,
``activation_expires_invalid``, ``activation_capability_expired``,
``activation_certificate_not_passed``, ``activation_not_allowed``,
``activation_review_age_invalid``, ``activation_review_key_revoked``,
``activation_trust_missing``, ``activation_verifier_invalid``,
``activation_verifier_mismatch``.
"""

import re

FORMAT = "az03-activation-v1"

_FIELDS = (
    "id",
    "evidence_id",
    "binding_server",
    "binding_login",
    "binding_symbol",
    "binding_magic",
    "config_id",
    "config_version",
    "build_hash",
    "reference_hash",
    "owner_generation",
    "expires_server",
    "certificate_status",
    "live_activation_allowed",
    "review_max_age_days",
    "review_key_id",
    "verifier_source_sha256",
)

_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_DIGITS = re.compile(r"[0-9]+\Z")


def _fail(code, message):
    return {"status": "failed", "reasons": [f"{code}: {message}"], "details": {}}


def validate_activation_capability(
    text,
    *,
    expected_binding,
    expected_config_id,
    expected_config_version,
    expected_build_hash,
    expected_reference_hash,
    expected_owner_generation,
    expected_verifier_source_sha256,
    revoked_key_ids=(),
    now_server,
):
    """Validate a capability text against expected EA state.

    ``revoked_key_ids`` must be a collection (list/tuple/set/frozenset)
    of non-empty strings; a bare string refuses on type, never by
    substring matching. Returns a ``status``/``reasons``/``details``
    dict; on success ``details["capability"]`` carries the parsed
    capability with ``verified`` True — a validation result only,
    not a Live grant.
    """
    if not isinstance(text, str) or not text.strip():
        return _fail("activation_capability_missing", "capability text is empty")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or lines[0].rstrip("\r") != FORMAT:
        return _fail(
            "activation_capability_version",
            "first line must be exactly az03-activation-v1",
        )
    values = {}
    for raw in lines[1:]:
        line = raw.rstrip("\r")
        if not line or "=" not in line:
            return _fail(
                "activation_capability_malformed",
                "every capability line must be key=value",
            )
        key, value = line.split("=", 1)
        if key not in _FIELDS or key in values:
            return _fail(
                "activation_capability_malformed",
                f"unknown or duplicate capability field: {key}",
            )
        values[key] = value
    for key in _FIELDS:
        if key not in values or values[key] == "":
            return _fail(
                "activation_capability_missing_field", f"missing capability field: {key}"
            )
    if isinstance(revoked_key_ids, str) or not isinstance(
        revoked_key_ids, (list, tuple, set, frozenset)
    ):
        return _fail(
            "activation_revoked_type",
            "revoked_key_ids must be a collection of non-empty strings",
        )
    for key_id in revoked_key_ids:
        if not isinstance(key_id, str) or key_id == "":
            return _fail(
                "activation_revoked_type",
                "revoked_key_ids must be a collection of non-empty strings",
            )
    binding = {
        "server": values["binding_server"],
        "login": values["binding_login"],
        "symbol": values["binding_symbol"],
        "magic": values["binding_magic"],
    }
    if (
        not binding["server"]
        or not binding["symbol"]
        or not _DIGITS.match(binding["login"])
        or not _DIGITS.match(binding["magic"])
    ):
        return _fail("activation_binding_invalid", "capability binding is not well-formed")
    if binding != expected_binding:
        return _fail(
            "activation_binding_mismatch",
            "capability binding does not match expected binding",
        )
    if (
        values["config_id"] != expected_config_id
        or values["config_version"] != expected_config_version
    ):
        return _fail(
            "activation_config_mismatch",
            "capability config does not match expected config",
        )
    if not _HEX64.match(values["build_hash"]):
        return _fail("activation_build_invalid", "build_hash is not lowercase hex64")
    if values["build_hash"] != expected_build_hash:
        return _fail(
            "activation_build_mismatch",
            "capability build does not match expected build",
        )
    if not _HEX64.match(values["reference_hash"]):
        return _fail(
            "activation_reference_invalid", "reference_hash is not lowercase hex64"
        )
    if values["reference_hash"] != expected_reference_hash:
        return _fail(
            "activation_reference_mismatch",
            "capability reference does not match expected reference",
        )
    if not _DIGITS.match(values["owner_generation"]):
        return _fail(
            "activation_generation_invalid", "owner_generation is not a non-negative integer"
        )
    if int(values["owner_generation"]) != expected_owner_generation:
        return _fail(
            "activation_generation_mismatch",
            "capability owner generation does not match expected generation",
        )
    if not _DIGITS.match(values["expires_server"]):
        return _fail(
            "activation_expires_invalid", "expires_server is not a non-negative integer"
        )
    expires = int(values["expires_server"])
    if expires <= now_server:
        return _fail("activation_capability_expired", "capability has expired")
    if values["certificate_status"] != "passed":
        return _fail(
            "activation_certificate_not_passed",
            "certificate status is not passed",
        )
    if values["live_activation_allowed"] != "true":
        return _fail(
            "activation_not_allowed",
            "live_activation_allowed is not exactly true",
        )
    if not _DIGITS.match(values["review_max_age_days"]):
        return _fail(
            "activation_review_age_invalid",
            "review_max_age_days is not a non-negative integer",
        )
    if int(values["review_max_age_days"]) > 90:
        return _fail(
            "activation_review_age_invalid",
            "review_max_age_days is looser than the 90-day production policy",
        )
    if values["review_key_id"] in revoked_key_ids:
        return _fail(
            "activation_review_key_revoked", "review key id is revoked"
        )
    if not expected_verifier_source_sha256:
        return _fail(
            "activation_trust_missing",
            "no approved verifier-source hash was supplied",
        )
    if not _HEX64.match(values["verifier_source_sha256"]):
        return _fail(
            "activation_verifier_invalid", "verifier_source_sha256 is not lowercase hex64"
        )
    if values["verifier_source_sha256"] != expected_verifier_source_sha256:
        return _fail(
            "activation_verifier_mismatch",
            "verifier source hash does not match the approved record "
            "(stale or substituted verifier copy)",
        )
    capability = {
        "verified": True,
        "id": values["id"],
        "evidence_id": values["evidence_id"],
        "binding": binding,
        "config_id": values["config_id"],
        "config_version": values["config_version"],
        "build_hash": values["build_hash"],
        "reference_hash": values["reference_hash"],
        "owner_generation": int(values["owner_generation"]),
        "expires_server": expires,
    }
    return {"status": "passed", "reasons": [], "details": {"capability": capability}}
