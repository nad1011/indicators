# ROUND16 Section A tests (Linux-runnable Python mirrors only).
# Native cases added alongside live in ClockProvisioningCases.mqh (F2
# vectors + wrapped-head measurement) and ClockIntegrationCases.mqh
# (lease equality); those native cases are NOT RUN here (no MT5) and
# are WINDOWS-PENDING. Nothing here grants authority, Live, or release.
from copy import deepcopy

import pytest

from az03_native.clock_producer import measure_capacity_components
from az03_native.service_contracts import CLOCK_LEASE_SOURCE_VERSION as LEASE_VERSION
from az03_native.service_contracts import (
    CLOCK_SOURCE_ID,
    ClockRuntime,
    _b_int,
    _b_text,
    _enc_optional_text,
    _enc_proof_head,
    _wrap_committed,
    decode_clock_map,
    decode_clock_map_legacy,
    encode_clock_map,
    encode_clock_map_legacy,
    encode_proof_head,
    lease_policy,
    service_clock_operating,
)


def _binding():
    return {"server": "fixture", "login": "1", "symbol": "NAS100", "magic": "9713"}


def _row(server_from, server_until, utc_from, utc_until):
    return {"server_from": server_from, "server_until": server_until,
            "utc_from": utc_from, "utc_until": utc_until,
            "offset_seconds": 10800, "provenance": "broker", "version": "v1"}


def _map(utc, evidence_id):
    # Same fixture values as native AZProvMap, with the two optionals
    # varied: this is the nested case (envelope utc inside the map, plus
    # the map's own evidence_id).
    return {"envelope": {"version": "az03-native-v1", "kind": "clock_map",
                         "time_basis": "broker", "binding": _binding(), "utc": utc},
            "id": "clock-1", "server_from": 1699996400, "server_until": 1700003600,
            "offset_seconds": 10800, "verified": True, "evidence_id": evidence_id,
            "map_version": "1",
            "rows": [_row(1699996400, 1700000000, 1699985600, 1699989200),
                     _row(1700000000, 1700003600, 1699989200, 1699992800)],
            "ny_rows": []}


# ---------------- (a) absent optional-text: F2 resolution ----------------

def test_sectionA_absent_optional_is_eight_zero_bytes_native_form():
    # Canonical = native AZStateCodeAZOptionalText: Bool + Text always.
    assert _enc_optional_text((False, "")) == b"\x00" * 8
    assert _enc_optional_text((False, "")) == _b_int(0) + _b_text("")


def test_sectionA_present_optional_bytes_unchanged():
    # Present encoding is identical under the old and canonical encoders.
    assert _enc_optional_text((True, "ev-1")) == _b_int(1) + _b_text("ev-1")


def test_sectionA_canonical_map_roundtrips_absent_present_and_mixed():
    for utc, evidence in [((False, ""), (False, "")),
                          ((True, "2026-01-01T00:00:00+00:00"), (True, "ev-1")),
                          ((False, ""), (True, "ev-1")),
                          ((True, "2026-01-01T00:00:00+00:00"), (False, ""))]:
        original = _map(utc, evidence)
        assert decode_clock_map(encode_clock_map(original)) == original


def test_sectionA_canonical_absent_map_is_243_bytes_and_legacy_is_235():
    absent_both = _map((False, ""), (False, ""))
    canonical = encode_clock_map(absent_both)
    legacy = encode_clock_map_legacy(absent_both)
    # Two absent optionals x 4 omitted Text-length bytes each.
    assert len(canonical) == 243
    assert len(legacy) == 235
    assert len(canonical) - len(legacy) == 8
    assert decode_clock_map_legacy(legacy) == absent_both


def test_sectionA_legacy_bytes_migrate_by_legacy_decode_then_canonical_encode():
    absent_both = _map((False, ""), (False, ""))
    legacy = encode_clock_map_legacy(absent_both)
    # Legacy bytes are NOT native/canonical-decodable when absent: the
    # canonical decoder reads the following field as a Text length and
    # refuses, instead of silently misaligning.
    with pytest.raises(ValueError, match="binary_text_size"):
        decode_clock_map(legacy)
    # The migration path is explicit: legacy decode, canonical re-encode.
    assert encode_clock_map(decode_clock_map_legacy(legacy)) == encode_clock_map(absent_both)


def test_sectionA_trailing_and_truncated_canonical_bytes_refused():
    data = encode_clock_map(_map((False, ""), (False, "")))
    with pytest.raises(ValueError, match="binary_trailing"):
        decode_clock_map(data + b"\x00")
    with pytest.raises(ValueError, match="binary_truncated"):
        decode_clock_map(data[:-1])
    legacy = encode_clock_map_legacy(_map((False, ""), (False, "")))
    with pytest.raises(ValueError, match="binary_trailing"):
        decode_clock_map_legacy(legacy + b"\x00")


# ---------------- (b) same-head committed lease equality ----------------

def _operating_setup():
    binding = _binding()
    now = [500000]
    runtime = ClockRuntime(monotonic=lambda: now[0])
    challenge = runtime.init(binding, 1)
    frame = {"service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "produced_uptime_msc": 500000, "pair_uptime_msc": 500000,
             "proof_head": {"last_sequence": 1, "last_digest": "a" * 64}}
    marker = {"binding": dict(binding), "service_instance": "svc-1",
              "started_uptime_msc": 499000}
    runtime.accept(frame, marker)
    policy = lease_policy(binding=binding, policy_id="policy-1", config_id="cfg-1",
                          config_version="v1", build_hash="a" * 64,
                          reference_hash="b" * 64, historical_digest="c" * 64,
                          generation=1, offset_seconds=10800, confirmed=True)
    lease = {"binding": dict(binding), "id": "az03-clock-lease-1699989200-policy-1",
             "policy_id": "policy-1", "historical_digest": "c" * 64,
             "source_id": CLOCK_SOURCE_ID, "source_version": LEASE_VERSION,
             "previous_digest": "",
             "cloudflare_sample_digest": "c" * 64, "google_sample_digest": "d" * 64,
             "quote_sample_digest": "e" * 64,
             "service_instance": "svc-1",
             "consumer_instance": challenge["consumer_instance"],
             "challenge_nonce": challenge["nonce"],
             "policy_generation": 1, "sequence": 1,
             "observed_server": 1700000001, "observed_utc": 1699989200,
             "expires_server": 1700000601, "expires_utc": 1699989800,
             "pair_uptime_msc": 500000, "offset_seconds": 10800}
    coverage = {"binding": dict(binding), "historical_digest": "c" * 64,
                "previous_digest": "", "digest": "d" * 64, "policy_generation": 1,
                "sequence": 5,
                "rows": [{"server_from": 1700000000, "server_until": 1700000001,
                          "utc_from": 1699989200, "utc_until": 1699989201,
                          "offset_seconds": 10800, "provenance": "operating",
                          "version": "observed-second-v1"}],
                "row_proof_records": [2], "proof_chain_digests": ["e" * 64]}
    head = {"last_sequence": 4, "last_digest": "a" * 64}
    service = {"binding": dict(binding), "config_id": "cfg-1", "config_version": "v1",
               "clock_status": "ready", "clock_source_id": CLOCK_SOURCE_ID,
               "clock_source_version": LEASE_VERSION, "sequence": 7,
               "lease": deepcopy(lease), "coverage": deepcopy(coverage),
               "proof_head": dict(head)}
    configuration = {"confirmed": True, "binding": dict(binding),
                     "id": "cfg-1", "version": "v1", "clock": {}}
    checkpoint = {"accepted_service_sequence": 7, "policy": policy,
                  "coverage": deepcopy(coverage), "proof_head": dict(head),
                  "lease": deepcopy(lease)}
    quote = {"server_epoch": 1700000001, "bid": 100, "ask": 100.01}
    return service, configuration, checkpoint, runtime, quote, marker


def test_sectionA_valid_same_head_reuse_passes():
    service, configuration, checkpoint, runtime, quote, marker = _operating_setup()
    assert service_clock_operating(service, configuration, checkpoint, runtime,
                                   quote, marker) == 1699989200000


def test_sectionA_changed_lease_id_against_same_head_refused():
    service, configuration, checkpoint, runtime, quote, marker = _operating_setup()
    service["lease"]["id"] = "az03-clock-lease-renewed-ci"
    with pytest.raises(ValueError, match="operating_service_lease"):
        service_clock_operating(service, configuration, checkpoint, runtime,
                                quote, marker)


def test_sectionA_changed_proof_head_fields_against_same_coverage_refused():
    service, configuration, checkpoint, runtime, quote, marker = _operating_setup()
    changed = deepcopy(service)
    changed["proof_head"]["last_digest"] = "f" * 64
    with pytest.raises(ValueError, match="operating_service_head"):
        service_clock_operating(changed, configuration, checkpoint, runtime,
                                quote, marker)
    changed = deepcopy(service)
    changed["proof_head"]["last_sequence"] = 5
    with pytest.raises(ValueError, match="operating_service_head"):
        service_clock_operating(changed, configuration, checkpoint, runtime,
                                quote, marker)


def test_sectionA_changed_coverage_fields_refused_not_appended():
    service, configuration, checkpoint, runtime, quote, marker = _operating_setup()
    changed = deepcopy(service)
    changed["coverage"]["digest"] = "f" * 64
    with pytest.raises(ValueError, match="operating_coverage"):
        service_clock_operating(changed, configuration, checkpoint, runtime,
                                quote, marker)


def test_sectionA_actual_renewal_passes_only_after_checkpoint_update():
    service, configuration, checkpoint, runtime, quote, marker = _operating_setup()
    renewed = deepcopy(service)
    renewed["lease"]["id"] = "az03-clock-lease-renewed-ci"
    # Against the OLD checkpoint the renewed lease alone is refused on
    # lease equality (same coverage, same head, new lease id).
    with pytest.raises(ValueError, match="operating_service_lease"):
        service_clock_operating(renewed, configuration, checkpoint, runtime,
                                quote, marker)
    # A renewal that also grows the head is refused against the old
    # checkpoint on the head check first (head is checked before lease
    # in both the native and Python equality paths).
    renewed["proof_head"] = {"last_sequence": 5, "last_digest": "b" * 64}
    with pytest.raises(ValueError, match="operating_service_head"):
        service_clock_operating(renewed, configuration, checkpoint, runtime,
                                quote, marker)
    # After Timer adoption updates the checkpoint lease AND head
    # together, the same renewed frame passes.
    adopted = deepcopy(checkpoint)
    adopted["lease"] = deepcopy(renewed["lease"])
    adopted["proof_head"] = dict(renewed["proof_head"])
    assert service_clock_operating(renewed, configuration, adopted, runtime,
                                   quote, marker) == 1699989200000


# ---------------- (c) wrapped-head 768 decision, recomputed ----------------

def test_sectionA_wrapped_head_and_48h_total_recomputed_from_encodings():
    sizes = measure_capacity_components()
    assert sizes["raw_head"] == 350
    assert sizes["raw_head_wrapped"] == 817
    assert sizes["quote_step_batch"] == 1906
    assert sizes["coalesce_record_1024"] == 8612
    assert sizes["groups_48h"] == 169
    assert sizes["segments_48h"] == 424
    assert sizes["record_bound_48h"] == 355572
    assert sizes["record_bound_48h"] < 1048576
    assert sizes["quote_step_batch"] <= 4096
    assert sizes["total_48h"] == 974716928
    assert sizes["total_48h_wrapped"] == 983184128
    assert sizes["reserve_remaining_wrapped"] == 90557696
    assert sizes["total_48h_wrapped"] < 1073741824
    assert sizes["reserve_use_estimate"] < sizes["reserve_bytes"]
    # Independent recomputation of the 48 h wrapped total from the
    # measured wrapped head, not from the reported total.
    assert 172800 * (4096 + sizes["raw_head_wrapped"]) + 134217728 == 983184128
    # Wrapper arithmetic from the raw payload itself: fmt text (4+24)
    # + int (4) + hex text (4+2*350) + digest text (4+64) + marker
    # text (4+9) = 817. The raw payload is fixture-measured, so 817 is
    # a lower bound for production bindings, not a universal maximum.
    assert 28 + 4 + (4 + 2 * 350) + 68 + 13 == 817
    head = {"binding": {"server": "round14-fixture", "login": "1",
                        "symbol": "NAS100", "magic": "1"},
            "first_sequence": 1, "last_sequence": 1048576,
            "last_digest": "0" * 64, "last_batch_name": "v2-" + "0" * 64 + ".bin",
            "last_batch_sha256": "0" * 64, "retained_record_count": 1048576,
            "retained_byte_count": 1073741824}
    wrapped, full = encode_proof_head(head)
    assert len(_enc_proof_head(full)) == 350
    assert len(wrapped) == 817
    assert len(_wrap_committed("az03-clock-proof-head-v2",
                               _enc_proof_head(full))) == 817


def test_sectionA_wrapped_head_exceeds_plan_768_decision_still_open():
    # This test RECORDS the spec failure; it does not pass a 768 bound.
    # The plan's 768 figure fails under the stored-head (wrapped)
    # reading: 817 > 768. The decision — raise the stored-head bound
    # (with production-binding margin, not merely to 817) or change the
    # head format — is OPEN with the design owner, and no 1 GiB /
    # record / batch limit was changed to hide it. Feasibility under
    # wrapped heads still holds (983184128 < 1073741824), but that is
    # not a bound pass.
    sizes = measure_capacity_components()
    assert sizes["raw_head"] == 350
    assert sizes["raw_head_wrapped"] == 817
    assert sizes["raw_head_wrapped"] > 768
