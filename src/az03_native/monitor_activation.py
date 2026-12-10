"""ROUND29 Item 3 — production activation monitor/startup preflight.

Python-side monitor logic for the production activation path. This
module is READ-ONLY and grants nothing: it never activates, confirms,
revokes, writes to the owner home, places orders, or reads a
capability/trust file. It mirrors, on Linux, the monitor view the
operator needs on Windows:

* what the native Controller already publishes per Drive — the
  ``release`` Status (live id / ``activation_not_confirmed`` health
  reason / specific production reason / ``observe_release_pending``),
  the branch-mapped ``clock`` Status (operating lease id or legacy
  proof id), the ``account`` / ``configuration`` Statuses, and
  ``RefreshReadiness`` branch-mapped clock telemetry — and
* design section 3.7 steps 7–8 (EffectiveLive + health release =
  ready, then a read-only monitor attached to the telemetry root
  with a pre-expiry alert).

What it is NOT: it is not the native monitor, not a terminal
behavior, and not native/Windows/MT5 proof. Anything that requires
a production terminal (reading live Status/telemetry, the Panel
Review/Confirm itself, the Drive trust re-read, the actual monitor
launch and liveness observation) is specified-for-Windows in the
Item 3 report and checklist, not implemented here.

NONSECRET rule (task (a)(iii)): every output of this module is a
flat dict of enums, booleans, counts, durations, and error codes
ONLY. No binding, payload, digest, path, price, ticket, setup id,
key, or credential may appear in any output. ``sanitize_diagnostic``
enforces the key allowlist and drops every non-scalar value, so a
caller that feeds it identifier-bearing data gets the identifiers
removed, not passed through. The native release Status already
carries the active activation id per design C5; this module adds
no identifier channel of its own (activation presence is a
boolean, ids are never emitted).

Guard values (unchanged, design section 1.4): quote agreement
2000 ms, quote staleness 3000 ms. The pre-expiry warning threshold
is a CALLER-SUPPLIED operator choice (``warn_before_seconds``),
not a ratified guard: no threshold value is blessed here, and the
Windows checklist requires the operator to record the chosen
threshold before relying on the alert.
"""

QUOTE_AGREEMENT_MS = 2000
QUOTE_STALENESS_MS = 3000

# Migration phases the native code assigns (Migration.mqh): a
# checkpoint is either imported-observe or committed-native; an
# empty phase means no migration checkpoint exists. Any other phase
# string at startup means unsettled migration state.
SETTLED_MIGRATION_PHASES = ("", "imported_observe", "committed_native")

# Allowlisted diagnostic keys. Anything else — binding fields,
# ids, hashes, digests, paths, prices, tickets, keys, secrets —
# is dropped by sanitize_diagnostic.
_ALLOWED_KEYS = frozenset(
    {
        "effective_mode",
        "activation_state",
        "clock_branch",
        "clock_ok",
        "clock_code",
        "owner_held",
        "account_connected",
        "config_confirmed",
        "latched",
        "staged",
        "slot_installed",
        "seconds_to_expiry",
        "seconds_to_lease_expiry",
        "quote_agreement_ms",
        "quote_age_ms",
        "component_ready_count",
        "component_waiting_count",
        "component_blocked_count",
        "position_count",
        "daily_protection_ok",
        "total_loss_protection_ok",
        "exposure_ok",
        "error_code",
        "decision",
        "alert",
    }
)


def sanitize_diagnostic(diagnostic):
    """Return only the NONSECRET subset of a diagnostic dict.

    Keeps allowlisted keys with scalar (bool/int/float/str/None)
    values; drops every other key and every dict/list value. A
    caller must still only put codes/counts/timings into the
    allowlisted keys — the sanitizer enforces the key set, not
    the provenance of a string value.
    """
    clean = {}
    for key, value in diagnostic.items():
        if key not in _ALLOWED_KEYS:
            continue
        if value is None or isinstance(value, (bool, int, float, str)):
            clean[key] = value
    return clean


def activation_state(slot_installed, latched, staged, expires_server, now_server):
    """Activation state enum for the monitor view.

    ``latched`` dominates (a latched slot is always cleared in the
    same Drive, design T4/E7); an installed slot whose expiry has
    passed is ``expired`` (expiry flips to Observe without
    clearing the slot, E2); ``staged`` grants nothing (C3).
    """
    if latched:
        return "latched"
    if slot_installed:
        if now_server >= expires_server:
            return "expired"
        return "installed"
    if staged:
        return "staged"
    return "absent"


def clock_health(
    branch_operating,
    lease_expires_server,
    now_server,
    quote_agreement_ms=None,
    quote_age_ms=None,
):
    """Clock/calendar health for the monitor view.

    Returns branch, seconds to lease expiry (None when the caller
    supplies no lease expiry), ok flag, and failing code. Guards:
    lease expiry -> ``operating_lease_expired``; quote age above
    3000 ms or agreement above 2000 ms -> ``operating_quote_stale``
    (design section 1.4 maps both failures to that code). On the
    operating branch, missing quote timings fail CLOSED (freshness
    unproven); the legacy branch has no quote-pair concept, so it
    ignores them.
    """
    branch = "operating" if branch_operating else "legacy"
    seconds_to_lease = None
    if lease_expires_server is not None:
        seconds_to_lease = lease_expires_server - now_server
    if seconds_to_lease is not None and seconds_to_lease <= 0:
        return {
            "clock_branch": branch,
            "seconds_to_lease_expiry": seconds_to_lease,
            "clock_ok": False,
            "clock_code": "operating_lease_expired",
        }
    if branch_operating:
        if quote_age_ms is None or quote_agreement_ms is None:
            return {
                "clock_branch": branch,
                "seconds_to_lease_expiry": seconds_to_lease,
                "clock_ok": False,
                "clock_code": "operating_quote_stale",
            }
        if quote_age_ms > QUOTE_STALENESS_MS or quote_agreement_ms > QUOTE_AGREEMENT_MS:
            return {
                "clock_branch": branch,
                "seconds_to_lease_expiry": seconds_to_lease,
                "clock_ok": False,
                "clock_code": "operating_quote_stale",
            }
    return {
        "clock_branch": branch,
        "seconds_to_lease_expiry": seconds_to_lease,
        "clock_ok": True,
        "clock_code": "",
    }


def pre_expiry_alert(expires_server, now_server, warn_before_seconds):
    """Pre-expiry alert (design section 3.7 step 8 mitigation).

    Returns None while expiry is further away than the caller's
    threshold, ``expiring_soon`` inside it, and ``expired`` once
    expiry has passed — the point at which the mode flips to
    Observe and open positions are unmanaged except by
    broker-side protection (J4). The threshold is an operator
    choice, not a guard; a negative threshold raises instead of
    silently disabling the alert.
    """
    if warn_before_seconds < 0:
        raise ValueError("warn_before_seconds must be non-negative")
    seconds = expires_server - now_server
    if seconds <= 0:
        return {"alert": "expired", "seconds_to_expiry": seconds}
    if seconds <= warn_before_seconds:
        return {"alert": "expiring_soon", "seconds_to_expiry": seconds}
    return None


def monitor_view(
    *,
    effective_live,
    slot_installed,
    latched,
    staged,
    expires_server,
    now_server,
    branch_operating,
    lease_expires_server,
    quote_agreement_ms=None,
    quote_age_ms=None,
    owner_held=None,
    account_connected=None,
    config_confirmed=None,
    component_ready_count=None,
    component_waiting_count=None,
    component_blocked_count=None,
    position_count=None,
    daily_protection_ok=None,
    total_loss_protection_ok=None,
    exposure_ok=None,
    error_code="",
):
    """NONSECRET monitor view: enums, booleans, counts, durations,
    and one error code. No identifiers are emitted.

    ``error_code`` is the caller's first failing code (the Drive
    release reason on the terminal); when Live is false and no
    code is supplied it defaults to the pre-activation default
    ``observe_release_pending``, matching native Drive behavior.
    Risk/exposure inputs are display state only: daily (0.03) /
    total-loss (90000) protections and aggregate exposure are
    enforced by the native readiness/predicate paths, not by this
    view, and a breached protection surfaces here only as a
    boolean/count the terminal supplied.
    """
    health = clock_health(
        branch_operating,
        lease_expires_server,
        now_server,
        quote_agreement_ms,
        quote_age_ms,
    )
    code = error_code
    if not effective_live and not code:
        code = health["clock_code"] or "observe_release_pending"
    view = {
        "effective_mode": "Live" if effective_live else "Observe",
        "activation_state": activation_state(
            slot_installed, latched, staged, expires_server, now_server
        ),
        "clock_branch": health["clock_branch"],
        "clock_ok": health["clock_ok"],
        "clock_code": health["clock_code"],
        "owner_held": owner_held,
        "account_connected": account_connected,
        "config_confirmed": config_confirmed,
        "latched": latched,
        "staged": staged,
        "slot_installed": slot_installed,
        "seconds_to_expiry": (
            expires_server - now_server if slot_installed else None
        ),
        "seconds_to_lease_expiry": health["seconds_to_lease_expiry"],
        "quote_agreement_ms": quote_agreement_ms,
        "quote_age_ms": quote_age_ms,
        "component_ready_count": component_ready_count,
        "component_waiting_count": component_waiting_count,
        "component_blocked_count": component_blocked_count,
        "position_count": position_count,
        "daily_protection_ok": daily_protection_ok,
        "total_loss_protection_ok": total_loss_protection_ok,
        "exposure_ok": exposure_ok,
        "error_code": code,
    }
    return sanitize_diagnostic(view)


def validate_startup(
    *,
    binding_same,
    config_confirmed,
    build_same,
    reference_same,
    installer_identity_ok,
    owner_held,
    account_connected,
    migration_phase,
    clock_ok,
    clock_code="",
    latched=False,
    latch_reason="",
    slot_installed=False,
    expires_server=None,
    now_server=None,
    staged=False,
    warn_before_seconds=None,
):
    """Startup preflight: what refuses startup vs what warns.

    This gates STARTING the session, not going Live: a session
    with no activation installed starts in Observe (decision
    ``ok``), and Live itself is decided only by the native
    ``EffectiveLive`` predicate on the terminal. ``refuse`` means
    the terminal/EA state is inconsistent and must be repaired
    before any production activity (binding, configuration,
    build/reference/installer identity, ownership, account,
    migration, clock, latch, expiry — each with its existing
    code; no new code is minted here). ``warn`` never grants
    anything: a staged-but-unconfirmed activation (health reason
    ``activation_not_confirmed`` ONLY, never a refusal code) or
    an activation inside the caller's pre-expiry threshold.
    ``warnings`` are labels, not codes. Refusal dominates warning.
    """
    checks = []
    refuse_code = ""
    if not binding_same:
        checks.append(("binding", "refuse"))
        refuse_code = refuse_code or "controller_binding_changed"
    if not config_confirmed:
        checks.append(("configuration", "refuse"))
        refuse_code = refuse_code or "configuration_missing"
    if not build_same or not reference_same or not installer_identity_ok:
        checks.append(("build_reference_installer", "refuse"))
        refuse_code = refuse_code or "configuration_build_or_binding"
    if not owner_held:
        checks.append(("ownership", "refuse"))
        refuse_code = refuse_code or "owner_not_held"
    if not account_connected:
        checks.append(("account", "refuse"))
        refuse_code = refuse_code or "broker_disconnected"
    if migration_phase not in SETTLED_MIGRATION_PHASES:
        checks.append(("migration", "refuse"))
        refuse_code = refuse_code or "migration_checkpoint_conflict"
    if not clock_ok:
        checks.append(("clock", "refuse"))
        refuse_code = refuse_code or clock_code or "clock_live_source_or_status"
    if latched:
        checks.append(("latch", "refuse"))
        refuse_code = refuse_code or latch_reason or "observe_release_pending"
    if (
        slot_installed
        and expires_server is not None
        and now_server is not None
        and now_server >= expires_server
    ):
        checks.append(("expiry", "refuse"))
        refuse_code = refuse_code or "activation_capability_expired"
    warnings = []
    if staged:
        # Health reason only (design C3/J7): staged grants nothing
        # and this label is never raised as a refusal code.
        warnings.append("activation_not_confirmed:health_reason_only")
    if (
        slot_installed
        and expires_server is not None
        and now_server is not None
        and warn_before_seconds is not None
        and 0 < expires_server - now_server <= warn_before_seconds
    ):
        warnings.append("pre_expiry")
    if refuse_code:
        return {
            "decision": "refuse",
            "code": refuse_code,
            "warnings": warnings,
            "checks": dict(checks),
        }
    if warnings:
        return {
            "decision": "warn",
            "code": "",
            "warnings": warnings,
            "checks": dict(checks),
        }
    return {"decision": "ok", "code": "", "warnings": [], "checks": dict(checks)}
