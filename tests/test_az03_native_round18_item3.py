"""ROUND18 Item 3 (Python mirror): carried items from ROUND16 Section C
and ROUND18 Item 2 — candidate coverage equality (a), recovery-branch
candidate proof (b), wrapped-head margin arithmetic (c, decision OPEN),
services short-root fixture arithmetic (d), and the attempted-publish
latch gate (g). Items (e) and (f) are documentation/report corrections
with no Python mirror change; (c) records arithmetic only and changes
no bound.

Native cases with the same names live in
mt5/Tests/AZ03/ClockIntegrationCases.mqh and
mt5/Tests/AZ03/ServiceRuntimeCases.mqh and are NOT RUN on this
machine. Python mirrors are not native execution evidence. No Live,
MT5, Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_round18_item3.py
"""

import copy

import pytest
from test_az03_native_clock_adoption import _advance_producer
from test_az03_native_clock_producer import (
    _booted_producer,
)
from test_az03_native_sectionC import (
    _account,
    _candidate,
    _staged,
)

from az03_native.clock_adoption import (
    AdoptionError,
    OperatingJournal,
    confirm_policy,
    empty_state,
    published_candidate_gate,
    validate_candidate_proof,
)
from az03_native.clock_producer import measure_capacity_components
from az03_native.service_contracts import (
    encode_proof_head,
    proof_home_capacity,
    resolve_proof_home,
    utf16_units,
)

COMMON58 = "C:\\" + "x" * 55
NONCE = "0123456789abcdef" * 2
HASH64 = "a" * 64


# ---------------- (a) replayed/claimed coverage equality ----------------

def test_item3_candidate_claimed_empty_replayed_empty_passes():
    """Pair-only stream, explicit empty coverage claim: the new
    equality check passes when replayed == claimed, so it is a
    comparison, not a blanket refusal."""
    producer, writer, store = _booted_producer()
    claimed = producer._coverage_dict()
    assert claimed["rows"] == [] and claimed["row_proof_records"] == []
    candidate = {"candidate_lineage_id": producer.lineage_id,
                 "coverage": copy.deepcopy(claimed)}
    validate_candidate_proof(candidate, store=store,
                             lineages=producer.lineages(),
                             proof_head=dict(writer.head))


def test_item3_candidate_claimed_nonempty_replayed_empty_refused():
    """Reverse-direction isolation of the equality code: the kind
    gate passes (pair-only stream, quote/HTTP/lease records only),
    but the claimed coverage names a row the replay never
    produced, so the comparison itself refuses with
    operating_candidate_coverage."""
    producer, writer, store = _booted_producer()
    claimed = producer._coverage_dict()
    claimed["rows"] = [{"server_from": 1, "server_until": 2,
                        "utc_from": 1, "utc_until": 2,
                        "offset_seconds": 10800,
                        "provenance": "operating",
                        "version": "observed-second-v1"}]
    claimed["row_proof_records"] = [1]
    claimed["proof_chain_digests"] = ["0" * 64]
    claimed["sequence"] = 1
    candidate = {"candidate_lineage_id": producer.lineage_id,
                 "coverage": claimed}
    with pytest.raises(AdoptionError, match="operating_candidate_coverage"):
        validate_candidate_proof(candidate, store=store,
                                 lineages=producer.lineages(),
                                 proof_head=dict(writer.head))


def test_item3_candidate_claimed_empty_with_proof_refs_refused():
    """Empty claimed coverage carrying a proof reference refuses:
    rows are empty but row_proof_records is not, so the claim is
    internally inconsistent with the replayed empty coverage."""
    producer, writer, store = _booted_producer()
    claimed = producer._coverage_dict()
    claimed["row_proof_records"] = [1]
    claimed["proof_chain_digests"] = ["0" * 64]
    candidate = {"candidate_lineage_id": producer.lineage_id,
                 "coverage": claimed}
    with pytest.raises(AdoptionError, match="operating_candidate_coverage"):
        validate_candidate_proof(candidate, store=store,
                                 lineages=producer.lineages(),
                                 proof_head=dict(writer.head))


def test_item3_candidate_stepped_stream_refused():
    """Stepped stream with no coverage claim: the replayed
    coverage is non-empty while a candidate frame claims zero
    rows. In the Python mirror the kind gate fires first for
    steps under the candidate lineage (documented, not hidden);
    the native stepped test isolates the equality code itself,
    because native D2-lineage steps fold as active instead."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    candidate = {"candidate_lineage_id": producer.lineage_id}
    with pytest.raises(AdoptionError, match="operating_candidate_coverage"):
        validate_candidate_proof(candidate, store=store,
                                 lineages=producer.lineages(),
                                 proof_head=dict(writer.head))


# ---------------- (b) recovery-shaped candidate proof ----------------

def test_item3_recovery_candidate_proof_preserves_operating_coverage():
    """Mirror-level recovery shape: an operating producer with
    stepped coverage (the retained operating view) plus a
    SEPARATE pair-only candidate stream whose proof replays to
    READY. Confirm with the candidate store passes, and the
    resulting checkpoint coverage is the preserved operating
    coverage — the candidate's empty coverage never replaces it
    and no hand-built summary is accepted as proof. This is a
    mirror test, not a native recovery Confirm; the native
    recovery test drives the real store/transition/pair chain."""
    operating, _, _ = _booted_producer()
    _advance_producer(operating, 3)
    operating_coverage = operating._coverage_dict()
    assert len(operating_coverage["rows"]) >= 1
    candidate_producer, candidate_writer, candidate_store = _booted_producer()
    staged = _staged()
    candidate = dict(_candidate(staged),
                     candidate_lineage_id=candidate_producer.lineage_id)
    state = empty_state()
    state["checkpoint"]["coverage"] = copy.deepcopy(operating_coverage)
    new_state = confirm_policy(
        staged, candidate, confirm_uptime=501000, account=_account(),
        current_challenge={"consumer_instance": "ea-1", "nonce": "nonce-1"},
        consumed_digest="d" * 64, journal=OperatingJournal(), state=state,
        store=candidate_store, lineages=candidate_producer.lineages(),
        proof_head=dict(candidate_writer.head))
    assert new_state["checkpoint"]["coverage"] == operating_coverage


# ---------------- (c) wrapped-head margin arithmetic (OPEN) ----------------

def _head(binding):
    return {"binding": binding, "first_sequence": 1,
            "last_sequence": 1048576, "last_digest": "0" * 64,
            "last_batch_name": "v2-" + "0" * 64 + ".bin",
            "last_batch_sha256": "0" * 64,
            "retained_record_count": 1048576,
            "retained_byte_count": 1073741824}


def test_item3_wrapped_head_margin_arithmetic():
    """Margin analysis for the OPEN 768 decision (no bound is
    changed by this test): the fixture wrapped head is 817, the
    wrapped size is 739 + 2 * binding_bytes, so a 1024 allowance
    admits at most 126 total binding characters (fixture: 23),
    and the re-derived 48 h total under that allowance still
    fits 1 GiB with the reserve-use estimate inside the
    remainder. Production binding is unbounded in code
    (AZBindingValid checks only non-empty server/symbol and
    decimal login/magic), so choosing the cap is a design-owner
    decision, not arithmetic this test can make."""
    sizes = measure_capacity_components()
    assert sizes["raw_head"] == 350
    assert sizes["raw_head_wrapped"] == 817
    fixture_binding = {"server": "round14-fixture", "login": "1",
                       "symbol": "NAS100", "magic": "1"}
    binding_bytes = sum(4 + len(v.encode()) for v in fixture_binding.values())
    wrapped, _ = encode_proof_head(_head(fixture_binding))
    assert len(wrapped) == 739 + 2 * binding_bytes == 817
    # Boundary at the proposed (not adopted) 1024 allowance:
    # 126 total binding characters fit, 127 do not.
    chars_126 = dict(fixture_binding, server="s" * 118)  # 118+1+6+1
    chars_127 = dict(fixture_binding, server="s" * 119)
    wrapped_126, _ = encode_proof_head(_head(chars_126))
    wrapped_127, _ = encode_proof_head(_head(chars_127))
    assert len(wrapped_126) <= 1024 < len(wrapped_127)
    total_1024 = 172800 * (4096 + 1024) + 134217728
    assert total_1024 == 1018953728
    assert total_1024 < 1073741824
    remaining_1024 = 1073741824 - total_1024
    assert remaining_1024 == 54788096
    assert sizes["reserve_use_estimate"] < remaining_1024
    # The wrapped-reading total under the old 768 allowance also
    # fits; the failure is that 768 is not a bound for wrapped
    # heads (817 > 768), not a 1 GiB overflow.
    assert sizes["total_48h_wrapped"] == 983184128
    assert sizes["reserve_remaining_wrapped"] == 90557696


# ---------------- (d) services short-root fixture arithmetic ----------------

def test_item3_services_short_root_fits_long_root_refuses_reporting_machine():
    """Option (a) arithmetic on the reporting machine (Common 58):
    the short-root services home (105 relative) resolves to a
    256-unit artifact destination and passes the 258 preflight,
    while the long-root home (108 relative) resolves to 259 and
    refuses. The bound is unchanged; only the fixture root
    shortens, after the segment-parse fix in Loop/Credentials."""
    short_home = "AZ03-T/" + NONCE + "/" + HASH64 + "/"
    long_home = "AZ03-Test/" + NONCE + "/" + HASH64 + "/"
    assert utf16_units(short_home) == 105
    assert utf16_units(long_home) == 108
    resolved_short = resolve_proof_home(short_home, COMMON58)
    resolved_long = resolve_proof_home(long_home, COMMON58)
    assert utf16_units(resolved_short) + 86 == 256
    assert utf16_units(resolved_long) + 86 == 259
    assert proof_home_capacity(short_home, COMMON58) is True
    assert proof_home_capacity(long_home, COMMON58) is False
    # Segment-parse rule (mirror of native AZStorageRootFromHome):
    # the root is everything before the final 65 characters.
    assert short_home[:-65] == "AZ03-T/" + NONCE + "/"
    assert long_home[:-65] == "AZ03-Test/" + NONCE + "/"
    assert short_home[:-65] != long_home[:-65]


# ---------------- (g) attempted-publish latch gate ----------------

def test_item3_latch_absent_after_failed_publish_refused():
    """Failed publication + no file: the latch refuses instead of
    falling back to the legacy path."""
    with pytest.raises(AdoptionError,
                       match="operating_candidate_publish_failed"):
        published_candidate_gate({}, home="h/", published_digest=None,
                                 publish_attempted=True)


def test_item3_latch_never_attempted_keeps_legacy_path():
    """Never attempted (or abandoned): the legacy absent path is
    unchanged and returns None."""
    assert published_candidate_gate({}, home="h/", published_digest=None,
                                    publish_attempted=False) is None


def test_item3_latch_present_file_still_validated_in_full():
    """A present file is returned for full validation even when
    the latch is set: the latch blocks only the absent-file
    downgrade, never valid evidence."""
    import hashlib
    import json
    payload = json.dumps({"request_id": "req-1"}).encode()
    files = {"h/clock-candidate-request.bin": payload}
    request, digest = published_candidate_gate(
        files, home="h/", published_digest=None, publish_attempted=True)
    assert request["request_id"] == "req-1"
    assert digest == hashlib.sha256(payload).hexdigest()
