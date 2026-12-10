"""ROUND29 Item 3 — production activation monitor/startup tests.

Tests for ``src/az03_native/monitor_activation.py`` (Python-side
monitor view, pre-expiry alert, startup preflight, NONSECRET
sanitizer). These run on Linux; they are NEVER presented as
native/Windows/MT5 proof. The native monitor behaviors (live
Status/telemetry reads, Panel flow, Drive trust re-read, actual
monitor launch + liveness) are Windows-checklist items, not
covered here.

Fixture identifiers below (server/hash/id strings) appear ONLY as
inputs that must NOT survive sanitization — never as expected
outputs. No production key, trust pin, or activation evidence is
created here; the production pin stays EMPTY.
"""

import pytest

NOW = 1700000000
BUILD = "a" * 64
VERIFIER = "c" * 64


def view(**overrides):
    from az03_native.monitor_activation import monitor_view

    params = {
        "effective_live": False,
        "slot_installed": False,
        "latched": False,
        "staged": False,
        "expires_server": NOW + 3600,
        "now_server": NOW,
        "branch_operating": False,
        "lease_expires_server": NOW + 600,
    }
    params.update(overrides)
    return monitor_view(**params)


def startup(**overrides):
    from az03_native.monitor_activation import validate_startup

    params = {
        "binding_same": True,
        "config_confirmed": True,
        "build_same": True,
        "reference_same": True,
        "installer_identity_ok": True,
        "owner_held": True,
        "account_connected": True,
        "migration_phase": "imported_observe",
        "clock_ok": True,
    }
    params.update(overrides)
    return validate_startup(**params)


# -- activation state --------------------------------------------------------


def test_activation_state_matrix():
    from az03_native.monitor_activation import activation_state

    assert activation_state(False, False, False, NOW + 10, NOW) == "absent"
    assert activation_state(False, False, True, NOW + 10, NOW) == "staged"
    assert activation_state(True, False, False, NOW + 10, NOW) == "installed"
    assert activation_state(True, False, False, NOW, NOW) == "expired"
    assert activation_state(True, False, False, NOW - 1, NOW) == "expired"
    # Latch dominates even if a stale slot flag is still passed.
    assert activation_state(True, True, False, NOW + 10, NOW) == "latched"
    # Staged grants nothing: staged + installed cannot co-occur in
    # the native flow, but installed wins if both are passed.
    assert activation_state(True, False, True, NOW + 10, NOW) == "installed"


# -- clock health --------------------------------------------------------------


def test_clock_health_branches_and_guards():
    from az03_native.monitor_activation import clock_health

    ok = clock_health(True, NOW + 600, NOW, 1000, 500)
    assert ok == {
        "clock_branch": "operating",
        "seconds_to_lease_expiry": 600,
        "clock_ok": True,
        "clock_code": "",
    }
    legacy = clock_health(False, NOW + 600, NOW)
    assert legacy["clock_branch"] == "legacy"
    assert legacy["clock_ok"] is True
    # Boundaries pass: agreement 2000 ms, age 3000 ms.
    assert clock_health(True, NOW + 600, NOW, 2000, 3000)["clock_ok"] is True
    # One millisecond over either guard refuses with the same code.
    assert clock_health(True, NOW + 600, NOW, 2001, 500)["clock_code"] == (
        "operating_quote_stale"
    )
    assert clock_health(True, NOW + 600, NOW, 500, 3001)["clock_code"] == (
        "operating_quote_stale"
    )
    # Expired lease refuses with the lease code, not the quote code.
    expired = clock_health(True, NOW, NOW, 500, 500)
    assert expired["clock_code"] == "operating_lease_expired"
    assert expired["seconds_to_lease_expiry"] == 0
    # Operating branch without quote timings fails CLOSED.
    assert clock_health(True, NOW + 600, NOW)["clock_code"] == (
        "operating_quote_stale"
    )


# -- pre-expiry alert ------------------------------------------------------------


def test_pre_expiry_alert_threshold_is_caller_supplied():
    from az03_native.monitor_activation import pre_expiry_alert

    assert pre_expiry_alert(NOW + 90000, NOW, 86400) is None
    soon = pre_expiry_alert(NOW + 3600, NOW, 86400)
    assert soon == {"alert": "expiring_soon", "seconds_to_expiry": 3600}
    assert pre_expiry_alert(NOW, NOW, 86400)["alert"] == "expired"
    assert pre_expiry_alert(NOW - 5, NOW, 86400)["alert"] == "expired"
    with pytest.raises(ValueError):
        pre_expiry_alert(NOW + 3600, NOW, -1)


# -- NONSECRET sanitizer ---------------------------------------------------------


def test_sanitizer_drops_every_identifier_bearing_key_and_nested_value():
    from az03_native.monitor_activation import sanitize_diagnostic

    dirty = {
        "effective_mode": "Observe",
        "error_code": "activation_capability_expired",
        "seconds_to_expiry": 3600,
        "component_ready_count": 7,
        "binding": {"server": "fixture-server", "login": "123456"},
        "binding_server": "fixture-server",
        "activation_id": "fixture-capability-1",
        "evidence_id": "fixture-evidence-1",
        "build_hash": BUILD,
        "verifier_source_sha256": VERIFIER,
        "digest": "d" * 64,
        "path": "FILE_COMMON/owner/activation-capability.txt",
        "price": 12345.67,
        "ticket": 987654321,
        "setup_id": "setup-1",
        "review_key_id": "fixture-key-1",
        "secret": "never",
        "credential": "never",
        "nested": {"error_code": "x"},
        "codes": ["a", "b"],
    }
    clean = sanitize_diagnostic(dirty)
    assert clean == {
        "effective_mode": "Observe",
        "error_code": "activation_capability_expired",
        "seconds_to_expiry": 3600,
        "component_ready_count": 7,
    }
    for forbidden in (
        "fixture-server",
        "fixture-capability-1",
        BUILD,
        VERIFIER,
        "activation-capability.txt",
    ):
        assert forbidden not in str(clean.values())


def test_monitor_view_is_sanitized_by_construction_and_emits_no_ids():
    from az03_native.monitor_activation import sanitize_diagnostic

    result = view(
        effective_live=True,
        slot_installed=True,
        component_ready_count=9,
        component_waiting_count=1,
        component_blocked_count=0,
        position_count=2,
        daily_protection_ok=True,
        total_loss_protection_ok=True,
        exposure_ok=True,
        owner_held=True,
        account_connected=True,
        config_confirmed=True,
    )
    assert sanitize_diagnostic(result) == result
    assert result["effective_mode"] == "Live"
    assert result["activation_state"] == "installed"
    assert result["seconds_to_expiry"] == 3600
    blob = str(result.values())
    for forbidden in ("fixture-server", "fixture-capability-1", BUILD, VERIFIER):
        assert forbidden not in blob


def test_monitor_view_observe_default_reason_and_clock_failure_code():
    result = view()
    assert result["effective_mode"] == "Observe"
    assert result["error_code"] == "observe_release_pending"
    assert result["activation_state"] == "absent"
    failed = view(branch_operating=True, quote_agreement_ms=2500, quote_age_ms=100)
    assert failed["clock_ok"] is False
    assert failed["clock_code"] == "operating_quote_stale"
    assert failed["error_code"] == "operating_quote_stale"


# -- startup preflight -------------------------------------------------------------


def test_startup_ok_observe_without_activation_and_settled_phases():
    for phase in ("", "imported_observe", "committed_native"):
        result = startup(migration_phase=phase)
        assert result["decision"] == "ok", (phase, result)
        assert result["code"] == "" and result["warnings"] == []


def test_startup_refusals_carry_existing_codes_in_order():
    cases = (
        ({"binding_same": False}, "controller_binding_changed"),
        ({"config_confirmed": False}, "configuration_missing"),
        ({"build_same": False}, "configuration_build_or_binding"),
        ({"reference_same": False}, "configuration_build_or_binding"),
        ({"installer_identity_ok": False}, "configuration_build_or_binding"),
        ({"owner_held": False}, "owner_not_held"),
        ({"account_connected": False}, "broker_disconnected"),
        ({"migration_phase": "half_imported"}, "migration_checkpoint_conflict"),
        (
            {"clock_ok": False, "clock_code": "operating_service_source"},
            "operating_service_source",
        ),
        ({"clock_ok": False}, "clock_live_source_or_status"),
        (
            {"latched": True, "latch_reason": "activation_review_key_revoked"},
            "activation_review_key_revoked",
        ),
        (
            {
                "slot_installed": True,
                "expires_server": NOW,
                "now_server": NOW,
            },
            "activation_capability_expired",
        ),
    )
    for overrides, code in cases:
        result = startup(**overrides)
        assert result["decision"] == "refuse", (overrides, result)
        assert result["code"] == code, (overrides, result)


def test_startup_warns_never_refuses_on_staged_and_pre_expiry():
    staged = startup(staged=True)
    assert staged["decision"] == "warn"
    assert staged["code"] == ""
    assert staged["warnings"] == ["activation_not_confirmed:health_reason_only"]
    expiring = startup(
        slot_installed=True,
        expires_server=NOW + 3600,
        now_server=NOW,
        warn_before_seconds=86400,
    )
    assert expiring["decision"] == "warn"
    assert expiring["warnings"] == ["pre_expiry"]
    far = startup(
        slot_installed=True,
        expires_server=NOW + 90000,
        now_server=NOW,
        warn_before_seconds=86400,
    )
    assert far["decision"] == "ok"
    # Refusal dominates warning: staged + broken binding refuses.
    both = startup(staged=True, binding_same=False)
    assert both["decision"] == "refuse"
    assert both["code"] == "controller_binding_changed"
