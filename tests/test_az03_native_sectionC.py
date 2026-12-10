"""ROUND16 Section C (Python mirror): native ceremony/export and the
Python mirror — candidate Confirm hardening, committed-journal policy
authority/export with descriptors, repeat-frame no-commit alignment,
Section A M1, and Section B M1/M2/M6 carryovers.

Native cases with the same names live in
mt5/Tests/AZ03/ClockIntegrationCases.mqh and
mt5/Tests/AZ03/ClockProvisioningCases.mqh and are NOT RUN on this
machine. Python mirrors are not native execution evidence. No Live,
MT5, Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_sectionC.py
"""

import copy
import hashlib
import json

import pytest
from test_az03_native_clock_adoption import (
    MARKER,
    _adoptable,
    _advance_producer,
    _runtime_and_frame,
    _runtime_quote,
)
from test_az03_native_clock_producer import (
    BINDING,
    _booted_producer,
)

from az03_native import clock_producer as cp
from az03_native.clock_adoption import (
    AdoptionError,
    BoundedAdoption,
    OperatingJournal,
    check_consumed_mapping,
    confirm_policy,
    consumed_mapping_digest,
    empty_state,
    export_authorized_policy_with_descriptor,
    repair_export_from_authority,
    stage_candidate,
    validate_candidate_proof,
    verify_authorized_policy,
)
from az03_native.service_contracts import (
    coverage_digest,
    lease_policy,
    service_clock_operating,
)


def _policy_map():
    hist = {"binding": dict(BINDING), "id": "clock-1", "rows": []}
    policy = {"binding": dict(BINDING), "id": "policy-1",
              "config_id": "cfg", "config_version": "1",
              "build_hash": "a" * 64, "reference_hash": "b" * 64,
              "historical_digest": "c" * 64, "generation": 1,
              "offset_seconds": 10800, "max_lease_seconds": 600,
              "renew_seconds": 300, "max_observation_gap_msc": 3000,
              "confirmed": False}
    return hist, policy


def _staged():
    hist, policy = _policy_map()
    return stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"}, 500000,
                           "req-1")


def _candidate(staged, *, produced=501000, pair=500000):
    return {"request_id": staged["request_id"],
            "challenge": dict(staged["challenge"]),
            "map": copy.deepcopy(staged["map"]),
            "policy": copy.deepcopy(staged["policy"]),
            "produced_uptime_msc": produced, "pair_uptime_msc": pair,
            "lease": {"observed_utc": 1699989200, "pair_uptime_msc": pair,
                      "offset_seconds": 10800}}


def _account(**over):
    account = {"positions": [], "orders": [], "resolved": True,
               "binding": dict(BINDING)}
    account.update(over)
    return account


def _confirm(staged, candidate, *, account=None, **kw):
    journal = kw.pop("journal", OperatingJournal())
    state = kw.pop("state", empty_state())
    return confirm_policy(staged, candidate, confirm_uptime=501000,
                          account=_account() if account is None else account,
                          current_challenge={"consumer_instance": "ea-1",
                                             "nonce": "nonce-1"},
                          consumed_digest="d" * 64, journal=journal,
                          state=state, **kw)


# ---------------- Confirm: no safe defaults ----------------

def test_sectionC_confirm_missing_positions_refused():
    staged = _staged()
    account = _account()
    del account["positions"]
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged), account=account)


def test_sectionC_confirm_missing_orders_refused():
    staged = _staged()
    account = _account()
    del account["orders"]
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged), account=account)


def test_sectionC_confirm_missing_resolved_refused():
    staged = _staged()
    account = _account()
    del account["resolved"]
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged), account=account)


def test_sectionC_confirm_resolved_false_refused():
    staged = _staged()
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged),
                 account=_account(resolved=False))


def test_sectionC_confirm_missing_binding_refused():
    staged = _staged()
    account = _account()
    del account["binding"]
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged), account=account)


def test_sectionC_confirm_foreign_binding_refused():
    staged = _staged()
    foreign = dict(BINDING, symbol="XAUUSD")
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged),
                 account=_account(binding=foreign))


def test_sectionC_confirm_nonmonotonic_refused():
    staged = _staged()
    journal, state = OperatingJournal(), empty_state()
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged, produced=499000,
                                           pair=499000),
                       confirm_uptime=499500, account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_sectionC_confirm_future_produced_refused():
    staged = _staged()
    journal, state = OperatingJournal(), empty_state()
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged, produced=502000),
                       confirm_uptime=501000, account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_sectionC_confirm_missing_lease_refused():
    staged = _staged()
    candidate = _candidate(staged)
    del candidate["lease"]
    with pytest.raises(AdoptionError):
        _confirm(staged, candidate)


def test_sectionC_confirm_lease_offset_mismatch_refused():
    staged = _staged()
    candidate = _candidate(staged)
    candidate["lease"] = dict(candidate["lease"], offset_seconds=7200)
    with pytest.raises(AdoptionError):
        _confirm(staged, candidate)


def test_sectionC_confirm_runtime_quote_wired():
    """Confirm calls runtime.now on the candidate lease and current
    quote; a refusing runtime blocks Confirm with no commit."""

    class RefusingRuntime:
        def now(self, lease, quote, marker):
            raise ValueError("operating_quote_stale")

    staged = _staged()
    with pytest.raises(AdoptionError):
        _confirm(staged, _candidate(staged), runtime=RefusingRuntime(),
                 quote={"server_epoch": 1700000000}, marker={})
    # And a runtime without a quote refuses before any commit.
    staged = _staged()
    journal = OperatingJournal()
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged), confirm_uptime=501000,
                       account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=empty_state(), runtime=RefusingRuntime(),
                       marker={})
    assert journal.committed_trailer is None


# ---------------- Consumed mapping recompute ----------------

def test_sectionC_confirm_consumed_mapping_recomputed():
    view = [{"server_from": 1700000000, "server_until": 1700000100,
             "utc_from": 1699989200, "utc_until": 1699989300}]
    regions = [{"entered": 1699989250}]
    digest = consumed_mapping_digest(view)
    assert check_consumed_mapping(regions, view) is True
    staged = _staged()
    journal = OperatingJournal()
    new_state = confirm_policy(staged, _candidate(staged),
                               confirm_uptime=501000, account=_account(),
                               current_challenge={"consumer_instance": "ea-1",
                                                  "nonce": "nonce-1"},
                               consumed_digest=digest, journal=journal,
                               state=empty_state(),
                               consumed_regions=regions,
                               effective_view=view)
    assert new_state["checkpoint"]["policy"]["confirmed"] is True
    # Tampered digest refuses even with covered regions.
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged), confirm_uptime=501000,
                       account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="e" * 64, journal=OperatingJournal(),
                       state=empty_state(), consumed_regions=regions,
                       effective_view=view)
    # Uncovered region refuses even with the recomputed digest.
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged), confirm_uptime=501000,
                       account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest=digest, journal=OperatingJournal(),
                       state=empty_state(),
                       consumed_regions=[{"entered": 1699989400}],
                       effective_view=view)


# ---------------- Candidate proof replay (real store) ----------------

def test_sectionC_candidate_proof_replay_genuine_pair_only():
    """Genuine pair-only producer stream: quote/HTTP/lease records
    only, replayed from real store bytes to READY. The Python
    producer has no candidate mode, so the candidate lineage id here
    is the producer's actual lineage id, stated explicitly: the
    replay + kind gate are real, the candidate-lineage naming is a
    native-side contract (candidate-<request_digest>)."""
    producer, writer, store = _booted_producer()
    candidate = {"candidate_lineage_id": producer.lineage_id}
    validate_candidate_proof(candidate, store=store,
                             lineages=producer.lineages(),
                             proof_head=dict(writer.head))


def test_sectionC_candidate_proof_replay_forged_head_refused():
    producer, writer, store = _booted_producer()
    forged = dict(writer.head, last_digest="f" * 64)
    candidate = {"candidate_lineage_id": producer.lineage_id}
    with pytest.raises(AdoptionError):
        validate_candidate_proof(candidate, store=store,
                                 lineages=producer.lineages(),
                                 proof_head=forged)


def test_sectionC_candidate_proof_step_under_lineage_refused():
    """After polls, step records exist under the same lineage, so
    the candidate kind gate refuses: a candidate lease may never be
    referenced by a step/coalesce record."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    candidate = {"candidate_lineage_id": producer.lineage_id}
    with pytest.raises(AdoptionError):
        validate_candidate_proof(candidate, store=store,
                                 lineages=producer.lineages(),
                                 proof_head=dict(writer.head))


def test_sectionC_candidate_proof_missing_store_refused():
    with pytest.raises(AdoptionError):
        validate_candidate_proof({"candidate_lineage_id": "x"},
                                 store=None, lineages=None,
                                 proof_head={"last_sequence": 1})


# ---------------- Export descriptor: absent/torn/foreign/stale/revoked ---

def _confirmed(journal=None, state=None):
    staged = _staged()
    journal = journal or OperatingJournal()
    state = state or empty_state()
    confirm_policy(staged, _candidate(staged), confirm_uptime=501000,
                   account=_account(),
                   current_challenge={"consumer_instance": "ea-1",
                                      "nonce": "nonce-1"},
                   consumed_digest="d" * 64, journal=journal, state=state)
    return journal


def test_sectionC_export_descriptor_absent_refused():
    journal = OperatingJournal()
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, None, {"confirmed": True})


def test_sectionC_export_descriptor_roundtrip_and_repair():
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    assert policy["confirmed"] is True
    assert authority["authorization_sequence"] == journal.commit_count == 1
    assert authority["policy_digest"] is not None
    # Restart reload: committed state/trailer/identity copied, pending
    # lost — repair re-verifies without a new Confirm.
    journal2 = OperatingJournal()
    journal2.committed_state = copy.deepcopy(journal.committed_state)
    journal2.committed_trailer = copy.deepcopy(journal.committed_trailer)
    journal2.commit_count = journal.commit_count
    journal2.record_digest = journal.record_digest
    journal2.owner_generation = journal.owner_generation
    assert repair_export_from_authority(journal2, authority, policy) == policy


def test_sectionC_export_descriptor_torn_refused():
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    torn = dict(policy, id="policy-2")
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, authority, torn)


def test_sectionC_export_descriptor_foreign_refused():
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    foreign = dict(authority, binding=dict(BINDING, symbol="XAUUSD"))
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, foreign, policy)


def test_sectionC_export_descriptor_stale_refused():
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    # An ordinary later commit advances the journal tip; the old
    # descriptor no longer names the current tip.
    journal.commit(copy.deepcopy(journal.committed_state))
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, authority, policy)


def test_sectionC_export_descriptor_revoked_refused():
    journal = _confirmed()
    old_policy, old_authority = export_authorized_policy_with_descriptor(
        journal)
    # A later Confirm supersedes the policy in the same journal.
    hist2, policy2 = _policy_map()
    policy2 = dict(policy2, id="policy-2")
    staged2 = stage_candidate(hist2, policy2,
                              {"consumer_instance": "ea-1",
                               "nonce": "nonce-1"}, 600000, "req-2")
    candidate2 = {"request_id": "req-2",
                  "challenge": dict(staged2["challenge"]),
                  "map": copy.deepcopy(staged2["map"]),
                  "policy": copy.deepcopy(staged2["policy"]),
                  "produced_uptime_msc": 601000, "pair_uptime_msc": 600000,
                  "lease": {"observed_utc": 1699989200,
                            "pair_uptime_msc": 600000,
                            "offset_seconds": 10800}}
    confirm_policy(staged2, candidate2, confirm_uptime=601000,
                   account=_account(),
                   current_challenge={"consumer_instance": "ea-1",
                                      "nonce": "nonce-1"},
                   consumed_digest="d" * 64, journal=journal,
                   state=copy.deepcopy(journal.committed_state))
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, old_authority, old_policy)


def test_sectionC_synthetic_successor_is_not_journal_recovery():
    """LABELLED EXPLICITLY: a caller-retained successor dict (policy
    bytes held by the caller, no journal) is NOT a genuine
    journal-authorized recovery test and must NOT be presented as
    one. Genuine recovery is the repair test above: journal state
    authorizes it. This test asserts the synthetic fixture refuses."""
    journal = OperatingJournal()
    synthetic = {"confirmed": True, "id": "policy-1",
                 "binding": dict(BINDING)}
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, None, synthetic)
    with pytest.raises(AdoptionError):
        repair_export_from_authority(journal, None, synthetic)


# ---------------- Repeat-frame alignment (Section B M2/M6) ----------------

def _drive(driver, frame, *, store, lineages, runtime, marker, quote, clock):
    result = None
    while True:
        result = driver.timer_step(
            frame, store=store, lineages=lineages, runtime=runtime,
            marker_before=marker, marker_now=marker, quote=quote,
            clock_now=clock[0])
        if result["status"] != "pending":
            return result


def _adopted(producer, writer, store):
    _, frame = _adoptable(producer, writer, store)
    frame["sequence"] = 1
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    quote = _runtime_quote(frame["lease"], clock[0])
    journal = OperatingJournal()
    driver = BoundedAdoption(empty_state(), journal)
    result = _drive(driver, frame, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker=MARKER, quote=quote, clock=clock)
    assert result["status"] == "ready"
    return frame, runtime, quote, journal, result["state"], clock


def test_sectionC_repeat_frame_commits_nothing():
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    frame, runtime, quote, journal, adopted, clock = _adopted(
        producer, writer, store)
    assert journal.commit_count == 1
    # Repeat of the identical frame: ready, no new journal commit,
    # checkpoint unchanged.
    driver2 = BoundedAdoption(adopted, journal)
    result2 = _drive(driver2, frame, store=store,
                     lineages=producer.lineages(), runtime=runtime,
                     marker=MARKER, quote=quote, clock=clock)
    assert result2["status"] == "ready"
    assert journal.commit_count == 1
    assert result2["state"] == adopted


def test_sectionC_repeat_frame_changed_lease_blocked():
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    frame, runtime, quote, journal, adopted, clock = _adopted(
        producer, writer, store)
    changed = copy.deepcopy(frame)
    changed["lease"] = dict(frame["lease"], id="lease-other")
    driver2 = BoundedAdoption(adopted, journal)
    result2 = _drive(driver2, changed, store=store,
                     lineages=producer.lineages(), runtime=runtime,
                     marker=MARKER, quote=quote, clock=clock)
    assert result2["status"] == "blocked"
    assert result2["code"] == "operating_service_lease"
    assert journal.commit_count == 1


def test_sectionC_marker_before_instance_mismatch_blocked():
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    _, frame = _adoptable(producer, writer, store)
    frame["sequence"] = 1
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    quote = _runtime_quote(frame["lease"], clock[0])
    wrong_before = {"binding": dict(BINDING), "service_instance": "svc-2",
                    "started_uptime_msc": 0}
    driver = BoundedAdoption(empty_state(), OperatingJournal())
    result = driver.timer_step(frame, store=store,
                               lineages=producer.lineages(), runtime=runtime,
                               marker_before=wrong_before, marker_now=MARKER,
                               quote=quote, clock_now=clock[0])
    assert result["status"] == "blocked"
    assert result["code"] == "operating_runtime_marker"


# ---------------- Section A M1 ----------------

def test_sectionC_sectionA_M1_empty_coverage_proof_refs_refused():
    policy = lease_policy(binding=BINDING, policy_id="policy-1",
                          config_id="cfg", config_version="1",
                          build_hash="a" * 64, reference_hash="b" * 64,
                          historical_digest="c" * 64, generation=1,
                          offset_seconds=10800, confirmed=True)
    empty_refs = {"binding": dict(BINDING), "historical_digest": "c" * 64,
                  "previous_digest": "", "digest": "",
                  "policy_generation": 1, "sequence": 0, "rows": [],
                  "row_proof_records": [1],
                  "proof_chain_digests": ["a" * 64]}
    empty_refs["digest"] = coverage_digest(empty_refs)
    checkpoint = {"policy": policy, "coverage": copy.deepcopy(empty_refs),
                  "proof_head": {"last_sequence": 0, "last_digest": ""},
                  "lease": {"id": "lease-1"},
                  "accepted_service_sequence": 0}
    configuration = {"confirmed": True, "binding": dict(BINDING),
                     "id": "cfg", "version": "1", "clock": {"rows": []}}
    service = {"binding": dict(BINDING), "config_id": "cfg",
               "config_version": "1", "clock_status": "ready",
               "clock_source_id": "cloudflare_trace+google_generate_204",
               "clock_source_version": "az03-clock-lease-v1",
               "sequence": 0,
               "lease": {"binding": dict(BINDING), "id": "lease-1",
                         "source_id": "cloudflare_trace+google_generate_204",
                         "source_version": "az03-clock-lease-v1",
                         "policy_id": "policy-1", "policy_generation": 1,
                         "historical_digest": "c" * 64,
                         "previous_digest": "",
                         "offset_seconds": 10800, "observed_utc": 1699989200,
                         "observed_server": 1700000000,
                         "expires_utc": 1699989800,
                         "expires_server": 1700000600, "sequence": 1,
                         "pair_uptime_msc": 10000,
                         "service_instance": "svc-1",
                         "consumer_instance": "ea-1",
                         "challenge_nonce": "nonce-1",
                         "cloudflare_sample_digest": "c" * 64,
                         "google_sample_digest": "d" * 64,
                         "quote_sample_digest": "e" * 64},
               "coverage": copy.deepcopy(empty_refs),
               "proof_head": {"last_sequence": 0, "last_digest": ""}}
    with pytest.raises(ValueError, match="operating_service_coverage"):
        service_clock_operating(service, configuration, checkpoint,
                                runtime=None, quote={}, marker={})


# ---------------- Section B M1: cursor output straight into restore ----

def test_sectionC_restore_from_cursor_output_direct():
    """Section B M1 wiring in the mirror: the cursor's READY
    coverage output goes directly into restore_from_coverage — never
    a re-serialized or caller-rebuilt coverage. The fresh producer's
    writer head is restored first via the bounded begin_step loop,
    exactly as Section B's restart path does."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    old_rows = producer.coverage_rows()
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    verified = cursor.ready_coverage()
    assert verified["rows"] == old_rows
    writer2 = cp.ProofWriter(store, binding=BINDING)
    status = writer2.begin_step(producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = writer2.begin_step(producer.lineages())
    assert status == cp.ReplayStatus.READY
    assert writer2.head == writer.head
    from test_az03_native_clock_producer import (
        ScriptedChallenge,
        ScriptedHttp,
        ScriptedSource,
        _pair_fixture,
    )
    quotes, replies = _pair_fixture(date_shift=310)
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([{"service_instance": "svc-2",
                                      "consumer_instance": "ea-2",
                                      "nonce": "nonce-2"}]),
        writer=writer2, source=ScriptedSource(quotes),
        http=ScriptedHttp(replies))
    # The cursor output itself — not a rebuilt dict — restores.
    fresh.restore_from_coverage(verified, writer.head)
    assert fresh.coverage_rows() == old_rows
    assert fresh.lease is None
    assert fresh.gap is True
    # Native hardening counterpart: a second restore onto the
    # now-non-empty view refuses (fresh-view-only rule).
    with pytest.raises(cp.ClockError):
        fresh.restore_from_coverage(verified, writer.head)


# ---------------- ROUND25 Item 2: four carried Item 5 evidence gaps ----

def _round25_journal_identity(journal):
    """The mirror's journal-record identity: sequence, record digest,
    owner generation, and deep copies of the committed state/trailer
    (the mirror has no raw journal file; state/trailer deep equality
    is its byte-identity analogue). Pending stages are included:
    a refusal must leave no staged trailer behind."""
    return (journal.commit_count, journal.record_digest,
            journal.owner_generation,
            copy.deepcopy(journal.committed_state),
            copy.deepcopy(journal.committed_trailer),
            journal.pending_trailer)


def _round25_policy_digest(policy):
    """Independent recomputation of the mirror policy digest
    (canonical JSON, sort_keys), not a reuse of the mirror's own
    _digest helper, so the digest linkage is checked, not assumed."""
    return hashlib.sha256(json.dumps(
        policy, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _round25_second_stage():
    hist2, policy2 = _policy_map()
    policy2 = dict(policy2, id="policy-2")
    staged2 = stage_candidate(hist2, policy2,
                              {"consumer_instance": "ea-1",
                               "nonce": "nonce-1"}, 600000, "req-2")
    candidate2 = {"request_id": "req-2",
                  "challenge": dict(staged2["challenge"]),
                  "map": copy.deepcopy(staged2["map"]),
                  "policy": copy.deepcopy(staged2["policy"]),
                  "produced_uptime_msc": 601000, "pair_uptime_msc": 600000,
                  "lease": {"observed_utc": 1699989200,
                            "pair_uptime_msc": 600000,
                            "offset_seconds": 10800}}
    return staged2, candidate2


def test_round25_item2_stale_refusal_leaves_journal_and_authority_identical():
    """Gap (a)/(b), stale variant: a Confirm refused by a stale
    quote (mirror: a runtime whose now() raises
    operating_quote_stale) leaves the journal sequence, record
    digest, committed state/trailer and pending stage identical.
    The pre-existing state-digest style checks do not prove this:
    they never read the journal identity back."""
    journal = _confirmed()
    assert journal.commit_count == 1
    staged2, candidate2 = _round25_second_stage()

    class StaleRuntime:
        def now(self, lease, quote, marker):
            raise ValueError("operating_quote_stale")

    before = _round25_journal_identity(journal)
    with pytest.raises(AdoptionError, match="operating_quote_stale"):
        confirm_policy(staged2, candidate2, confirm_uptime=601000,
                       account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=copy.deepcopy(journal.committed_state),
                       runtime=StaleRuntime(), quote={}, marker={})
    assert _round25_journal_identity(journal) == before
    # Non-vacuity, in-test: the identity comparison catches a
    # changed record digest and a changed sequence.
    tampered_digest = (before[0], "e" * 64, before[2], before[3],
                       before[4], before[5])
    assert tampered_digest != before
    assert (before[0] + 1, before[1], before[2], before[3],
            before[4], before[5]) != before


def test_round25_item2_pending_refusal_leaves_journal_and_authority_identical():
    """Gap (a)/(b), pending variant: the same invariance on the
    different refusal path (pending-order guard fires before any
    quote/Now check). One path's proof cannot stand in for the
    other's."""
    journal = _confirmed()
    staged2, candidate2 = _round25_second_stage()
    before = _round25_journal_identity(journal)
    with pytest.raises(AdoptionError,
                       match="operating_candidate_pending_order"):
        confirm_policy(staged2, candidate2, confirm_uptime=601000,
                       account=_account(orders=[{"ticket": "555"}]),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=copy.deepcopy(journal.committed_state))
    assert _round25_journal_identity(journal) == before


def test_round25_item2_exported_policy_decodes_to_committed_policy():
    """Gap (c): the exported policy is decoded and required to
    equal the committed journal-trailer policy field by field
    (id, generation, history, config, binding, limits, confirmed
    flag), and its independently recomputed digest must equal the
    authority descriptor's policy digest. File existence alone
    proves none of this."""
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    trailer_policy = journal.committed_trailer["checkpoint"]["policy"]
    assert policy == trailer_policy
    assert policy["confirmed"] is True
    assert policy["id"] == "policy-1"
    assert policy["generation"] == 1
    assert policy["historical_digest"] == "c" * 64
    assert policy["config_id"] == "cfg"
    assert policy["config_version"] == "1"
    assert policy["binding"] == dict(BINDING)
    assert policy["offset_seconds"] == 10800
    assert policy["max_lease_seconds"] == 600
    assert policy["renew_seconds"] == 300
    assert policy["max_observation_gap_msc"] == 3000
    assert _round25_policy_digest(policy) == authority["policy_digest"]
    assert verify_authorized_policy(journal, authority, policy) == policy
    # Non-vacuity: a tampered policy fails both equality and verify.
    tampered = dict(policy, id="policy-2")
    assert tampered != trailer_policy
    assert _round25_policy_digest(tampered) != authority["policy_digest"]
    with pytest.raises(AdoptionError):
        verify_authorized_policy(journal, authority, tampered)


def test_round25_item2_exported_authority_links_match_committed_tip():
    """Gap (d): the exported authority descriptor's links are
    decoded and required to name the committed journal tip exactly:
    sequence, owner generation, record digest, binding and policy
    digest, and full verification against that tip passes."""
    journal = _confirmed()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    assert authority["authorization_sequence"] == journal.commit_count == 1
    assert authority["authorization_record_digest"] == journal.record_digest
    assert (authority["authorization_owner_generation"]
            == journal.owner_generation)
    assert authority["binding"] == policy["binding"] == dict(BINDING)
    assert authority["policy_digest"] == _round25_policy_digest(policy)
    assert verify_authorized_policy(journal, authority, policy) == policy
    # Non-vacuity: a descriptor naming another tip refuses as stale.
    with pytest.raises(AdoptionError):
        verify_authorized_policy(
            journal,
            dict(authority,
                 authorization_sequence=journal.commit_count + 1), policy)
    with pytest.raises(AdoptionError):
        verify_authorized_policy(
            journal,
            dict(authority,
                 authorization_record_digest="e" * 64), policy)
