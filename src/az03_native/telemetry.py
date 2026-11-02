"""M1: strict read-only telemetry adapter for native AZ03 snapshots.

Reads only the bound telemetry namespace: ``snapshot.json`` plus its
``snapshot.commit.json`` marker, and ``*.jsonl`` event files. Never
writes to the namespace, never queries a terminal, never reads a
credential file, and never imports MetaTrader5, the legacy dashboard,
or any trading subprocess helper. IDs above 2**53 must remain strings;
a numeric ticket above that bound is rejected as precision-unsafe.
"""

import hashlib
import json
import math
import os
import re
import stat
from datetime import UTC, datetime
from pathlib import Path

from az03_native.contracts import read_committed_snapshot, validate_record

MAX_EVENT_FILE_BYTES = 1024 * 1024
MAX_DEALS = 500
STALE_SECONDS = 10


def _safe_path(path: Path):
    for item in (path, *path.parents):
        if item.is_symlink():
            raise ValueError("reparse/symlink telemetry path refused")
        try:
            if getattr(item.lstat(), "st_file_attributes", 0) & 0x400:
                raise ValueError("reparse telemetry path refused")
        except FileNotFoundError:
            continue


def _bounded(path: Path) -> bytes:
    _safe_path(path)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("regular telemetry file required")
        raw = stream.read(MAX_EVENT_FILE_BYTES + 1)
        after = path.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_ino, after.st_size, after.st_mtime_ns
        ):
            raise ValueError("telemetry changed during read; retry committed pair")
    if len(raw) > MAX_EVENT_FILE_BYTES:
        raise ValueError("telemetry file exceeds 1 MiB")
    return raw


def _finite(value, path, errors):
    if isinstance(value, float) and not math.isfinite(value):
        errors.append(f"{path}: nonfinite data")
        return False
    if isinstance(value, dict):
        if {str(key).lower() for key in value} & {"token", "bot_token", "password", "api_key"}:
            errors.append(f"{path}: credential field refused")
            return False
        return all(_finite(v, f"{path}.{k}", errors) for k, v in value.items())
    if isinstance(value, list):
        return all(_finite(v, f"{path}[{i}]", errors) for i, v in enumerate(value))
    return True


def _check_ids(value, path, errors):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"ticket", "order_id", "position_id", "deal_id", "identifier"}:
                if item is not None and not isinstance(item, str):
                    errors.append(f"{path}.{key}: string identifier required")
            _check_ids(item, f"{path}.{key}", errors)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _check_ids(item, f"{path}[{i}]", errors)


def _load_json_bytes(raw: bytes, errors):
    def _bad_constant(value):
        raise ValueError(f"nonfinite constant {value}")

    try:
        return json.loads(raw.decode("utf-8"), parse_constant=_bad_constant)
    except (ValueError, UnicodeError, RecursionError) as error:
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
    if not _binding_valid(binding):
        errors.append("complete known monitor binding required")
        return result
    try:
        _safe_path(root)
    except (OSError, ValueError) as error:
        errors.append(str(error))
        return result
    if not root.is_dir():
        errors.append("nonexistent root")
        return result
    body_path = root / "snapshot.json"
    marker_path = root / "snapshot.commit.json"
    if not body_path.is_file() or not marker_path.is_file():
        errors.append("incomplete checksum/marker: snapshot or commit file missing")
        return result
    try:
        modified = min(body_path.stat().st_mtime, marker_path.stat().st_mtime)
        raw = _bounded(body_path)
        marker = _load_json_bytes(_bounded(marker_path), errors)
    except (OSError, ValueError) as error:
        errors.append(f"unreadable snapshot: {error}")
        return result
    if not isinstance(marker, dict):
        errors.append("commit marker object required")
        return result
    try:
        same = previous is not None and all(
            marker.get(key) == previous.get(key)
            for key in ("owner_generation", "publication_sequence", "sequence")
        )
        snapshot = read_committed_snapshot(raw, marker, previous=None if same else previous)
        if same and previous.get("_payload_sha256") != hashlib.sha256(raw).hexdigest():
            raise ValueError("unchanged publication identity has changed bytes")
    except (ValueError, RecursionError) as error:
        errors.append(str(error))
        return result
    _finite(snapshot, "snapshot", errors)
    _check_ids(snapshot, "snapshot", errors)
    for field in ("positions", "account_positions", "orders", "deals", "components", "manual"):
        rows = snapshot.get(field, [])
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            errors.append(f"{field}: array of objects required")
    for field in ("server_epoch", "latest_m5_server", "latest_h1_server", "event_sequence",
                  "published_sequence", "input_wait_seconds"):
        if field in snapshot and type(snapshot[field]) is not int:
            errors.append(f"{field}: integer required")
    for field in ("account", "account_risk"):
        if (field in snapshot and snapshot[field] is not None
                and not isinstance(snapshot[field], dict)):
            errors.append(f"{field}: object or null required")
    if "activation" in snapshot:
        activation = snapshot["activation"]
        if not isinstance(activation, dict):
            errors.append("activation: object required")
        else:
            for field in ("slot_installed", "latched", "staged"):
                if type(activation.get(field)) is not bool:
                    errors.append(f"activation.{field}: boolean required")
            expires = activation.get("expires_server")
            if type(expires) is not int or expires < 0:
                errors.append("activation.expires_server: non-negative integer required")
            elif activation.get("slot_installed") is True and expires == 0:
                errors.append("activation.expires_server: installed slot requires expiry")
            if not isinstance(activation.get("reason"), str):
                errors.append("activation.reason: string required")
    if errors:
        return result
    snap_binding = snapshot.get("binding")
    if not _binding_valid(snap_binding):
        errors.append("complete snapshot binding required")
        return result
    for key in ("server", "login", "symbol", "magic"):
        if snap_binding.get(key) != binding.get(key):
            errors.append("wrong binding")
            return result
    if snapshot.get("schema") != 1:
        errors.append("unsupported schema version")
        return result
    result["valid"] = True
    result["data"] = snapshot
    # Filesystem UTC is a monitoring freshness hint, never financial clock proof.
    age = now.timestamp() - modified
    if age < -2:
        errors.append("snapshot file time is in the future; freshness unavailable")
    receipt = previous.get("_receipt_time") if same else now
    if receipt is not None:
        age = max(age, (now - receipt).total_seconds())
    result["age_seconds"] = max(0, age)
    result["stale"] = age > STALE_SECONDS or bool(errors)
    result["last_success"] = (receipt or now).astimezone(UTC).isoformat()
    result["provenance"]["freshness"] = "filesystem_utc_and_publication_receipt"
    if previous is not None:
        if snapshot.get("owner_generation") != previous.get("owner_generation"):
            result["generation_changed"] = True
            result["stale"] = True
            errors.append("owner generation changed; snapshot is not presented as healthy")
    snapshot["_receipt_time"] = receipt or now
    snapshot["_payload_sha256"] = hashlib.sha256(raw).hexdigest()
    return result


def read_events(root: Path, limit: int = 150, *, binding: dict | None = None) -> dict:
    """Read a bounded tail of events.jsonl backed by committed outbox files.

    Uncertain archives are never read. Every returned event must match its
    immutable file/marker and inner checksum/schema/binding. At most 1 MiB
    of journal bytes and 500 rows are considered; UI displays the last150.
    """
    root = Path(root)
    events: list[dict] = []
    errors: list[str] = []
    truncated = False
    if not root.is_dir():
        return {"events": [], "errors": ["nonexistent root"], "truncated": False}
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("event limit must be 1..500")
    path = root / "events.jsonl"
    try:
        _safe_path(path)
        if not path.exists():
            return {"events": [], "errors": [], "truncated": False}
        with path.open("rb") as stream:
            size = stream.seek(0, 2)
            offset = max(0, size - MAX_EVENT_FILE_BYTES)
            stream.seek(offset)
            raw = stream.read(MAX_EVENT_FILE_BYTES)
        truncated = offset > 0
        if offset:
            raw = raw.partition(b"\n")[2]
        lines = raw.splitlines(keepends=True)
        previous_sequence = None
        for line in lines:
            try:
                if not line.endswith(b"\n"):
                    raise ValueError("incomplete event tail")
                wrapper = json.loads(line)
                if not isinstance(wrapper, dict):
                    raise ValueError("event wrapper object required")
                sequence = wrapper.get("sequence")
                if (type(sequence) is not int or sequence <= 0 or wrapper.get("schema") != 1
                        or previous_sequence is not None and sequence != previous_sequence + 1):
                    raise ValueError("event sequence/schema mismatch")
                name = root / "outbox" / f"{sequence:020}.json"
                committed = _bounded(name)
                marker = json.loads(_bounded(name.with_suffix(".json.commit")))
                if not isinstance(marker, dict):
                    raise ValueError("event marker object required")
                if (committed != line.rstrip(b"\r\n") or marker.get("schema") != 1
                        or marker.get("sequence") != sequence
                        or marker.get("sha256") != hashlib.sha256(committed).hexdigest()):
                    raise ValueError("event commit mismatch")
                payload = wrapper["event_json"]
                if not isinstance(payload, str):
                    raise ValueError("event_json text required")
                if hashlib.sha256(payload.encode("utf-8")).hexdigest() != wrapper.get("sha256"):
                    raise ValueError("event checksum mismatch")
                event = validate_record(json.loads(payload), "event")
                if binding is not None and event.get("binding") != binding:
                    raise ValueError("event binding mismatch")
                events.append(event)
                previous_sequence = sequence
            except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
                errors.append(f"events.jsonl: {error}; untrusted tail omitted")
                break
    except (OSError, ValueError) as error:
        errors.append(str(error))
    if len(events) > limit:
        truncated = True
        events = events[-limit:]
    return {"events": events, "errors": errors, "truncated": truncated}


def _binding_valid(binding):
    return isinstance(binding, dict) and all(
        isinstance(binding.get(key), str) and binding[key].strip()
        for key in ("server", "login", "symbol", "magic")
    ) and all(re.fullmatch(r"[0-9]+", binding[key]) for key in ("login", "magic"))


def read_service_status(root: Path, binding: dict, now: datetime) -> dict:
    """Independent producer status is display evidence only, never an EA input."""
    result = {"valid": False, "stale": True, "data": None, "errors": []}
    try:
        if not _binding_valid(binding):
            raise ValueError("complete known service binding required")
        path = Path(root) / "service.status.json"
        modified = path.stat().st_mtime
        raw = _bounded(path)
        marker = json.loads(_bounded(path.with_suffix(".json.commit")))
        body = json.loads(raw)
        if (not isinstance(body, dict) or not isinstance(marker, dict)
                or body.get("schema") != 1 or marker.get("schema") != 1
                or type(body.get("sequence")) is not int or body["sequence"] <= 0
                or body["sequence"] != marker.get("sequence")
                or hashlib.sha256(raw).hexdigest() != marker.get("sha256")
                or body.get("binding") != binding):
            raise ValueError("service status checksum/schema/binding mismatch")
        _finite(body, "services", result["errors"])
        _check_ids(body, "services", result["errors"])
        if result["errors"]:
            return result
        age = now.timestamp() - modified
        result.update(valid=True, stale=age > STALE_SECONDS or age < -2,
                      age_seconds=max(0, age), data=body)
    except (OSError, ValueError, TypeError, RecursionError) as error:
        result["errors"].append(f"service status unavailable: {error}")
    return result
