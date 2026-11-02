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
        "review_key_id": values["review_key_id"],
        "verifier_source_sha256": values["verifier_source_sha256"],
    }
    return {"status": "passed", "reasons": [], "details": {"capability": capability}}


# ---------------------------------------------------------------------------
# ROUND29 Item 2 — production activation (Python mirror of the NEW native
# production layer in mt5/Include/AZ03/Activation.mqh, plus the
# Controller-side state machine in Controller.mqh). The dormant reader
# above is UNCHANGED. Nothing here grants Live authority: this mirror
# is executable on Linux so the production rules can be tested where
# native suites cannot run; it is never presented as native proof.
# No new refusal code is introduced: activation_not_confirmed is a
# HEALTH REASON ONLY, never a refusal code. No Ed25519 verification,
# no key, no trust pin, and no activation evidence is created here.
# ---------------------------------------------------------------------------

TRUST_FORMAT = "az03-activation-trust-v1"
WINDOW_SECONDS = 7 * 86400
_ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")


def is_id_valid(value):
    """Producer/loader id rule (design P3/C2): [A-Za-z0-9_-]+, 1-128."""
    return isinstance(value, str) and _ID.match(value) is not None


def window_ok(expires_server, now_server):
    """7-day code gate at install only (design E6/J6)."""
    return expires_server > now_server and expires_server - now_server <= WINDOW_SECONDS


def clock_branch_operating(has_operating, operating_present):
    """Corrected selector (design 3.6, R-1): frame OR checkpoint."""
    return bool(has_operating) or bool(operating_present)


def parse_trust(text):
    """Parse az03-activation-trust-v1 (design T2, ruling N-4).

    Whitespace handling MIRRORS the capability reader exactly: a
    single trailing CR per line is stripped and nothing else is
    trimmed. Returns a passed/failed dict; on success details holds
    verifier_source_sha256 plus revoked_key_ids / revoked_capability_ids
    as de-duplicated (set-semantics) lists in first-seen order.
    """
    if not isinstance(text, str):
        return _fail("activation_trust_malformed", "trust text is not text")
    lines = text.split("\n")
    if not lines:
        return _fail("activation_trust_malformed", "trust text is empty")
    first = lines[0]
    if first.endswith("\r"):
        first = first[:-1]
    if first != TRUST_FORMAT:
        return _fail(
            "activation_trust_malformed",
            "first line must be exactly az03-activation-trust-v1",
        )
    verifier = None
    seen_revoked = False
    revoked_keys = []
    revoked_caps = []
    for index, raw in enumerate(lines[1:], start=1):
        line = raw[:-1] if raw.endswith("\r") else raw
        if not line:
            if index == len(lines) - 1:
                continue
            return _fail(
                "activation_trust_malformed", "every trust line must be key=value"
            )
        if "=" not in line:
            return _fail(
                "activation_trust_malformed", "every trust line must be key=value"
            )
        key, value = line.split("=", 1)
        if key == "verifier_source_sha256":
            if verifier is not None or seen_revoked:
                return _fail(
                    "activation_trust_malformed",
                    "verifier line must be exactly one and precede all revoked lines",
                )
            if not _HEX64.match(value):
                return _fail(
                    "activation_trust_malformed",
                    "verifier_source_sha256 is not lowercase hex64",
                )
            verifier = value
        elif key in ("revoked_key_id", "revoked_capability_id"):
            if verifier is None:
                return _fail(
                    "activation_trust_malformed",
                    "revoked line before the verifier line refuses",
                )
            if value == "":
                return _fail(
                    "activation_trust_malformed", "revoked id must be non-empty"
                )
            seen_revoked = True
            target = revoked_keys if key == "revoked_key_id" else revoked_caps
            if value not in target:
                target.append(value)
        else:
            return _fail(
                "activation_trust_malformed", f"unknown trust field: {key}"
            )
    if verifier is None:
        return _fail(
            "activation_trust_malformed",
            "trust file requires exactly one verifier line",
        )
    return {
        "status": "passed",
        "reasons": [],
        "details": {
            "verifier_source_sha256": verifier,
            "revoked_key_ids": revoked_keys,
            "revoked_capability_ids": revoked_caps,
        },
    }


def trust_flip_code(slot_installed, trust_present, trust_error_code, trust, slot):
    """Revocation/trust-loss flip classification (design T4/E4/E7).

    Returns "" when there is no flip. With no slot installed this
    returns "" regardless of trust content, so a pre-activation
    restore, absence, or malformation never latches. ``trust`` is a
    parsed-trust details dict (or None); ``slot`` carries review_key_id,
    id, and verifier_source_sha256.
    """
    if not slot_installed:
        return ""
    if not trust_present:
        return trust_error_code
    if slot["review_key_id"] in trust["revoked_key_ids"]:
        return "activation_review_key_revoked"
    if slot["id"] in trust["revoked_capability_ids"]:
        return "activation_capability_revoked"
    if trust["verifier_source_sha256"] != slot["verifier_source_sha256"]:
        return "activation_verifier_mismatch"
    return ""


def production_live_evaluate(**inputs):
    """Pure production predicate (design 3.5), mirroring
    AZProductionLiveEvaluate field for field, including reason order.

    Inputs are explicit booleans/values (slot_installed, verified, id,
    evidence_id, latched, latched_reason, binding_same, config_same,
    build_same, reference_same, generation_same, owner_held,
    server_epoch, expires_server, key_revoked, capability_revoked,
    trust_present, trust_verifier, slot_verifier, requested_live,
    config_confirmed, poisoned, runtime_ready, waiting_account,
    account_connected, clock_ok, clock_code, currency_ok, margin_ok).
    Returns (live: bool, reason: str).
    """
    get = inputs.get
    # Latched is checked BEFORE installed, deliberately: a latched
    # slot is always cleared in the same Drive (E7), so installed-
    # first would mask the flip code with the default reason. The
    # predicate OUTCOME is identical either way (False); E7 requires
    # the health reason to be the latched flip code.
    if get("latched"):
        return False, get("latched_reason") or "observe_release_pending"
    if not get("slot_installed"):
        return False, "observe_release_pending"
    if not get("verified"):
        return False, "activation_capability_malformed"
    if (
        not get("id")
        or not get("evidence_id")
        or not is_id_valid(get("id"))
        or not is_id_valid(get("evidence_id"))
    ):
        return False, "activation_capability_malformed"
    if not get("binding_same"):
        return False, "activation_binding_mismatch"
    if not get("config_same"):
        return False, "activation_config_mismatch"
    if not get("build_same"):
        return False, "activation_build_mismatch"
    if not get("reference_same"):
        return False, "activation_reference_mismatch"
    if not get("generation_same"):
        return False, "activation_generation_mismatch"
    if not get("owner_held"):
        return False, "owner_not_held"
    if not (get("server_epoch") < get("expires_server")):
        return False, "activation_capability_expired"
    if get("key_revoked"):
        return False, "activation_review_key_revoked"
    if get("capability_revoked"):
        return False, "activation_capability_revoked"
    if not get("trust_present"):
        return False, "activation_trust_missing"
    if get("trust_verifier") != get("slot_verifier"):
        return False, "activation_verifier_mismatch"
    if not get("requested_live"):
        return False, "observe_release_pending"
    if not get("config_confirmed"):
        return False, "configuration_missing"
    if get("poisoned"):
        return False, "controller_storage_or_startup"
    if not get("runtime_ready") or get("waiting_account") or not get("account_connected"):
        return False, "observe_release_pending"
    if not get("clock_ok"):
        return False, get("clock_code") or "clock_live_source_or_status"
    if not get("currency_ok", True) or not get("margin_ok", True):
        return False, "controller_binding_changed"
    return True, ""


def production_preview(slot, trust, now_server):
    """Panel preview text (design C3/C7): built from the staged slot,
    never from the file; FULL 64-hex verifier hash, never truncated."""
    return (
        f"activation id={slot['id']} evidence_id={slot['evidence_id']}"
        f" binding={slot['binding']['server']}/{slot['binding']['login']}/"
        f"{slot['binding']['symbol']}/{slot['binding']['magic']}"
        f" config={slot['config_id']}/{slot['config_version']}"
        f" build={slot['build_hash'][:16]} reference={slot['reference_hash'][:16]}"
        f" generation={slot['owner_generation']}"
        f" expires_server={slot['expires_server']}"
        f" review_key_id={slot['review_key_id']}"
        f" verifier_source_sha256={slot['verifier_source_sha256']}"
        f" revoked_keys={len(trust['revoked_key_ids'])}"
        f" revoked_capabilities={len(trust['revoked_capability_ids'])}"
        f" window_seconds={slot['expires_server'] - now_server}"
        f" window_ok={'true' if window_ok(slot['expires_server'], now_server) else 'false'}"
        " COMPARE the full verifier hash character-for-character against the"
        " independently obtained C5 record before Confirm; Confirm attests to"
        " that comparison."
    )


class ProductionActivation:
    """Controller-side production activation state machine (mirror).

    ``review`` is the operator Panel Review route (the ONLY loader
    trigger, C1); ``confirm`` is the Panel Confirm route through the
    Apply branch (C7) with RUL-L1 latch revalidation; ``revoke`` is
    the explicit Panel Revoke (E5); ``drive_trust_reread`` is the
    once-per-Drive trust re-read (T4). Staging grants nothing:
    effective_live() is False while staged-but-unconfirmed, and the
    release health reason is then activation_not_confirmed (HEALTH
    REASON ONLY, never raised as a refusal code).
    """

    def __init__(self):
        self.slot = None
        self.latched = False
        self.latch_reason = ""
        self.trust = None
        self.trust_present = False
        self.staged = None
        self.last_reason = "observe_release_pending"

    # -- internal helpers -------------------------------------------------
    def _validate(self, capability_text, trust, expected, now_server):
        return validate_activation_capability(
            capability_text,
            expected_binding=expected["binding"],
            expected_config_id=expected["config_id"],
            expected_config_version=expected["config_version"],
            expected_build_hash=expected["build_hash"],
            expected_reference_hash=expected["reference_hash"],
            expected_owner_generation=expected["owner_generation"],
            expected_verifier_source_sha256=trust["verifier_source_sha256"],
            revoked_key_ids=trust["revoked_key_ids"],
            now_server=now_server,
        )

    @staticmethod
    def _code(result):
        for reason in result["reasons"]:
            return reason.split(":", 1)[0]
        return ""

    def _drop_staged(self):
        self.staged = None

    # -- operator Review route (C1 loader + C3 staging) -------------------
    def review(
        self, capability_text, trust_text, *, tester, held, expected, now_server, source_bound
    ):
        """Stage a validated capability. Returns a status dict.

        Check order (design C2): Tester mode, ownership held, trust
        presence, trust parse, capability validation, revoked
        capability, id form, 7-day window, source bound, already
        active. Staging WHILE latched is allowed: it is the E7(a)
        clearing path, decided at Confirm under RUL-L1.
        """
        if tester:
            return _fail("activation_mode_mismatch", "production loader must not run in Tester")
        if not held:
            return _fail("owner_not_held", "exclusive local ownership required")
        if trust_text is None:
            return _fail("activation_trust_missing", "owner trust file absent")
        parsed = parse_trust(trust_text)
        if parsed["status"] != "passed":
            return parsed
        trust = parsed["details"]
        validated = self._validate(capability_text, trust, expected, now_server)
        if validated["status"] != "passed":
            return validated
        capability = validated["details"]["capability"]
        if capability["id"] in trust["revoked_capability_ids"]:
            return _fail("activation_capability_revoked", "capability id is revoked")
        if not is_id_valid(capability["id"]) or not is_id_valid(capability["evidence_id"]):
            return _fail("activation_capability_malformed", "id/evidence_id form invalid")
        if not window_ok(capability["expires_server"], now_server):
            return _fail(
                "activation_validity_window", "capability window exceeds 7 days at install"
            )
        if not source_bound:
            return _fail("operating_source_unbound", "no production observation source bound")
        if self.slot is not None:
            return _fail(
                "activation_already_active",
                "revoke the active activation before installing another",
            )
        self.staged = {
            "capability": capability,
            "trust": trust,
            "latched_at_stage": self.latched,
            "staged_server": now_server,
            "preview": production_preview(capability, trust, now_server),
        }
        return {"status": "passed", "reasons": [], "details": {"staged_id": capability["id"]}}

    # -- operator Confirm route (C7 Apply branch, RUL-L1) ------------------
    def confirm(self, *, expected, now_server, trust_text, source_bound, activation_id=None):
        """Confirm the staged capability. Refuses and drops BOTH
        staging halves on any failure. RUL-L1: refuse if and only if
        the latch state CHANGED since staging; a fresh install staged
        while latched clears the latch on full validation. When
        activation_id is supplied (the Panel request's lookup key),
        a mismatch with the staged slot refuses with the existing
        Apply-guard code control_unconfirmed_or_expired."""
        if self.staged is None:
            return _fail(
                "control_unconfirmed_or_expired",
                "no staged activation matches this Confirm",
            )
        if activation_id is not None and activation_id != self.staged["capability"]["id"]:
            self._drop_staged()
            return _fail(
                "control_unconfirmed_or_expired",
                "staged activation does not match the Panel request",
            )
        staged_server = self.staged["staged_server"]
        if now_server < staged_server or now_server > staged_server + 60:
            self._drop_staged()
            return _fail(
                "control_unconfirmed_or_expired",
                "staged activation expired after 60 seconds",
            )
        if self.latched != self.staged["latched_at_stage"]:
            self._drop_staged()
            return _fail("control_unconfirmed_or_expired", "latch state changed since staging")
        if self.slot is not None:
            self._drop_staged()
            return _fail(
                "activation_already_active",
                "revoke the active activation before installing another",
            )
        if trust_text is None:
            self._drop_staged()
            return _fail("activation_trust_missing", "owner trust file absent at Confirm")
        parsed = parse_trust(trust_text)
        if parsed["status"] != "passed":
            self._drop_staged()
            return parsed
        trust = parsed["details"]
        # Full live-state revalidation of the staged fields, in the
        # native Apply order (Controller.mqh activation branch):
        # revoked-capability, revoked-key, verifier, binding,
        # config, build, reference, generation, id form, expiry,
        # 7-day window, bound source — each failure with its
        # SPECIFIC code, dropping both halves. No grouped code:
        # the mirror must never return a code the native code
        # cannot (ROUND29 Item 2 review I-1).
        capability = self.staged["capability"]
        if capability["id"] in trust["revoked_capability_ids"]:
            self._drop_staged()
            return _fail("activation_capability_revoked", "capability id is revoked")
        if capability["review_key_id"] in trust["revoked_key_ids"]:
            self._drop_staged()
            return _fail("activation_review_key_revoked", "review key id is revoked")
        if capability["verifier_source_sha256"] != trust["verifier_source_sha256"]:
            self._drop_staged()
            return _fail(
                "activation_verifier_mismatch",
                "trust verifier hash changed since staging",
            )
        if capability["binding"] != expected["binding"]:
            self._drop_staged()
            return _fail(
                "activation_binding_mismatch",
                "staged capability binding no longer matches live binding",
            )
        if (
            capability["config_id"] != expected["config_id"]
            or capability["config_version"] != expected["config_version"]
        ):
            self._drop_staged()
            return _fail(
                "activation_config_mismatch",
                "staged capability config no longer matches live config",
            )
        if capability["build_hash"] != expected["build_hash"]:
            self._drop_staged()
            return _fail(
                "activation_build_mismatch",
                "staged capability build no longer matches live build",
            )
        if capability["reference_hash"] != expected["reference_hash"]:
            self._drop_staged()
            return _fail(
                "activation_reference_mismatch",
                "staged capability reference no longer matches live reference",
            )
        if capability["owner_generation"] != expected["owner_generation"]:
            self._drop_staged()
            return _fail(
                "activation_generation_mismatch",
                "staged capability generation no longer matches live generation",
            )
        if not is_id_valid(capability["id"]) or not is_id_valid(capability["evidence_id"]):
            self._drop_staged()
            return _fail("activation_capability_malformed", "id/evidence_id form invalid")
        if capability["expires_server"] <= now_server:
            self._drop_staged()
            return _fail(
                "activation_capability_expired", "staged capability expired before Confirm"
            )
        if not window_ok(capability["expires_server"], now_server):
            self._drop_staged()
            return _fail(
                "activation_validity_window", "capability window exceeds 7 days at install"
            )
        if not source_bound:
            self._drop_staged()
            return _fail("operating_source_unbound", "no production observation source bound")
        self.slot = capability
        self.trust = trust
        self.trust_present = True
        self.latched = False
        self.latch_reason = ""
        self._drop_staged()
        return {
            "status": "passed",
            "reasons": [],
            "details": {
                "journal": {
                    "id": capability["id"],
                    "compared_verifier_hash": capability["verifier_source_sha256"],
                    "trust_comparison_attested": True,
                }
            },
        }

    # -- explicit Revoke (E5) ----------------------------------------------
    def revoke(self):
        """Clear the slot immediately; drop any staged capability;
        NEVER set the latch, NEVER clear the latch."""
        active_id = self.slot["id"] if self.slot is not None else "none"
        self.slot = None
        self._drop_staged()
        return {"status": "passed", "reasons": [], "details": {"revoked_id": active_id}}

    def cancel(self):
        """Cancel drops BOTH staging halves (Panel + Controller)."""
        self._drop_staged()
        return {"status": "passed", "reasons": [], "details": {}}

    # -- once-per-Drive trust re-read (T4) ----------------------------------
    def drive_trust_reread(self, trust_text):
        """Re-read trust once per Drive. Returns the flip code or "".

        On a flip while a slot is installed: slot cleared + latch set
        in the same Drive; restoring the file afterwards never
        re-enables (only a fresh review+confirm does, via RUL-L1).
        With no slot installed, no latch is ever set."""
        if trust_text is None:
            present = False
            code = "activation_trust_missing"
            trust = None
        else:
            parsed = parse_trust(trust_text)
            if parsed["status"] != "passed":
                present = False
                code = self._code(parsed)
                trust = None
            else:
                present = True
                code = ""
                trust = parsed["details"]
        flip = trust_flip_code(self.slot is not None, present, code, trust, self.slot)
        if present:
            self.trust = trust
            self.trust_present = True
        else:
            self.trust_present = False
        if flip:
            self.slot = None
            self.latched = True
            self.latch_reason = flip
        return flip

    # -- predicate + health --------------------------------------------------
    def effective_live(self, **live_inputs):
        """Production predicate over current state + caller inputs
        (clock_ok, clock_code, requested_live, config_confirmed,
        poisoned, runtime_ready, waiting_account, account_connected,
        currency_ok, margin_ok, server_epoch). Tester state never
        reaches this mirror: the caller selects the branch."""
        inputs = {
            "slot_installed": self.slot is not None,
            "verified": self.slot["verified"] if self.slot else False,
            "id": self.slot["id"] if self.slot else "",
            "evidence_id": self.slot["evidence_id"] if self.slot else "",
            "latched": self.latched,
            "latched_reason": self.latch_reason,
            "binding_same": True,
            "config_same": True,
            "build_same": True,
            "reference_same": True,
            "generation_same": True,
            "owner_held": True,
            "server_epoch": live_inputs.get("server_epoch", 0),
            "expires_server": self.slot["expires_server"] if self.slot else 0,
            "key_revoked": False,
            "capability_revoked": False,
            "trust_present": self.trust_present,
            "trust_verifier": self.trust["verifier_source_sha256"] if self.trust else "",
            "slot_verifier": self.slot["verifier_source_sha256"] if self.slot else "",
            "requested_live": live_inputs.get("requested_live", False),
            "config_confirmed": live_inputs.get("config_confirmed", True),
            "poisoned": live_inputs.get("poisoned", False),
            "runtime_ready": live_inputs.get("runtime_ready", True),
            "waiting_account": live_inputs.get("waiting_account", False),
            "account_connected": live_inputs.get("account_connected", True),
            "clock_ok": live_inputs.get("clock_ok", False),
            "clock_code": live_inputs.get("clock_code", ""),
            "currency_ok": live_inputs.get("currency_ok", True),
            "margin_ok": live_inputs.get("margin_ok", True),
        }
        inputs.update({k: v for k, v in live_inputs.items() if k in inputs})
        # Revocation is evaluated from the CURRENT trust snapshot, not
        # from install time: a Drive re-read already latched on flip,
        # but an evaluator that never re-read must still refuse. An
        # explicitly passed revocation input is respected as-is.
        if self.slot is not None and self.trust is not None:
            if "key_revoked" not in live_inputs:
                inputs["key_revoked"] = self.slot["review_key_id"] in self.trust["revoked_key_ids"]
            if "capability_revoked" not in live_inputs:
                inputs["capability_revoked"] = (
                    self.slot["id"] in self.trust["revoked_capability_ids"]
                )
        live, reason = production_live_evaluate(**inputs)
        self.last_reason = reason
        return live, reason

    def release_reason(self, live):
        """Drive release health reason: live id, staged health reason,
        latched/production reason, else the pre-activation default."""
        if live:
            return self.slot["id"]
        if self.staged is not None:
            return "activation_not_confirmed"
        if self.latched:
            return self.latch_reason
        if self.slot is not None:
            return self.last_reason
        return "observe_release_pending"
