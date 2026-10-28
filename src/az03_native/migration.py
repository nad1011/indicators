"""Task 14: migration artifact build/verify/apply-observe (offline).

Schema ``az03.migration.v1``. ``build_migration`` defaults to
dry-run (no file written). ``verify_migration`` is read-only.
``apply_observe`` fences Python (config owner -> ``handoff_pending``)
and writes a staged handoff record; it NEVER enables Live, never
deletes a halt/ledger file, and never closes an order.
``committed_native`` is not performed by any function here; it
requires an explicit user action in MT5 after the EA imports the
handoff in Observe mode.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = "az03.migration.v1"
BROKER_SCHEMA = "az03.migration.broker.v1"
MAX_DAILY_EVIDENCE_HOURS = 24


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False).encode()


def _hash(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _read_json(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ValueError(f"unreadable migration input {path}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"migration input {path} is not an object")
    return data


def build_migration(home, reference, output, *, dry_run=True, broker=None):
    """Build a migration artifact from a legacy home directory.

    ``reference`` is a path (or identifier string) for the frozen
    reference the artifact must match; it is recorded verbatim,
    never reinterpreted. ``broker`` is an optional read-only broker
    envelope (see ``verify_migration``); when absent, the artifact
    records broker evidence as not provided and cannot be applied.
    """
    home = Path(home)
    config = _read_json(home / "config.json")
    state_path = home / "state.json"
    state = _read_json(state_path) if state_path.exists() else {}
    binding = {
        "server": config.get("server"),
        "login": config.get("login"),
        "symbol": config.get("symbol", "NAS100"),
        "magic": config.get("magic"),
    }
    if not all(binding.values()):
        raise ValueError("legacy config binding incomplete; migration refused")
    artifact = {
        "schema": SCHEMA,
        "state": "prepared",
        "binding": binding,
        "reference": str(reference),
        "legacy_state": {
            "halt": state.get("halt"),
            "intent": state.get("intent"),
            "amendment": state.get("amendment"),
            "consumed_count": len(state.get("consumed", []) or []),
            "binding": state.get("binding"),
        },
        "broker_evidence": broker if broker is not None else "not_provided",
        "created_at": datetime.now(UTC).isoformat(),
    }
    artifact["hash"] = _hash({k: v for k, v in artifact.items() if k != "hash"})
    if not dry_run:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    return artifact


def verify_migration(artifact, broker):
    """Read-only verification. Returns (ok, errors list)."""
    errors = []
    if not isinstance(artifact, dict) or artifact.get("schema") != SCHEMA:
        return False, ["artifact schema mismatch"]
    stored = artifact.get("hash")
    body = {k: v for k, v in artifact.items() if k != "hash"}
    if stored != _hash(body):
        errors.append("artifact hash changed; migration refused")
    if artifact.get("state") not in ("prepared", "fenced", "staged"):
        errors.append(f"artifact state {artifact.get('state')} cannot be applied")
    legacy = artifact.get("legacy_state") or {}
    if legacy.get("halt") or legacy.get("intent") or legacy.get("amendment"):
        errors.append("halted or unknown execution; migration refused")
    if not isinstance(broker, dict) or broker.get("schema") != BROKER_SCHEMA:
        errors.append("broker envelope schema mismatch")
        return False, errors
    if broker.get("binding") != artifact.get("binding"):
        # Envelope may carry binding inline instead of nested.
        inline = {
            "server": broker.get("server"),
            "login": broker.get("login"),
            "symbol": broker.get("symbol"),
            "magic": broker.get("magic"),
        }
        if inline != artifact.get("binding"):
            errors.append("wrong account; migration refused")
    if broker.get("positions") or broker.get("orders") or broker.get("amendments"):
        errors.append("open positions, pending orders or amendments; migration refused")
    if broker.get("halt"):
        errors.append("broker halted; migration refused")
    age = broker.get("daily_evidence_age_hours")
    if age is None or not isinstance(age, (int, float)) or age > MAX_DAILY_EVIDENCE_HOURS:
        errors.append("expired or missing daily evidence; migration refused")
    return (not errors), errors


def apply_observe(home, artifact, broker):
    """Fence Python and stage the handoff. Never enables Live."""
    ok, errors = verify_migration(artifact, broker)
    if not ok:
        raise ValueError("; ".join(errors))
    home = Path(home)
    config_path = home / "config.json"
    config = _read_json(config_path)
    if config.get("execution_owner") not in (None, "python", "handoff_pending"):
        raise ValueError("execution already owned by native; apply-observe refused")
    config["execution_owner"] = "handoff_pending"
    config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")
    handoff = {
        "schema": SCHEMA,
        "state": "staged",
        "artifact_hash": artifact["hash"],
        "binding": artifact["binding"],
        "created_at": datetime.now(UTC).isoformat(),
    }
    (home / "migration-handoff.json").write_text(
        json.dumps(handoff, indent=2), encoding="utf-8"
    )
    return handoff
