"""ROUND13 Task 4 — dormant native activation reader (Python mirror tests).

Tests FIRST for the dormant activation reader. The native reader lives in
``mt5/Include/AZ03/Activation.mqh`` and is NOT wired into the Controller:
``InstallActivationEvidence`` still refuses production and ``EffectiveLive``
is still Tester-only, so no capability validated here — fixture or real —
can open a Live path by itself. The Python module
``src/az03_native/activation.py`` mirrors the native reader's format and
refusal codes exactly, so the logic is executable on Linux; the native
cases themselves are UNCOMPILED on Linux and are never claimed as native
PASS.

Fixture key warning: ``fixture-key-1`` below is a TEST-ONLY identifier
whose use here is as a string matched against a revoked list. It is NOT a
production key, it is never pinned into ``observe.TRUSTED_REVIEW_KEYS``,
and no private key material appears in this file. The production pin
stays EMPTY until the real C1–C8 ceremony.
"""

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]

BUILD = "a" * 64
REFERENCE = "b" * 64
VERIFIER = "c" * 64
NOW = 1700000000
BINDING = {
    "server": "fixture-server",
    "login": "123456",
    "symbol": "NAS100",
    "magic": "9713",
}


def cap(**overrides):
    """Build one valid fixture capability text, then apply overrides.

    An override value of ``None`` drops the field entirely (the
    missing-field / missing-review-age branches). Any other value
    replaces the field verbatim.
    """
    fields = [
        ("id", "fixture-capability-1"),
        ("evidence_id", "fixture-evidence-1"),
        ("binding_server", BINDING["server"]),
        ("binding_login", BINDING["login"]),
        ("binding_symbol", BINDING["symbol"]),
        ("binding_magic", BINDING["magic"]),
        ("config_id", "native-fixture-config"),
        ("config_version", "v1"),
        ("build_hash", BUILD),
        ("reference_hash", REFERENCE),
        ("owner_generation", "7"),
        ("expires_server", str(NOW + 3600)),
        ("certificate_status", "passed"),
        ("live_activation_allowed", "true"),
        ("review_max_age_days", "90"),
        ("review_key_id", "fixture-key-1"),
        ("verifier_source_sha256", VERIFIER),
    ]
    lines = ["az03-activation-v1"]
    for key, value in fields:
        if key in overrides:
            if overrides[key] is None:
                continue
            value = overrides[key]
        lines.append(f"{key}={value}")
    return "\n".join(lines) + "\n"


def validate(text, **overrides):
    from az03_native.activation import validate_activation_capability

    kwargs = {
        "expected_binding": BINDING,
        "expected_config_id": "native-fixture-config",
        "expected_config_version": "v1",
        "expected_build_hash": BUILD,
        "expected_reference_hash": REFERENCE,
        "expected_owner_generation": 7,
        "expected_verifier_source_sha256": VERIFIER,
        "revoked_key_ids": (),
        "now_server": NOW,
    }
    kwargs.update(overrides)
    return validate_activation_capability(text, **kwargs)


def assert_refused(result, code):
    assert result["status"] == "failed", result
    assert any(code in reason for reason in result["reasons"]), result


def test_valid_fixture_capability_passes_with_exact_capability_fields():
    result = validate(cap())
    assert result["status"] == "passed", result
    capability = result["details"]["capability"]
    assert capability["verified"] is True
    assert capability["id"] == "fixture-capability-1"
    assert capability["evidence_id"] == "fixture-evidence-1"
    assert capability["binding"] == BINDING
    assert capability["config_id"] == "native-fixture-config"
    assert capability["config_version"] == "v1"
    assert capability["build_hash"] == BUILD
    assert capability["reference_hash"] == REFERENCE
    assert capability["owner_generation"] == 7
    assert capability["expires_server"] == NOW + 3600
    # The mirror returns a capability record only; it carries no trading
    # parameter, risk computation, or BE logic, and it grants nothing.
    assert "risk" not in capability and "stop" not in capability


def test_review_age_boundary_90_and_0_pass():
    assert validate(cap(review_max_age_days="90"))["status"] == "passed"
    assert validate(cap(review_max_age_days="0"))["status"] == "passed"


def test_missing_capability_refuses():
    assert_refused(validate(""), "activation_capability_missing")
    assert_refused(validate("   \n"), "activation_capability_missing")


def test_wrong_format_version_refuses():
    text = cap().replace("az03-activation-v1", "az03-activation-v2", 1)
    assert_refused(validate(text), "activation_capability_version")


def test_malformed_line_refuses():
    assert_refused(validate(cap() + "no-equals-sign\n"), "activation_capability_malformed")


def test_duplicate_field_refuses():
    assert_refused(validate(cap() + "id=second-id\n"), "activation_capability_malformed")


def test_unknown_field_refuses():
    assert_refused(validate(cap() + "surprise_field=yes\n"), "activation_capability_malformed")


def test_missing_field_refuses():
    assert_refused(validate(cap(expires_server=None)), "activation_capability_missing_field")
    assert_refused(validate(cap(id=None)), "activation_capability_missing_field")
    assert_refused(validate(cap(evidence_id=None)), "activation_capability_missing_field")
    assert_refused(validate(cap(review_key_id=None)), "activation_capability_missing_field")


def test_missing_review_age_refuses_as_missing_field():
    # A None-stamped certificate refuses in the Python activation gate
    # (trust_record.check_activation_inputs); in the text capability
    # format the same branch is an absent review_max_age_days field.
    assert_refused(
        validate(cap(review_max_age_days=None)), "activation_capability_missing_field"
    )


def test_missing_key_and_missing_trust_refuse():
    assert_refused(validate(cap(review_key_id="")), "activation_capability_missing_field")
    assert_refused(
        validate(cap(), expected_verifier_source_sha256=""), "activation_trust_missing"
    )


def test_binding_mismatch_and_invalid_binding_refuse():
    assert_refused(validate(cap(binding_server="other-server")), "activation_binding_mismatch")
    assert_refused(validate(cap(binding_login="not-a-number")), "activation_binding_invalid")


def test_config_mismatch_refuses():
    assert_refused(validate(cap(config_id="other-config")), "activation_config_mismatch")
    assert_refused(validate(cap(config_version="v2")), "activation_config_mismatch")


def test_build_mismatch_and_invalid_refuse():
    assert_refused(validate(cap(build_hash="d" * 64)), "activation_build_mismatch")
    assert_refused(validate(cap(build_hash="not-hex")), "activation_build_invalid")


def test_reference_mismatch_and_invalid_refuse():
    assert_refused(validate(cap(reference_hash="d" * 64)), "activation_reference_mismatch")
    assert_refused(validate(cap(reference_hash="XYZ")), "activation_reference_invalid")


def test_generation_mismatch_and_invalid_refuse():
    assert_refused(
        validate(cap(owner_generation="8")), "activation_generation_mismatch"
    )
    assert_refused(
        validate(cap(owner_generation="seven")), "activation_generation_invalid"
    )


def test_expired_capability_refuses_at_and_before_now():
    assert_refused(validate(cap(expires_server=str(NOW))), "activation_capability_expired")
    assert_refused(
        validate(cap(expires_server=str(NOW - 1))), "activation_capability_expired"
    )
    assert_refused(validate(cap(expires_server="soon")), "activation_expires_invalid")


def test_certificate_not_passed_and_not_allowed_refuse():
    assert_refused(
        validate(cap(certificate_status="pending")), "activation_certificate_not_passed"
    )
    assert_refused(
        validate(cap(live_activation_allowed="false")), "activation_not_allowed"
    )
    # Exact "true" only: a truthy-looking capitalised value is not accepted.
    assert_refused(
        validate(cap(live_activation_allowed="True")), "activation_not_allowed"
    )


def test_review_age_too_loose_or_non_numeric_refuses():
    assert_refused(validate(cap(review_max_age_days="91")), "activation_review_age_invalid")
    assert_refused(validate(cap(review_max_age_days="ninety")), "activation_review_age_invalid")


def test_revoked_key_refuses():
    assert_refused(
        validate(cap(), revoked_key_ids=("fixture-key-1",)),
        "activation_review_key_revoked",
    )
    # A different key is not revoked by the same list.
    assert validate(cap(), revoked_key_ids=("some-other-key",))["status"] == "passed"


def test_bare_string_revoked_list_refuses_on_type():
    # ROUND8 (b) analogue: revoked ids must be a collection of
    # non-empty strings; a bare string refuses on type, never by
    # substring matching — even when it names the fixture key.
    assert_refused(
        validate(cap(), revoked_key_ids="fixture-key-1"), "activation_revoked_type"
    )
    assert_refused(validate(cap(), revoked_key_ids="other"), "activation_revoked_type")


def test_stale_verifier_copy_refuses_on_hash_mismatch():
    # Stale copy: a capability built against an OLD verifier tree
    # (old hash) presented where the approved C5 record hash is new.
    assert_refused(
        validate(cap(verifier_source_sha256="d" * 64)), "activation_verifier_mismatch"
    )
    assert_refused(
        validate(cap(verifier_source_sha256="not-hex")), "activation_verifier_invalid"
    )


def test_tampered_payload_refuses():
    # One hex character changed in the build hash: still well-formed,
    # but no longer the expected closure — refused, not repaired.
    tampered = cap(build_hash=BUILD[:-1] + "c")
    assert_refused(validate(tampered), "activation_build_mismatch")
    # Tampering the policy stamp looser than production policy refuses.
    assert_refused(validate(cap(review_max_age_days="91")), "activation_review_age_invalid")


def test_replayed_capability_against_different_binding_build_config_refuses():
    # The same valid fixture capability, replayed where the EA state
    # differs, must fail on the differing field in each case.
    other_binding = dict(BINDING, server="replay-server")
    assert_refused(
        validate(cap(), expected_binding=other_binding), "activation_binding_mismatch"
    )
    assert_refused(
        validate(cap(), expected_build_hash="e" * 64), "activation_build_mismatch"
    )
    assert_refused(
        validate(cap(), expected_config_id="replay-config"), "activation_config_mismatch"
    )
    assert_refused(
        validate(cap(), expected_owner_generation=8), "activation_generation_mismatch"
    )


def test_production_pin_stays_empty_and_guards_untouched():
    from az03_native import observe

    assert len(observe.TRUSTED_REVIEW_KEYS) == 0
    controller = (ROOT / "mt5/Include/AZ03/Controller.mqh").read_text()
    assert "release_producer_unavailable" in controller
    assert "MQLInfoInteger(MQL_TESTER)" in controller
    # ROUND29 Item 2 SUPERSEDES the old dormant assertion below it:
    # wiring the reader into the Controller via the production
    # loader (ReviewProductionActivation) is exactly what Item 2
    # does, under the re-reviewed design. What is PRESERVED is the
    # Tester gate: InstallActivationEvidence still refuses outside
    # Tester, and the production slot is separate from m_activation.
    assert "Activation.mqh" in controller
    assert "ReviewProductionActivation" in controller
    assert "InstallActivationEvidence" in controller
    assert "m_production_activation" in controller
    activation = (ROOT / "mt5/Include/AZ03/Activation.mqh").read_text()
    # Prose in the header comment may name the guards; code lines must
    # not touch them: no store into m_activation, no EffectiveLive call.
    code_lines = [
        line
        for line in activation.splitlines()
        if not line.strip().startswith("//")
    ]
    code = "\n".join(code_lines)
    assert "m_activation" not in code
    assert "EffectiveLive" not in code
    # The Python mirror takes its trust input as a caller-supplied
    # approved hash; it never reads the production pin itself.
    mirror = (ROOT / "src/az03_native/activation.py").read_text()
    assert "TRUSTED_REVIEW_KEYS" not in mirror


def test_native_activation_case_count_matches_suites_json():
    text = (ROOT / "mt5/Tests/AZ03/ControllerCases.mqh").read_text()
    start = text.index("void AZActivationDormantCases()")
    end = text.index("\n}\n", start) + len("\n}\n")
    body = text[start:end]
    assert "AZAssert(" in body
    count = body.count("AZAssert(")
    suites = json.loads((ROOT / "mt5/Tests/AZ03/suites.json").read_text())
    assert count == 40
    maintenance = (ROOT / "mt5/Tests/AZ03/ClockMaintenanceCases.mqh").read_text()
    runtime_cases = (
        "operating_runtime_fresh_frame_gap_preserved",
        "operating_runtime_fresh_pair_accepts",
        "operating_runtime_fresh_pair_now_ok",
    )
    for case in runtime_cases:
        assert maintenance.count(f'"{case}"') == 1
    # ROUND16 Task D mechanical reconciliation (executed-count semantics,
    # NOT a literal count): ControllerCases.mqh holds 185 literal asserts
    # across 18 called case functions, plus 10 in ClockMaintenanceCases'
    # AZControllerClockExtensionCases = 195 called-function literals.
    # Loop/conditional multiplication adds 42 (ConfigurationFix +8,
    # Baseline +2, Deadline +4, ManagementFix +8, ClockCases +8,
    # ClockExtension own +12) -> 237 direct executed asserts. Called
    # subfunctions add 96 (AppendBoundary 8, Populated 14,
    # OperatingClockCases 60, OperatingFixCases 14). 237 + 96 = 333,
    # + 4 new straight-line Item 3 asserts = 337, + 6 new
    # straight-line ROUND25 Item 2 asserts (exported policy,
    # exported authority, stale journal, stale digest, pending
    # journal, pending digest) = 343, + 1 runtime harness
    # assert (AZ03Harness.mq5) = 344 = the ROUND28 registry value.
    # ROUND29 Item 2 adds 57 straight-line asserts in the called
    # AZProductionActivationCases() (counted by
    # test_production_activation_native_case_count below), so the
    # ROUND31 adds four activation telemetry assertions and one empty
    # checkpoint assertion: 344 + 57 + 5 = 406 controller. ROUND32
    # adds 23 operator-approval assertions, 13 migration assertions and
    # 14 service usability assertions: controller 429; total 3838.
    # This replaces the stale 289 + 40 + 3
    # = 332 formula, which predated the executed-count
    # reconciliation; it changes no production behaviour and no other
    # expectation. The Windows lane must still confirm 429 as the
    # OBSERVED runtime count (registry I-4) before any controller
    # pass claim.
    assert suites["controller"]["case_count"] == 429, (
        count,
        suites["controller"]["case_count"],
    )
    # ROUND33: eight candidate-to-confirmed producer assertions, 85 -> 93.
    assert suites["clock_producer"]["case_count"] == 108
    # Eleven identity-only build adoption checks live in clock_integration.
    assert suites["clock_integration"]["case_count"] == 112
    assert sum(spec["case_count"] for name, spec in suites.items() if name != "simple") == 3910
    assert "AZActivationDormantCases()" in text.split("string AZControllerCases()")[1]
