"""ROUND16 P2 Python mirrors: the native coalesce digest defect and its
fix algorithm, plus the real Python producer's coalesce behavior.

Native fix lives in mt5/Include/AZ03/Services/ClockProducer.mqh (Poll,
three-record coalesce branch) and native cases live in
mt5/Tests/AZ03/ClockProducerCases.mqh; both are NOT RUN on this machine.
Python mirrors are not native execution evidence. No Live, MT5,
Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Defect (native only): after CommitBatch succeeds, native Poll called
BuildRecords AGAIN from the advanced writer state (next sequence and
previous digest already moved past the committed batch) and published
full_records[2].digest as the coalesce view digest. That rebuilt digest
describes a hypothetical later batch, not the committed coalesce
record, so the producer view's proof digests differ from replay. The
fix captures the writer head digest immediately after the successful
commit and uses it as the view digest.

The Python producer never had this defect: it chains and commits the
same records it applies to the view, so its coalesce tests are
regression guards, not the RED case. The RED case is the algorithm
mirror below, which faithfully replicates the old native rebuild and
shows the mismatch against a real committed batch.
"""

import pytest

from az03_native import clock_producer as cp
from az03_native.service_contracts import (
    MemoryProofStore,
    lease_policy,
)

BINDING = {"server": "round14-fixture", "login": "1", "symbol": "NAS100",
           "magic": "1"}
BASE_UTC = 1_700_000_000  # a synthetic UTC epoch second
OFFSET = 10800


def _headers(date_epoch):
    import datetime
    text = datetime.datetime.fromtimestamp(date_epoch, datetime.UTC)
    date = text.strftime("%a, %d %b %Y %H:%M:%S GMT")
    return f"Date: {date}\n"


def _quote(server_msc, uptime, bid=100.0):
    return {"symbol": "NAS100", "server_msc": server_msc,
            "observed_uptime_msc": uptime, "active_lease_record": 0,
            "bid": bid, "ask": bid + 0.5}


class ScriptedSource:
    """Fake IAZClockObservationSource: scripted quotes, fake uptime."""

    def __init__(self, quotes, *, server="round14-fixture", login="1"):
        self.quotes = list(quotes)
        self.calls = 0
        self.server = server
        self.login = login

    def quote(self, binding):
        if binding != BINDING:
            raise cp.ClockError("operating_quote_binding")
        if self.server != binding["server"] or self.login != binding["login"]:
            raise cp.ClockError("operating_account_binding")
        if self.calls >= len(self.quotes):
            raise cp.ClockError("operating_quote_exhausted")
        quote = self.quotes[self.calls]
        self.calls += 1
        return dict(quote)

    def process_marker(self):
        return {"binding": dict(BINDING), "service_instance": "svc-1",
                "started_uptime_msc": 0}


class ScriptedHttp:
    """Fake clock transports: one scripted reply per request, in order."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = 0
        self.telegram_requests = 0
        self.endpoints = []

    def request(self, source, endpoint=""):
        if "telegram" in endpoint:
            self.telegram_requests += 1
        self.endpoints.append(endpoint)
        if self.requests >= len(self.replies):
            raise cp.ClockError("operating_http_exhausted")
        reply = self.replies[self.requests]
        self.requests += 1
        assert reply["source"] == source
        return dict(reply)


class ScriptedChallenge:
    def __init__(self, values):
        self.values = list(values)
        self.calls = 0

    def current(self):
        value = self.values[min(self.calls, len(self.values) - 1)]
        self.calls += 1
        return dict(value)


CHALLENGE = {"service_instance": "svc-1", "consumer_instance": "ea-1",
             "nonce": "nonce-1"}


def _history(server_until, offset=OFFSET):
    return [{"server_from": BASE_UTC + offset - 100000,
             "server_until": server_until,
             "utc_from": BASE_UTC - 100000,
             "utc_until": server_until - offset,
             "offset_seconds": offset,
             "provenance": "historical", "version": "v1"}]


def _policy(history_digest, generation=1, offset=OFFSET):
    return lease_policy(binding=BINDING, policy_id="pol-1",
                        config_id="cfg-1", config_version="1",
                        build_hash="a" * 64, reference_hash="b" * 64,
                        historical_digest=history_digest, generation=generation,
                        offset_seconds=offset, confirmed=True)


def _pair_fixture(*, offset=OFFSET,
                  uptimes=(10000, 10100, 11000, 11100, 12500)):
    """Consistent per-request pair: Date diff == mid diff, so p0 == p1."""
    utc = BASE_UTC
    date0 = utc
    date1 = utc + 1
    s0, e0, s1, e1, freeze = uptimes
    mid1 = (s1 + e1) // 2
    q = []
    for start, end, date in ((s0, e0, date0), (s1, e1, date1)):
        mid = (start + end) // 2
        q.append(_quote((date + offset) * 1000 + (start - 50 - mid), start - 50))
        q.append(_quote((date + offset) * 1000 + (end + 50 - mid), end + 50))
    q[3] = _quote((date1 + offset) * 1000 + (freeze - mid1), freeze)
    replies = [
        {"source": "cloudflare_trace", "status": 200,
         "response_headers": _headers(date0), "raw_body": b"trace-body",
         "request_start_uptime_msc": s0, "request_end_uptime_msc": e0},
        {"source": "google_generate_204", "status": 204,
         "response_headers": _headers(date1), "raw_body": b"",
         "request_start_uptime_msc": s1, "request_end_uptime_msc": e1},
    ]
    return q, replies


def _make_producer(history_until=None, *, quotes=None, replies=None):
    history = _history(BASE_UTC + OFFSET + 100000 if history_until is None
                       else history_until)
    hist_digest = cp.history_digest(history, BINDING)
    policy = _policy(hist_digest)
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    source = ScriptedSource(quotes or [])
    http = ScriptedHttp(replies or [])
    challenge = ScriptedChallenge([CHALLENGE])
    producer = cp.ClockProducer(binding=BINDING, policy=policy,
                                historical_rows=history, challenge=challenge,
                                writer=writer, source=source, http=http)
    return producer, source, http, writer, store


def _booted_producer():
    quotes, replies = _pair_fixture()
    producer, _, _, writer, store = _make_producer(quotes=quotes, replies=replies)
    producer.acquire_pair()
    return producer, writer, store


def _poll_quotes(producer, start_server, start_uptime, count, step_ms=1000):
    for i in range(count):
        producer.source.quotes.append(
            _quote(start_server + i * 1000, start_uptime + i * step_ms))


def _row(server_from, server_until):
    return {"server_from": server_from, "server_until": server_until,
            "utc_from": server_from - OFFSET, "utc_until": server_until - OFFSET,
            "offset_seconds": OFFSET, "provenance": "operating",
            "version": "observed-second-v1"}


def _build_three_record_batch(base, previous_digest):
    """Faithful mirror of native BuildRecords for quote/step/coalesce.

    The native builder derives sequence from the writer's next sequence
    and chains from the writer's last digest; the caller supplies both
    here so the same builder can be run against pre-commit state (the
    committed batch) and post-commit state (the old native rebuild).
    """
    quote = cp.quote_record(BINDING, base, previous_digest, "lineage-test",
                            _quote((BASE_UTC + OFFSET) * 1000, 20000))
    step = cp.step_record(BINDING, base + 1, "", "lineage-test", base,
                          base, 7, _row(BASE_UTC + 1, BASE_UTC + 2))
    coalesce = cp.coalesce_record(BINDING, base + 2, "", "lineage-test",
                                  "f" * 64, [base + 1],
                                  _row(BASE_UTC + 1, BASE_UTC + 2))
    chained = []
    previous = previous_digest
    for record in (quote, step, coalesce):
        record = dict(record)
        record["previous_digest"] = previous
        encoded = cp.encode_proof_record(record)
        record["digest"] = encoded["digest"]
        previous = encoded["digest"]
        chained.append(record)
    return chained


def _committed_batch_with_head():
    """A real writer holding one prior quote plus one committed batch."""
    store = MemoryProofStore()
    writer = cp.ProofWriter(store, binding=BINDING)
    writer.begin()
    prior = _build_three_record_batch(1, "")[:1]
    writer.commit(prior, [])
    base = writer.next_sequence
    assert base == 2
    committed = _build_three_record_batch(base, writer.last_digest)
    writer.commit(committed, [])
    return store, writer, committed


def test_old_postcommit_rebuild_digest_differs_from_committed():
    """RED mirror: the old native post-commit rebuild is not the batch.

    Native Poll rebuilt the records AFTER CommitBatch had advanced the
    writer, so the rebuilt coalesce record carries later sequences and
    a chain rooted at the committed coalesce digest. Its digest must
    differ from the committed coalesce digest and from the writer head
    digest -- the exact mismatch the native fix removes.
    """
    _, writer, committed = _committed_batch_with_head()
    rebuilt = _build_three_record_batch(writer.next_sequence,
                                        writer.last_digest)
    assert rebuilt[0]["sequence"] == committed[2]["sequence"] + 1
    assert rebuilt[2]["sequence"] == committed[2]["sequence"] + 3
    assert rebuilt[2]["digest"] != committed[2]["digest"]
    assert rebuilt[2]["digest"] != writer.head["last_digest"]


def test_fixed_head_digest_equals_committed_coalesce_digest():
    """Fix algorithm: the committed head digest IS the coalesce digest.

    The native fix reads the writer head immediately after the
    successful commit (coalesce is the final record of the batch, so
    head.last_sequence == coalesce sequence) and publishes that digest
    as the view digest, with no second encoding.
    """
    _, writer, committed = _committed_batch_with_head()
    assert writer.head["last_sequence"] == committed[2]["sequence"]
    assert writer.head["last_digest"] == committed[2]["digest"]


def _drive_to_coalesce(producer, writer):
    server = (BASE_UTC + OFFSET) * 1000 + 5000
    _poll_quotes(producer, server, 13500, 257)
    for _ in range(257):
        producer.poll()
    return server


def test_python_producer_256_coalesce_digest_equals_replay():
    """Python producer (already correct): view digest == replay digest.

    Pair (7 records) + seed quote (1) + 255 quote/step batches + the
    256th step's three-record batch gives head last_sequence 521, and
    the single coalesce view row carries proof record 521 with the
    writer head digest. Replay of the same head must verify READY with
    rows, proof records, proof-chain digests, and digest identical to
    the producer's coverage.
    """
    producer, writer, store = _booted_producer()
    _drive_to_coalesce(producer, writer)
    head = writer.head
    assert head["last_sequence"] == 521
    rows = producer.coverage_rows()
    assert len(rows) == 1
    coverage = producer._coverage_dict()
    assert coverage["row_proof_records"] == [521]
    assert coverage["proof_chain_digests"] == [head["last_digest"]]
    records = cp.read_all_records(store, head)
    coalesces = [r for r in records if r["kind"] == "coalesce"]
    assert len(coalesces) == 1
    coalesce = coalesces[0]
    assert coalesce["sequence"] == 521
    assert coalesce["digest"] == head["last_digest"]
    assert coalesce["payload"]["step_records"] == [10 + 2 * j for j in range(256)]
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(head, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(head, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    replayed = cursor.ready_coverage()
    assert replayed["rows"] == coverage["rows"]
    assert replayed["row_proof_records"] == coverage["row_proof_records"]
    assert replayed["proof_chain_digests"] == coverage["proof_chain_digests"]
    assert replayed["digest"] == coverage["digest"]


def _drive_255_steps(producer):
    server = (BASE_UTC + OFFSET) * 1000 + 5000
    _poll_quotes(producer, server, 13500, 256)
    for _ in range(256):
        producer.poll()
    return server


def test_python_producer_coalesce_commit_failure_preserves_state():
    """A failed 256th-step commit publishes nothing: head, records,
    and producer view (rows and coverage digest) are unchanged."""
    producer, writer, store = _booted_producer()
    server = _drive_255_steps(producer)
    head_before = dict(writer.head)
    records_before = cp.read_all_records(store, head_before)
    rows_before = producer.coverage_rows()
    coverage_before = producer._coverage_dict()
    original_commit = writer.commit

    def fail_once(records, artifacts):
        raise cp.ClockError("operating_commit_injected")

    writer.commit = fail_once
    producer.source.quotes.append(
        _quote(server + 256 * 1000, 13500 + 256 * 1000))
    with pytest.raises(cp.ClockError):
        producer.poll()
    writer.commit = original_commit
    assert writer.head == head_before
    assert cp.read_all_records(store, writer.head) == records_before
    assert producer.coverage_rows() == rows_before
    assert producer._coverage_dict() == coverage_before


def test_python_producer_coalesce_failure_then_retry_coalesces_cleanly():
    """After a failed 256th-step commit, the retry coalesces exactly.

    The retry step reuses the failed step's sequence (the writer never
    advanced), so the coalesce must reference exactly the 256 distinct
    step sequences with no duplicate, and the view must collapse to
    the single coalesce row whose digest equals the writer head.
    """
    producer, writer, store = _booted_producer()
    server = _drive_255_steps(producer)
    original_commit = writer.commit

    def fail_once(records, artifacts):
        raise cp.ClockError("operating_commit_injected")

    writer.commit = fail_once
    producer.source.quotes.append(
        _quote(server + 256 * 1000, 13500 + 256 * 1000))
    with pytest.raises(cp.ClockError):
        producer.poll()
    writer.commit = original_commit
    producer.source.quotes.append(
        _quote(server + 257 * 1000, 13500 + 257 * 1000))
    producer.poll()
    head = writer.head
    assert head["last_sequence"] == 521
    rows = producer.coverage_rows()
    assert len(rows) == 1
    coverage = producer._coverage_dict()
    assert coverage["row_proof_records"] == [521]
    assert coverage["proof_chain_digests"] == [head["last_digest"]]
    records = cp.read_all_records(store, head)
    coalesces = [r for r in records if r["kind"] == "coalesce"]
    assert len(coalesces) == 1
    refs = coalesces[0]["payload"]["step_records"]
    assert len(refs) == 256
    assert len(set(refs)) == 256
    assert refs == [10 + 2 * j for j in range(256)]
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(head, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(head, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    assert cursor.ready_coverage()["digest"] == coverage["digest"]
