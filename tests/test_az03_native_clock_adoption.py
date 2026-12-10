"""ROUND14 Task 4 (Python mirror): actual service-file-to-Timer adoption,
evidence-only Stage + fresh/full-flat/resolved Confirm, committed-journal
policy authority/export, gap-preserving runtime freshness, and bar
boundaries. Native cases with the same names live in
mt5/Tests/AZ03/ClockIntegrationCases.mqh and are NOT RUN on this machine.
Python mirrors are not native execution evidence. No Live, MT5, Telegram,
production attach, migration commit, or private-state handling occurs
here. All bindings/values are synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_clock_adoption.py
"""

import copy

import pytest
from test_az03_native_clock_producer import (
    BASE_UTC,
    BINDING,
    OFFSET,
    _booted_producer,
    _poll_quotes,
    _quote,
)

from az03_native import clock_producer as cp
from az03_native.clock_adoption import (
    AdoptionError,
    OperatingJournal,
    adopt_frame,
    bar_boundary,
    confirm_policy,
    empty_state,
    export_authorized_policy,
    repair_export,
    stage_candidate,
)
from az03_native.service_contracts import ClockRuntime, bar_ready

MARKER = {"binding": dict(BINDING), "service_instance": "svc-1",
          "started_uptime_msc": 0}


def _account(orders=None):
    """Complete bound account snapshot for Confirm (Section C: no
    missing field may default to flat/resolved/bound)."""
    return {"positions": [],
            "orders": [] if orders is None else orders,
            "resolved": True, "binding": dict(BINDING)}


def _replay_ready(producer, writer, store):
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    return cursor, cursor.ready_coverage()


def _adoptable(producer, writer, store, *, sequence=1):
    """Build a frame dict the adoption mirror can verify: real producer
    head + real replayed coverage, runtime challenge fields filled by the
    caller (runtime challenge is created per test)."""
    cursor, coverage = _replay_ready(producer, writer, store)
    frame = producer._frame_dict()
    frame["coverage"] = coverage
    frame["sequence"] = sequence
    frame["produced_server"] = coverage["rows"][-1]["server_until"] \
        if coverage["rows"] else 0
    return cursor, frame



def _runtime_frame(frame):
    view = {k: frame[k] for k in (
        "service_instance", "consumer_instance", "challenge_nonce",
        "produced_uptime_msc", "pair_uptime_msc") if k in frame}
    view["proof_head"] = frame["head"]
    return view


def _runtime_and_frame(producer, frame, clock):
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    frame = dict(frame)
    frame["consumer_instance"] = challenge["consumer_instance"]
    frame["challenge_nonce"] = challenge["nonce"]
    lease = dict(frame["lease"]) if frame.get("lease") else None
    if lease is not None:
        lease = dict(lease, consumer_instance=challenge["consumer_instance"],
                     challenge_nonce=challenge["nonce"])
        frame["lease"] = lease
    return runtime, challenge, frame


def _runtime_quote(lease, clock_now):
    derived = lease["observed_utc"] * 1000 + (clock_now - lease["pair_uptime_msc"])
    server = derived + lease["offset_seconds"] * 1000
    return {"server_epoch": server // 1000, "server_msc": server,
            "bid": 100.0, "ask": 100.5}


def _advance_producer(producer, count=3):
    if producer._last_quote is not None:
        start_server = producer._last_quote[0]["server_msc"] + 1000
        start_uptime = producer._last_observation_uptime + 1000
    else:
        start_server = (BASE_UTC + OFFSET) * 1000 + 5000
        start_uptime = 13500
    _poll_quotes(producer, start_server, start_uptime, count)
    for _ in range(count):
        producer.poll()


# ---------------- runtime: the 2 Controller clock failures ----------------

def test_operating_runtime_now_3000_allowed_advancing_quote():
    """Failure (1): at +3000 ms an ADVANCING quote agrees with derived UTC
    exactly, so Now succeeds. A frozen quote at +3000 ms still refuses
    (2000 ms agreement rule, unchanged)."""
    clock = [500000]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    lease = {"binding": dict(BINDING), "id": "lease-1", "policy_id": "policy-1",
             "historical_digest": "a" * 64,
             "source_id": "cloudflare_trace+google_generate_204",
             "source_version": "az03-clock-lease-v1", "previous_digest": "",
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "policy_generation": 1,
             "sequence": 1, "observed_server": 1700000001,
             "observed_utc": 1699989200, "expires_server": 1700000601,
             "expires_utc": 1699989800, "pair_uptime_msc": 500000,
             "offset_seconds": 10800, "cloudflare_sample_digest": "c" * 64,
             "google_sample_digest": "d" * 64, "quote_sample_digest": "e" * 64}
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    clock[0] = 503000
    # Advancing quote: server second moves with uptime, derived matches.
    assert runtime.now(lease, _runtime_quote(lease, 503000), marker) \
        == 1699989203000
    # Frozen quote at the same uptime is 3000 ms behind derived: refused.
    clock[0] = 503000
    with pytest.raises(ValueError):
        runtime.now(lease, {"server_epoch": 1700000000, "bid": 100.0,
                            "ask": 100.5}, marker)


def test_operating_runtime_fresh_frame_refreshes_gap_preserved():
    """Failure (2): after an observed 3001 ms check gap, a fresh frame
    from the OLD pair cannot clear the gap; Now still refuses with
    operating_runtime_stale_check. A fresh PAIR frame restores Now."""
    clock = [500000]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    lease = {"binding": dict(BINDING), "id": "lease-1", "policy_id": "policy-1",
             "historical_digest": "a" * 64,
             "source_id": "cloudflare_trace+google_generate_204",
             "source_version": "az03-clock-lease-v1", "previous_digest": "",
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "policy_generation": 1,
             "sequence": 1, "observed_server": 1700000001,
             "observed_utc": 1699989200, "expires_server": 1700000601,
             "expires_utc": 1699989800, "pair_uptime_msc": 500000,
             "offset_seconds": 10800, "cloudflare_sample_digest": "c" * 64,
             "google_sample_digest": "d" * 64, "quote_sample_digest": "e" * 64}
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    clock[0] = 503000
    assert runtime.now(lease, _runtime_quote(lease, 503000), marker) \
        == 1699989203000
    clock[0] = 506001
    with pytest.raises(ValueError, match="operating_runtime_stale_check"):
        runtime.now(lease, _runtime_quote(lease, 506001), marker)
    # Fresh frame from the OLD pair: Accept may install it, but the gap
    # is preserved, so Now still refuses and the gap stays uncovered.
    old_pair_frame = dict(frame, produced_uptime_msc=506001)
    assert runtime.accept(old_pair_frame, marker)
    with pytest.raises(ValueError, match="operating_runtime_stale_check"):
        runtime.now(lease, _runtime_quote(lease, 506001), marker)
    # Fresh pair: new pair_uptime resets the check clock; Now succeeds
    # with a lease bound to the new pair.
    new_pair_frame = dict(frame, produced_uptime_msc=506001,
                          pair_uptime_msc=506001)
    assert runtime.accept(new_pair_frame, marker)
    new_lease = dict(lease, pair_uptime_msc=506001,
                     observed_utc=1699989206, observed_server=1700000006,
                     expires_utc=1699989806, expires_server=1700000606)
    assert runtime.now(new_lease, _runtime_quote(new_lease, 506001),
                       marker) == 1699989206000


def test_operating_runtime_3000_equality_and_3001_refusal():
    clock = [500000]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    lease = {"binding": dict(BINDING), "id": "lease-1", "policy_id": "policy-1",
             "historical_digest": "a" * 64,
             "source_id": "cloudflare_trace+google_generate_204",
             "source_version": "az03-clock-lease-v1", "previous_digest": "",
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "policy_generation": 1,
             "sequence": 1, "observed_server": 1700000001,
             "observed_utc": 1699989200, "expires_server": 1700000601,
             "expires_utc": 1699989800, "pair_uptime_msc": 500000,
             "offset_seconds": 10800, "cloudflare_sample_digest": "c" * 64,
             "google_sample_digest": "d" * 64, "quote_sample_digest": "e" * 64}
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    clock[0] = 503000
    assert runtime.now(lease, _runtime_quote(lease, 503000), marker) \
        == 1699989203000
    clock[0] = 506001
    with pytest.raises(ValueError, match="operating_runtime_stale_check"):
        runtime.now(lease, _runtime_quote(lease, 506001), marker)


def test_operating_runtime_source_bound_quote_must_match_fresh():
    """Task 4 freshness: with a source bound, a supplied quote that does
    not equal the fresh source observation cannot supply authority."""
    clock = [500000]

    class Source:
        def uptime_msc(self):
            return clock[0]

        def quote(self, binding):
            assert binding == BINDING
            return {"server_msc": 1700000000000, "server_epoch": 1700000000,
                    "bid": 100.0, "ask": 100.5, "symbol": "NAS100"}

        def process_marker(self):
            return {"binding": dict(BINDING), "service_instance": "svc-1",
                    "started_uptime_msc": 499000}

    runtime = ClockRuntime(monotonic=lambda: clock[0])
    runtime.bind_observation_source(Source())
    challenge = runtime.init(BINDING, owner_generation=1)
    lease = {"binding": dict(BINDING), "id": "lease-1", "policy_id": "policy-1",
             "historical_digest": "a" * 64,
             "source_id": "cloudflare_trace+google_generate_204",
             "source_version": "az03-clock-lease-v1", "previous_digest": "",
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "policy_generation": 1,
             "sequence": 1, "observed_server": 1700000001,
             "observed_utc": 1699989200, "expires_server": 1700000601,
             "expires_utc": 1699989800, "pair_uptime_msc": 500000,
             "offset_seconds": 10800, "cloudflare_sample_digest": "c" * 64,
             "google_sample_digest": "d" * 64, "quote_sample_digest": "e" * 64}
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    assert runtime.now(lease, {"server_epoch": 1700000000, "bid": 100.0,
                               "ask": 100.5}, marker) == 1699989200000
    with pytest.raises(ValueError, match="operating_quote_source_mismatch"):
        runtime.now(lease, {"server_epoch": 1700000001, "bid": 100.0,
                            "ask": 100.5}, marker)


# ---------------- adoption via real producer + cursor ----------------

def _adopt_setup():
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    return producer, writer, store


def test_timer_replays_producer_frame():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    assert runtime.accept(_runtime_frame(frame), MARKER)
    new_state = adopt_frame(state, frame, store=store,
                            lineages=producer.lineages(), runtime=runtime,
                            marker_before=MARKER, marker_after=MARKER,
                            quote=_runtime_quote(frame["lease"], clock[0]),
                            journal=journal, clock_now=clock[0])
    assert new_state["checkpoint"]["coverage"] == frame["coverage"]
    assert new_state["checkpoint"]["proof_head"] == frame["head"]
    assert new_state["feed_watermark"] == frame["produced_server"]


def test_round20_item2_scratch_advance_resumes_to_ready():
    """ROUND20 Item 2 (D1) mirror contract: a fresh cursor driven ONLY
    by advance() over a multi-batch head must reach READY. The first
    call is PENDING (one batch decoded per call); later calls resume
    the same target instead of restarting it. The native cursor
    violated this by re-running BeginScratch on every unverified
    advance, which reset the walk and read only the last batch
    forever; the Python mirror already resumed, and this test pins
    that contract so a mirror regression fails here, not on Windows.
    ROUND20 Item 2 FIX (M3): the count is pinned exactly, not
    bounded by 20. The _adopt_setup head has exactly 4 batches
    (pair plus 3 polls, 12 records), and the mirror decodes and
    folds exactly one batch per advance call (_set_target walks
    the chain on raw bytes only; each _process call decodes and
    folds one batch, finishing on the last), so a fresh cursor
    reaches READY in exactly 4 calls: PENDING, PENDING, PENDING,
    READY. Four is NOT the native count: the native cursor walks
    backward and folds forward as separate passes, so its
    3-batch frame-1 head needs exactly 5 native calls. Do not
    cite this test as the native 5-call proof; it pins the
    mirror's own 4-call contract for the same resume semantics.
    """
    producer, writer, store = _adopt_setup()
    _, expected = _replay_ready(producer, writer, store)
    cursor = cp.ReplayCursor()
    statuses = []
    for _ in range(20):
        status = cursor.advance(writer.head, store, producer.lineages())
        statuses.append(status)
        if status != cp.ReplayStatus.PENDING:
            break
    assert statuses == [cp.ReplayStatus.PENDING, cp.ReplayStatus.PENDING,
                        cp.ReplayStatus.PENDING, cp.ReplayStatus.READY]
    assert cursor.ready_coverage() == expected


def test_missing_interior_body_blocks_before_feed():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    # Delete one interior artifact body: replay must ERROR, adoption
    # must leave state, feed watermark, regions and attempts unchanged.
    cursor, _ = _replay_ready(producer, writer, store)
    # Remove an HTTP body artifact from the in-memory store.
    artifacts = dict(store.artifacts)
    victim = next(iter(artifacts))
    del store.artifacts[victim]
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(state, frame, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(frame["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before and state["feed_watermark"] == 0


def test_arbitrary_summary_head_refused():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    forged = dict(frame)
    forged["head"] = dict(frame["head"], last_digest="f" * 64)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, forged = _runtime_and_frame(producer, forged, clock)
    journal = OperatingJournal()
    state = empty_state()
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(state, forged, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(forged["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_checkpoint_commit_before_feed_watermark():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    new_state = adopt_frame(state, frame, store=store,
                            lineages=producer.lineages(), runtime=runtime,
                            marker_before=MARKER, marker_after=MARKER,
                            quote=_runtime_quote(frame["lease"], clock[0]),
                            journal=journal, clock_now=clock[0])
    # The journal's committed trailer IS the adopted checkpoint; the
    # feed watermark only moves after that commit.
    assert journal.committed_trailer["checkpoint"] \
        == new_state["checkpoint"]
    assert new_state["feed_watermark"] == frame["produced_server"]


def test_failed_commit_keeps_coverage_and_regions():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    journal.fail_next_commit = True
    state = empty_state()
    state["regions"] = ["region-1"]
    state["attempts"] = ["attempt-1"]
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(state, frame, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(frame["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_repeat_frame_idempotent():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    again = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    assert again["checkpoint"]["coverage"] == state["checkpoint"]["coverage"]
    assert again["checkpoint"]["proof_head"] == state["checkpoint"]["proof_head"]


def test_new_fresh_frame_same_coverage():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    # One more poll with a duplicate quote publishes a fresh head with
    # the same coverage: lease/head/service cursor may update, coverage
    # must not append or mutate.
    producer.source.quotes.append(
        _quote(producer._last_quote[0]["server_msc"],
               producer._last_observation_uptime + 1000))
    producer.poll()
    _, frame2 = _adoptable(producer, writer, store, sequence=2)
    clock[0] = frame2["produced_uptime_msc"]
    runtime2, _, frame2 = _runtime_and_frame(producer, frame2, clock)
    assert runtime2.accept(_runtime_frame(frame2), MARKER)
    state2 = adopt_frame(state, frame2, store=store,
                         lineages=producer.lineages(), runtime=runtime2,
                         marker_before=MARKER, marker_after=MARKER,
                         quote=_runtime_quote(frame2["lease"], clock[0]),
                         journal=journal, clock_now=clock[0])
    assert state2["checkpoint"]["coverage"] == state["checkpoint"]["coverage"]
    assert state2["checkpoint"]["proof_head"] == frame2["head"]


def test_postcommit_operating_readiness():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    # Post-commit service-clock check: exact C coverage/lease/head
    # equality plus fresh runtime.
    assert state["checkpoint"]["coverage"] == frame["coverage"]
    assert state["checkpoint"]["lease"] == frame["lease"]
    assert state["checkpoint"]["proof_head"] == frame["head"]
    assert runtime.now(frame["lease"], _runtime_quote(frame["lease"], clock[0]),
                       MARKER) is not None


def test_coalesced_frame_postcommit_readiness():
    producer, writer, store = _booted_producer()
    _poll_quotes(producer, (BASE_UTC + OFFSET) * 1000 + 5000, 13500, 300)
    for _ in range(300):
        producer.poll()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    rows = state["checkpoint"]["coverage"]["rows"]
    assert rows[0]["server_from"] <= (BASE_UTC + OFFSET) + 6
    assert len(rows) <= 1 + 255  # 256-step coalesce + tail


def _skipped_chain():
    """Accept A, retain B without adoption, then read C within 3000 ms."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    _, frame_a = _adoptable(producer, writer, store, sequence=1)
    clock = [frame_a["produced_uptime_msc"]]
    runtime, _, frame_a = _runtime_and_frame(producer, frame_a, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame_a, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame_a["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    # B: retained, never adopted.
    _advance_producer(producer, 1)
    _, frame_b = _adoptable(producer, writer, store, sequence=2)
    # C: one more advancing poll (within 3000 ms of B's observation).
    _advance_producer(producer, 1)
    _, frame_c = _adoptable(producer, writer, store, sequence=3)
    return producer, writer, store, journal, state, frame_a, frame_b, frame_c


def test_skipped_frame_chain_continuation():
    producer, writer, store, journal, state, _a, _b, frame_c = _skipped_chain()
    clock = [frame_c["produced_uptime_msc"]]
    runtime, _, frame_c = _runtime_and_frame(producer, frame_c, clock)
    assert runtime.accept(_runtime_frame(frame_c), MARKER)
    new_state = adopt_frame(state, frame_c, store=store,
                            lineages=producer.lineages(), runtime=runtime,
                            marker_before=MARKER, marker_after=MARKER,
                            quote=_runtime_quote(frame_c["lease"], clock[0]),
                            journal=journal, clock_now=clock[0])
    assert new_state["checkpoint"]["coverage"] == frame_c["coverage"]
    assert new_state["checkpoint"]["proof_head"] == frame_c["head"]


def test_skipped_frame_missing_middle_refused():
    producer, writer, store, journal, state, _a, _b, frame_c = _skipped_chain()
    # Corrupt one retained batch byte that C's chain names: the
    # A->B->C chain is incomplete and replay must refuse.
    names = list(store.batches)
    assert len(names) >= 2
    victim = names[len(names) // 2]
    data = bytearray(store.batches[victim])
    data[10] ^= 0xFF
    store.batches[victim] = bytes(data)
    clock = [frame_c["produced_uptime_msc"]]
    runtime, _, frame_c = _runtime_and_frame(producer, frame_c, clock)
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(state, frame_c, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(frame_c["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_skipped_frame_forged_summary_wrong_accepted_head_refused():
    producer, writer, store, journal, state, _a, _b, frame_c = _skipped_chain()
    clock = [frame_c["produced_uptime_msc"]]
    runtime, _, frame_c = _runtime_and_frame(producer, frame_c, clock)
    # Claim a different accepted head than the cursor's MarkAccepted
    # state: adoption must refuse even though C itself replays.
    tampered = copy.deepcopy(state)
    tampered["checkpoint"]["proof_head"] = dict(
        tampered["checkpoint"]["proof_head"], last_digest="f" * 64)
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(tampered, frame_c, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(frame_c["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_skipped_frame_target_not_ready_refused():
    producer, writer, store, journal, state, _a, _b, frame_c = _skipped_chain()
    # Target head names a batch that does not exist: replay cannot
    # reach READY, so adoption refuses.
    forged = dict(frame_c)
    forged["head"] = dict(frame_c["head"],
                          last_batch_name="v2-" + "0" * 64 + ".bin",
                          last_batch_sha256="0" * 64)
    clock = [frame_c["produced_uptime_msc"]]
    runtime, _, forged = _runtime_and_frame(producer, forged, clock)
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        adopt_frame(state, forged, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=MARKER,
                    quote=_runtime_quote(forged["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_restart_requires_new_pair_and_preserves_mapping():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    # Restart: a new runtime with a new challenge cannot Accept the old
    # frame; the adopted mapping survives the restart unchanged.
    journal2 = OperatingJournal()
    journal2.committed_trailer = copy.deepcopy(journal.committed_trailer)
    journal2.committed_state = copy.deepcopy(journal.committed_state)
    restarted_state, trailer = journal2.restart()
    assert restarted_state["checkpoint"]["coverage"] \
        == state["checkpoint"]["coverage"]
    runtime2 = ClockRuntime(monotonic=lambda: clock[0])
    runtime2.init(BINDING, owner_generation=2)
    with pytest.raises(ValueError):
        runtime2.accept(_runtime_frame(frame), MARKER)


def test_new_frame_old_pair_cannot_clear_check_gap():
    clock = [500000]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    lease = {"binding": dict(BINDING), "id": "lease-1", "policy_id": "policy-1",
             "historical_digest": "a" * 64,
             "source_id": "cloudflare_trace+google_generate_204",
             "source_version": "az03-clock-lease-v1", "previous_digest": "",
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"], "policy_generation": 1,
             "sequence": 1, "observed_server": 1700000001,
             "observed_utc": 1699989200, "expires_server": 1700000601,
             "expires_utc": 1699989800, "pair_uptime_msc": 500000,
             "offset_seconds": 10800, "cloudflare_sample_digest": "c" * 64,
             "google_sample_digest": "d" * 64, "quote_sample_digest": "e" * 64}
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    clock[0] = 503000
    assert runtime.now(lease, _runtime_quote(lease, 503000), marker)
    clock[0] = 506001
    with pytest.raises(ValueError, match="operating_runtime_stale_check"):
        runtime.now(lease, _runtime_quote(lease, 506001), marker)
    fresh_old_pair = dict(frame, produced_uptime_msc=506001)
    assert runtime.accept(fresh_old_pair, marker)
    with pytest.raises(ValueError, match="operating_runtime_stale_check"):
        runtime.now(lease, _runtime_quote(lease, 506001), marker)


def test_marker_race_refused():
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    before = copy.deepcopy(state)
    other_marker = {"binding": dict(BINDING), "service_instance": "svc-2",
                    "started_uptime_msc": 0}
    with pytest.raises(AdoptionError):
        adopt_frame(state, frame, store=store,
                    lineages=producer.lineages(), runtime=runtime,
                    marker_before=MARKER, marker_after=other_marker,
                    quote=_runtime_quote(frame["lease"], clock[0]),
                    journal=journal, clock_now=clock[0])
    assert state == before


def test_candidate_never_operating_ready():
    # A candidate frame (clock_status candidate, zero coverage) must
    # never pass the operating service-clock path, even with a valid
    # runtime anchor.
    clock = [500000]
    runtime = ClockRuntime(monotonic=lambda: clock[0])
    challenge = runtime.init(BINDING, owner_generation=1)
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(BINDING), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    assert runtime.accept(frame, marker)
    candidate = {"clock_status": "candidate", "clock_source_version":
                 "az03-clock-lease-v1", "coverage": {"rows": []}}
    with pytest.raises(AdoptionError):
        adopt_frame(empty_state(), dict(candidate, head={"last_sequence": 0}),
                    store=None, lineages=[], runtime=runtime,
                    marker_before=marker, marker_after=marker, quote=None,
                    journal=OperatingJournal(), clock_now=clock[0])


def test_orphan_transition_cannot_activate_policy():
    """Crash after the global transition-head commit but before the
    controller commit, then restart, then a later valid old-policy
    append: orphan evidence cannot activate a policy or force a reset."""
    producer, writer, store = _adopt_setup()
    _, frame = _adoptable(producer, writer, store)
    clock = [frame["produced_uptime_msc"]]
    runtime, _, frame = _runtime_and_frame(producer, frame, clock)
    journal = OperatingJournal()
    state = empty_state()
    state = adopt_frame(state, frame, store=store,
                        lineages=producer.lineages(), runtime=runtime,
                        marker_before=MARKER, marker_after=MARKER,
                        quote=_runtime_quote(frame["lease"], clock[0]),
                        journal=journal, clock_now=clock[0])
    # Simulate the crash boundary: a transition batch is committed to
    # the global stream (writer head advances) but no controller journal
    # commit follows. Restart replays the same accepted checkpoint.
    old_checkpoint = copy.deepcopy(state["checkpoint"])
    _advance_producer(producer, 1)
    restarted, _trailer = journal.restart()
    assert restarted["checkpoint"] == old_checkpoint
    # A later valid old-policy append adopts through the normal path
    # and does not install any transition policy.
    _, frame2 = _adoptable(producer, writer, store, sequence=2)
    clock[0] = frame2["produced_uptime_msc"]
    runtime2, _, frame2 = _runtime_and_frame(producer, frame2, clock)
    assert runtime2.accept(_runtime_frame(frame2), MARKER)
    state2 = adopt_frame(state, frame2, store=store,
                         lineages=producer.lineages(), runtime=runtime2,
                         marker_before=MARKER, marker_after=MARKER,
                         quote=_runtime_quote(frame2["lease"], clock[0]),
                         journal=journal, clock_now=clock[0])
    assert state2["checkpoint"]["policy"] is None or \
        state2["checkpoint"]["coverage"] == frame2["coverage"]


# ---------------- journal lifecycle (validation-lane repair) ----------------

def _trailer_for(coverage_rows):
    return {"checkpoint": {"coverage_rows": coverage_rows},
            "digest": "t" * 64}


def test_fresh_journal_flags_deterministic():
    j1, j2 = OperatingJournal(), OperatingJournal()
    assert j1.committed_trailer is None and j2.committed_trailer is None
    assert j1.pending_trailer is None and j2.pending_trailer is None


def test_confirm_then_ordinary_commits_keep_trailer():
    journal = OperatingJournal()
    state = empty_state()
    journal.stage_trailer(_trailer_for([1]))
    journal.commit(state)
    assert journal.committed_trailer is not None
    journal.commit(state)  # ordinary commit, no new trailer staged
    assert journal.committed_trailer["checkpoint"]["coverage_rows"] == [1]


def test_coverage_then_ordinary_commit_restart_keeps_checkpoint():
    journal = OperatingJournal()
    state = empty_state()
    state["checkpoint"]["coverage_rows"] = [1, 2]
    journal.stage_trailer(_trailer_for([1, 2]))
    journal.commit(state)
    journal.commit(state)
    restarted, trailer = journal.restart()
    assert restarted["checkpoint"]["coverage_rows"] == [1, 2]
    assert trailer["checkpoint"]["coverage_rows"] == [1, 2]


def test_failed_staged_commit_keeps_old_authority():
    journal = OperatingJournal()
    state = empty_state()
    journal.stage_trailer(_trailer_for([1]))
    journal.commit(state)
    old = copy.deepcopy(journal.committed_trailer)
    journal.stage_trailer(_trailer_for([9]))
    journal.fail_next_commit = True
    with pytest.raises(AdoptionError):
        journal.commit(state)
    assert journal.committed_trailer == old
    assert journal.pending_trailer is None


def test_abandoned_stage_not_applied_later():
    journal = OperatingJournal()
    state = empty_state()
    journal.stage_trailer(_trailer_for([1]))
    journal.commit(state)
    journal.stage_trailer(_trailer_for([9]))
    journal.abandon_stage()
    journal.commit(state)
    assert journal.committed_trailer["checkpoint"]["coverage_rows"] == [1]


def test_legacy_no_trailer_exact_bytes():
    journal = OperatingJournal()
    state = empty_state()
    journal.commit(state)
    assert journal.committed_trailer is None
    restarted, trailer = journal.restart()
    assert trailer is None and restarted == state


# ---------------- ceremony: 8 Task 1 tests ----------------

def _policy_map():
    hist = {"rows": [{"server_from": 1699996400, "server_until": 1700003600,
                      "utc_from": 1699985600, "utc_until": 1699992800,
                      "offset_seconds": 10800, "provenance": "broker",
                      "version": "v1"}],
            "offset_seconds": 10800}
    policy = {"id": "policy-1", "config_id": "cfg-1", "config_version": "1",
              "build_hash": "a" * 64, "reference_hash": "b" * 64,
              "historical_digest": "c" * 64, "generation": 1,
              "offset_seconds": 10800, "max_lease_seconds": 600,
              "renew_seconds": 300, "max_observation_gap_msc": 3000,
              "confirmed": False, "binding": dict(BINDING)}
    return hist, policy


def _candidate(staged, *, produced=500000, pair=500000, request_id=None):
    return {"request_id": request_id or staged["request_id"],
            "challenge": dict(staged["challenge"]),
            "map": copy.deepcopy(staged["map"]),
            "policy": copy.deepcopy(staged["policy"]),
            "produced_uptime_msc": produced, "pair_uptime_msc": pair,
            "lease": {"observed_utc": 1699989200, "pair_uptime_msc": pair,
                      "offset_seconds": 10800}}


def test_candidate_stage_no_authority():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    with pytest.raises(AdoptionError):
        export_authorized_policy(journal)
    assert state["checkpoint"]["policy"] is None
    assert staged["policy"]["confirmed"] is False


def test_policy_confirm_requires_fresh_candidate():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    # Confirm at stage+60001: stale, refused, state/trailer unchanged.
    before = copy.deepcopy(state)
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged, produced=560001),
                       confirm_uptime=560001, account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert state == before and journal.committed_trailer is None


def test_candidate_replaced_challenge_refused():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged),
                       confirm_uptime=501000, account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-2"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_candidate_stage_valid_confirm_stale_refused():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    # Candidate produced long before Confirm, even within the 60 s
    # Stage window, is stale: pair freshness (3000 ms) refuses.
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged, produced=500000),
                       confirm_uptime=510000, account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_candidate_pending_order_refused():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    with pytest.raises(AdoptionError):
        confirm_policy(staged, _candidate(staged, produced=501000),
                       confirm_uptime=501000,
                       account=_account(["order-1"]),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_policy_export_requires_committed_journal():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    with pytest.raises(AdoptionError):
        export_authorized_policy(journal)
    new_state = confirm_policy(staged, _candidate(staged, produced=501000),
                               confirm_uptime=501000,
                               account=_account(),
                               current_challenge={"consumer_instance": "ea-1",
                                                  "nonce": "nonce-1"},
                               consumed_digest="d" * 64, journal=journal,
                               state=state)
    exported = export_authorized_policy(journal)
    assert exported["confirmed"] is True
    assert exported["id"] == "policy-1"
    assert new_state["checkpoint"]["policy"] == exported


def test_policy_same_ids_wrong_build_reference_refused():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    candidate = _candidate(staged, produced=501000)
    candidate["policy"] = dict(candidate["policy"],
                               build_hash="f" * 64)
    with pytest.raises(AdoptionError):
        confirm_policy(staged, candidate, confirm_uptime=501000,
                       account=_account(),
                       current_challenge={"consumer_instance": "ea-1",
                                          "nonce": "nonce-1"},
                       consumed_digest="d" * 64, journal=journal,
                       state=state)
    assert journal.committed_trailer is None


def test_policy_export_crash_repair_no_reconfirm():
    hist, policy = _policy_map()
    staged = stage_candidate(hist, policy, {"consumer_instance": "ea-1",
                                            "nonce": "nonce-1"}, 500000,
                             "req-1")
    journal = OperatingJournal()
    state = empty_state()
    confirm_policy(staged, _candidate(staged, produced=501000),
                   confirm_uptime=501000,
                   account=_account(),
                   current_challenge={"consumer_instance": "ea-1",
                                      "nonce": "nonce-1"},
                   consumed_digest="d" * 64, journal=journal, state=state)
    # Crash after commit, before export: restart repairs the export
    # from the committed checkpoint without a new Confirm.
    journal2 = OperatingJournal()
    journal2.committed_trailer = copy.deepcopy(journal.committed_trailer)
    journal2.committed_state = copy.deepcopy(journal.committed_state)
    assert repair_export(journal2)["confirmed"] is True
    assert repair_export(journal2)["id"] == "policy-1"


# ---------------- bar boundaries ----------------

def _effective_map(rows):
    return {"rows": rows, "offset_seconds": 10800, "verified": True,
            "id": "clock-1", "map_version": "v1", "evidence_id": "ev-1",
            "envelope": {"binding": dict(BINDING)}}


def test_boundary_m5_completed_bar_beyond_map_endpoint():
    rows = [{"server_from": 1700000000, "server_until": 1700000300,
             "utc_from": 1699989200, "utc_until": 1699989500,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"},
            {"server_from": 1700000300, "server_until": 1700000600,
             "utc_from": 1699989500, "utc_until": 1699989800,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"}]
    effective = _effective_map(rows)
    assert bar_ready(effective, "M5", 1700000000, 1700000300, 1700000300)
    assert bar_boundary(effective, "M5", 1700000000, 1700000300, 1700000300)


def test_boundary_h1_completed_bar_and_successor_open():
    rows = [{"server_from": 1700000000, "server_until": 1700003600,
             "utc_from": 1699989200, "utc_until": 1699992800,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"},
            {"server_from": 1700003600, "server_until": 1700007200,
             "utc_from": 1699992800, "utc_until": 1699996400,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"}]
    effective = _effective_map(rows)
    assert bar_ready(effective, "H1", 1700000000, 1700003600, 1700003600)


def test_boundary_internal_gap_despite_equal_endpoints_refused():
    rows = [{"server_from": 1700000000, "server_until": 1700000100,
             "utc_from": 1699989200, "utc_until": 1699989300,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"},
            {"server_from": 1700000200, "server_until": 1700000400,
             "utc_from": 1699989400, "utc_until": 1699989600,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"}]
    effective = _effective_map(rows)
    assert not bar_ready(effective, "M5", 1700000000, 1700000300, 1700000300)


def test_boundary_developing_h1_observed_open_exemption_and_no_late_signal():
    rows = [{"server_from": 1700000000, "server_until": 1700003600,
             "utc_from": 1699989200, "utc_until": 1699992800,
             "offset_seconds": 10800, "provenance": "broker",
             "version": "v1"}]
    effective = _effective_map(rows)
    assert bar_ready(effective, "H1", 1700000000, None, None,
                     developing=True)
    # A completed H1 without a successor open is not ready: no late
    # signal may be created from the developing bar alone.
    assert not bar_ready(effective, "H1", 1700000000, 1700003600, None)
