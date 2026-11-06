"""ROUND14 Task 4 Python mirror: actual service-file-to-Timer adoption,
evidence-only Stage + fresh/full-flat/resolved Confirm, committed-journal
policy authority/export, and bar boundaries.

This module mirrors the native Controller/Timer adoption order, not a
summary shortcut:

1. Marker-before, committed frame, marker-after are compared exactly
   (binding/instance/start uptime); the bound account quote is
   refreshed independently before acceptance.
2. The cursor replays the target head to READY; the claimed coverage
   must equal the replayed coverage completely. A candidate frame
   (clock_status "candidate") never reaches this path.
3. ProvesCoverageAdvance(accepted_head, accepted, target_head,
   proposed) runs BEFORE any journal/feed mutation; replayed
   intermediate versions stay temporary/evidence-only.
4. A fresh same-coverage frame may update lease/head/service cursor;
   it does not append or mutate coverage.
5. The final checkpoint is staged with ordinary state and committed
   ONCE; only then is MarkAccepted called and the service/effective
   view/feed watermark exposed. A failed or pending proof or commit
   cannot advance the accepted cursor, feed, regions, or attempts.
6. Stage is pure local validation plus evidence-only request
   publication; it grants no authority. Confirm refreshes the account,
   replays the candidate, rechecks the unique offset, current quote,
   expiry, full-flat, resolved and consumed-mapping guards, and commits
   policy/trailer once. Export of the authorized policy happens ONLY
   after that commit; a failed export blocks and cannot expose an
   obsolete policy as current. Crash repair re-exports from the already
   committed checkpoint without a new Confirm.

Present-optional paths only: Task 4 does NOT assume absent-optional
sidecars round-trip cross-language (open design decision F2, see the
Task C report). No guard is weakened, no release is enabled, and
production stays Observe. Native cases with the same names live in
mt5/Tests/AZ03/ClockIntegrationCases.mqh and are NOT RUN here.
"""

import copy
import hashlib
import json

from az03_native.service_contracts import bar_ready, coverage_digest

MAX_OBSERVATION_GAP_MSC = 3000
STAGE_LIFETIME_MSC = 60000


class AdoptionError(ValueError):
    """Adoption/Confirm refusal. The message is the refusal code."""


def _fail(code):
    raise AdoptionError(code)


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _digest(value) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _digest_any(value) -> str:
    """Digest over values that may contain bytes (e.g. a full state
    with a migration blob): bytes become hex text before canonical
    JSON encoding. Used only for the journal record digest, never
    for policy/checkpoint digests, which stay pure-JSON."""

    def clean(item):
        if isinstance(item, bytes):
            return {"__bytes_hex__": item.hex()}
        if isinstance(item, dict):
            return {key: clean(val) for key, val in item.items()}
        if isinstance(item, (list, tuple)):
            return [clean(val) for val in item]
        return item

    return hashlib.sha256(
        json.dumps(clean(value), sort_keys=True,
                   separators=(",", ":")).encode()).hexdigest()


def empty_state() -> dict:
    """A fresh controller state: no accepted checkpoint, no watermark."""
    return {"checkpoint": {"policy": None, "lease": None, "coverage": None,
                           "proof_head": None, "lineages": [],
                           "accepted_service_sequence": 0,
                           "last_server": 0, "last_utc": 0},
            "feed_watermark": 0, "regions": [], "attempts": [],
            "migration": b""}


class OperatingJournal:
    """In-memory mirror of the native journal trailer lifecycle
    (validation-lane repair already in this base: deterministic trailer
    flags, ordinary-commit preservation, invalid-replacement staging
    cleanup).

    committed_trailer is the only authority. A staged trailer is
    pending until commit(); an abandoned or failed stage never applies.
    Legacy journals (no trailer) stay trailer-free exactly: ordinary
    commits add no trailer bytes.
    """

    def __init__(self):
        self.committed_state = None
        self.committed_trailer = None
        self.pending_trailer = None
        self.fail_next_commit = False
        # ROUND16 Section C: the committed-journal identity that an
        # authority descriptor must name exactly. commit_count is the
        # journal sequence of the latest committed transaction (0
        # before any commit); record_digest is the digest of the
        # committed (state, trailer) pair; owner_generation is set by
        # the caller to the bound owner generation at commit time.
        self.commit_count = 0
        self.record_digest = ""
        self.owner_generation = 0

    def stage_trailer(self, trailer) -> None:
        if trailer is None:
            _fail("operating_trailer_partial")
        self.pending_trailer = copy.deepcopy(trailer)

    def abandon_stage(self) -> None:
        self.pending_trailer = None

    def commit(self, state) -> dict:
        if self.fail_next_commit:
            self.fail_next_commit = False
            self.pending_trailer = None
            _fail("operating_journal_commit_failed")
        if self.pending_trailer is not None:
            self.committed_trailer = copy.deepcopy(self.pending_trailer)
            self.pending_trailer = None
        # Ordinary commits preserve the committed trailer exactly.
        self.committed_state = copy.deepcopy(state)
        self.commit_count += 1
        self.record_digest = _digest_any(
            {"state": self.committed_state,
             "trailer": self.committed_trailer})
        return copy.deepcopy(self.committed_state)

    def restart(self):
        """Reload from committed state only: pending stages are lost,
        exactly as after a process restart."""
        self.pending_trailer = None
        return (copy.deepcopy(self.committed_state)
                if self.committed_state is not None else empty_state(),
                copy.deepcopy(self.committed_trailer))


# ---------------- Stage / Confirm ceremony ----------------

def stage_candidate(hist_map: dict, policy: dict, challenge: dict,
                    stage_uptime_msc: int, request_id: str) -> dict:
    """Stage is pure local validation plus an evidence-only request.
    It freezes map/policy and the current challenge and grants NO
    authority: the staged policy stays confirmed=False and no policy
    is exported, no coverage is accepted, no readiness is granted."""
    if not request_id or policy.get("confirmed"):
        _fail("operating_candidate_stage")
    if policy.get("offset_seconds") not in (7200, 10800):
        _fail("operating_policy_limits")
    staged = {"request_id": request_id,
              "action": "clock_lease_policy",
              "challenge": copy.deepcopy(challenge),
              "map": copy.deepcopy(hist_map),
              "policy": copy.deepcopy(policy),
              "binding": copy.deepcopy(policy.get("binding", {})),
              "stage_uptime_msc": stage_uptime_msc,
              "expires_uptime_msc": stage_uptime_msc + STAGE_LIFETIME_MSC,
              "staged_policy_digest": _digest(policy)}
    return staged


def _is_hex64(value) -> bool:
    return (type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def consumed_mapping_digest(view_rows) -> str:
    """Recomputed consumed-mapping digest: the canonical span list of
    the effective view rows a consumed region must map under. Callers
    must recompute this from actual view rows, never trust a caller
    digest on its own."""
    text = "".join(
        f"{row['server_from']},{row['server_until']},"
        f"{row['utc_from']},{row['utc_until']};"
        for row in view_rows)
    return hashlib.sha256(text.encode()).hexdigest()


def check_consumed_mapping(consumed_regions, view_rows) -> bool:
    """Every consumed region's entered UTC must lie inside an
    effective-view row span, or equal the last row's utc_until
    (native F-C5 rule). Returns False on any uncovered region."""
    for region in consumed_regions:
        entered = region.get("entered")
        covered = False
        for row in view_rows:
            if row["utc_from"] <= entered < row["utc_until"]:
                covered = True
        if not covered and view_rows and entered == view_rows[-1]["utc_until"]:
            covered = True
        if not covered:
            return False
    return True


def validate_candidate_proof(candidate: dict, *, store, lineages,
                             proof_head: dict) -> None:
    """Real store replay for a candidate frame (ROUND16 Section C).
    Drives a ReplayCursor to READY over the candidate's proof head
    (bounded slices, one batch per advance), requires the replayed
    head to equal the candidate head exactly, and requires every
    record under the candidate lineage to be a quote, HTTP or lease
    record: no step or coalesce record may reference a candidate
    lease, and a candidate frame's coverage stays zero rows. A caller
    summary digest is never accepted as proof; a missing store, a
    forged head, or a step/coalesce under the candidate lineage
    refuses. The caller supplies proof_head (the candidate frame's
    retained head) and lineages (including the candidate lineage
    descriptor); this function reads only store bytes.

    ROUND18 Item 3 (a): the replayed coverage is no longer
    discarded. When the candidate carries an explicit "coverage"
    claim it must equal the replayed coverage exactly (digest,
    sequence, rows, proof references, chain digests, historical
    digest, policy generation); when it carries no coverage claim,
    the replayed coverage must be empty — a candidate frame
    claims zero rows by definition. An empty replayed coverage
    carrying proof references refuses unconditionally. Any
    mismatch refuses with operating_candidate_coverage and
    never mints authority on a coverage gap.

    ROUND20 Item 8: "replayed coverage" here is the CANDIDATE
    SEGMENT (ReplayCursor.segment_coverage, mirroring native
    VerifiedCoverageForLineage), not the whole/active coverage:
    the candidate lineage descriptor (found in `lineages` by id,
    as native AZValidateClockCandidate requires) supplies the
    segment header, and frozen operating rows from before a
    transition can no longer falsely refuse a candidate whose
    own segment is empty. A missing descriptor, or one without
    a historical digest / generation, refuses with
    operating_candidate_lineage (fail closed, as native does
    when no lineage descriptor matches the staged policy)."""
    from az03_native.clock_producer import ReplayCursor, ReplayStatus, read_all_records
    if store is None or lineages is None or not isinstance(proof_head, dict):
        _fail("operating_proof_store_required")
    # ROUND20 Item 8: the lineage descriptor is required BEFORE
    # replay, as native AZValidateClockCandidate requires it
    # before cursor.Advance — so a missing descriptor reports
    # operating_candidate_lineage, not a replay code.
    lineage_id = candidate.get("candidate_lineage_id")
    if not lineage_id:
        _fail("operating_candidate_lineage")
    descriptor = None
    for entry in lineages:
        if type(entry) is dict and entry.get("id") == lineage_id:
            descriptor = entry
            break
    if descriptor is None:
        _fail("operating_candidate_lineage")
    segment_generation = descriptor.get("generation")
    if segment_generation is None and type(descriptor.get("policy")) is dict:
        segment_generation = descriptor["policy"].get("generation")
    if (type(descriptor.get("historical_digest")) is not str
            or not descriptor["historical_digest"]
            or type(segment_generation) is not int):
        _fail("operating_candidate_lineage")
    cursor = ReplayCursor()
    status = cursor.advance(proof_head, store, lineages)
    guard = 0
    while status == ReplayStatus.PENDING and guard < 100000:
        status = cursor.advance(proof_head, store, lineages)
        guard += 1
    if status != ReplayStatus.READY:
        _fail(cursor.error_code() or "operating_replay_error")
    # READY for this exact target head is itself the head proof: the
    # cursor verifies the head's digest chain from store bytes, so a
    # forged head cannot reach READY here.
    try:
        records = read_all_records(store, proof_head)
    except Exception:
        _fail("operating_candidate_proof")
    seen = False
    for record in records:
        if record.get("lineage_id") != lineage_id:
            continue
        seen = True
        if record.get("kind") not in ("quote", "http", "lease"):
            _fail("operating_candidate_coverage")
    if not seen:
        _fail("operating_candidate_proof")
    # ROUND20 Item 8: candidate-SEGMENT equality (see docstring).
    # The descriptor header is the candidate's own, never the
    # active lease's; the descriptor was resolved above, before
    # replay, in native order.
    replayed = cursor.segment_coverage(
        lineage_id, descriptor["historical_digest"], segment_generation)
    if not replayed.get("rows") and (replayed.get("row_proof_records")
                                     or replayed.get("proof_chain_digests")):
        _fail("operating_candidate_coverage")
    if "coverage" in candidate:
        claimed = candidate["coverage"]
        if not isinstance(claimed, dict):
            _fail("operating_candidate_coverage")
        for field in ("digest", "sequence", "rows", "row_proof_records",
                      "proof_chain_digests", "historical_digest",
                      "policy_generation"):
            if claimed.get(field) != replayed.get(field):
                _fail("operating_candidate_coverage")
    elif replayed.get("rows") or replayed.get("row_proof_records") \
            or replayed.get("proof_chain_digests"):
        _fail("operating_candidate_coverage")


def confirm_policy(staged: dict, candidate: dict, *, confirm_uptime: int,
                   account: dict, current_challenge: dict,
                   consumed_digest: str, journal: OperatingJournal,
                   state: dict, quote=None, runtime=None, marker=None,
                   store=None, lineages=None, proof_head=None,
                   consumed_regions=None, effective_view=None) -> dict:
    """Actual Confirm. Refreshes the account (the caller supplies the
    current bound account snapshot), replays the candidate in the
    caller, and rechecks every guard; commits policy/trailer ONCE.
    Any refusal leaves state and trailer byte-identical and exports
    nothing. Confirm may refresh the pair only for identical staged
    bytes: a candidate whose map/policy digest differs from the staged
    digest refuses.

    ROUND16 Section C hardening (no safe defaults): the account
    snapshot must be COMPLETE — positions and orders keys present
    and empty, resolved present and True, binding present and equal
    to the staged binding. A missing positions/orders/resolved/
    binding field refuses; it never defaults to flat/resolved/bound.
    The candidate lease must be explicit and bind the staged policy
    offset. confirm_uptime must be monotonic (at/after Stage) and
    the candidate produced time must not be in the future. When a
    runtime + quote + marker are supplied, runtime.now rechecks the
    candidate lease against the current bound quote. When a store is
    supplied, validate_candidate_proof replays the candidate head
    from real store bytes. When consumed_regions + effective_view
    are supplied, the consumed mapping is recomputed from the view
    rows and must match consumed_digest."""
    if candidate.get("request_id") != staged["request_id"]:
        _fail("operating_candidate_request")
    if candidate.get("challenge") != staged["challenge"]:
        _fail("operating_candidate_challenge")
    if current_challenge != staged["challenge"]:
        _fail("operating_candidate_replaced_challenge")
    if confirm_uptime > staged["expires_uptime_msc"]:
        _fail("operating_candidate_stale")
    if confirm_uptime < staged["stage_uptime_msc"]:
        _fail("operating_candidate_clock_jump")
    produced = candidate.get("produced_uptime_msc")
    if type(produced) is not int or produced > confirm_uptime \
            or confirm_uptime - produced > MAX_OBSERVATION_GAP_MSC \
            or produced < candidate.get("pair_uptime_msc", produced):
        _fail("operating_candidate_stale")
    if _digest(candidate.get("policy", {})) != staged["staged_policy_digest"] \
            or _digest(candidate.get("map", {})) != _digest(staged["map"]):
        _fail("operating_policy_build")
    policy = candidate["policy"]
    if policy.get("offset_seconds") not in (7200, 10800):
        _fail("operating_policy_limits")
    if policy.get("confirmed"):
        _fail("operating_candidate_self_confirm")
    # Complete bound account state: no missing field defaults safe.
    if not isinstance(account, dict) or "positions" not in account \
            or "orders" not in account or "resolved" not in account \
            or "binding" not in account:
        _fail("operating_candidate_account_incomplete")
    if account["positions"] or account["orders"]:
        _fail("operating_candidate_pending_order")
    if account["resolved"] is not True:
        _fail("operating_candidate_unresolved")
    if account["binding"] != staged.get("binding", policy.get("binding")):
        _fail("operating_candidate_binding")
    # Explicit lease: present, structurally bound to the policy
    # offset, and (when it carries a binding) to the staged binding.
    lease = candidate.get("lease")
    if not isinstance(lease, dict):
        _fail("operating_candidate_lease")
    if lease.get("offset_seconds") != policy.get("offset_seconds"):
        _fail("operating_candidate_lease")
    if type(lease.get("observed_utc")) is not int \
            or lease["observed_utc"] <= 0:
        _fail("operating_candidate_lease")
    if "binding" in lease and lease["binding"] != staged.get(
            "binding", policy.get("binding")):
        _fail("operating_candidate_binding")
    if not _is_hex64(consumed_digest):
        _fail("operating_candidate_consumed_mapping")
    if consumed_regions is not None and effective_view is not None:
        if not check_consumed_mapping(consumed_regions, effective_view):
            _fail("operating_candidate_consumed_mapping")
        if consumed_mapping_digest(effective_view) != consumed_digest:
            _fail("operating_candidate_consumed_mapping")
    if runtime is not None:
        if quote is None or marker is None:
            _fail("operating_candidate_quote_required")
        try:
            runtime.now(lease, quote, marker)
        except ValueError as exc:
            raise AdoptionError(str(exc)
                                or "operating_candidate_quote") from exc
    if store is not None:
        validate_candidate_proof(candidate, store=store,
                                 lineages=lineages, proof_head=proof_head)
    # Full-flat: no positions, no orders (checked above), resolved.
    confirmed_policy = copy.deepcopy(policy)
    confirmed_policy["confirmed"] = True
    new_state = copy.deepcopy(state)
    checkpoint = {"policy": confirmed_policy, "lease": candidate.get("lease"),
                  "coverage": new_state["checkpoint"]["coverage"],
                  "proof_head": new_state["checkpoint"]["proof_head"],
                  "lineages": new_state["checkpoint"]["lineages"],
                  "accepted_service_sequence":
                      new_state["checkpoint"]["accepted_service_sequence"],
                  "last_server": new_state["checkpoint"]["last_server"],
                  "last_utc": new_state["checkpoint"]["last_utc"]}
    new_state["checkpoint"] = checkpoint
    trailer = {"checkpoint": copy.deepcopy(checkpoint),
               "digest": _digest(checkpoint)}
    journal.stage_trailer(trailer)
    try:
        journal.commit(new_state)
    except AdoptionError:
        raise
    except ValueError as exc:
        raise AdoptionError(str(exc)) from exc
    return new_state


def export_authorized_policy(journal: OperatingJournal) -> dict:
    """Export ONLY after a committed journal checkpoint authorizes it.
    A failed export blocks and never exposes an obsolete policy."""
    trailer = journal.committed_trailer
    if trailer is None:
        _fail("operating_policy_export_requires_committed_journal")
    policy = trailer["checkpoint"].get("policy")
    if not isinstance(policy, dict) or not policy.get("confirmed"):
        _fail("operating_policy_export_requires_committed_journal")
    if trailer.get("digest") != _digest(trailer["checkpoint"]):
        _fail("operating_policy_export_checksum")
    return copy.deepcopy(policy)


def repair_export(journal: OperatingJournal) -> dict:
    """Deterministic crash repair: re-export from the already committed
    checkpoint/authorization record. This is NOT a new Confirm."""
    return export_authorized_policy(journal)


def export_authorized_policy_with_descriptor(
        journal: OperatingJournal) -> tuple[dict, dict]:
    """Export ONLY after a committed journal checkpoint authorizes it,
    WITH the exact authority descriptor the service must verify. The
    descriptor is published LAST, after the policy file: it names the
    committed journal sequence, owner generation, record digest, and
    policy digest. It is a lookup descriptor, not an alternate
    authorization source — the journal trailer stays authoritative."""
    policy = export_authorized_policy(journal)
    authority = {
        "binding": copy.deepcopy(policy.get("binding", {})),
        "authorization_sequence": journal.commit_count,
        "authorization_owner_generation": journal.owner_generation,
        "authorization_record_digest": journal.record_digest,
        "policy_digest": _digest(policy),
    }
    return policy, authority


def verify_authorized_policy(journal: OperatingJournal, authority: dict,
                             policy: dict) -> dict:
    """Service policy loading verification (ROUND16 Section C).
    Verifies the committed authority AND the exact descriptor /
    journal / binding / generation / policy links. An operator file
    with confirmed=true alone is INSUFFICIENT: absent, torn, foreign,
    stale, and revoked exports refuse BEFORE acquisition.

    - absent: no committed trailer, or no authority descriptor.
    - torn: the authority's policy digest does not match the
      supplied policy bytes, or the trailer checksum fails.
    - foreign: binding mismatch (policy, authority, or trailer).
    - stale: the authority's sequence / record digest / generation
      does not match the CURRENT committed journal tip.
    - revoked: the authority is self-consistent with the supplied
      policy, but the committed trailer authorizes a DIFFERENT
      policy (a superseded export)."""
    if journal.committed_trailer is None or authority is None:
        _fail("operating_policy_authority_absent")
    if not isinstance(policy, dict) or not policy.get("confirmed"):
        _fail("operating_policy_export_requires_committed_journal")
    trailer = journal.committed_trailer
    if trailer.get("digest") != _digest(trailer["checkpoint"]):
        _fail("operating_policy_export_checksum")
    trailer_policy = trailer["checkpoint"].get("policy")
    if not isinstance(trailer_policy, dict) \
            or not trailer_policy.get("confirmed"):
        _fail("operating_policy_export_requires_committed_journal")
    if policy.get("binding") != trailer_policy.get("binding") \
            or authority.get("binding") != trailer_policy.get("binding"):
        _fail("operating_policy_foreign")
    if authority.get("policy_digest") != _digest(policy):
        _fail("operating_policy_torn")
    if authority.get("policy_digest") != _digest(trailer_policy):
        # Self-consistent with the file, but the journal authorizes
        # something else: a superseded (revoked) export.
        _fail("operating_policy_revoked")
    if authority.get("authorization_sequence") != journal.commit_count \
            or authority.get("authorization_record_digest") \
            != journal.record_digest \
            or authority.get("authorization_owner_generation") \
            != journal.owner_generation:
        _fail("operating_policy_stale")
    if policy != trailer_policy:
        _fail("operating_policy_torn")
    return copy.deepcopy(policy)


def repair_export_from_authority(journal: OperatingJournal,
                                 authority: dict, policy: dict) -> dict:
    """Deterministic crash repair from committed journal state:
    re-verify the already-committed authority descriptor and re-issue
    the policy. This is NOT another Confirm and fabricates no record:
    a torn, foreign, stale, or revoked descriptor still refuses."""
    return verify_authorized_policy(journal, authority, policy)


def operator_repair_export(journal: OperatingJournal) -> tuple[dict, dict]:
    """ROUND18 Item 2 (c): the documented executable operator /
    service-program repair step. The service program calls this at
    startup before the first acquisition, or the operator triggers
    it by restarting the service (the startup sequence below runs
    the same verify-or-repair automatically). It re-exports the
    ALREADY committed journal tip and nothing else: it is not a
    Confirm, it stages no policy, and it fabricates no record. A
    home with no journal tip refuses."""
    return export_authorized_policy_with_descriptor(journal)


def service_startup_policy(journal: OperatingJournal, exported_policy,
                           exported_authority,
                           *, allow_descriptor_only=False):
    """ROUND18 Item 2 (c): the production startup/restart authority
    sequence, mirroring native
    AZVerifyOrRepairCommittedPolicyAuthority. Verify the export
    against the CURRENT journal tip; if (and only if) that
    verification fails, repair the export from the journal tip and
    verify again, exactly once. Returns (policy, repaired, mode)
    where mode is "verified", "repaired", or
    "descriptor_only_retained_open". An ordinary later commit
    makes the old descriptor stale (the commit preserves the
    trailer but advances sequence/record digest); the startup
    sequence repairs it to the same confirmed policy without a new
    Confirm. A superseded export is repaired to the CURRENT policy,
    never restored to the old one. A config-change-after-commit
    still refuses (repair publishes the same policy, so the
    re-verification still fails in the native path; in this mirror
    config is bound only through exact policy == trailer-policy
    equality, so the mirror re-verification passes exactly when
    the tip policy equals the repaired policy). Committed
    authority is never relaxed: success requires a full
    verify_authorized_policy pass against the tip.

    Journal-absent limitation: RETAINED-OPEN (owner: Windows lane).
    By default a journal-absent startup refuses, exactly as the
    mirror's verify does. Only an explicit
    allow_descriptor_only=True (the standalone/test-home mode,
    mirroring the native Loop's journal-absent descriptor-only
    branch) returns the descriptor-verified policy, flagged with
    mode "descriptor_only_retained_open" so it can never be
    mistaken for journal-tip proof. Standalone fixture behaviour
    is not proof of the production authority gate: closure needs
    confirmation, on the real service host, that the service home
    IS the EA owner directory (which always carries journal.bin),
    after which the native else-branch must refuse."""
    if journal.committed_trailer is None:
        if allow_descriptor_only and isinstance(exported_policy, dict) \
                and isinstance(exported_authority, dict) \
                and exported_policy.get("confirmed") \
                and exported_authority.get("policy_digest") \
                == _digest(exported_policy) \
                and exported_authority.get("binding") \
                == exported_policy.get("binding"):
            return (copy.deepcopy(exported_policy), False,
                    "descriptor_only_retained_open")
        _fail("operating_policy_authority_absent")
    try:
        return (verify_authorized_policy(journal, exported_authority,
                                         exported_policy),
                False, "verified")
    except AdoptionError:
        pass
    policy, authority = operator_repair_export(journal)
    return (verify_authorized_policy(journal, authority, policy),
            True, "repaired")


# ---------------- ROUND18 Item 2 (a)/(d): candidate file ceremony ----

def publish_candidate_request_checked(request: dict, files: dict, *,
                                      home: str,
                                      common_data_path=None) -> str:
    """ROUND18 Item 2 (a)/(d): the production candidate-publication
    route in the mirror, with the P1 store/writer fix applied to
    it. `files` is an in-memory home (path -> exact bytes); `home`
    is the resolved-home string used for the capacity preflight
    (an absolute home, or a relative home resolved against
    common_data_path). Order mirrors native
    AZPublishCandidateRequest: (1) the resolved-home 258-unit
    capacity preflight runs BEFORE any write, so an overlimit home
    refuses with `files` unchanged; (2) the artifact name is the
    full 64-hex digest, never truncated; (3) the request file and
    the retained artifact are read back and byte-compared before
    the digest is returned. A failed read-back is a failed
    publication even if files were written."""
    from az03_native.service_contracts import proof_home_capacity

    payload = _canonical(request).encode()
    digest = hashlib.sha256(payload).hexdigest()
    if not _is_hex64(digest):
        _fail("operating_encode")
    if not proof_home_capacity(home, common_data_path):
        _fail("operating_path_capacity")
    files[home + "clock-candidate-request.bin"] = payload
    files[home + "clock-proof/artifacts/" + digest] = payload
    _readback_candidate_files(files, home, digest, payload)
    return digest


def _readback_candidate_files(files: dict, home: str, digest: str,
                              payload: bytes) -> bool:
    """Canonical read-back for a published candidate request: the
    wrapped request file and the retained artifact must both equal
    the published payload bytes exactly."""
    if files.get(home + "clock-candidate-request.bin") != payload \
            or files.get(home + "clock-proof/artifacts/" + digest) \
            != payload:
        _fail("operating_publish_readback")
    return True


def acquire_candidate_request(files: dict, *, home: str, binding: dict):
    """ROUND18 Item 2 (a): production service acquisition. FAILS
    CLOSED on absence (operating_candidate_absent): unlike the EA
    Controller's legacy Panel-direct path, a service acquisition
    with no request file never passes. A present request must be
    bound to this service, carry a clock action, and have its
    retained artifact byte-identical to the request payload.
    Returns (request, digest); only an acquired pair arms
    publish_candidate_result_checked."""
    request_bytes = files.get(home + "clock-candidate-request.bin")
    if request_bytes is None:
        _fail("operating_candidate_absent")
    request = json.loads(request_bytes.decode())
    digest = hashlib.sha256(request_bytes).hexdigest()
    _readback_candidate_files(files, home, digest, request_bytes)
    if request.get("binding") != binding:
        _fail("operating_candidate_binding")
    if request.get("action") not in ("clock_lease_policy",
                                     "clock_recovery"):
        _fail("operating_candidate_action")
    return request, digest


def published_candidate_gate(files: dict, *, home: str,
                             published_digest, publish_attempted=False):
    """ROUND18 Item 2 (a): the Confirm-time published gate in the
    mirror. When published_digest is not None (the Panel published
    a candidate for this staged action), the request file MUST be
    present and its digest MUST equal the published digest;
    absent raises operating_candidate_absent and a different
    digest raises operating_candidate_digest. When
    published_digest is None, returns None only if no request file
    exists (the legacy Panel-direct path); a file present without
    a published digest is returned for the caller's full candidate
    validation, never silently passed.

    ROUND18 Item 3 (g): the attempted-publish latch (F2). When
    publish_attempted is True and no published digest was
    recorded, an absent file refuses with
    operating_candidate_publish_failed instead of falling back
    to the legacy path: a failed publication must not silently
    downgrade a candidate-evidence Confirm into a no-evidence
    one. A present file is still returned for full validation,
    latch or not, and publish_attempted=False (never attempted,
    or abandoned via Cancel / superseded by a new Stage) keeps
    the legacy path exactly as before."""
    request_bytes = files.get(home + "clock-candidate-request.bin")
    if publish_attempted and published_digest is None \
            and request_bytes is None:
        _fail("operating_candidate_publish_failed")
    if published_digest is not None:
        if request_bytes is None:
            _fail("operating_candidate_absent")
        digest = hashlib.sha256(request_bytes).hexdigest()
        if digest != published_digest:
            _fail("operating_candidate_digest")
        return json.loads(request_bytes.decode()), digest
    if request_bytes is None:
        return None
    return (json.loads(request_bytes.decode()),
            hashlib.sha256(request_bytes).hexdigest())


def publish_candidate_result_checked(files: dict, *, home: str,
                                     acquired, result: dict) -> None:
    """ROUND18 Item 2 (a): production candidate-result publication.
    Requires an acquired (request, digest) pair: the result must
    name that request id and digest, share its binding, and pass
    candidate-result shape validation (candidate status,
    evidence-local sequence 1, zero coverage rows). This does NOT
    mint a result from a ready frame — a ready frame fails shape
    validation here — and it never fabricates result files: the
    candidate frame comes from produce_candidate_result (ROUND20
    Item 1: the native Loop candidate mode, which pairs under the
    staged unconfirmed policy and builds only a candidate frame).
    A ready snapshot is never an acceptable input here."""
    if acquired is None:
        _fail("operating_candidate_absent")
    request, digest = acquired
    if result.get("request_id") != request.get("request_id") \
            or result.get("request_digest") != digest:
        _fail("operating_candidate_request")
    if result.get("binding") != request.get("binding"):
        _fail("operating_candidate_binding")
    frame = result.get("frame")
    if not isinstance(frame, dict) \
            or frame.get("clock_status") != "candidate" \
            or frame.get("sequence") != 1 \
            or frame.get("coverage_rows"):
        _fail("operating_candidate_coverage")
    payload = _canonical(result).encode()
    files[home + "clock-candidate-result.bin"] = payload
    if files.get(home + "clock-candidate-result.bin") != payload:
        _fail("operating_publish_readback")


def produce_candidate_result(acquired, *, files, home, config,
                             current_challenge, marker, service_instance,
                             clockmap, now_uptime_msc,
                             make_producer, operating_loaded=False):
    """ROUND20 Item 1: Loop candidate-mode production in the mirror.
    Mirrors native CAZServiceLoop VerifyCandidateLinkage +
    ConfigureCandidateProducer + BuildCandidateResult +
    CandidateProducerStep for the single-pair path (the mirror
    producer pairs in one call; the native Loop stages one request
    per Step). Linkage is re-verified fresh against the request
    file, the current challenge file contents (supplied as
    current_challenge) and the process marker — nothing is trusted
    from acquisition time: a substituted request digest, a replaced
    challenge, a foreign marker, an expired request, a confirmed
    policy, a config mismatch, or a history mismatch refuses
    fail-closed. Check order follows native VerifyCandidateLinkage:
    request/history (RequestValid) before expiry, expiry before
    loaded config, loaded config before the loaded clockmap, then
    challenge, then marker (review M4).
    service_instance is the Loop's own instance (native
    m_service_instance, Loop.mqh:1048-1049): the marker is compared
    against it, NOT against the challenge (review I1). The native
    AZClockChallenge has no service_instance field (Types.mqh),
    so a challenge service_instance value in this mirror is
    mirror-only fixture data and is ignored by the challenge
    comparison, which covers only the native fields (binding,
    owner_generation, consumer_instance, nonce,
    issued_uptime_msc) present on either side. The result frame's
    service_instance is likewise the Loop instance, not the
    challenge's. clockmap is the loaded clockmap (native
    ReloadClockMap + m_map_digest vs policy historical_digest,
    Loop.mqh:1043-1045, review I2): its history digest must equal
    the policy historical_digest, or the production refuses; the
    request's own historical rows alone are only the RequestValid
    internal check. A home with an operating policy already loaded
    refuses with operating_candidate_transition_required: a
    recovery candidate pair needs a committed transition record
    before any candidate pair (native limitation, still open).
    The producer is built by the caller-supplied make_producer
    factory (policy, historical_rows, challenge) -> producer; its
    writer's retained head is verified under the candidate lineage
    only, so a retained operating prefix refuses with
    operating_candidate_transition_required while a retained
    candidate prefix is kept. The built frame is candidate status,
    evidence-local sequence 1, zero coverage rows, the pair lease
    and proof head, and is published through
    publish_candidate_result_checked — a ready frame can never
    pass that gate. Returns the published result dict."""
    from az03_native.clock_producer import ClockError, history_digest
    if acquired is None:
        _fail("operating_candidate_absent")
    request, digest = acquired
    request_bytes = files.get(home + "clock-candidate-request.bin")
    if request_bytes is None:
        _fail("operating_candidate_absent")
    if hashlib.sha256(request_bytes).hexdigest() != digest:
        _fail("operating_candidate_digest")
    reread = json.loads(request_bytes.decode())
    if reread.get("request_id") != request.get("request_id"):
        _fail("operating_candidate_request")
    if reread.get("binding") != request.get("binding"):
        _fail("operating_candidate_binding")
    if reread.get("action") not in ("clock_lease_policy",
                                    "clock_recovery"):
        _fail("operating_candidate_action")
    policy = reread.get("policy", {})
    if policy.get("confirmed"):
        _fail("operating_candidate_unconfirmed")
    historical = reread.get("historical", {})
    rows = historical.get("rows", []) if isinstance(historical, dict) \
        else []
    if policy.get("historical_digest") != history_digest(
            rows, reread.get("binding", {})):
        _fail("operating_candidate_history")
    if now_uptime_msc > reread.get("expires_uptime_msc", 0):
        _fail("operating_candidate_stale")
    if config.get("config_id") != policy.get("config_id") \
            or config.get("config_version") != policy.get("config_version"):
        _fail("operating_candidate_config")
    clockmap_rows = clockmap.get("rows", []) \
        if isinstance(clockmap, dict) else []
    if policy.get("historical_digest") != history_digest(
            clockmap_rows, reread.get("binding", {})):
        _fail("operating_candidate_history")
    req_challenge = reread.get("challenge", {})
    if not isinstance(current_challenge, dict) or not isinstance(
            req_challenge, dict) or any(
            current_challenge.get(field) != req_challenge.get(field)
            for field in ("binding", "owner_generation",
                          "consumer_instance", "nonce",
                          "issued_uptime_msc")
            if field in current_challenge or field in req_challenge):
        _fail("operating_candidate_challenge")
    if not isinstance(marker, dict) \
            or marker.get("binding") != reread.get("binding") \
            or marker.get("service_instance") != service_instance:
        _fail("operating_runtime_marker")
    if operating_loaded:
        _fail("operating_candidate_transition_required")
    producer = make_producer(policy, rows, reread.get("challenge"))
    try:
        producer.writer.begin(producer.lineages())
    except ClockError:
        _fail("operating_candidate_transition_required")
    lease = producer.acquire_pair()
    if producer.coverage_rows():
        _fail("operating_candidate_coverage")
    head = dict(producer.writer.head)
    if head.get("last_sequence", 0) < 1 or not _is_hex64(
            head.get("last_digest", "")):
        _fail("operating_candidate_proof_head")
    result = {"binding": copy.deepcopy(reread.get("binding")),
              "request_id": reread.get("request_id"),
              "request_digest": digest,
              "frame": {"clock_status": "candidate", "sequence": 1,
                        "coverage_rows": [],
                        "lease": copy.deepcopy(lease),
                        "proof_head": head,
                        "produced_uptime_msc": producer.produced_uptime_msc,
                        "pair_uptime_msc": producer.pair_uptime_msc,
                        "service_instance": service_instance,
                        "consumer_instance": reread.get(
                            "challenge", {}).get("consumer_instance"),
                        "challenge_nonce": reread.get(
                            "challenge", {}).get("nonce")}}
    publish_candidate_result_checked(files, home=home, acquired=acquired,
                                     result=result)
    return result


# ---------------- adoption ----------------

def _marker_equal(a, b) -> bool:
    return (isinstance(a, dict) and isinstance(b, dict)
            and a.get("binding") == b.get("binding")
            and a.get("service_instance") == b.get("service_instance")
            and a.get("started_uptime_msc") == b.get("started_uptime_msc"))


def fresh_pair_frame(frame: dict, *, pair_uptime_msc: int,
                     produced_uptime_msc: int) -> dict:
    """A frame from a fresh pair (new pair_uptime): the only frame that
    can clear an observed check gap. Refreshing a frame from the old
    pair cannot revive it."""
    out = copy.deepcopy(frame)
    out["pair_uptime_msc"] = pair_uptime_msc
    out["produced_uptime_msc"] = produced_uptime_msc
    if out.get("lease") is not None:
        out["lease"] = dict(out["lease"], pair_uptime_msc=pair_uptime_msc)
    return out


class BoundedAdoption:
    """ROUND16 Section B: the Timer mirror of Controller adoption.
    The cursor and the pending frame survive across timer_step calls;
    each call advances replay by at most one batch (<= 256 records,
    including any uncached dependency batch: a coalesce reference
    outside the verified group refuses instead of pulling extra
    records beyond the budget) and PENDING installs nothing. Phase 0
    = idle, 1 = verifying the committed head (so it can be
    MarkAccepted), 2 = verifying the staged target head. MarkAccepted
    for the NEW head happens only after the journal commit in the
    completing step; MarkAccepted for the COMMITTED head happens in
    phase 1 because proves_coverage_advance requires an accepted
    state, and it records cursor state only, granting no capability
    by itself. A pre-commit freshness failure (marker changed, quote
    stale or absent) discards the attempt WITHOUT poisoning: the
    frame is simply not adopted. A failed journal commit returns
    status "error" with no MarkAccepted and no state change, so a
    retry re-runs the commit-time rechecks before committing. An
    ERROR cursor is discarded, never resumed (a failed fold may have
    partially applied one batch). timer_step returns a dict with
    status ("pending", "ready", "blocked", "error"), phase,
    decoded_delta (records decoded by this step, 0 on a refused or
    already-ready step), code (refusal, when blocked/error), and
    state (the new state, only when ready, or a poisoned state when
    the post-commit MarkAccepted itself fails). The input state is
    never mutated; clock_now is accepted for signature parity with
    adopt_frame (the runtime's own monotonic source is authority).
    """

    def __init__(self, state: dict, journal: OperatingJournal):
        self._state = copy.deepcopy(state)
        self.journal = journal
        self._cursor = None
        self._phase = 0
        self._frame = None
        self._marker_before = None
        self._accepted_verified_head = None

    def _accepted(self):
        checkpoint = self._state["checkpoint"]
        return checkpoint.get("proof_head"), checkpoint.get("coverage")

    def _blocked(self, code, decoded_delta=0):
        return {"status": "blocked", "phase": self._phase,
                "decoded_delta": decoded_delta, "code": code,
                "state": None}

    def timer_step(self, frame: dict, *, store, lineages, runtime,
                   marker_before, marker_now, quote, clock_now: int) -> dict:
        from az03_native.clock_producer import ReplayCursor, ReplayStatus
        if self._phase != 0 and not _marker_equal(self._marker_before, marker_now):
            self._cursor = None
            self._phase = 0
            return self._blocked("operating_runtime_marker")
        if not isinstance(frame, dict) \
                or frame.get("clock_status") == "candidate":
            return self._blocked("operating_candidate_never_ready")
        if not _marker_equal(marker_before, marker_now):
            return self._blocked("operating_runtime_marker")
        marker = marker_now
        if marker.get("service_instance") != frame.get("service_instance"):
            return self._blocked("operating_runtime_marker")
        # ROUND16 Section C (M6, partial): the caller-supplied
        # attempt-start marker must ALSO name this frame's
        # service instance and binding. Residual DI limitation,
        # stated honestly: the mirror receives both markers from
        # its caller, so it proves marker consistency, not the
        # fresh-disk-read freshness native Timer gets from
        # AZReadClockProcessMarker; a caller fabricating two
        # equal markers is outside what this mirror can prove.
        if marker_before.get("service_instance") \
                != frame.get("service_instance") \
                or (frame.get("binding") is not None
                    and marker_before.get("binding")
                    != frame.get("binding")):
            return self._blocked("operating_runtime_marker")
        if store is None or lineages is None:
            return self._blocked("operating_proof_store_required")
        head = frame.get("head")
        proposed = frame.get("coverage")
        if not isinstance(head, dict) or not isinstance(proposed, dict):
            return self._blocked("operating_frame_incomplete")
        if proposed.get("digest") != coverage_digest(proposed):
            return self._blocked("operating_coverage_digest")
        runtime_frame = {key: frame[key] for key in (
            "service_instance", "consumer_instance", "challenge_nonce",
            "produced_uptime_msc", "pair_uptime_msc", "proof_head")
            if key in frame}
        runtime_frame["proof_head"] = head
        if frame.get("lease") is not None:
            runtime_frame["lease"] = frame["lease"]
        try:
            runtime.accept(runtime_frame, marker)
        except ValueError as exc:
            return self._blocked(str(exc) or "operating_runtime_error")
        lease = frame.get("lease")
        if lease is not None and quote is not None:
            try:
                runtime.now(lease, quote, marker)
            except ValueError as exc:
                return self._blocked(str(exc) or "operating_runtime_error")
        if self._phase == 0:
            self._frame = copy.deepcopy(frame)
            self._marker_before = copy.deepcopy(marker_before)
            accepted_head, _ = self._accepted()
            accepted_known = (self._cursor is not None
                              and self._accepted_verified_head == accepted_head)
            self._phase = 1 if accepted_head is not None and not accepted_known else 2
        accepted_head, accepted_coverage = self._accepted()
        head = self._frame["head"]
        proposed = self._frame["coverage"]
        target_head = accepted_head if self._phase == 1 else head
        if self._cursor is None:
            self._cursor = ReplayCursor()
        before_decode = self._cursor.decode_count()
        # advance() starts a fresh target itself when it holds none,
        # and otherwise resumes or suffix-extends; either way exactly
        # one batch is decoded by this step.
        status = self._cursor.advance(target_head, store, lineages)
        decoded_delta = self._cursor.decode_count() - before_decode
        if status == ReplayStatus.PENDING:
            return {"status": "pending", "phase": self._phase,
                    "decoded_delta": decoded_delta, "code": "",
                    "state": None}
        if status == ReplayStatus.ERROR:
            code = self._cursor.error_code() or "operating_replay_error"
            self._cursor = None
            self._phase = 0
            self._frame = None
            self._marker_before = None
            return self._blocked(code, decoded_delta)
        if self._phase == 1:
            if not self._cursor.mark_accepted(accepted_head,
                                             accepted_coverage):
                self._cursor = None
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return self._blocked("operating_accepted_state_mismatch",
                                     decoded_delta)
            self._accepted_verified_head = copy.deepcopy(accepted_head)
            self._frame = copy.deepcopy(frame)
            self._phase = 2
            return {"status": "pending", "phase": self._phase,
                    "decoded_delta": decoded_delta, "code": "",
                    "state": None}
        replayed = self._cursor.ready_coverage()
        for field in ("rows", "row_proof_records", "proof_chain_digests",
                      "digest", "binding", "historical_digest",
                      "policy_generation", "sequence"):
            if replayed.get(field) != proposed.get(field):
                self._cursor = None
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return self._blocked("operating_coverage_replay_mismatch",
                                     decoded_delta)
        if accepted_head is not None and accepted_coverage is not None:
            if not self._cursor.proves_coverage_advance(
                    accepted_head, accepted_coverage, head, proposed):
                self._cursor = None
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return self._blocked("operating_coverage_advance_unproven",
                                     decoded_delta)
        # A completed old target remains proof evidence only. Catch up to
        # the latest exact frame before staging any capability or journal.
        if _digest_any(frame) != _digest_any(self._frame):
            if frame["sequence"] <= self._frame["sequence"]:
                self._cursor = None
                self._phase = 0
                return self._blocked("service_binding_sequence_or_time", decoded_delta)
            self._frame = copy.deepcopy(frame)
            return {"status": "pending", "phase": self._phase,
                    "decoded_delta": decoded_delta, "code": "", "state": None}
        # Commit-time freshness recheck, BEFORE any journal mutation:
        # the marker must still equal the attempt-start marker, and
        # Now must still pass on the quote supplied with this step.
        if not _marker_equal(self._marker_before, marker_now):
            self._cursor = None
            self._phase = 0
            self._frame = None
            self._marker_before = None
            return self._blocked("operating_runtime_marker", decoded_delta)
        lease = self._frame.get("lease")
        if lease is not None and quote is not None:
            try:
                runtime.now(lease, quote, marker_now)
            except ValueError as exc:
                self._cursor = None
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return self._blocked(str(exc) or "operating_runtime_error",
                                     decoded_delta)
        # ROUND16 Section C (M2/M6 alignment with native Timer):
        # a repeat frame (same coverage, same lease, same head, same
        # accepted service sequence) carries no new authority. It
        # still passed the commit-time marker + Now recheck above,
        # but it must NOT stage or commit a trailer: the journal is
        # untouched and the checkpoint is unchanged. A same-coverage
        # frame at the SAME sequence with a different lease or head
        # is not a repeat — native equality refuses it — so it blocks
        # here instead of committing. A same-coverage frame with an
        # ADVANCING sequence is a fresh frame: it falls through to
        # the commit path below, which updates lease/head/service
        # cursor without mutating coverage (plan equality case).
        if accepted_coverage is not None \
                and proposed["digest"] == accepted_coverage["digest"]:
            accepted_lease = self._state["checkpoint"].get("lease") or {}
            same_lease = (lease or {}).get("id") == accepted_lease.get("id")
            same_head = head.get("last_digest") \
                == (accepted_head or {}).get("last_digest") \
                and head.get("last_sequence") \
                == (accepted_head or {}).get("last_sequence")
            same_sequence = self._frame.get("sequence") == \
                self._state["checkpoint"].get("accepted_service_sequence")
            if same_lease and same_head and same_sequence:
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return {"status": "ready", "phase": 0,
                        "decoded_delta": decoded_delta, "code": "",
                        "state": copy.deepcopy(self._state)}
            if same_sequence and not (same_lease and same_head):
                self._cursor = None
                self._phase = 0
                self._frame = None
                self._marker_before = None
                return self._blocked("operating_service_lease",
                                     decoded_delta)
        # (The equal-coverage case returned above; only genuinely new
        # coverage reaches this commit path.)
        new_coverage = copy.deepcopy(proposed)
        new_state = copy.deepcopy(self._state)
        new_checkpoint = {"policy": self._state["checkpoint"]["policy"],
                          "lease": copy.deepcopy(lease),
                          "coverage": new_coverage,
                          "proof_head": copy.deepcopy(head),
                          "lineages": copy.deepcopy(lineages),
                          "accepted_service_sequence":
                              self._frame.get("sequence", 0),
                          "last_server": proposed["rows"][-1]["server_until"]
                          if proposed["rows"]
                          else self._state["checkpoint"]["last_server"],
                          "last_utc": proposed["rows"][-1]["utc_until"]
                          if proposed["rows"]
                          else self._state["checkpoint"]["last_utc"]}
        new_state["checkpoint"] = new_checkpoint
        trailer = {"checkpoint": copy.deepcopy(new_checkpoint),
                   "digest": _digest(new_checkpoint)}
        self.journal.stage_trailer(trailer)
        try:
            self.journal.commit(new_state)
        except ValueError as exc:
            self._phase = 0
            self._frame = None
            self._marker_before = None
            return {"status": "error", "phase": self._phase,
                    "decoded_delta": decoded_delta,
                    "code": str(exc) or "operating_journal_commit_failed",
                    "state": None}
        # Only now may the cursor record acceptance.
        if not self._cursor.mark_accepted(head, proposed):
            new_state["poisoned"] = True
            self._phase = 0
            self._frame = None
            self._marker_before = None
            return {"status": "error", "phase": self._phase,
                    "decoded_delta": decoded_delta,
                    "code": "operating_mark_accepted_failed",
                    "state": new_state}
        self._accepted_verified_head = copy.deepcopy(head)
        new_state["feed_watermark"] = self._frame.get(
            "produced_server",
            proposed["rows"][-1]["server_until"] if proposed["rows"] else 0)
        self._state = new_state
        self._phase = 0
        self._frame = None
        self._marker_before = None
        return {"status": "ready", "phase": 0,
                "decoded_delta": decoded_delta, "code": "",
                "state": new_state}


def adopt_frame(state: dict, frame: dict, *, store, lineages, runtime,
                marker_before, marker_after, quote, journal: OperatingJournal,
                clock_now: int) -> dict:
    """Adopt one service frame into controller state, in Task 4 order.
    Returns the NEW state; the input state is never mutated, so every
    refusal leaves accepted state/feed/regions/attempts unchanged.
    Single-shot convenience: loops the bounded BoundedAdoption
    timer_step primitive (one batch per step) until it completes;
    Timer callers must drive timer_step once per call instead, so a
    long retained stream never verifies in one call. A blocked or
    error step raises AdoptionError with the refusal code, exactly as
    the previous direct implementation did."""
    driver = BoundedAdoption(state, journal)
    while True:
        result = driver.timer_step(
            frame, store=store, lineages=lineages, runtime=runtime,
            marker_before=marker_before, marker_now=marker_after,
            quote=quote, clock_now=clock_now)
        if result["status"] == "ready":
            return result["state"]
        if result["status"] == "pending":
            continue
        raise AdoptionError(result["code"] or "operating_adoption_error")


def bar_boundary(effective: dict, timeframe: str, server_open,
                 server_close, successor_open, *, developing: bool = False) -> bool:
    """Task 4 bar-boundary wrapper over the shared bar_ready check:
    one M5 and one H1 completed bar beyond the immutable map endpoint,
    complete span and successor opens, internal gap despite equal
    endpoint offsets, developing-H1 observed-open exemption, and no
    late signal. Raw flags/bars and earlier consumed regions/attempts/
    migration bytes are untouched by this read-only check."""
    return bar_ready(effective, timeframe, server_open, server_close,
                     successor_open, developing=developing)
