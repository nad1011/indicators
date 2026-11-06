"""ROUND29 Item 2 — production activation (Python mirror tests).

Mirrors the NEW native production layer in
``mt5/Include/AZ03/Activation.mqh`` and the Controller-side state
machine in ``mt5/Include/AZ03/Controller.mqh`` (review + confirm +
revoke + once-per-Drive trust re-read + production predicate). These
tests run on Linux because native suites cannot run here; they are
NEVER presented as native/Windows/MT5 proof. Native cases live in
``mt5/Tests/AZ03/ControllerCases.mqh`` (AZProductionActivationCases)
and are UNCOMPILED on Linux.

Fixture key warning: ``fixture-key-1`` below is a TEST-ONLY identifier
matched against revoked lists. It is NOT a production key, it is never
pinned into ``observe.TRUSTED_REVIEW_KEYS``, and no private key
material appears in this file. The production pin stays EMPTY.

Every new assertion here must FAIL if the property it checks is
removed: refusal tests assert the exact refusal code, acceptance
tests assert Live is False at every step before the final Confirm,
and latch tests assert Observe is retained after each restore.
"""

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]

BUILD = "a" * 64
REFERENCE = "b" * 64
VERIFIER = "c" * 64
VERIFIER2 = "d" * 64
NOW = 1700000000
BINDING = {
    "server": "fixture-server",
    "login": "123456",
    "symbol": "NAS100",
    "magic": "9713",
}
EXPECTED = {
    "binding": BINDING,
    "config_id": "native-fixture-config",
    "config_version": "v1",
    "build_hash": BUILD,
    "reference_hash": REFERENCE,
    "owner_generation": 7,
}


def cap(**overrides):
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


def trust(**overrides):
    """Build a trust file text. revoked_keys / revoked_caps are lists;
    verifier / first_line / extra_lines override the defaults."""
    first = overrides.get("first_line", "az03-activation-trust-v1")
    verifier = overrides.get("verifier", VERIFIER)
    lines = [first]
    if verifier is not None:
        lines.append(f"verifier_source_sha256={verifier}")
    for key_id in overrides.get("revoked_keys", []):
        lines.append(f"revoked_key_id={key_id}")
    for cap_id in overrides.get("revoked_caps", []):
        lines.append(f"revoked_capability_id={cap_id}")
    lines.extend(overrides.get("extra_lines", []))
    return "\n".join(lines) + "\n"


def fresh():
    from az03_native.activation import ProductionActivation

    return ProductionActivation()


_DEFAULT = object()


def review(pa, capability=None, trust_text=_DEFAULT, **kwargs):
    params = {
        "tester": False,
        "held": True,
        "expected": EXPECTED,
        "now_server": NOW,
        "source_bound": True,
    }
    params.update(kwargs)
    return pa.review(
        cap() if capability is None else capability,
        trust() if trust_text is _DEFAULT else trust_text,
        **params,
    )


def confirm(pa, trust_text=_DEFAULT, **kwargs):
    params = {"expected": EXPECTED, "now_server": NOW, "source_bound": True}
    params.update(kwargs)
    return pa.confirm(
        trust_text=trust() if trust_text is _DEFAULT else trust_text, **params
    )


def live_kwargs(**overrides):
    params = {
        "server_epoch": NOW,
        "requested_live": True,
        "clock_ok": True,
        "clock_code": "",
    }
    params.update(overrides)
    return params


def assert_refused(result, code):
    assert result["status"] == "failed", result
    assert any(code in reason for reason in result["reasons"]), result


def assert_live(pa, **kwargs):
    live, reason = pa.effective_live(**live_kwargs(**kwargs))
    assert live is True, (live, reason)
    assert reason == ""


def assert_observe(pa, reason_code=None, **kwargs):
    live, reason = pa.effective_live(**live_kwargs(**kwargs))
    assert live is False, (live, reason)
    if reason_code is not None:
        assert reason == reason_code, (reason, reason_code)
    return reason


# -- trust parser ------------------------------------------------------------


def test_trust_valid_crlf_and_set_semantics():
    from az03_native.activation import parse_trust

    parsed = parse_trust(trust())
    assert parsed["status"] == "passed"
    assert parsed["details"]["verifier_source_sha256"] == VERIFIER
    assert parsed["details"]["revoked_key_ids"] == []
    crlf = trust().replace("\n", "\r\n")
    assert parse_trust(crlf)["status"] == "passed"
    dup = trust(revoked_keys=["k1", "k1"], revoked_caps=["c1", "c1"])
    parsed = parse_trust(dup)
    assert parsed["status"] == "passed"
    assert parsed["details"]["revoked_key_ids"] == ["k1"]
    assert parsed["details"]["revoked_capability_ids"] == ["c1"]


def test_trust_ordering_unknown_hex_and_empty_refuse_as_malformed():
    from az03_native.activation import parse_trust

    before = (
        "az03-activation-trust-v1\nrevoked_key_id=k1\n"
        f"verifier_source_sha256={VERIFIER}\n"
    )
    assert_refused(parse_trust(before), "activation_trust_malformed")
    second = trust() + f"verifier_source_sha256={VERIFIER}\n"
    assert_refused(parse_trust(second), "activation_trust_malformed")
    assert_refused(
        parse_trust(trust(extra_lines=["surprise=yes"])),
        "activation_trust_malformed",
    )
    assert_refused(
        parse_trust(trust(verifier="not-hex")), "activation_trust_malformed"
    )
    assert_refused(
        parse_trust(trust(revoked_keys=[""])), "activation_trust_malformed"
    )
    assert_refused(
        parse_trust(trust(first_line="az03-activation-trust-v2")),
        "activation_trust_malformed",
    )
    assert_refused(parse_trust(trust(verifier=None)), "activation_trust_malformed")
    blank_middle = (
        f"az03-activation-trust-v1\nverifier_source_sha256={VERIFIER}\n\n"
        "revoked_key_id=k1\n"
    )
    assert_refused(parse_trust(blank_middle), "activation_trust_malformed")


def test_trust_whitespace_mirrors_capability_reader_exactly():
    """Ruling N-4: only a single trailing CR is stripped. A trailing
    space stays part of the value and fails the hex64 check; a
    leading space in a revoked id is part of that id, not trimmed."""
    from az03_native.activation import parse_trust

    spaced_verifier = (
        f"az03-activation-trust-v1\nverifier_source_sha256={VERIFIER} \n"
    )
    assert_refused(parse_trust(spaced_verifier), "activation_trust_malformed")
    spaced_id = trust(revoked_keys=[" k1"])
    parsed = parse_trust(spaced_id)
    assert parsed["status"] == "passed"
    assert parsed["details"]["revoked_key_ids"] == [" k1"]


# -- review refusals -----------------------------------------------------------


def test_review_refused_without_valid_evidence():
    pa = fresh()
    assert_refused(review(pa, trust_text=None), "activation_trust_missing")
    assert_refused(review(pa, capability=""), "activation_capability_missing")
    assert_refused(
        review(pa, trust_text="garbage\n"), "activation_trust_malformed"
    )


def test_review_refused_with_forged_or_tampered_evidence():
    pa = fresh()
    assert_refused(
        review(pa, capability=cap(binding_server="other-server")),
        "activation_binding_mismatch",
    )
    assert_refused(
        review(pa, capability=cap(build_hash=VERIFIER2)),
        "activation_build_mismatch",
    )
    assert_refused(
        review(pa, capability=cap(verifier_source_sha256=VERIFIER2)),
        "activation_verifier_mismatch",
    )
    assert_refused(
        review(pa, capability=cap(certificate_status="failed")),
        "activation_certificate_not_passed",
    )
    assert_refused(
        review(pa, capability=cap(live_activation_allowed="false")),
        "activation_not_allowed",
    )


def test_review_refused_with_expired_evidence():
    pa = fresh()
    assert_refused(
        review(pa, capability=cap(expires_server=str(NOW))),
        "activation_capability_expired",
    )


def test_review_refused_on_account_config_build_mismatch():
    pa = fresh()
    assert_refused(
        review(pa, capability=cap(config_id="other-config")),
        "activation_config_mismatch",
    )
    assert_refused(
        review(pa, capability=cap(owner_generation="8")),
        "activation_generation_mismatch",
    )
    assert_refused(
        review(pa, capability=cap(review_max_age_days="91")),
        "activation_review_age_invalid",
    )


def test_review_refused_on_unbound_source_overlong_window_and_bad_id():
    pa = fresh()
    assert_refused(
        review(pa, source_bound=False), "operating_source_unbound"
    )
    assert_refused(
        review(pa, capability=cap(expires_server=str(NOW + 8 * 86400))),
        "activation_validity_window",
    )
    assert review(pa, capability=cap(expires_server=str(NOW + 7 * 86400)))[
        "status"
    ] == "passed"
    for bad_id in ("bad/id", "a" * 129, "a b", "bad:id"):
        pa = fresh()
        assert_refused(
            review(pa, capability=cap(id=bad_id)),
            "activation_capability_malformed",
        )
        pa = fresh()
        assert_refused(
            review(pa, capability=cap(evidence_id=bad_id)),
            "activation_capability_malformed",
        )
    # An empty id never reaches the id-form check: the existing
    # reader refuses it first as a missing field (unchanged order).
    pa = fresh()
    assert_refused(
        review(pa, capability=cap(id="")), "activation_capability_missing_field"
    )
    pa = fresh()
    assert_refused(
        review(pa, capability=cap(evidence_id="")),
        "activation_capability_missing_field",
    )
    pa = fresh()
    assert review(pa, capability=cap(id="a" * 128))["status"] == "passed"


def test_review_refused_in_tester_and_without_ownership():
    pa = fresh()
    assert_refused(review(pa, tester=True), "activation_mode_mismatch")
    assert_refused(review(pa, held=False), "owner_not_held")


def test_review_refused_on_revoked_key_or_capability():
    pa = fresh()
    assert_refused(
        review(pa, trust_text=trust(revoked_keys=["fixture-key-1"])),
        "activation_review_key_revoked",
    )
    pa = fresh()
    assert_refused(
        review(pa, trust_text=trust(revoked_caps=["fixture-capability-1"])),
        "activation_capability_revoked",
    )


# -- staging / confirm ---------------------------------------------------------


def install(pa, **kwargs):
    assert review(pa, **kwargs)["status"] == "passed"
    result = confirm(pa, **kwargs)
    assert result["status"] == "passed", result
    return result


def test_staged_without_confirm_grants_nothing_and_health_reason_is_not_a_code():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_observe(pa, "observe_release_pending")
    # C3: the release health reason while staged is
    # activation_not_confirmed — a HEALTH REASON ONLY, never raised
    # as a refusal code (it appears in no refusal path below).
    assert pa.release_reason(False) == "activation_not_confirmed"
    assert pa.staged is not None and pa.slot is None


def test_accepted_only_with_complete_valid_confirm_and_full_hash_attestation():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert pa.staged["preview"].count(VERIFIER) == 1
    assert VERIFIER in pa.staged["preview"]
    result = confirm(pa)
    assert result["status"] == "passed"
    journal = result["details"]["journal"]
    assert journal["compared_verifier_hash"] == VERIFIER
    assert journal["trust_comparison_attested"] is True
    assert_live(pa)
    assert pa.release_reason(True) == "fixture-capability-1"


def test_confirm_past_60s_refuses_and_drops_staging():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(
        confirm(pa, now_server=NOW + 61), "control_unconfirmed_or_expired"
    )
    assert pa.staged is None and pa.slot is None
    assert_observe(pa, "observe_release_pending")


def test_confirm_mismatched_activation_id_refuses_and_drops_both_halves():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(
        confirm(pa, activation_id="other-id"), "control_unconfirmed_or_expired"
    )
    assert pa.staged is None and pa.slot is None


def test_confirm_revalidation_failure_drops_both_halves():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(
        confirm(pa, trust_text=trust(revoked_caps=["fixture-capability-1"])),
        "activation_capability_revoked",
    )
    assert pa.staged is None and pa.slot is None
    pa = fresh()
    assert review(pa)["status"] == "passed"
    changed = dict(EXPECTED)
    changed["binding"] = dict(BINDING, server="other-server")
    assert_refused(
        confirm(pa, expected=changed), "activation_binding_mismatch"
    )
    assert pa.staged is None and pa.slot is None
    # ROUND29 Item 3 (Item 2 review I-1): Confirm revalidation
    # returns the SPECIFIC native code per field, never a grouped
    # code. Each case below changes exactly one live-state input.
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(
        confirm(pa, trust_text=trust(verifier=VERIFIER2)),
        "activation_verifier_mismatch",
    )
    assert pa.staged is None and pa.slot is None
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(
        confirm(pa, trust_text=trust(revoked_keys=["fixture-key-1"])),
        "activation_review_key_revoked",
    )
    assert pa.staged is None and pa.slot is None
    pa = fresh()
    assert review(pa, capability=cap(expires_server=str(NOW + 30)))["status"] == "passed"
    assert_refused(
        confirm(pa, now_server=NOW + 31), "activation_capability_expired"
    )
    assert pa.staged is None and pa.slot is None
    pa = fresh()
    assert review(pa)["status"] == "passed"
    assert_refused(confirm(pa, source_bound=False), "operating_source_unbound")
    assert pa.staged is None and pa.slot is None


def test_cancel_drops_staging():
    pa = fresh()
    assert review(pa)["status"] == "passed"
    pa.cancel()
    assert pa.staged is None
    assert_refused(confirm(pa), "control_unconfirmed_or_expired")


def test_second_install_while_active_refuses_until_revoke():
    pa = fresh()
    install(pa)
    assert_live(pa)
    assert_refused(review(pa), "activation_already_active")
    assert_live(pa)
    assert pa.revoke()["status"] == "passed"
    assert_observe(pa, "observe_release_pending")
    install(pa)
    assert_live(pa)


def test_stale_clock_refuses_and_legacy_failure_does_not_veto_operating():
    """R7d in mirror form: the predicate takes clock_ok from the
    SELECTED branch only; a legacy failure alongside a valid
    operating authorization is not an input to this function at all
    (the selector, not an OR-fallback, decides which clock counts)."""
    pa = fresh()
    install(pa)
    assert_observe(pa, "operating_service_source", clock_ok=False,
                   clock_code="operating_service_source")
    assert_observe(pa, "clock_live_expired", clock_ok=False,
                   clock_code="clock_live_expired")
    assert_live(pa, clock_ok=True)


def test_clock_selector_r7a_to_r7d():
    from az03_native.activation import clock_branch_operating

    # R7a: v1 snapshot WITH a committed checkpoint still selects
    # operating (checkpoint alone holds the branch) — so the
    # operating branch refuses with operating_service_source and
    # the fresh legacy clock never rescues it.
    assert clock_branch_operating(False, True) is True
    pa = fresh()
    install(pa)
    assert_observe(pa, "operating_service_source", clock_ok=False,
                   clock_code="operating_service_source")
    # R7b: restart case — frame present, checkpoint absent — selects
    # operating and fails on the m_operating_present conjunct until
    # Timer adoption (modelled here as clock_ok=False while the
    # branch is operating-selected).
    assert clock_branch_operating(True, False) is True
    # R7c: pure legacy — no frame, no checkpoint — selects legacy.
    assert clock_branch_operating(False, False) is False
    # R7d: pure operating — frame + checkpoint — selects operating.
    assert clock_branch_operating(True, True) is True


# -- expiry / revocation / latch ------------------------------------------------


def test_expiry_flips_to_observe_without_latching_and_without_force_close():
    pa = fresh()
    install(pa)
    assert pa.latched is False
    assert_observe(
        pa, "activation_capability_expired", server_epoch=NOW + 3600
    )
    assert pa.latched is False
    assert pa.slot is not None  # expiry does not clear the slot; E2 flip only


def test_revoke_then_restore_old_trust_still_observe():
    pa = fresh()
    install(pa)
    assert pa.revoke()["details"]["revoked_id"] == "fixture-capability-1"
    assert pa.latched is False  # explicit Revoke never sets the latch
    assert pa.drive_trust_reread(trust()) == ""
    assert_observe(pa, "observe_release_pending")
    # A leftover un-consumed capability file stages nothing by
    # itself; only a fresh Review+Confirm re-enables.
    assert pa.slot is None
    install(pa)
    assert_live(pa)


def test_revoke_reachable_without_staged_capability_and_noop_when_none_active():
    pa = fresh()
    assert pa.revoke()["details"]["revoked_id"] == "none"
    install(pa)
    assert pa.revoke()["details"]["revoked_id"] == "fixture-capability-1"
    assert pa.revoke()["details"]["revoked_id"] == "none"


def test_revocation_latches_and_restore_never_reenables():
    pa = fresh()
    install(pa)
    flip = pa.drive_trust_reread(trust(revoked_keys=["fixture-key-1"]))
    assert flip == "activation_review_key_revoked"
    assert pa.slot is None and pa.latched is True
    assert_observe(pa, "activation_review_key_revoked")
    # Restore the byte-identical pre-revocation trust file: still Observe.
    assert pa.drive_trust_reread(trust()) == ""
    assert pa.latched is True and pa.slot is None
    assert_observe(pa, "activation_review_key_revoked")
    assert pa.release_reason(False) == "activation_review_key_revoked"


def test_capability_revocation_and_verifier_change_latch_like_key_revocation():
    for trust_text, code in (
        (trust(revoked_caps=["fixture-capability-1"]), "activation_capability_revoked"),
        (trust(verifier=VERIFIER2), "activation_verifier_mismatch"),
    ):
        pa = fresh()
        install(pa)
        assert pa.drive_trust_reread(trust_text) == code
        assert pa.drive_trust_reread(trust()) == ""
        assert pa.latched is True
        assert_observe(pa, code)


def test_trust_loss_and_failed_reread_latch_and_good_file_does_not_clear():
    for missing_or_bad in (None, "az03-activation-trust-v1\nverifier_source_sha256=nope\n"):
        pa = fresh()
        install(pa)
        flip = pa.drive_trust_reread(missing_or_bad)
        assert flip in ("activation_trust_missing", "activation_trust_malformed")
        assert pa.latched is True and pa.slot is None
        assert pa.drive_trust_reread(trust()) == ""
        assert pa.latched is True
        assert_observe(pa, flip)


def test_pre_activation_trust_loss_never_latches():
    pa = fresh()
    assert pa.drive_trust_reread(None) == ""
    assert pa.latched is False
    assert pa.drive_trust_reread("garbage\n") == ""
    assert pa.latched is False
    install(pa)
    assert_live(pa)


def test_only_fresh_install_reenables_after_latch_rul_l1_clearing_path():
    pa = fresh()
    install(pa)
    assert pa.drive_trust_reread(trust(revoked_keys=["fixture-key-1"])) != ""
    assert pa.latched is True
    # Fresh P3 + C1-C3 staged WHILE latched: staging is allowed.
    assert review(pa)["status"] == "passed"
    assert pa.staged["latched_at_stage"] is True
    assert confirm(pa)["status"] == "passed"
    assert pa.latched is False and pa.latch_reason == ""
    assert_live(pa)


def test_rul_l1_latch_change_since_staging_refuses():
    """The latch-change guard, exercised directly: in the normal
    single-stage flow the latch cannot change between stage and
    confirm (install is refused while a slot is active, and the
    latch fires only while a slot is installed), so the guard is
    driven here by the staged record itself — exactly what RUL-L1
    requires the implementation to store and evaluate."""
    pa = fresh()
    assert review(pa)["status"] == "passed"
    pa.latched = True
    pa.latch_reason = "activation_review_key_revoked"
    assert_refused(confirm(pa), "control_unconfirmed_or_expired")
    assert pa.staged is None and pa.slot is None
    # The reverse change (staged while latched, latch cleared by
    # another path before Confirm) refuses the same way.
    pa = fresh()
    install(pa)
    assert pa.drive_trust_reread(trust(revoked_keys=["fixture-key-1"])) != ""
    assert review(pa)["status"] == "passed"
    pa.latched = False
    pa.latch_reason = ""
    assert_refused(confirm(pa), "control_unconfirmed_or_expired")
    assert pa.staged is None


def test_restart_clears_slot_and_latch():
    pa = fresh()
    install(pa)
    assert pa.drive_trust_reread(trust(revoked_keys=["fixture-key-1"])) != ""
    assert pa.latched is True
    restarted = fresh()  # process restart: fresh process memory
    assert restarted.slot is None and restarted.latched is False
    assert_observe(restarted, "observe_release_pending")


def test_revoke_does_not_clear_latch():
    pa = fresh()
    install(pa)
    assert pa.drive_trust_reread(trust(revoked_keys=["fixture-key-1"])) != ""
    assert pa.revoke()["details"]["revoked_id"] == "none"
    assert pa.latched is True
    assert_observe(pa, "activation_review_key_revoked")


# -- predicate unit checks + code closure + registry ---------------------------


def test_production_predicate_reason_order_and_window_scope():
    from az03_native.activation import production_live_evaluate

    base = {
        "slot_installed": True,
        "verified": True,
        "id": "fixture-capability-1",
        "evidence_id": "fixture-evidence-1",
        "latched": False,
        "latched_reason": "",
        "binding_same": True,
        "config_same": True,
        "build_same": True,
        "reference_same": True,
        "generation_same": True,
        "owner_held": True,
        "server_epoch": NOW,
        "expires_server": NOW + 3600,
        "key_revoked": False,
        "capability_revoked": False,
        "trust_present": True,
        "trust_verifier": VERIFIER,
        "slot_verifier": VERIFIER,
        "requested_live": True,
        "config_confirmed": True,
        "poisoned": False,
        "runtime_ready": True,
        "waiting_account": False,
        "account_connected": True,
        "clock_ok": True,
        "clock_code": "",
        "currency_ok": True,
        "margin_ok": True,
    }
    assert production_live_evaluate(**base) == (True, "")
    # The 7-day window is an INSTALL gate only: a slot already
    # installed with a longer remaining life still evaluates Live.
    long_life = dict(base, expires_server=NOW + 8 * 86400)
    assert production_live_evaluate(**long_life) == (True, "")
    for override, code in (
        ({"verified": False}, "activation_capability_malformed"),
        ({"binding_same": False}, "activation_binding_mismatch"),
        ({"config_same": False}, "activation_config_mismatch"),
        ({"build_same": False}, "activation_build_mismatch"),
        ({"reference_same": False}, "activation_reference_mismatch"),
        ({"generation_same": False}, "activation_generation_mismatch"),
        ({"owner_held": False}, "owner_not_held"),
        ({"trust_present": False}, "activation_trust_missing"),
        ({"config_confirmed": False}, "configuration_missing"),
        ({"poisoned": True}, "controller_storage_or_startup"),
        ({"currency_ok": False}, "controller_binding_changed"),
    ):
        merged = dict(base, **override)
        assert production_live_evaluate(**merged) == (False, code), override


def test_no_new_refusal_code_beyond_the_ratified_set():
    """Design 3.8 closure: every code the production mirror can
    return must be an existing code or a ratified new code, plus
    the existing Apply-guard code. activation_not_confirmed must
    never appear as a refusal code."""
    allowed = {
        "activation_capability_missing",
        "activation_capability_version",
        "activation_capability_malformed",
        "activation_capability_missing_field",
        "activation_revoked_type",
        "activation_binding_invalid",
        "activation_binding_mismatch",
        "activation_config_mismatch",
        "activation_build_invalid",
        "activation_build_mismatch",
        "activation_reference_invalid",
        "activation_reference_mismatch",
        "activation_generation_invalid",
        "activation_generation_mismatch",
        "activation_expires_invalid",
        "activation_capability_expired",
        "activation_certificate_not_passed",
        "activation_not_allowed",
        "activation_review_age_invalid",
        "activation_review_key_revoked",
        "activation_trust_missing",
        "activation_verifier_invalid",
        "activation_verifier_mismatch",
        "owner_not_held",
        "control_unconfirmed_or_expired",
        "configuration_missing",
        "controller_storage_or_startup",
        "controller_binding_changed",
        "clock_live_source_or_status",
        "operating_service_source",
        "clock_live_expired",
        "observe_release_pending",
        # Ratified new codes (design 3.8):
        "activation_mode_mismatch",
        "activation_trust_malformed",
        "activation_capability_revoked",
        "activation_already_active",
        "operating_source_unbound",
        "activation_validity_window",
    }
    seen = set()
    probes = []
    pa = fresh()
    probes.append(review(pa, trust_text=None))
    probes.append(review(pa, capability=""))
    probes.append(review(pa, capability=cap(id="bad/id")))
    probes.append(review(pa, source_bound=False))
    probes.append(review(pa, tester=True))
    probes.append(review(pa, held=False))
    probes.append(review(pa, trust_text=trust(revoked_keys=["fixture-key-1"])))
    probes.append(review(pa, trust_text=trust(revoked_caps=["fixture-capability-1"])))
    probes.append(review(pa, trust_text="garbage\n"))
    probes.append(
        review(pa, capability=cap(expires_server=str(NOW + 8 * 86400)))
    )
    pa = fresh()
    install(pa)
    probes.append(review(pa))
    # ROUND29 Item 3 (Item 2 review I-1): the closure probes MUST
    # exercise the Confirm revalidation path, not only Review. The
    # old probe set never reached confirm(), so the mirror's grouped
    # confirm code was never in `seen` and the subset assertion
    # passed vacuously for it. Each probe below changes exactly one
    # live-state input between Review and Confirm and must fail
    # with the SPECIFIC native code (non-vacuity: the expected code
    # is asserted per probe, not only collected).
    confirm_probes = []
    pa = fresh()
    assert review(pa)["status"] == "passed"
    confirm_probes.append(
        (confirm(pa, trust_text=trust(revoked_caps=["fixture-capability-1"])),
         "activation_capability_revoked")
    )
    pa = fresh()
    assert review(pa)["status"] == "passed"
    confirm_probes.append(
        (confirm(pa, trust_text=trust(revoked_keys=["fixture-key-1"])),
         "activation_review_key_revoked")
    )
    pa = fresh()
    assert review(pa)["status"] == "passed"
    confirm_probes.append(
        (confirm(pa, trust_text=trust(verifier=VERIFIER2)),
         "activation_verifier_mismatch")
    )
    pa = fresh()
    assert review(pa)["status"] == "passed"
    changed = dict(EXPECTED)
    changed["binding"] = dict(BINDING, server="other-server")
    confirm_probes.append(
        (confirm(pa, expected=changed), "activation_binding_mismatch")
    )
    for field, value, code in (
        ("config_id", "other-config", "activation_config_mismatch"),
        ("build_hash", VERIFIER2, "activation_build_mismatch"),
        ("reference_hash", VERIFIER2, "activation_reference_mismatch"),
        ("owner_generation", 8, "activation_generation_mismatch"),
    ):
        pa = fresh()
        assert review(pa)["status"] == "passed"
        changed = dict(EXPECTED, **{field: value})
        confirm_probes.append((confirm(pa, expected=changed), code))
    pa = fresh()
    assert review(pa, capability=cap(expires_server=str(NOW + 30)))["status"] == "passed"
    confirm_probes.append(
        (confirm(pa, now_server=NOW + 31), "activation_capability_expired")
    )
    pa = fresh()
    assert review(pa)["status"] == "passed"
    confirm_probes.append(
        (confirm(pa, source_bound=False), "operating_source_unbound")
    )
    for probe, code in confirm_probes:
        assert_refused(probe, code)
        probes.append(probe)
    # Note (not a gap in the test): the Confirm id-form and window
    # codes are unreachable through staged-record inputs — a staged
    # record already passed both at Review, and the window only
    # shrinks as now_server advances within the 60 s Confirm window
    # (a backward now_server hits the 60 s guard first). Both codes
    # ARE probed through Review (bad id above, 8-day window above).
    for probe in probes:
        for reason in probe["reasons"]:
            seen.add(reason.split(":", 1)[0])
    assert "activation_not_confirmed" not in seen
    assert "activation_capability_mismatch" not in seen
    assert seen <= allowed, seen - allowed


def test_native_production_case_count_matches_suites_json():
    text = (ROOT / "mt5/Tests/AZ03/ControllerCases.mqh").read_text()
    start = text.index("void AZProductionActivationCases()")
    end = text.index("\n}\n", start) + len("\n}\n")
    body = text[start:end]
    count = body.count("AZAssert(")
    names = [
        name
        for name in __import__("re").findall(r',"(production_[a-z0-9_]+)"', body)
    ]
    assert count == 57, count
    assert len(names) == 57 and len(set(names)) == 57
    assert "AZProductionActivationCases();" in text.split(
        "string AZControllerCases()"
    )[1]
    suites = json.loads(
        (ROOT / "mt5/Tests/AZ03/suites.json").read_text()
    )
    # ROUND31: 406 controller. ROUND32: +23 operator controller,
    # +13 migration and +14 service usability assertions.
    assert suites["controller"]["case_count"] == 429
    # ROUND33: +8 producer handoff assertions; controller is unchanged.
    assert suites["clock_producer"]["case_count"] == 108
    assert suites["clock_integration"]["case_count"] == 112
    assert sum(spec["case_count"] for name, spec in suites.items() if name != "simple") == 3910
