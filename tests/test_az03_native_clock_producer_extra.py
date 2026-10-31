"""ROUND14 Task B extra mirrors: fault-injection boundaries, file-store
staging, 1200-Step replay instrumentation, and A/B/C coverage advance.

Same status as the main Task B test file: Python mirrors only, native
cases are NOT RUN on this machine. No Live, MT5, Telegram, production
attach, migration commit, or private-state handling occurs here.
"""

import hashlib

import pytest

from az03_native import clock_producer as cp
from az03_native.service_contracts import MemoryProofStore

from test_az03_native_clock_producer import (
    BASE_UTC,
    BINDING,
    OFFSET,
    _booted_producer,
    _make_producer,
    _pair_fixture,
    _poll_quotes,
    _quote,
    _renew_contiguous,
)


def test_fault_injection_no_publication_references_incomplete():
    for stage in ("artifact", "batch", "head", "pointer"):
        producer, writer, store = _booted_producer()
        old_head = dict(writer.head)
        failing = cp.ProofWriter(store, binding=BINDING, fail_after=stage)
        failing.head = dict(writer.head)
        failing.next_sequence = writer.next_sequence
        failing.last_digest = writer.head["last_digest"]
        failing.prev_batch_name = writer.head["last_batch_name"]
        failing.prev_batch_sha = writer.head["last_batch_sha256"]
        record = cp.quote_record(BINDING, writer.next_sequence,
                                 writer.head["last_digest"], "lineage-1",
                                 {"symbol": "NAS100", "server_msc": 1,
                                  "observed_uptime_msc": 0,
                                  "active_lease_record": 0,
                                  "bid": 1.0, "ask": 1.0})
        with pytest.raises(cp.ClockError):
            failing.commit([record], [])
        # The writer's in-memory state never advances, so no frame can
        # reference the incomplete commit. For artifact/batch/head
        # stages the latest pointer also stays old; for the pointer
        # stage the pointer itself is the commit point, but the writer
        # state (and therefore any frame) still references the old head.
        assert failing.head == old_head
        assert producer.writer.head == old_head
        if stage in ("artifact", "batch", "head"):
            assert store.latest_head == old_head
        else:
            assert store.latest_head["last_sequence"] == old_head["last_sequence"] + 1
            assert failing.head == old_head


def test_file_store_staging_and_empty_artifact(tmp_path):
    store = cp.FileProofStore(str(tmp_path))
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    empty_sha = hashlib.sha256(b"").hexdigest()
    record = cp.quote_record(BINDING, 1, "", "lineage-1",
                             {"symbol": "NAS100", "server_msc": 1700010800000,
                              "observed_uptime_msc": 1000,
                              "active_lease_record": 0,
                              "bid": 100.0, "ask": 100.5})
    writer.commit([record], [(empty_sha, b"")])
    # Present-empty artifact is valid on disk; no staging file remains.
    assert store.read_artifact(empty_sha) == b""
    leftovers = [p.name for p in tmp_path.rglob("*") if p.suffix == ".tmp"]
    assert leftovers == []
    assert (tmp_path / "clock-proof" / "artifacts" / empty_sha).exists()
    with pytest.raises(cp.ClockError):
        store.read_artifact("f" * 64)


def test_instrumentation_1200_steps_bounded_replay():
    producer, writer, store = _booted_producer()
    server = (BASE_UTC + OFFSET) * 1000 + 5000
    uptime = 13500
    current = server
    for block in range(3):
        for _ in range(400):
            producer.source.quotes.append(_quote(current, uptime))
            producer.poll()
            current += 1000
            uptime += 1000
        if block < 2:
            _renew_contiguous(producer)
            current = producer._last_quote[0]["server_msc"] + 1000
            uptime = producer._last_observation_uptime + 1000
    counting = cp.CountingStore(store)
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, counting, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, counting, producer.lineages())
    assert status == cp.ReplayStatus.READY
    # Each new batch/body read once during initial verification; each
    # record decoded once; a raw step appears in at most four successive
    # growing-group coalesces through its cached preimage/index.
    assert counting.batch_reads == len(counting.batches)
    assert cursor.decode_count() == writer.head["retained_record_count"]
    assert max(cursor.coalesce_ref_counts().values(), default=0) <= 4
    assert len(producer.coverage_rows()) <= 424
    # Incremental advance after more polls reads only suffix batches.
    before = counting.batch_reads
    for _ in range(3):
        producer.source.quotes.append(_quote(current, uptime))
        producer.poll()
        current += 1000
        uptime += 1000
    status = cursor.advance(writer.head, counting, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, counting, producer.lineages())
    assert status == cp.ReplayStatus.READY
    assert counting.batch_reads - before <= 3


def test_proves_coverage_advance_skipped_versions():
    producer, writer, store = _booted_producer()
    server = (BASE_UTC + OFFSET) * 1000 + 5000
    _poll_quotes(producer, server, 13500, 3)
    producer.poll()
    producer.poll()
    head_a = dict(writer.head)
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(head_a, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(head_a, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    coverage_a = cursor.ready_coverage()
    assert cursor.mark_accepted(head_a, coverage_a)
    # B is retained but never read by the controller; C is read next.
    _poll_quotes(producer, server + 3000, 16500, 2)
    producer.poll()
    producer.poll()
    head_c = dict(writer.head)
    status = cursor.advance(head_c, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(head_c, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    coverage_c = cursor.ready_coverage()
    assert cursor.proves_coverage_advance(head_a, coverage_a, head_c, coverage_c)
    # A wrong accepted head/coverage cannot prove the advance.
    assert not cursor.proves_coverage_advance(head_c, coverage_c, head_c, coverage_c)
    assert not cursor.proves_coverage_advance(head_a, coverage_c, head_c, coverage_c)
