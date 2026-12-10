"""Candidate proof survives manual policy confirmation without granting coverage."""

import copy

import pytest
from test_az03_native_clock_producer import (
    BASE_UTC,
    BINDING,
    CHALLENGE,
    OFFSET,
    ScriptedChallenge,
    ScriptedHttp,
    ScriptedSource,
    _history,
    _make_producer,
    _pair_fixture,
    _policy,
    _poll_quotes,
)

from az03_native import clock_producer as cp
from az03_native.service_contracts import MemoryProofStore, policy_digest


def candidate_pair():
    history_until = BASE_UTC + OFFSET + 6
    policy = _policy(cp.history_digest(_history(history_until), BINDING))
    policy["confirmed"] = False
    quotes, replies = _pair_fixture()
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    source, http = ScriptedSource(quotes), ScriptedHttp(replies)
    producer = cp.ClockProducer(
        binding=BINDING, policy=policy, historical_rows=_history(history_until),
        challenge=ScriptedChallenge([CHALLENGE]), writer=writer,
        source=source, http=http, candidate=True)
    producer.acquire_pair()
    confirmed = dict(policy, confirmed=True)
    lineage = dict(id=f"lineage-1-{policy_digest(confirmed)}",
                   historical_digest=confirmed["historical_digest"],
                   policy=confirmed, active=True)
    return producer, source, http, writer, store, lineage


def replay(writer, store, lineage):
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, store, [lineage])
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, store, [lineage])
    return cursor, status


def test_confirmed_policy_retains_candidate_pair_as_evidence_only():
    _, _, _, writer, store, lineage = candidate_pair()
    original_head = copy.deepcopy(writer.head)
    cursor, status = replay(writer, store, lineage)
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    assert cursor.ready_coverage()["rows"] == []
    assert cursor._active_lease is None
    assert writer.head == original_head


@pytest.mark.parametrize("field,value", [
    ("build_hash", "d" * 64), ("reference_hash", "e" * 64),
    ("config_version", "foreign"), ("generation", 2),
])
def test_confirmed_policy_cannot_alias_another_candidate(field, value):
    _, _, _, writer, store, lineage = candidate_pair()
    lineage["policy"][field] = value
    lineage["id"] = f"lineage-{lineage['policy']['generation']}-{policy_digest(lineage['policy'])}"
    cursor, status = replay(writer, store, lineage)
    assert status == cp.ReplayStatus.ERROR
    assert cursor.error_code() == "operating_replay_lineage"


def test_candidate_suffix_cannot_create_coverage_after_confirmation():
    producer, _, _, writer, store, lineage = candidate_pair()
    # Adversarial fixture bypasses the sender guard. The consuming replay
    # must independently reject a real, hash-valid candidate step.
    producer.candidate = False
    _poll_quotes(producer, (BASE_UTC + OFFSET + 4) * 1000, 13500, 2)
    producer.poll()
    producer.poll()
    cursor, status = replay(writer, store, lineage)
    assert status == cp.ReplayStatus.ERROR
    assert cursor.error_code() == "operating_step_proof"


def test_active_lineage_cannot_borrow_a_candidate_lease_for_coverage():
    producer, _, _, writer, store, lineage = candidate_pair()
    # Hash-valid active-ID quotes/step borrowing the pre-Confirm lease
    # still must not manufacture active coverage or restart authority.
    producer.candidate = False
    producer.lineage_id = lineage["id"]
    _poll_quotes(producer, (BASE_UTC + OFFSET + 4) * 1000, 13500, 2)
    producer.poll()
    producer.poll()
    cursor, status = replay(writer, store, lineage)
    assert status == cp.ReplayStatus.ERROR
    assert cursor.error_code() == "operating_step_proof"


def test_candidate_handoff_restores_no_lease_then_records_only_fresh_steps():
    _, _, _, old_writer, store, lineage = candidate_pair()
    policy = dict(lineage["policy"])
    quotes, replies = _pair_fixture(
        date_shift=20, uptimes=(30000, 30100, 31000, 31100, 32500))
    fresh, _, _, writer, _ = _make_producer(
        BASE_UTC + OFFSET + 6, policy=policy, quotes=quotes,
        replies=replies, store=store)
    retained = copy.deepcopy(old_writer.head)
    writer.begin([lineage])
    cp.startup_restore_producer(fresh, writer, store, [lineage])
    assert fresh.lease is None
    assert fresh.coverage_rows() == []
    assert writer.head == retained
    fresh.acquire_pair()
    _poll_quotes(fresh, (BASE_UTC + OFFSET + 24) * 1000, 33500, 2)
    fresh.poll()
    assert fresh.coverage_rows() == []
    fresh.poll()
    rows = fresh.coverage_rows()
    assert len(rows) == 1
    assert rows[0]["server_from"] >= BASE_UTC + OFFSET + 24
    assert writer.head["last_sequence"] > retained["last_sequence"]
    cursor, status = replay(writer, store, lineage)
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    assert cursor.ready_coverage()["rows"] == rows
