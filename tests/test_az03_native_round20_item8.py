"""ROUND20 Item 8 (Python mirror): carried parity items.

(a) Transition-proof digest alignment: recovery_confirm now
recomputes the flipped-derived fields (Item 3 re-review carried
observation). Candidate-segment parity: validate_candidate_proof
now compares the candidate SEGMENT, not the whole/active
coverage. Journal-absent parity stays a documented limitation
(mirror default refuses; native descriptor-only branch is
RETAINED-OPEN with the Windows lane) and is NOT changed here:
flipping the mirror default to the riskier native default would
loosen a fail-closed mirror gate.

Native cases with related names live in
mt5/Tests/AZ03/ClockIntegrationCases.mqh and are NOT RUN on this
machine. Python mirrors are not native execution evidence. No
Live, MT5, Telegram, production attach, migration commit, or
private-state handling occurs here. All bindings/values are
synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_round20_item8.py
"""

import copy
import hashlib

import pytest
from test_az03_native_clock_adoption import _advance_producer
from test_az03_native_clock_producer import _booted_producer
from test_az03_native_service_contracts import (
    _OC_BINDING,
    _oc_lease,
    _oc_map,
    _oc_policy,
    _oc_row,
)

from az03_native.clock_adoption import (
    AdoptionError,
    validate_candidate_proof,
)
from az03_native.clock_producer import (
    ReplayCursor,
    ReplayStatus,
    read_all_records,
)
from az03_native.service_contracts import (
    MemoryProofStore,
    _enc_transition_proof,
    _sha_text,
    clock_map_digest,
    coverage_digest,
    encode_proof_head,
    policy_digest,
    recovery_confirm,
    recovery_stage,
)

# ---------------- (a1) transition-proof digest: flipped bytes ----------------

def _recovery_original(new_hist, new_policy, lease):
    hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000)])
    old_policy = _oc_policy(clock_map_digest(hist), generation=1)
    return {
        "configuration": {"binding": dict(_OC_BINDING), "id": "cfg-1",
                          "version": "1", "clock": hist,
                          "economics": ["eco-1"], "confirmed": True},
        "checkpoint": {"policy": old_policy, "lease": lease,
                       "coverage": {"binding": dict(_OC_BINDING),
                                    "historical_digest": clock_map_digest(hist),
                                    "previous_digest": "", "digest": "d" * 64,
                                    "policy_generation": 1, "sequence": 1,
                                    "rows": [_oc_row(1700000000)],
                                    "row_proof_records": [7],
                                    "proof_chain_digests": ["a" * 64]},
                       "proof_head": {"binding": dict(_OC_BINDING),
                                      "first_sequence": 1, "last_sequence": 7,
                                      "last_digest": "a" * 64,
                                      "last_batch_name": "b",
                                      "last_batch_sha256": "c" * 64,
                                      "retained_record_count": 7,
                                      "retained_byte_count": 100,
                                      "manifest_digest": "e" * 64},
                       "lineages": [], "lineage_root": "r" * 64,
                       "last_server": 1700000000, "last_utc": 1699989200,
                       "accepted_service_sequence": 9},
        "consumed_regions": ["reg-1"], "attempts": ["att-1"],
        "watermark": 1700000000, "collection_id": "col-1",
        "feed_bars": [], "consumed_spans": [(1700000000, 1700003600,
                                             1699989200, 1699992800)]}


def _stage_unconfirmed():
    """Stage a recovery whose proposal policy is UNCONFIRMED, as
    native Apply sees it before the C1 flip: the staged
    transition proof then binds the pre-confirm digest."""
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000),
                        _oc_row(1700003600)])
    new_policy = _oc_policy(clock_map_digest(new_hist), generation=2)
    new_policy["confirmed"] = False
    lease = _oc_lease(hist=new_hist, policy=new_policy)
    original = _recovery_original(new_hist, new_policy, lease)
    _, empty_head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 0, "last_sequence": 0,
         "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
         "retained_record_count": 0, "retained_byte_count": 0})
    proposal = {"historical": new_hist, "policy": new_policy,
                "candidate_lease": lease, "proof_head": empty_head}
    candidate = recovery_stage(original, proposal, MemoryProofStore(),
                               runtime=None)
    return candidate, new_policy, lease


def test_item8_confirm_recomputes_transition_proof_from_flipped_bytes():
    """Discriminating case: pre-confirm vs flipped bytes differ
    ONLY in the confirmed flag, so their policy digests differ.
    Before Item 8 the committed transition proof still bound
    the pre-confirm digest; now it binds the flipped digest,
    and the lineage id, lineage root, transition proof fields
    and new lineage transition digest all follow the flipped
    bytes, exactly as native StageWithCheckpoint does when it
    runs on the already-flipped proposal."""
    candidate, new_policy, lease = _stage_unconfirmed()
    staged = candidate["transition_proof"]
    pre_digest = policy_digest(new_policy)
    assert staged["new_policy_digest"] == pre_digest
    staged_lineage_id = candidate["checkpoint"]["lineages"][-1]["id"]
    assert staged_lineage_id == f"lineage-2-{pre_digest}"
    staged_input = copy.deepcopy(candidate)
    committed = recovery_confirm(candidate, flat=True, pending_order=False,
                                 candidate_lease=lease, now_utc=1699989300)
    flipped = dict(new_policy, confirmed=True)
    flipped_digest = policy_digest(flipped)
    assert flipped_digest != pre_digest
    # The staged candidate object itself is never mutated.
    assert candidate == staged_input
    assert committed["checkpoint"]["policy"]["confirmed"] is True
    assert committed["checkpoint"]["lineages"][-1]["policy"]["confirmed"] is True
    # Prior lineage untouched (byte-identical to the staged one).
    assert (committed["checkpoint"]["lineages"][0]
            == staged_input["checkpoint"]["lineages"][0])
    assert committed["transition_proof"]["new_policy_digest"] == flipped_digest
    expected_root = _sha_text(staged["old_lineage_root"]
                              + staged["new_historical_digest"]
                              + flipped_digest
                              + staged["consumed_mapping_digest"])
    assert committed["transition_proof"]["new_lineage_root"] == expected_root
    assert committed["checkpoint"]["lineage_root"] == expected_root
    assert (committed["checkpoint"]["lineages"][-1]["id"]
            == f"lineage-2-{flipped_digest}")
    assert (committed["checkpoint"]["lineages"][-1]["id"]
            != staged_lineage_id)
    expected_transition_digest = hashlib.sha256(
        _enc_transition_proof(committed["transition_proof"])).hexdigest()
    assert (committed["checkpoint"]["lineages"][-1]["transition_digest"]
            == expected_transition_digest)
    assert (committed["checkpoint"]["lineages"][-1]["transition_digest"]
            != candidate["checkpoint"]["lineages"][-1]["transition_digest"])


def test_item8_confirm_on_already_confirmed_stage_is_identity():
    """Control: a stage built from already-confirmed bytes
    recomputes to the identical digests (no-op). This pins the
    mirror identity only; natively Apply refuses a self-confirm
    before staging, so this path is not a native Confirm claim."""
    new_hist = _oc_map([_oc_row(1699996400), _oc_row(1700000000),
                        _oc_row(1700003600)])
    new_policy = _oc_policy(clock_map_digest(new_hist), generation=2)
    lease = _oc_lease(hist=new_hist, policy=new_policy)
    original = _recovery_original(new_hist, new_policy, lease)
    _, empty_head = encode_proof_head(
        {"binding": dict(_OC_BINDING), "first_sequence": 0, "last_sequence": 0,
         "last_digest": "", "last_batch_name": "", "last_batch_sha256": "",
         "retained_record_count": 0, "retained_byte_count": 0})
    candidate = recovery_stage(
        original,
        {"historical": new_hist, "policy": new_policy,
         "candidate_lease": lease, "proof_head": empty_head},
        MemoryProofStore(), runtime=None)
    staged_digest = candidate["transition_proof"]["new_policy_digest"]
    staged_root = candidate["checkpoint"]["lineage_root"]
    staged_lineage = copy.deepcopy(candidate["checkpoint"]["lineages"][-1])
    committed = recovery_confirm(candidate, flat=True, pending_order=False,
                                 candidate_lease=lease, now_utc=1699989300)
    assert committed["transition_proof"]["new_policy_digest"] == staged_digest
    assert committed["checkpoint"]["lineage_root"] == staged_root
    assert committed["checkpoint"]["lineages"][-1] == staged_lineage


# ---------------- (a2) candidate-segment parity ----------------

def _combined_store():
    """One chain, two lineages, no transition record: producer A
    stepped (frozen once B becomes last/active), then a second
    pair under lineage B (same policy fields, so the frozen/active
    lease continuity checks pass). Returns (producer, writer,
    store, new_head, a_desc, b_desc, b_id)."""
    producer, writer, store = _booted_producer()
    pair = read_all_records(store, writer.head)
    assert pair and pair[-1]["kind"] == "lease"
    _advance_producer(producer, 3)
    a_id = producer.lineage_id
    b_id = "lineage-9-" + "e" * 64
    old_lease_seq = next(r["sequence"] for r in pair if r["kind"] == "lease")
    assert sum(1 for r in pair if r["kind"] == "http") == 2
    # Precompute the whole sequence mapping first: pair quotes
    # name the pair lease, which comes AFTER them in the stream.
    mapping = {r["sequence"]: writer.next_sequence + i
               for i, r in enumerate(pair)}
    new_records = []
    for record in pair:
        payload = copy.deepcopy(record["payload"])
        if record["kind"] == "quote":
            # Every pair quote names the pair lease as its active
            # lease; remap all of them to the new lease sequence.
            payload["active_lease_record"] = mapping[old_lease_seq]
        if record["kind"] == "lease":
            payload["cloudflare_http_record"] = mapping[
                payload["cloudflare_http_record"]]
            payload["google_http_record"] = mapping[
                payload["google_http_record"]]
        new_records.append({"binding": dict(record["binding"]),
                            "sequence": mapping[record["sequence"]],
                            "lineage_id": b_id, "kind": record["kind"],
                            "previous_digest": "",
                            "payload": payload})
    # Chain the new records in order (writer.commit re-verifies
    # every digest, so compute them here first).
    from az03_native.clock_producer import encode_proof_record
    chained = []
    previous = writer.last_digest
    for record in new_records:
        staged = dict(record, previous_digest=previous)
        encoded = encode_proof_record(staged)
        chained.append(dict(staged, digest=encoded["digest"]))
        previous = encoded["digest"]
    new_head = writer.commit(chained, [])
    hist = producer.policy["historical_digest"]
    gen = producer.policy["generation"]
    a_desc = {"id": a_id, "historical_digest": hist, "generation": gen}
    b_desc = {"id": b_id, "historical_digest": hist, "generation": gen}
    return producer, writer, store, new_head, a_desc, b_desc, b_id


def _replay_to_ready(store, head, lineages):
    cursor = ReplayCursor()
    status = cursor.advance(head, store, lineages)
    guard = 0
    while status == ReplayStatus.PENDING and guard < 100000:
        status = cursor.advance(head, store, lineages)
        guard += 1
    assert status == ReplayStatus.READY
    return cursor


def test_item8_segment_coverage_filters_by_lineage():
    """Cursor-level segment proof: A stepped, B pair-only, B
    last/active. The active (ready) coverage is B's empty view,
    while segment(A) is A's full stepped coverage and
    segment(B) is empty — the lineage filter native
    VerifiedCoverageForLineage performs, which ready_coverage
    alone cannot express."""
    producer, _, store, head, a_desc, b_desc, _ = _combined_store()
    cursor = _replay_to_ready(store, head, [a_desc, b_desc])
    expected = producer._coverage_dict()
    assert len(expected["rows"]) >= 1
    segment_a = cursor.segment_coverage(
        a_desc["id"], a_desc["historical_digest"], a_desc["generation"])
    assert segment_a["rows"] == expected["rows"]
    assert segment_a["row_proof_records"] == expected["row_proof_records"]
    assert segment_a["proof_chain_digests"] == expected["proof_chain_digests"]
    assert segment_a["digest"] == expected["digest"]
    assert segment_a["sequence"] == expected["sequence"]
    assert cursor.ready_coverage()["rows"] == []
    segment_b = cursor.segment_coverage(
        b_desc["id"], b_desc["historical_digest"], b_desc["generation"])
    assert segment_b["rows"] == []
    assert segment_b["sequence"] == 0


def _empty_claim(binding, hist, gen):
    claim = {"binding": dict(binding), "historical_digest": hist,
             "previous_digest": "", "digest": "",
             "policy_generation": gen, "sequence": 0, "rows": [],
             "row_proof_records": [], "proof_chain_digests": []}
    claim["digest"] = coverage_digest(claim)
    return claim


def test_item8_validate_uses_segment_not_active_coverage():
    """Validate-level discrimination: candidate lineage B is
    NOT the cursor-active lineage (A is last/active, with
    stepped rows). Under the old whole/active comparison this
    refused (active rows != empty claim); under segment
    comparison it passes, as native segment validation does.
    The same candidate also passes when B is active, and a
    stepped lineage claimed empty still refuses via the kind
    gate (steps under the candidate lineage are never excused
    by the segment change)."""
    producer, _, store, head, a_desc, b_desc, b_id = _combined_store()
    claim = _empty_claim(producer.binding,
                         producer.policy["historical_digest"],
                         producer.policy["generation"])
    candidate = {"candidate_lineage_id": b_id, "coverage": copy.deepcopy(claim)}
    # B non-active (A last): the discriminating order.
    validate_candidate_proof(candidate, store=store,
                             lineages=[b_desc, a_desc], proof_head=dict(head))
    # B active: the ordinary order still passes.
    validate_candidate_proof(candidate, store=store,
                             lineages=[a_desc, b_desc], proof_head=dict(head))
    # Stepped lineage claimed empty still refuses (kind gate).
    with pytest.raises(AdoptionError, match="operating_candidate_coverage"):
        validate_candidate_proof(
            {"candidate_lineage_id": producer.lineage_id,
             "coverage": copy.deepcopy(claim)},
            store=store, lineages=[a_desc, b_desc], proof_head=dict(head))
    # Missing descriptor refuses fail-closed (native requires it).
    with pytest.raises(AdoptionError, match="operating_candidate_lineage"):
        validate_candidate_proof(candidate, store=store,
                                 lineages=[a_desc], proof_head=dict(head))
