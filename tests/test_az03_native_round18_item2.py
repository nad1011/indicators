"""ROUND18 Item 2 (Python mirror): production wiring for the four
source-level findings — candidate ceremony end-to-end production
caller, producer restart restoration as a production restore,
authority/export repair as an operational startup sequence, and the
candidate artifact publication store boundary.

Native cases with the same names live in
mt5/Tests/AZ03/ClockProvisioningCases.mqh (boundary + published
gate), mt5/Tests/AZ03/ClockIntegrationCases.mqh (Panel staged
publication, production startup order, ordinary-commit repair) and
mt5/Tests/AZ03/ServiceRuntimeCases.mqh (real Loop ConfigureProducer
restart, service acquisition absent refusal) and are NOT RUN on this
machine. Python mirrors are not native execution evidence. No Live,
MT5, Telegram, production attach, migration commit, or private-state
handling occurs here. All bindings/values are synthetic fixtures.

Run (from the tree root): PYTHONPATH=src:tests python3 -m pytest -q
tests/test_az03_native_round18_item2.py
"""

import copy
import hashlib
import json

import pytest
from test_az03_native_clock_adoption import _advance_producer
from test_az03_native_clock_producer import (
    BINDING,
    ScriptedChallenge,
    ScriptedHttp,
    ScriptedSource,
    _booted_producer,
    _pair_fixture,
)
from test_az03_native_sectionC import _account, _candidate, _staged

from az03_native import clock_producer as cp
from az03_native.clock_adoption import (
    AdoptionError,
    OperatingJournal,
    acquire_candidate_request,
    confirm_policy,
    empty_state,
    export_authorized_policy_with_descriptor,
    operator_repair_export,
    publish_candidate_request_checked,
    publish_candidate_result_checked,
    published_candidate_gate,
    service_startup_policy,
    stage_candidate,
)
from az03_native.service_contracts import (
    proof_home_capacity,
    resolve_proof_home,
    utf16_units,
)

COMMON58 = "C:\\" + "x" * 55
HOME = "AZ03-Test/" + "0123456789abcdef" * 2 + "/"


def _pad_relative(root, target_resolved_units, common):
    segment = "p"
    while True:
        home = root + segment + "/"
        resolved = resolve_proof_home(home, common)
        if utf16_units(resolved) == target_resolved_units:
            return home, resolved
        assert utf16_units(resolved) < target_resolved_units
        segment += "x"


def _request_dict():
    return {"binding": dict(BINDING), "request_id": "req-round18",
            "action": "clock_lease_policy",
            "challenge": {"binding": dict(BINDING), "owner_generation": 1,
                          "consumer_instance": "ea-1", "nonce": "nonce-1",
                          "issued_uptime_msc": 500000},
            "staged_journal_sequence": 42, "staged_owner_generation": 1,
            "expires_uptime_msc": 560000,
            "staged_state_digest": "c" * 64,
            "historical": {"binding": dict(BINDING), "id": "clock-1",
                           "rows": []},
            "policy": {"binding": dict(BINDING), "id": "policy-1",
                       "config_id": "cfg", "config_version": "1",
                       "build_hash": "a" * 64, "reference_hash": "b" * 64,
                       "historical_digest": "c" * 64, "generation": 1,
                       "offset_seconds": 10800, "max_lease_seconds": 600,
                       "renew_seconds": 300, "max_observation_gap_msc": 3000,
                       "confirmed": False}}


def _candidate_result(request, digest):
    return {"binding": dict(BINDING), "request_id": request["request_id"],
            "request_digest": digest,
            "frame": {"clock_status": "candidate", "sequence": 1,
                      "coverage_rows": []}}


# ---------------- (a) candidate ceremony production path ----------------

def test_round18_publish_acquire_result_end_to_end():
    """The production route in order: publish (capacity + read-back),
    service acquisition (fail-closed), result publication for the
    acquired request only. The published digest is the full SHA256
    of the request payload; the artifact name is that digest."""
    files = {}
    home = "C:\\" + "a" * 168 + "\\"  # resolved 172; +86 = 258
    digest = publish_candidate_request_checked(_request_dict(), files,
                                               home=home)
    assert len(digest) == 64 and digest == hashlib.sha256(
        json.dumps(_request_dict(), sort_keys=True,
                   separators=(",", ":")).encode()).hexdigest()
    assert files[home + "clock-proof/artifacts/" + digest] == \
        files[home + "clock-candidate-request.bin"]
    request, acquired_digest = acquire_candidate_request(
        files, home=home, binding=dict(BINDING))
    assert acquired_digest == digest
    assert request["request_id"] == "req-round18"
    publish_candidate_result_checked(
        files, home=home, acquired=(request, acquired_digest),
        result=_candidate_result(request, digest))
    assert home + "clock-candidate-result.bin" in files


def test_round18_service_acquisition_absent_refused():
    """Production service acquisition never passes on an absent
    request: the test-only absent-returns-true behaviour must not
    leak into this path."""
    with pytest.raises(AdoptionError, match="operating_candidate_absent"):
        acquire_candidate_request({}, home=HOME, binding=dict(BINDING))


def test_round18_published_gate_absent_and_substituted_refused():
    """Confirm-time published gate: a published candidate whose file
    was deleted refuses absent (no legacy fallback), and a file
    whose digest differs from the published digest refuses as a
    substituted file. With no published digest and no file, the
    legacy path returns None."""
    files = {}
    home = "C:\\" + "a" * 168 + "\\"
    digest = publish_candidate_request_checked(_request_dict(), files,
                                               home=home)
    assert published_candidate_gate(files, home=home,
                                    published_digest=digest)[1] == digest
    with pytest.raises(AdoptionError, match="operating_candidate_digest"):
        published_candidate_gate(files, home=home,
                                 published_digest="0" * 64)
    del files[home + "clock-candidate-request.bin"]
    with pytest.raises(AdoptionError, match="operating_candidate_absent"):
        published_candidate_gate(files, home=home,
                                 published_digest=digest)
    assert published_candidate_gate({}, home=home,
                                    published_digest=None) is None


def test_round18_result_requires_acquisition_and_candidate_shape():
    """Result publication without an acquired request refuses; a
    ready frame (not a candidate frame) refuses even when acquired,
    so no result is ever minted from ordinary ready production."""
    files = {}
    home = "C:\\" + "a" * 168 + "\\"
    digest = publish_candidate_request_checked(_request_dict(), files,
                                               home=home)
    request, acquired_digest = acquire_candidate_request(
        files, home=home, binding=dict(BINDING))
    with pytest.raises(AdoptionError, match="operating_candidate_absent"):
        publish_candidate_result_checked(
            files, home=home, acquired=None,
            result=_candidate_result(request, digest))
    ready = _candidate_result(request, digest)
    ready["frame"] = {"clock_status": "ready", "sequence": 2,
                      "coverage_rows": [{"server_from": 1}]}
    with pytest.raises(AdoptionError):
        publish_candidate_result_checked(
            files, home=home, acquired=(request, acquired_digest),
            result=ready)
    wrong = _candidate_result(request, digest)
    wrong["request_digest"] = "0" * 64
    with pytest.raises(AdoptionError,
                       match="operating_candidate_request"):
        publish_candidate_result_checked(
            files, home=home, acquired=(request, acquired_digest),
            result=wrong)
    assert home + "clock-candidate-result.bin" not in files


def test_round18_acquisition_torn_artifact_refused():
    """A torn or substituted retained artifact refuses at
    acquisition, even when the wrapped request file itself decodes:
    the read-back is part of acquisition, not an optional check."""
    files = {}
    home = "C:\\" + "a" * 168 + "\\"
    digest = publish_candidate_request_checked(_request_dict(), files,
                                               home=home)
    files[home + "clock-proof/artifacts/" + digest] = b"tampered"
    with pytest.raises(AdoptionError, match="operating_publish_readback"):
        acquire_candidate_request(files, home=home, binding=dict(BINDING))


# ---------------- (b) production startup restore ----------------

def _configure_producer_startup(producer, writer, store):
    """Mirror of CAZServiceLoop.ConfigureProducer's order: the
    writer's bounded begin_step loop installs the retained head,
    the caller constructs the fresh producer (Configure
    equivalent: fresh challenge, no lease, empty view), and
    startup_restore_producer restores the view from the cursor's
    READY coverage before any pair is established."""
    status = writer.begin_step(producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = writer.begin_step(producer.lineages())
    assert status == cp.ReplayStatus.READY
    quotes, replies = _pair_fixture(date_shift=310)
    fresh = cp.ClockProducer(
        binding=BINDING, policy=producer.policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([{"service_instance": "svc-2",
                                      "consumer_instance": "ea-2",
                                      "nonce": "nonce-2"}]),
        writer=writer, source=ScriptedSource(quotes),
        http=ScriptedHttp(replies))
    verified = cp.startup_restore_producer(fresh, writer, store,
                                           producer.lineages())
    return fresh, verified


def test_round18_production_startup_restore():
    """The production startup path (not the helper in isolation):
    retained rows preserved, no lease revived, gap set, and a
    second restore onto the now-populated view refuses."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    old_rows = producer.coverage_rows()
    assert old_rows, "fixture must carry retained rows"
    writer2 = cp.ProofWriter(store, binding=BINDING)
    fresh, verified = _configure_producer_startup(producer, writer2,
                                                  store)
    assert verified["rows"] == old_rows
    assert fresh.coverage_rows() == old_rows
    assert fresh.lease is None
    assert fresh.gap is True
    with pytest.raises(cp.ClockError):
        fresh.restore_from_coverage(verified, writer.head)


def test_round18_production_startup_fresh_home_skips_restore():
    """A fresh home (no retained head) skips the restore and
    returns None: startup does not invent coverage. The producer
    argument is untouched on this path (the function returns before
    any restore call), so None stands in for the not-yet-needed
    fresh producer."""
    producer, _, _ = _booted_producer()
    from az03_native.service_contracts import MemoryProofStore
    empty_store = MemoryProofStore()
    empty_writer = cp.ProofWriter(empty_store, binding=BINDING)
    assert empty_writer.begin_step(producer.lineages()) == \
        cp.ReplayStatus.READY
    assert cp.startup_restore_producer(
        None, empty_writer, empty_store,
        producer.lineages()) is None


def test_round18_production_startup_wrong_policy_refuses():
    """A retained head under a different policy cannot restore:
    the cursor refuses the unknown lineage instead of restoring
    retained rows under the wrong policy."""
    producer, writer, store = _booted_producer()
    _advance_producer(producer, 3)
    writer2 = cp.ProofWriter(store, binding=BINDING)
    status = writer2.begin_step(producer.lineages())
    while status == cp.ReplayStatus.PENDING:
        status = writer2.begin_step(producer.lineages())
    assert status == cp.ReplayStatus.READY
    quotes, replies = _pair_fixture(date_shift=310)
    other_policy = dict(producer.policy, generation=99)
    fresh = cp.ClockProducer(
        binding=BINDING, policy=other_policy,
        historical_rows=producer.historical_rows,
        challenge=ScriptedChallenge([{"service_instance": "svc-2",
                                      "consumer_instance": "ea-2",
                                      "nonce": "nonce-2"}]),
        writer=writer2, source=ScriptedSource(quotes),
        http=ScriptedHttp(replies))
    with pytest.raises(cp.ClockError):
        cp.startup_restore_producer(fresh, writer2, store,
                                    fresh.lineages())


# ---------------- (c) startup/restart authority + repair ----------------

def _confirmed_journal():
    staged = _staged()
    journal = OperatingJournal()
    state = empty_state()
    confirm_policy(staged, _candidate(staged), confirm_uptime=501000,
                   account=_account(),
                   current_challenge={"consumer_instance": "ea-1",
                                      "nonce": "nonce-1"},
                   consumed_digest="d" * 64, journal=journal, state=state)
    return journal


def test_round18_startup_repairs_ordinary_commit_stale_export():
    """An ordinary later commit makes the old descriptor stale;
    the startup sequence repairs it from the tip (no new Confirm)
    and the repaired export verifies. Repair commits nothing: the
    journal commit count advances only by the ordinary commit."""
    journal = _confirmed_journal()
    policy, authority = export_authorized_policy_with_descriptor(journal)
    assert service_startup_policy(journal, policy, authority) == \
        (policy, False, "verified")
    journal.commit(copy.deepcopy(journal.committed_state))
    assert journal.commit_count == 2
    repaired_policy, repaired, mode = service_startup_policy(
        journal, policy, authority)
    assert repaired is True and mode == "repaired"
    assert repaired_policy == policy
    assert journal.commit_count == 2
    # The repaired export now verifies on a clean startup pass.
    _, authority2 = export_authorized_policy_with_descriptor(journal)
    assert service_startup_policy(journal, repaired_policy,
                                  authority2)[2] == "verified"


def test_round18_startup_repairs_to_current_policy_not_superseded():
    """A superseded (revoked) export is repaired to the CURRENT
    policy, never restored to the old one."""
    journal = _confirmed_journal()
    old_policy, old_authority = export_authorized_policy_with_descriptor(
        journal)
    # Second Confirm with a different policy id supersedes the first.
    from test_az03_native_sectionC import _policy_map
    hist2, policy2 = _policy_map()
    policy2 = dict(policy2, id="policy-2")
    staged2 = stage_candidate(hist2, policy2,
                              {"consumer_instance": "ea-1",
                               "nonce": "nonce-1"}, 600000, "req-2")
    candidate2 = {"request_id": "req-2",
                  "challenge": dict(staged2["challenge"]),
                  "map": copy.deepcopy(staged2["map"]),
                  "policy": copy.deepcopy(staged2["policy"]),
                  "produced_uptime_msc": 601000, "pair_uptime_msc": 600000,
                  "lease": {"observed_utc": 1699989200,
                            "pair_uptime_msc": 600000,
                            "offset_seconds": 10800}}
    confirm_policy(staged2, candidate2, confirm_uptime=601000,
                   account=_account(),
                   current_challenge={"consumer_instance": "ea-1",
                                      "nonce": "nonce-1"},
                   consumed_digest="d" * 64, journal=journal,
                   state=copy.deepcopy(journal.committed_state))
    repaired_policy, repaired, mode = service_startup_policy(
        journal, old_policy, old_authority)
    assert repaired is True and mode == "repaired"
    assert repaired_policy["id"] == "policy-2"
    assert repaired_policy != old_policy


def test_round18_operator_repair_step_is_not_a_confirm():
    """The documented operator repair step re-exports from the tip
    without staging or committing anything new."""
    journal = _confirmed_journal()
    policy, authority = operator_repair_export(journal)
    assert policy["confirmed"] is True
    assert authority["authorization_sequence"] == journal.commit_count
    assert journal.commit_count == 1


def test_round18_journal_absent_retained_open_explicit_only():
    """Journal-absent limitation: RETAINED-OPEN with an explicit
    opt-in only. By default a journal-absent startup refuses;
    only allow_descriptor_only=True returns the descriptor-verified
    policy, flagged as descriptor_only_retained_open so it can
    never be mistaken for journal-tip proof."""
    journal = OperatingJournal()
    policy = {"confirmed": True, "binding": dict(BINDING), "id": "p"}
    authority = {"binding": dict(BINDING),
                 "policy_digest": hashlib.sha256(
                     json.dumps(policy, sort_keys=True,
                                separators=(",", ":")).encode()
                     ).hexdigest()}
    with pytest.raises(AdoptionError,
                       match="operating_policy_authority_absent"):
        service_startup_policy(journal, policy, authority)
    returned, repaired, mode = service_startup_policy(
        journal, policy, authority, allow_descriptor_only=True)
    assert returned == policy and repaired is False
    assert mode == "descriptor_only_retained_open"


# ---------------- (d) candidate publication store boundary ----------------

def test_round18_candidate_publish_258_accepts_259_refuses():
    """At/over-boundary regression for the candidate route: a
    258-unit artifact destination accepts with the full digest
    name; a 259-unit destination refuses BEFORE any publication
    (files dict unchanged) and never truncates the SHA256 name."""
    files = {}
    accept = "C:\\" + "a" * 168 + "\\"  # 172 units; +86 = 258
    refuse = "C:\\" + "a" * 169 + "\\"  # 173 units; +86 = 259
    assert utf16_units(accept) == 172 and utf16_units(refuse) == 173
    assert proof_home_capacity(accept) is True
    assert proof_home_capacity(refuse) is False
    digest = publish_candidate_request_checked(_request_dict(), files,
                                               home=accept)
    assert len(digest) == 64
    assert accept + "clock-proof/artifacts/" + digest in files
    before = dict(files)
    with pytest.raises(AdoptionError, match="operating_path_capacity"):
        publish_candidate_request_checked(_request_dict(), files,
                                          home=refuse)
    assert files == before


def test_round18_candidate_publish_relative_258_259():
    """Same boundary through a relative home resolved against a
    58-unit Common path, mirroring the native resolved-home check."""
    files = {}
    home_ok, resolved_ok = _pad_relative(
        "AZ03-Test/" + "0123456789abcdef" * 2 + "/", 172, COMMON58)
    home_bad, resolved_bad = _pad_relative(
        "AZ03-Test/" + "0123456789abcdef" * 2 + "/", 173, COMMON58)
    assert utf16_units(resolved_ok) + 86 == 258
    assert utf16_units(resolved_bad) + 86 == 259
    digest = publish_candidate_request_checked(
        _request_dict(), files, home=home_ok,
        common_data_path=COMMON58)
    assert len(digest) == 64
    with pytest.raises(AdoptionError, match="operating_path_capacity"):
        publish_candidate_request_checked(
            _request_dict(), files, home=home_bad,
            common_data_path=COMMON58)
