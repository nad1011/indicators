"""M1: strict read-only telemetry adapter for native AZ03 snapshots.

Reads only the bound telemetry namespace: ``snapshot.json`` plus its
``snapshot.commit.json`` marker, and ``*.jsonl`` event files. Never
writes to the namespace, never queries a terminal, never reads a
credential file, and never imports MetaTrader5, the legacy dashboard,
or any trading subprocess helper. IDs above 2**53 must remain strings;
a numeric ticket above that bound is rejected as precision-unsafe.
"""

import json
import math
from datetime import UTC, datetime
from pathlib import Path

from az03_native.contracts import read_committed_snapshot

MAX_EVENT_FILE_BYTES = 1024 * 1024
MAX_DEALS = 500
STALE_SECONDS = 10
_SAFE_ID_LIMIT = 9007199254740991


def _finite(value, path, errors):
    if isinstance(value, float) and not math.isfinite(value):
        errors.append(f"{path}: nonfinite data")
        return False
    if isinstance(value, dict):
        return all(_finite(v, f"{path}.{k}", errors) for k, v in value.items())
    if isinstance(value, list):
        return all(_finite(v, f"{path}[{i}]", errors) for i, v in enumerate(value))
    return True


def _check_ids(value, path, errors):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"ticket", "order_id", "position_id", "deal_id"}:
                if isinstance(item, int) and item > _SAFE_ID_LIMIT:
                    errors.append(f"{path}.{key}: numeric id above 2^53")
            _check_ids(item, f"{path}.{key}", errors)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _check_ids(item, f"{path}[{i}]", errors)


def _load_json_bytes(raw: bytes, errors):
    def _bad_constant(value):
        raise ValueError(f"nonfinite constant {value}")

    try:
        return json.loads(raw.decode("utf-8"), parse_constant=_bad_constant)
    except (ValueError, UnicodeError) as error:
        errors.append(f"malformed JSON: {error}")
        return None


def read_snapshot(root: Path, binding: dict, now: datetime, previous: dict | None = None) -> dict:
    """Read one committed snapshot. ``previous`` is the last accepted
    snapshot dict returned by this function (for stale/generation
    tracking); callers must not fabricate it."""
    errors: list[str] = []
    root = Path(root)
    result = {
        "valid": False,
        "stale": True,
        "last_success": None,
        "age_seconds": None,
        "errors": errors,
        "data": None,
        "generation_changed": False,
        "provenance": {"root": str(root), "files": ["snapshot.json", "snapshot.commit.json"]},
    }
    if not root.is_dir():
        errors.append("nonexistent root")
        return result
    body_path = root / "snapshot.json"
    marker_path = root / "snapshot.commit.json"
    if not body_path.is_file() or not marker_path.is_file():
        errors.append("incomplete checksum/marker: snapshot or commit file missing")
        return result
    try:
        raw = body_path.read_bytes()
        marker = _load_json_bytes(marker_path.read_bytes(), errors)
    except OSError as error:
        errors.append(f"unreadable snapshot: {error}")
        return result
    if marker is None:
        return result
    try:
        snapshot = read_committed_snapshot(raw, marker, previous=previous)
    except ValueError as error:
        errors.append(str(error))
        return result
    _finite(snapshot, "snapshot", errors)
    _check_ids(snapshot, "snapshot", errors)
    if errors:
        return result
    snap_binding = snapshot.get("binding") or {}
    for key in ("server", "login", "symbol", "magic"):
        if snap_binding.get(key) != binding.get(key):
            errors.append("wrong binding")
            return result
    if snapshot.get("schema") != 1:
        errors.append("unsupported schema version")
        return result
    result["valid"] = True
    result["data"] = snapshot
    result["last_success"] = now.astimezone(UTC).isoformat()
    if previous is None:
        result["stale"] = False
        result["age_seconds"] = 0
    else:
        prev_receipt = previous.get("_receipt_time")
        if prev_receipt is not None:
            age = (now - prev_receipt).total_seconds()
            result["age_seconds"] = age
            result["stale"] = age > STALE_SECONDS
        else:
            result["stale"] = False
            result["age_seconds"] = 0
        if snapshot.get("owner_generation") != previous.get("owner_generation"):
            result["generation_changed"] = True
            result["stale"] = True
            errors.append("owner generation changed; snapshot is not presented as healthy")
    snapshot["_receipt_time"] = now
    return result


def read_events(root: Path, limit: int = 150) -> dict:
    """Read the last ``limit`` events from *.jsonl files in ``root``.

    Each file is capped at 1 MiB; larger files are skipped with an
    error entry, never partially trusted. No credential-named file is
    ever opened: only *.jsonl files are considered, and a file whose
    name contains 'credential' or 'token' is skipped.
    """
    root = Path(root)
    events: list[dict] = []
    errors: list[str] = []
    truncated = False
    if not root.is_dir():
        return {"events": [], "errors": ["nonexistent root"], "truncated": False}
    for path in sorted(root.glob("*.jsonl")):
        name = path.name.lower()
        if "credential" in name or "token" in name:
            continue
        try:
            if path.stat().st_size > MAX_EVENT_FILE_BYTES:
                errors.append(f"{path.name}: over 1 MiB, skipped")
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError as error:
            errors.append(f"{path.name}: {error}")
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except ValueError:
                errors.append(f"{path.name}: malformed event line skipped")
    if len(events) > limit:
        truncated = True
        events = events[-limit:]
    return {"events": events, "errors": errors, "truncated": truncated}
