"""ROUND16 Section B Python mirrors: bounded replay across Timer calls
and producer view restoration at restart.

Native cases with the same names live in
mt5/Tests/AZ03/ClockProducerCases.mqh (producer restore) and
mt5/Tests/AZ03/ClockIntegrationCases.mqh (bounded Timer adoption) and
are NOT RUN on this machine. Python mirrors are not native execution
evidence. No Live, MT5, Telegram, production attach, migration commit,
or private-state handling occurs here. All bindings/values are
synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_sectionB.py
"""

import copy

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
    CHALLENGE,
    ScriptedChallenge,
    ScriptedHttp,
    ScriptedSource,
    _booted_producer,
    _pair_fixture,
    _quote,
)

from az03_native import clock_producer as cp
from az03_native.clock_adoption import (
    BoundedAdoption,
    OperatingJournal,
    empty_state,
)


def _drive(driver, frame, *, store, lineages, runtime, marker_now,
           quote, clock, marker_before=MARKER):
    """Drive timer_step until a terminal status; return (result, steps,
    deltas). Every step's decoded_delta is recorded."""
    steps = 0
    deltas = []
    result = None
    while True:
        result = driver.timer_step(
            frame, store=store, lineages=lineages, runtime=runtime,
            marker_before=marker_before, marker_now=marker_now, quote=quote,
            clock_now=clock[0])
        steps += 1
        deltas.append(result["decoded_delta"])
        if result["status"] != "pending":
            return result, steps, deltas


def _long_producer(polls=300):
    producer, writer, store = _booted_producer()
    _advance_producer(producer, polls)
    return producer, writer, store


def _frame_for(producer, writer, store, *, sequence=1):
    _, frame = _adoptable(producer, writer, store)
    frame["sequence"] = sequence
    return frame


# ---------------- (1) bounded Controller replay ----------------

def test_bounded_timer_multi_batch_pending_then_ready():
    producer, writer, store = _long_producer(300)
    frame = _frame_for(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    before = copy.deepcopy(state)
    driver = BoundedAdoption(state, journal)
    quote = _runtime_quote(frame["lease"], clock[0])
    result, steps, deltas = _drive(
        driver, frame, store=store, lineages=producer.lineages(),
        runtime=runtime, marker_now=MARKER, quote=quote, clock=clock)
    assert result["status"] == "ready"
    # Measured work: one batch per step, never more than 256 records
    # in a step, and the total decoded equals the retained records.
    assert steps == len(store.batches)
    assert steps > 100
    assert max(deltas) <= 256
    assert sum(deltas) == writer.head["retained_record_count"]
    assert result["state"]["checkpoint"]["coverage"] == frame["coverage"]
    assert result["state"]["checkpoint"]["proof_head"] == frame["head"]
    assert journal.committed_trailer["checkpoint"] \
        == result["state"]["checkpoint"]
    # The input state was never mutated by the driver.
    assert state == before


def test_bounded_timer_pending_blocks_capability():
    producer, writer, store = _long_producer(300)
    frame = _frame_for(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    driver = BoundedAdoption(state, journal)
    quote = _runtime_quote(frame["lease"], clock[0])
    first = driver.timer_step(
        frame, store=store, lineages=producer.lineages(), runtime=runtime,
        marker_before=MARKER, marker_now=MARKER, quote=quote,
        clock_now=clock[0])
    assert first["status"] == "pending"
    assert first["decoded_delta"] <= 256
    # PENDING installs nothing: no journal commit, no state change,
    # no feed watermark, no accepted checkpoint.
    assert journal.committed_trailer is None
    assert state["checkpoint"]["proof_head"] is None
    assert state["feed_watermark"] == 0


def test_bounded_timer_skipped_head_verifies_intermediates():
    # Adopt the pair-only head first, then jump straight to a head
    # ~300 batches later: the skipped intermediates must all verify
    # in slices, and the advance must prove from the accepted head.
    producer, writer, store = _booted_producer()
    frame1 = _frame_for(producer, writer, store)
    clock = [frame1["produced_uptime_msc"]]
    runtime, _, frame1 = _runtime_and_frame(producer, frame1, clock)
    journal = OperatingJournal()
    state = empty_state()
    driver = BoundedAdoption(state, journal)
    result, _, _ = _drive(
        driver, frame1, store=store, lineages=producer.lineages(),
        runtime=runtime, marker_now=MARKER,
        quote=_runtime_quote(frame1["lease"], clock[0]), clock=clock)
    assert result["status"] == "ready"
    state = result["state"]
    _advance_producer(producer, 300)
    frame2 = _frame_for(producer, writer, store, sequence=2)
    clock = [frame2["produced_uptime_msc"]]
    runtime2, _, frame2 = _runtime_and_frame(producer, frame2, clock)
    driver2 = BoundedAdoption(state, journal)
    result2, steps2, deltas2 = _drive(
        driver2, frame2, store=store, lineages=producer.lineages(),
        runtime=runtime2, marker_now=MARKER,
        quote=_runtime_quote(frame2["lease"], clock[0]), clock=clock)
    assert result2["status"] == "ready"
    assert steps2 > 100
    assert max(deltas2) <= 256
    assert sum(deltas2) == writer.head["retained_record_count"]
    assert result2["state"]["checkpoint"]["proof_head"] == frame2["head"]
    assert result2["state"]["checkpoint"]["coverage"] == frame2["coverage"]


def test_bounded_timer_marker_change_at_commit_refused():
    producer, writer, store = _long_producer(300)
    frame = _frame_for(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    before = copy.deepcopy(state)
    driver = BoundedAdoption(state, journal)
    quote = _runtime_quote(frame["lease"], clock[0])
    changed = dict(MARKER, started_uptime_msc=999)
    result = None
    steps = 0
    # The marker changes mid-replay (after 5 pending steps): pending
    # steps must not fail on it, but the commit-time recheck must.
    while True:
        marker_now = MARKER if steps < 5 else changed
        result = driver.timer_step(
            frame, store=store, lineages=producer.lineages(),
            runtime=runtime, marker_before=MARKER, marker_now=marker_now,
            quote=quote, clock_now=clock[0])
        steps += 1
        assert result["decoded_delta"] <= 256
        if result["status"] != "pending":
            break
        assert steps < 10000
    assert result["status"] == "blocked"
    assert result["code"] == "operating_runtime_marker"
    assert journal.committed_trailer is None
    assert state == before
    # Retry with the unchanged marker adopts cleanly.
    driver2 = BoundedAdoption(state, journal)
    result2, _, deltas2 = _drive(
        driver2, frame, store=store, lineages=producer.lineages(),
        runtime=runtime, marker_now=MARKER, quote=quote, clock=clock)
    assert result2["status"] == "ready"
    assert max(deltas2) <= 256


def test_bounded_timer_failed_commit_no_accept_retry_succeeds():
    producer, writer, store = _long_producer(30)
    frame = _frame_for(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    journal.fail_next_commit = True
    state = empty_state()
    before = copy.deepcopy(state)
    driver = BoundedAdoption(state, journal)
    quote = _runtime_quote(frame["lease"], clock[0])
    result, _, deltas = _drive(
        driver, frame, store=store, lineages=producer.lineages(),
        runtime=runtime, marker_now=MARKER, quote=quote, clock=clock)
    assert result["status"] == "error"
    assert result["code"] == "operating_journal_commit_failed"
    assert max(deltas) <= 256
    # Failed commit: no state change, no trailer, no acceptance.
    assert journal.committed_trailer is None
    assert state == before
    assert driver._cursor is None or driver._cursor._accepted_head is None
    # Retry (the fail flag is consumed) commits and accepts.
    driver2 = BoundedAdoption(state, journal)
    result2, _, _ = _drive(
        driver2, frame, store=store, lineages=producer.lineages(),
        runtime=runtime, marker_now=MARKER, quote=quote, clock=clock)
    assert result2["status"] == "ready"
    assert journal.committed_trailer["checkpoint"] \
        == result2["state"]["checkpoint"]


def test_bounded_timer_corrupt_batch_is_error_not_pending():
    producer, writer, store = _long_producer(30)
    frame = _frame_for(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    driver = BoundedAdoption(state, journal)
    quote = _runtime_quote(frame["lease"], clock[0])
    # Corrupt the LAST retained batch before driving: the first step
    # must ERROR with a refusal code, never PENDING, and the cursor
    # must be discarded (never resumed from the error). Mirror
    # limitation, stated honestly: the Python cursor pre-reads all
    # raw batch bytes at target setup, so a batch corrupted AFTER
    # setup is masked by that read-once cache and is not observable
    # here; the native cursor reads one batch per Advance call and
    # catches mid-replay corruption on the Windows run (the native
    # missing-middle case covers the same refusal shape).
    bad = dict(store.batches)
    name = writer.head["last_batch_name"]
    bad[name] = b"corrupt" + bad[name][7:]
    corrupt_store = cp.DictStore(bad, store.artifacts)
    result = driver.timer_step(
        frame, store=corrupt_store, lineages=producer.lineages(),
        runtime=runtime, marker_before=MARKER, marker_now=MARKER,
        quote=quote, clock_now=clock[0])
    assert result["status"] == "blocked"
    assert result["code"] != ""
    assert result["decoded_delta"] == 0
    assert driver._cursor is None
    assert journal.committed_trailer is None


# ---------------- (2) producer restart restore ----------------

def _bounded_cursor_to_ready(head, store, lineages):
    cursor = cp.ReplayCursor()
    deltas = []
    status = cursor.advance(head, store, lineages)
    deltas.append(cursor.decode_count())
    while status == cp.ReplayStatus.PENDING:
        before = cursor.decode_count()
        status = cursor.advance(head, store, lineages)
        deltas.append(cursor.decode_count() - before)
    assert status == cp.ReplayStatus.READY
    return cursor, deltas


def _restored_producer(producer, writer, store):
    """Drive a bounded cursor to READY, restore a fresh producer's
    view from it via a bounded writer begin, and return the pieces."""
    cursor, deltas = _bounded_cursor_to_ready(
        writer.head, store, producer.lineages())
    assert max(deltas) <= 256
    assert sum(deltas) == writer.head["retained_record_count"]
    writer2 = cp.ProofWriter(store, binding=BINDING)
    steps = 0
    status = writer2.begin_step(producer.lineages())
    steps += 1
    while status == cp.ReplayStatus.PENDING:
        status = writer2.begin_step(producer.lineages())
        steps += 1
    assert status == cp.ReplayStatus.READY
    assert writer2.head == writer.head
    assert steps == len(store.batches)
    coverage = cursor.ready_coverage()
    return cursor, coverage, writer2, steps


def test_restart_producer_view_restored_no_lease_no_backfill():
    producer, writer, store = _long_producer(300)
    old_rows = producer.coverage_rows()
    old_last = old_rows[-1]
    cursor, coverage, writer2, _ = _restored_producer(producer, writer, store)
    assert coverage["rows"] == old_rows
    # A fresh producer under a fresh challenge, over the same store.
    quotes, replies = _pair_fixture(date_shift=310)
    last_pair_server = quotes[3]["server_msc"]
    seed = _quote(last_pair_server + 1000, 13500)
    step = _quote(last_pair_server + 2000, 14500)
    source = ScriptedSource(quotes + [seed, step])
    http = ScriptedHttp(replies)
    challenge2 = {"service_instance": "svc-2", "consumer_instance": "ea-2",
                  "nonce": "nonce-2"}
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([challenge2]),
        writer=writer2, source=source, http=http)
    fresh.restore_from_coverage(coverage, writer.head)
    assert fresh.coverage_rows() == old_rows
    assert fresh.lease is None
    assert fresh.gap is True
    # Polling before a fresh pair refuses: the old anchor is dead.
    with pytest.raises(cp.ClockError) as exc:
        fresh.poll()
    assert exc.value.code == "operating_lease_absent"
    # Fresh pair, then seed (no step) and one step.
    fresh.acquire_pair()
    assert fresh.lease is not None
    fresh.poll()
    assert fresh.coverage_rows() == old_rows
    fresh.poll()
    new_rows = fresh.coverage_rows()
    assert new_rows[:len(old_rows)] == old_rows
    assert len(new_rows) == len(old_rows) + 1
    new_row = new_rows[-1]
    assert new_row["server_from"] > old_last["server_until"]
    # The outage between the old stream and the new step is preserved:
    # no row covers the outage second just after the old stream end.
    outage_second = old_last["server_until"]
    assert not any(row["server_from"] <= outage_second < row["server_until"]
                   for row in new_rows)


def test_restart_producer_coalesce_row_preserved():
    producer, writer, store = _long_producer(300)
    old_rows = producer.coverage_rows()
    # The 256-step coalesce row is the first row of the long stream.
    assert old_rows[0]["server_until"] - old_rows[0]["server_from"] == 256
    _, coverage, writer2, _ = _restored_producer(producer, writer, store)
    quotes, replies = _pair_fixture(date_shift=310)
    last_pair_server = quotes[3]["server_msc"]
    seed = _quote(last_pair_server + 1000, 13500)
    step = _quote(last_pair_server + 2000, 14500)
    source = ScriptedSource(quotes + [seed, step])
    http = ScriptedHttp(replies)
    challenge2 = {"service_instance": "svc-2", "consumer_instance": "ea-2",
                  "nonce": "nonce-2"}
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([challenge2]),
        writer=writer2, source=source, http=http)
    fresh.restore_from_coverage(coverage, writer.head)
    fresh.acquire_pair()
    fresh.poll()
    fresh.poll()
    new_rows = fresh.coverage_rows()
    assert new_rows[0] == old_rows[0]
    assert new_rows[:len(old_rows)] == old_rows


def test_restart_producer_restore_refusals():
    producer, writer, store = _long_producer(30)
    cursor, coverage, writer2, _ = _restored_producer(producer, writer, store)
    # Tampered coverage digest refuses.
    bad = dict(coverage, digest="0" * 64)
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([CHALLENGE]),
        writer=writer2, source=ScriptedSource([]),
        http=ScriptedHttp([]))
    with pytest.raises(cp.ClockError):
        fresh.restore_from_coverage(bad, writer.head)
    assert fresh.coverage_rows() == []
    # A head that is not the writer head refuses.
    other_head = dict(writer.head, last_sequence=writer.head["last_sequence"] - 1)
    with pytest.raises(cp.ClockError):
        fresh.restore_from_coverage(coverage, other_head)
    assert fresh.coverage_rows() == []
    # A producer that already holds a lease can never restore over it.
    producer2, _, _ = _booted_producer()
    assert producer2.lease is not None
    with pytest.raises(cp.ClockError):
        producer2.restore_from_coverage(coverage, writer.head)


def test_restart_genuine_frame_drives_bounded_timer():
    """Restart test in Timer form, not dictionary comparison: after a
    restart, the restored producer's fresh-pair frame must adopt
    through BoundedAdoption timer steps (PENDING then READY), with
    the restored old rows carried in the adopted coverage."""
    producer, writer, store = _long_producer(30)
    old_rows = producer.coverage_rows()
    _, coverage, writer2, _ = _restored_producer(producer, writer, store)
    quotes, replies = _pair_fixture(date_shift=310)
    last_pair_server = quotes[3]["server_msc"]
    seed = _quote(last_pair_server + 1000, 13500)
    step = _quote(last_pair_server + 2000, 14500)
    source = ScriptedSource(quotes + [seed, step])
    http = ScriptedHttp(replies)
    challenge2 = {"service_instance": "svc-2", "consumer_instance": "ea-2",
                  "nonce": "nonce-2"}
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([challenge2]),
        writer=writer2, source=source, http=http)
    fresh.restore_from_coverage(coverage, writer.head)
    fresh.acquire_pair()
    fresh.poll()
    fresh.poll()
    # Build an adoptable frame from the fresh producer's own head and
    # a bounded replay of it (not from the producer's view dict).
    cursor2, _ = _bounded_cursor_to_ready(
        writer2.head, store, fresh.lineages())
    frame = fresh._frame_dict()
    frame["coverage"] = cursor2.ready_coverage()
    frame["sequence"] = 1
    frame["produced_server"] = frame["coverage"]["rows"][-1]["server_until"]
    # The fresh frame's lease carries the fresh challenge; adopt it
    # under a runtime initialized from that same fresh challenge.
    from az03_native.service_contracts import ClockRuntime
    clock = [frame["produced_uptime_msc"]]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    frame = dict(frame)
    frame["consumer_instance"] = challenge["consumer_instance"]
    frame["challenge_nonce"] = challenge["nonce"]
    lease = dict(frame["lease"],
                 consumer_instance=challenge["consumer_instance"],
                 challenge_nonce=challenge["nonce"])
    frame["lease"] = lease
    marker = {"binding": dict(BINDING), "service_instance": "svc-2",
              "started_uptime_msc": 0}
    # The runtime's accept requires the marker's service instance to
    # match the frame's: the fresh producer's frame carries svc-2.
    frame["service_instance"] = "svc-2"
    journal = OperatingJournal()
    driver = BoundedAdoption(empty_state(), journal)
    result, steps, deltas = _drive(
        driver, frame, store=store, lineages=fresh.lineages(),
        runtime=runtime, marker_before=marker, marker_now=marker,
        quote=_runtime_quote(frame["lease"], clock[0]), clock=clock)
    # Genuine Timer adoption: the multi-batch frame verifies in
    # slices (PENDING steps first), then READY carries the restored
    # old rows as an exact prefix of the adopted coverage.
    assert result["status"] == "ready"
    assert steps > 1
    assert max(deltas) <= 256
    assert sum(deltas) == writer2.head["retained_record_count"]
    assert result["state"]["checkpoint"]["coverage"]["rows"][:len(old_rows)] \
        == old_rows
    assert journal.committed_trailer["checkpoint"] \
        == result["state"]["checkpoint"]
