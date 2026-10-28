"""Task 15: native release certificate (read-only, never mutating).

``certify(manifest, results, observation)`` returns
``passed`` / ``pending`` / ``failed`` plus blockers, artifact
bindings and ``live_activation_allowed``. It cannot mutate any
account, configuration or EA mode, and it never activates Live:
a ``passed`` certificate only *permits* the user to activate Live
explicitly in MT5. Missing native report, wrong binary hash,
unresolved parity mismatch, stale calendar/time proof, no
observed rollover, no accepted setup, synthetic-only rollover,
or a restart gap all yield ``live_activation_allowed=False``.
"""

import copy

REQUIRED_OBSERVATION_DAYS = 2


def certify(manifest, results, observation):
    """Pure function: inputs are deep-copied, never written."""
    manifest = copy.deepcopy(manifest or {})
    results = copy.deepcopy(results or {})
    observation = copy.deepcopy(observation or {})
    blockers = []
    bindings = {
        "build_hash": manifest.get("build_hash"),
        "reference_hash": manifest.get("reference_hash"),
        "binary_hash": manifest.get("binary_hash"),
        "files": manifest.get("files", {}),
    }
    if not results.get("native_report"):
        blockers.append("missing native report")
    if results.get("binary_hash") != manifest.get("binary_hash"):
        blockers.append("binary hash mismatch")
    if results.get("parity_mismatches"):
        blockers.append("unresolved parity mismatch")
    if results.get("calendar_time_proof_stale"):
        blockers.append("stale calendar/time proof")
    if observation.get("synthetic_rollover_only"):
        blockers.append("synthetic rollover alone does not count")
    if observation.get("restart_gaps"):
        blockers.append("restart gap cannot count as continuous coverage")
    pending = []
    days = observation.get("complete_server_trading_days", 0)
    if days < REQUIRED_OBSERVATION_DAYS:
        pending.append(f"only {days} complete server trading day(s); need 2")
    if not observation.get("rollover_observed"):
        pending.append("no observed rollover")
    if not observation.get("accepted_setup_observed"):
        pending.append("no accepted setup observed")
    if blockers:
        status = "failed"
    elif pending:
        status = "pending"
    else:
        status = "passed"
    return {
        "status": status,
        "blockers": blockers,
        "pending_reasons": pending,
        "artifact_bindings": bindings,
        "live_activation_allowed": status == "passed",
        "observation": observation,
    }
