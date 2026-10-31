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
              "stage_uptime_msc": stage_uptime_msc,
              "expires_uptime_msc": stage_uptime_msc + STAGE_LIFETIME_MSC,
              "staged_policy_digest": _digest(policy)}
    return staged


def confirm_policy(staged: dict, candidate: dict, *, confirm_uptime: int,
                   account: dict, current_challenge: dict,
                   consumed_digest: str, journal: OperatingJournal,
                   state: dict) -> dict:
    """Actual Confirm. Refreshes the account (the caller supplies the
    current bound account snapshot), replays the candidate in the
    caller, and rechecks every guard; commits policy/trailer ONCE.
    Any refusal leaves state and trailer byte-identical and exports
    nothing. Confirm may refresh the pair only for identical staged
    bytes: a candidate whose map/policy digest differs from the staged
    digest refuses."""
    if candidate.get("request_id") != staged["request_id"]:
        _fail("operating_candidate_request")
    if candidate.get("challenge") != staged["challenge"]:
        _fail("operating_candidate_challenge")
    if current_challenge != staged["challenge"]:
        _fail("operating_candidate_replaced_challenge")
    if confirm_uptime > staged["expires_uptime_msc"]:
        _fail("operating_candidate_stale")
    produced = candidate.get("produced_uptime_msc")
    if type(produced) is not int or confirm_uptime - produced > MAX_OBSERVATION_GAP_MSC \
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
    if account.get("positions") or account.get("orders"):
        _fail("operating_candidate_pending_order")
    if not account.get("resolved", True):
        _fail("operating_candidate_unresolved")
    if consumed_digest is None:
        _fail("operating_candidate_consumed_mapping")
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


def adopt_frame(state: dict, frame: dict, *, store, lineages, runtime,
                marker_before, marker_after, quote, journal: OperatingJournal,
                clock_now: int) -> dict:
    """Adopt one service frame into controller state, in Task 4 order.
    Returns the NEW state; the input state is never mutated, so every
    refusal leaves accepted state/feed/regions/attempts unchanged."""
    if not isinstance(frame, dict) or frame.get("clock_status") == "candidate":
        _fail("operating_candidate_never_ready")
    if not _marker_equal(marker_before, marker_after):
        _fail("operating_runtime_marker")
    marker = marker_after
    if marker.get("service_instance") != frame.get("service_instance"):
        _fail("operating_runtime_marker")
    if store is None or lineages is None:
        _fail("operating_proof_store_required")
    head = frame.get("head")
    proposed = frame.get("coverage")
    if not isinstance(head, dict) or not isinstance(proposed, dict):
        _fail("operating_frame_incomplete")
    if proposed.get("digest") != coverage_digest(proposed):
        _fail("operating_coverage_digest")
    # Runtime acceptance with the independently refreshed bound quote.
    # The runtime's own Accept/Now rules (challenge, freshness, pair,
    # quote agreement, gap preservation) apply unchanged.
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
        raise AdoptionError(str(exc)) from exc
    lease = frame.get("lease")
    if lease is not None and quote is not None:
        try:
            runtime.now(lease, quote, marker)
        except ValueError as exc:
            raise AdoptionError(str(exc)) from exc
    # Cursor replay to READY; PENDING and ERROR both refuse, and the
    # verified suffix cache stays evidence-only.
    from az03_native.clock_producer import ReplayCursor, ReplayStatus
    cursor = ReplayCursor()
    status = cursor.reset_and_verify(head, store, lineages)
    while status == ReplayStatus.PENDING:
        status = cursor.advance(head, store, lineages)
    if status != ReplayStatus.READY:
        _fail(cursor.error_code() or "operating_replay_error")
    replayed = cursor.ready_coverage()
    for field in ("rows", "row_proof_records", "proof_chain_digests",
                  "digest", "binding", "historical_digest",
                  "policy_generation", "sequence"):
        if replayed.get(field) != proposed.get(field):
            _fail("operating_coverage_replay_mismatch")
    accepted_head = state["checkpoint"]["proof_head"]
    accepted_coverage = state["checkpoint"]["coverage"]
    if accepted_head is not None and accepted_coverage is not None:
        # ProvesCoverageAdvance BEFORE any journal/feed mutation.
        # The cursor must first be brought to the MarkAccepted state
        # for the previously adopted head: replay the accepted head,
        # mark it, then advance to the target and prove.
        prior = ReplayCursor()
        prior_status = prior.reset_and_verify(accepted_head, store, lineages)
        while prior_status == ReplayStatus.PENDING:
            prior_status = prior.advance(accepted_head, store, lineages)
        if prior_status != ReplayStatus.READY:
            _fail(prior.error_code() or "operating_replay_error")
        if not prior.mark_accepted(accepted_head, accepted_coverage):
            _fail("operating_accepted_state_mismatch")
        target_status = prior.advance(head, store, lineages)
        while target_status == ReplayStatus.PENDING:
            target_status = prior.advance(head, store, lineages)
        if target_status != ReplayStatus.READY:
            _fail(prior.error_code() or "operating_replay_error")
        if not prior.proves_coverage_advance(accepted_head, accepted_coverage,
                                             head, proposed):
            _fail("operating_coverage_advance_unproven")
        cursor = prior
    # Equality: a fresh same-coverage frame updates lease/head/service
    # cursor only; it does not append or mutate coverage.
    if accepted_coverage is not None and proposed["digest"] == accepted_coverage["digest"]:
        new_coverage = copy.deepcopy(accepted_coverage)
    else:
        new_coverage = copy.deepcopy(proposed)
    new_state = copy.deepcopy(state)
    new_checkpoint = {"policy": state["checkpoint"]["policy"],
                      "lease": copy.deepcopy(lease),
                      "coverage": new_coverage,
                      "proof_head": copy.deepcopy(head),
                      "lineages": copy.deepcopy(lineages),
                      "accepted_service_sequence": frame.get("sequence", 0),
                      "last_server": proposed["rows"][-1]["server_until"]
                      if proposed["rows"] else state["checkpoint"]["last_server"],
                      "last_utc": proposed["rows"][-1]["utc_until"]
                      if proposed["rows"] else state["checkpoint"]["last_utc"]}
    new_state["checkpoint"] = new_checkpoint
    # Stage the trailer with ordinary state and commit ONCE, before
    # exposing the service/effective view or feed advancement.
    trailer = {"checkpoint": copy.deepcopy(new_checkpoint),
               "digest": _digest(new_checkpoint)}
    journal.stage_trailer(trailer)
    try:
        journal.commit(new_state)
    except AdoptionError:
        raise
    except ValueError as exc:
        raise AdoptionError(str(exc)) from exc
    # Only now may the cursor record acceptance.
    if not cursor.mark_accepted(head, proposed):
        new_state["poisoned"] = True
        _fail("operating_mark_accepted_failed")
    new_state["feed_watermark"] = frame.get(
        "produced_server",
        proposed["rows"][-1]["server_until"] if proposed["rows"] else 0)
    return new_state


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
