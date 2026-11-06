"""Retain old subsecond proof records without granting empty clock coverage."""

import copy

import pytest
from test_az03_native_clock_producer import (
    BASE_UTC,
    OFFSET,
    _make_producer,
    _pair_fixture,
    _poll_quotes,
)

from az03_native import clock_producer as cp


def legacy_stream(monkeypatch, seconds=2, mutation=None, only_empty=False):
    """Reproduce the old native sender, including its original view digest."""
    original = cp.ClockProducer._row_between

    def legacy_row(previous, quote, lease):
        row = original(previous, quote, lease)
        if row is None:
            second = quote["server_msc"] // 1000 + 1
            row = dict(server_from=second, server_until=second,
                       utc_from=second - lease["offset_seconds"],
                       utc_until=second - lease["offset_seconds"],
                       offset_seconds=lease["offset_seconds"],
                       provenance="operating", version="observed-second-v1")
            if mutation:
                row.update(mutation)
        return row

    quotes, replies = _pair_fixture()
    producer, _, _, writer, store = _make_producer(quotes=quotes, replies=replies)
    producer.acquire_pair()
    base = (BASE_UTC + OFFSET + 3) * 1000
    _poll_quotes(producer, base, 13500, 1)
    producer.poll()  # Seed, never initial coverage.
    with monkeypatch.context() as fixture:
        fixture.setattr(cp.ClockProducer, "_row_between", staticmethod(legacy_row))
        for i in range(seconds):
            if i in (0, 258):
                _poll_quotes(producer, base + i * 1000 + 100,
                             13500 + i * 1000 + 100, 1)
                producer.poll()  # The old sender emitted an empty step here.
                if only_empty:
                    break
            _poll_quotes(producer, base + (i + 1) * 1000,
                         13500 + (i + 1) * 1000, 1)
            producer.poll()
    return producer, writer, store


def replay(writer, store, lineages):
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, store, lineages)
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, store, lineages)
    return cursor, status


def test_new_subsecond_ticks_emit_only_quotes_until_next_second():
    quotes, replies = _pair_fixture()
    producer, _, _, writer, store = _make_producer(quotes=quotes, replies=replies)
    producer.acquire_pair()
    base = (BASE_UTC + OFFSET + 3) * 1000
    _poll_quotes(producer, base, 13500, 1)
    producer.poll()
    count = writer.head["last_sequence"]
    _poll_quotes(producer, base + 100, 13600, 1)
    producer.poll()
    assert writer.head["last_sequence"] == count + 1
    assert producer.coverage_rows() == []
    _poll_quotes(producer, base + 1000, 14500, 1)
    producer.poll()
    cursor, status = replay(writer, store, producer.lineages())
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    assert cursor.ready_coverage()["rows"] == producer.coverage_rows()


def test_retained_empty_step_is_evidence_only_and_head_unchanged(monkeypatch):
    producer, writer, store = legacy_stream(monkeypatch)
    head = copy.deepcopy(writer.head)
    cursor, status = replay(writer, store, producer.lineages())
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    coverage = cursor.ready_coverage()
    assert len(coverage["rows"]) == coverage["sequence"] == 2
    assert all(row["server_from"] < row["server_until"] for row in coverage["rows"])
    assert writer.head == head
    segment = cursor.segment_coverage(producer.lineage_id,
                                     producer.policy["historical_digest"], 1)
    assert segment == coverage


def test_legacy_coalesce_digest_and_empty_tail_restore_canonical_view(monkeypatch):
    producer, writer, store = legacy_stream(monkeypatch, seconds=260)
    records = cp.read_all_records(store, writer.head)
    assert any(r["kind"] == "coalesce" for r in records)
    assert sum(r["kind"] == "step" and r["payload"]["row"]["server_from"]
               == r["payload"]["row"]["server_until"] for r in records) == 2
    cursor, status = replay(writer, store, producer.lineages())
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    coverage = cursor.ready_coverage()
    assert all(row["server_from"] < row["server_until"] for row in coverage["rows"])
    assert sum(r["server_until"] - r["server_from"] for r in coverage["rows"]) == 260
    fresh, _, _, fresh_writer, _ = _make_producer(store=store)
    fresh_writer.begin(producer.lineages())
    fresh.restore_from_coverage(coverage, writer.head)
    assert fresh.coverage_rows() == coverage["rows"]
    assert fresh.lease is None


def test_empty_only_prefix_grants_no_coverage(monkeypatch):
    producer, writer, store = legacy_stream(monkeypatch, only_empty=True)
    cursor, status = replay(writer, store, producer.lineages())
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    coverage = cursor.ready_coverage()
    assert coverage["rows"] == coverage["row_proof_records"] == []
    assert coverage["sequence"] == 0


def test_new_coalesce_after_restart_uses_canonical_view_without_filling_gap(monkeypatch):
    producer, writer, store = legacy_stream(monkeypatch, seconds=260)
    quotes, replies = _pair_fixture(
        date_shift=400, uptimes=(410000, 410100, 411000, 411100, 412500))
    fresh, _, _, fresh_writer, _ = _make_producer(
        quotes=quotes, replies=replies, store=store)
    fresh_writer.begin(producer.lineages())
    retained = cp.startup_restore_producer(fresh, fresh_writer, store,
                                         producer.lineages())
    fresh.acquire_pair()
    _poll_quotes(fresh, (BASE_UTC + OFFSET + 403) * 1000, 413500, 257)
    for _ in range(257):
        fresh.poll()
    cursor, status = replay(fresh_writer, store, fresh.lineages())
    assert status == cp.ReplayStatus.READY, cursor.error_code()
    coverage = cursor.ready_coverage()
    assert coverage["rows"] == fresh.coverage_rows()
    assert sum(row["server_until"] - row["server_from"]
               for row in coverage["rows"]) == 260 + 256
    assert coverage["rows"][:len(retained["rows"])] == retained["rows"]
    assert any(a["server_until"] < b["server_from"]
               for a, b in zip(coverage["rows"], coverage["rows"][1:], strict=False))


@pytest.mark.parametrize("mutation", [
    {"offset_seconds": 7200}, {"provenance": "forged"},
    {"version": "forged"}, {"server_until": BASE_UTC + OFFSET + 5},
    {"utc_until": BASE_UTC + 5},
    {"server_from": BASE_UTC + OFFSET + 3,
     "server_until": BASE_UTC + OFFSET + 3,
     "utc_from": BASE_UTC + 3, "utc_until": BASE_UTC + 3},
])
def test_empty_step_compatibility_refuses_forged_mapping(monkeypatch, mutation):
    producer, writer, store = legacy_stream(monkeypatch, mutation=mutation)
    cursor, status = replay(writer, store, producer.lineages())
    assert status == cp.ReplayStatus.ERROR
    assert cursor.error_code() in {"operating_row_invalid", "operating_step_proof"}
