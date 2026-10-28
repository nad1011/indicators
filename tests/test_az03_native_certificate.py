"""Task 15 certificate tests: pass/pending/fail and no mutation."""

import copy

from az03_native.certificate import certify

MANIFEST = {"build_hash": "b", "reference_hash": "r", "binary_hash": "bin", "files": {"a": "h"}}
RESULTS = {
    "native_report": True,
    "binary_hash": "bin",
    "parity_mismatches": [],
    "calendar_time_proof_stale": False,
}
OBSERVATION = {
    "complete_server_trading_days": 2,
    "rollover_observed": True,
    "accepted_setup_observed": True,
    "synthetic_rollover_only": False,
    "restart_gaps": [],
}


def test_passed_permits_but_does_not_activate():
    certificate = certify(MANIFEST, RESULTS, OBSERVATION)
    assert certificate["status"] == "passed"
    assert certificate["live_activation_allowed"] is True
    assert certificate["artifact_bindings"]["binary_hash"] == "bin"


def test_incomplete_observation_is_pending_not_passed():
    for change in (
        {"complete_server_trading_days": 1},
        {"rollover_observed": False},
        {"accepted_setup_observed": False},
    ):
        observation = {**OBSERVATION, **change}
        certificate = certify(MANIFEST, RESULTS, observation)
        assert certificate["status"] == "pending"
        assert certificate["live_activation_allowed"] is False


def test_blockers_fail():
    cases = [
        ({"native_report": False}, OBSERVATION),
        ({"binary_hash": "other"}, OBSERVATION),
        ({"parity_mismatches": ["x"]}, OBSERVATION),
        ({"calendar_time_proof_stale": True}, OBSERVATION),
        (RESULTS, {**OBSERVATION, "synthetic_rollover_only": True}),
        (RESULTS, {**OBSERVATION, "restart_gaps": ["2026-10-28"]}),
    ]
    for results_change, observation in cases:
        results = {**RESULTS, **results_change}
        certificate = certify(MANIFEST, results, observation)
        assert certificate["status"] == "failed"
        assert certificate["live_activation_allowed"] is False
        assert certificate["blockers"]


def test_certify_does_not_mutate_inputs():
    manifest = copy.deepcopy(MANIFEST)
    results = copy.deepcopy(RESULTS)
    observation = copy.deepcopy(OBSERVATION)
    certify(manifest, results, observation)
    assert (manifest, results, observation) == (MANIFEST, RESULTS, OBSERVATION)
