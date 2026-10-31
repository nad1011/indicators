"""ROUND14 Task 5 (Python): truthful operating-coverage certification.

Shape validity (validate_operating_coverage_shape) is NEVER qualified
evidence: certify_operating_coverage requires an actual bound store and
the exact retained head, performs replay, and compares the complete
reconstructed coverage and the authorized policy lineage. Missing
store/lineages, a forged replay-summary object, missing interior
preimages/bodies/heads, and unknown lineages all fail closed.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_operating_certification.py
"""

import copy
import hashlib

from test_az03_native_clock_producer import (
    BASE_UTC,
    BINDING,
    OFFSET,
    _booted_producer,
    _poll_quotes,
)

from az03_native import clock_producer as cp
from az03_native.service_contracts import (
    certify_operating_coverage,
    validate_operating_coverage_shape,
)


def _real_stream():
    """A real producer stream: booted pair + advancing polls, replayed
    by the cursor. Returns (producer, writer, store, head, coverage)."""
    producer, writer, store = _booted_producer()
    _poll_quotes(producer, (BASE_UTC + OFFSET) * 1000 + 5000, 13500, 3)
    for _ in range(3):
        producer.poll()
    cursor = cp.ReplayCursor()
    status = cursor.reset_and_verify(writer.head, store, producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = cursor.advance(writer.head, store, producer.lineages())
    assert status == cp.ReplayStatus.READY
    coverage = cursor.ready_coverage()
    evidence = {"source_version": "az03-clock-lease-v1",
                "proof_head": dict(writer.head)}
    return producer, writer, store, dict(writer.head), coverage, evidence


def _shape_ok(coverage, evidence):
    ok, reasons = validate_operating_coverage_shape(coverage, evidence)
    assert ok, reasons
    return True


def test_shape_valid_for_real_coverage_but_not_evidence():
    _p, _w, store, head, coverage, evidence = _real_stream()
    assert _shape_ok(coverage, evidence)
    # Shape validity alone must NOT certify: no store/lineages -> fail.
    accepted, reasons = certify_operating_coverage(coverage, evidence,
                                                   store=None,
                                                   lineages=None)
    assert accepted is False
    assert reasons


def test_certify_real_stream_passes_with_store_and_lineages():
    producer, _w, store, head, coverage, evidence = _real_stream()
    accepted, reasons = certify_operating_coverage(
        coverage, evidence, store=store, lineages=producer.lineages())
    assert accepted is True, reasons


def test_certify_absent_chain_digests_refused():
    _p, _w, _s, _h, coverage, evidence = _real_stream()
    bad = copy.deepcopy(coverage)
    bad["proof_chain_digests"] = []
    ok, _ = validate_operating_coverage_shape(bad, evidence)
    assert ok is False
    accepted, _ = certify_operating_coverage(bad, evidence, store=_s,
                                             lineages=_p.lineages())
    assert accepted is False


def test_certify_non_list_and_short_chain_digests_refused():
    _p, _w, store, _h, coverage, evidence = _real_stream()
    for bad_digests in (None, "a" * 64, coverage["proof_chain_digests"][:-1]):
        bad = copy.deepcopy(coverage)
        bad["proof_chain_digests"] = bad_digests
        ok, _ = validate_operating_coverage_shape(bad, evidence)
        assert ok is False
        accepted, _ = certify_operating_coverage(
            bad, evidence, store=store, lineages=_p.lineages())
        assert accepted is False


def test_certify_malformed_rows_refused():
    _p, _w, store, _h, coverage, evidence = _real_stream()
    bad = copy.deepcopy(coverage)
    bad["rows"][0]["server_until"] = bad["rows"][0]["server_from"]
    ok, _ = validate_operating_coverage_shape(bad, evidence)
    assert ok is False
    accepted, _ = certify_operating_coverage(
        bad, evidence, store=store, lineages=_p.lineages())
    assert accepted is False
    bad2 = copy.deepcopy(coverage)
    bad2["rows"][0]["offset_seconds"] = 3600
    ok, _ = validate_operating_coverage_shape(bad2, evidence)
    assert ok is False


def test_certify_duplicate_reversed_out_of_head_refs_refused():
    _p, _w, store, _h, coverage, evidence = _real_stream()
    refs = coverage["row_proof_records"]
    assert len(refs) >= 1
    for bad_refs in ([refs[0]] * len(refs),
                     list(reversed(refs)) if len(refs) > 1 else [refs[0], refs[0]],
                     [r + 10 ** 6 for r in refs]):
        bad = copy.deepcopy(coverage)
        bad["row_proof_records"] = bad_refs
        ok, _ = validate_operating_coverage_shape(bad, evidence)
        assert ok is False
        accepted, _ = certify_operating_coverage(
            bad, evidence, store=store, lineages=_p.lineages())
        assert accepted is False


def test_certify_wrong_binding_generation_digest_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    bad = copy.deepcopy(coverage)
    bad["binding"] = dict(BINDING, symbol="OTHER")
    accepted, _ = certify_operating_coverage(
        bad, evidence, store=store, lineages=producer.lineages())
    assert accepted is False
    bad2 = copy.deepcopy(coverage)
    bad2["policy_generation"] = 99
    accepted, _ = certify_operating_coverage(
        bad2, evidence, store=store, lineages=producer.lineages())
    assert accepted is False
    bad3 = copy.deepcopy(coverage)
    bad3["digest"] = "f" * 64
    accepted, _ = certify_operating_coverage(
        bad3, evidence, store=store, lineages=producer.lineages())
    assert accepted is False


def test_certify_missing_interior_preimage_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    # Delete one interior batch: the chain cannot replay.
    names = list(store.batches)
    assert len(names) >= 2
    del store.batches[names[len(names) // 2]]
    accepted, reasons = certify_operating_coverage(
        coverage, evidence, store=store, lineages=producer.lineages())
    assert accepted is False
    assert reasons


def test_certify_missing_interior_body_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    victim = next(iter(store.artifacts))
    del store.artifacts[victim]
    accepted, _ = certify_operating_coverage(
        coverage, evidence, store=store, lineages=producer.lineages())
    assert accepted is False


def test_certify_missing_head_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    bad_evidence = {"source_version": "az03-clock-lease-v1",
                    "proof_head": dict(evidence["proof_head"],
                                       last_batch_name="v2-" + "0" * 64 + ".bin",
                                       last_batch_sha256="0" * 64)}
    accepted, _ = certify_operating_coverage(
        coverage, bad_evidence, store=store, lineages=producer.lineages())
    assert accepted is False


def test_certify_unknown_candidate_lineage_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    unknown = [{"id": "candidate-" + "0" * 64,
                "historical_digest": coverage["historical_digest"],
                "policy_digest": "0" * 64, "generation": 1, "active": True}]
    accepted, _ = certify_operating_coverage(
        coverage, evidence, store=store, lineages=unknown)
    assert accepted is False


def test_certify_forged_replay_summary_refused():
    producer, _w, store, _h, coverage, evidence = _real_stream()
    # A summary object that claims replay success but carries no store
    # backing and a different coverage digest must never pass.
    forged = copy.deepcopy(coverage)
    forged["digest"] = hashlib.sha256(b"forged summary").hexdigest()
    forged_evidence = {"source_version": "az03-clock-lease-v1",
                       "proof_head": dict(evidence["proof_head"]),
                       "replay_summary": {"status": "READY",
                                          "coverage_digest": forged["digest"]}}
    accepted, _ = certify_operating_coverage(
        forged, forged_evidence, store=store, lineages=producer.lineages())
    assert accepted is False
    # Even a summary that matches the real digest passes nothing
    # without the store/lineage replay itself.
    accepted2, _ = certify_operating_coverage(
        coverage, forged_evidence, store=None, lineages=None)
    assert accepted2 is False


def test_certify_missing_store_or_lineages_never_summary_pass():
    _p, _w, _s, _h, coverage, evidence = _real_stream()
    for store, lineages in ((None, _p.lineages()), (_s, None),
                            (None, None)):
        accepted, _ = certify_operating_coverage(coverage, evidence,
                                                 store=store,
                                                 lineages=lineages)
        assert accepted is False


def test_shape_requires_hex64_chain_digests_and_increasing_refs():
    _p, _w, _s, _h, coverage, evidence = _real_stream()
    bad = copy.deepcopy(coverage)
    bad["proof_chain_digests"] = ["not-hex"] * len(bad["rows"])
    ok, reasons = validate_operating_coverage_shape(bad, evidence)
    assert ok is False and reasons
    bad2 = copy.deepcopy(coverage)
    bad2["row_proof_records"] = sorted(bad2["row_proof_records"],
                                       reverse=True)
    if len(bad2["row_proof_records"]) > 1:
        ok, _ = validate_operating_coverage_shape(bad2, evidence)
        assert ok is False


def test_fc4_length_tests_retained():
    # F-C4: exact array lengths are a shape rule, retained here.
    _p, _w, store, _h, coverage, evidence = _real_stream()
    bad = copy.deepcopy(coverage)
    bad["row_proof_records"] = bad["row_proof_records"][:-1] \
        if len(bad["row_proof_records"]) > 1 else []
    ok, _ = validate_operating_coverage_shape(bad, evidence)
    assert ok is False
    accepted, _ = certify_operating_coverage(
        bad, evidence, store=store, lineages=_p.lineages())
    assert accepted is False
