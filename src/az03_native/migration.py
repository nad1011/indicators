"""Offline exact legacy archive and strict, versioned native migration producer.

Supplied envelopes are evidence inputs, never broker queries. The shared
cross-home guard (native_cutover_guard) is implemented in this module:
it yields the verified bound AZ03-Native directory, holds a staging
exclusion, and stages the artifact/projection/staged marker there
immutably. No operation grants Live, and finalize_observe creates no
native migration commit receipt; it only mirrors one the EA published.
"""

import base64
import hashlib
import json
import math
import os
import re
import struct
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

SCHEMA = "az03.migration.v1"
BROKER_SCHEMA = "az03.migration.broker.v1"
# Observe startup fence (ROUND6 Stage 4). apply-observe is an offline
# script: it cannot query MT5, so it cannot itself prove an EA is
# running. What it CAN enforce is ordering: no fencing without an
# explicit, strict, fresh operator attestation that the bound EA is
# already running in Observe under the separately reviewed startup
# procedure. The attestation is an operator input in the same sense
# as the broker envelope (a supplied file, never broker truth), and
# it is checked before any fencing, staging, or config change.
OBSERVE_STARTUP_SCHEMA = "az03-observe-startup-v1"
OBSERVE_STARTUP_PROCEDURE_REF = (
    "docs/az03-mql5-ea.md: Observe startup self-attach procedure"
)
OBSERVE_STARTUP_KINDS = ("fresh_install_self_attach", "running_ea_migration")
# An attestation older than this is ambiguous (the EA may have
# stopped since it was written) and refuses; the operator re-checks
# the running EA and writes a fresh attestation instead of reusing
# a stale one. A future-dated attestation refuses for the same reason.
OBSERVE_STARTUP_MAX_AGE = timedelta(hours=1)
PROJECTION_VERSION = "az03-migration-projection-v1"
REFERENCE_SHA256 = "84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a"
MAX_BYTES = 64 * 1024 * 1024
SOURCE_NAMES = ("config.json", "state.json", "manual-be.json", "readiness.json")


def _canonical(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).encode("utf-8")


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _hash(value):
    return _digest(_canonical(value))


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field; migration refused")
        result[key] = value
    return result


def _document(raw):
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")),
        )
    except (ValueError, UnicodeError) as exc:
        raise ValueError("invalid migration JSON input") from exc
    if not isinstance(value, dict):
        raise ValueError("migration object required")
    return value


def _path(path):
    path = Path(path).absolute()
    if str(path).startswith("\\\\"):
        raise ValueError("local migration paths required")
    for item in (path, *path.parents):
        if item.exists() and (item.is_symlink() or item.is_junction()):
            raise ValueError("reparse migration path refused")
    return path.resolve()


def _bytes(path):
    path = _path(path)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("missing or oversized migration input")
    return path.read_bytes()


def _atomic_bytes(path, raw):
    path = _path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    with temporary.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _immutable(path, raw):
    path = _path(path)
    if path.exists():
        if _bytes(path) != raw:
            raise ValueError("existing migration archive differs; refusal without rollback")
    else:
        _atomic_bytes(path, raw)


def _binding(value):
    if not isinstance(value, dict):
        raise ValueError("binding missing")
    result = {}
    for key in ("server", "login", "symbol", "magic"):
        item = value.get(key)
        if key in ("login", "magic"):
            if type(item) is int:
                item = str(item)
            if (
                not isinstance(item, str)
                or not re.fullmatch(r"[0-9]+", item)
                or str(int(item)) != item
                or not 0 < int(item) < 2**63
            ):
                raise ValueError("exact positive decimal binding identifier required")
        elif not isinstance(item, str) or not item or "\x00" in item:
            raise ValueError("complete explicit binding required")
        result[key] = item
    return result


def _utc(value):
    if not isinstance(value, str):
        raise ValueError("timezone-aware timestamp required")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("timezone-aware timestamp required")
    return result.astimezone(UTC)


def _legacy_time(value):
    if not isinstance(value, dict) or set(value) != {"__datetime__"}:
        raise ValueError("unsupported legacy timestamp wrapper")
    stamp = _utc(value["__datetime__"])
    if stamp.microsecond or stamp.timestamp() <= 0:
        raise ValueError("subsecond or unsupported legacy timestamp precision")
    return stamp


def _text(value):
    if not isinstance(value, str) or not value or "\x00" in value or len(value.encode()) > 1048576:
        raise ValueError("nonempty native ID required")
    return value


def _server_close(stamp, clock_map):
    if not isinstance(clock_map, dict) or not isinstance(clock_map.get("segments"), list):
        raise ValueError("explicit unique clock map required for watermark")
    _text(clock_map.get("id"))
    epoch = int(stamp.timestamp())
    matches = []
    segments = clock_map["segments"]
    for segment in segments:
        if (
            not isinstance(segment, dict)
            or set(segment) != {"utc_start", "utc_end", "offset"}
            or any(type(segment[k]) is not int for k in segment)
            or segment["utc_start"] >= segment["utc_end"]
            or abs(segment["offset"]) > 86400
        ):
            raise ValueError("invalid clock-map segment")
        if segment["utc_start"] <= epoch < segment["utc_end"]:
            matches.append(segment)
    if len(matches) != 1:
        raise ValueError("unique watermark clock mapping required")
    server = epoch + matches[0]["offset"]
    inverses = [s for s in segments if s["utc_start"] <= server - s["offset"] < s["utc_end"]]
    if len(inverses) != 1:
        raise ValueError("unique clock round trip required")
    return server


def _projection(state, clock_map):
    required = {
        "version",
        "binding",
        "consumed",
        "attempts",
        "last_close",
        "halt",
        "intent",
        "position",
    }
    if not required <= state.keys() or type(state["version"]) is not int or state["version"] != 1:
        raise ValueError("complete typed legacy state version 1 required")
    if not isinstance(state["consumed"], list) or not isinstance(state["attempts"], list):
        raise ValueError("complete consumed and attempts arrays required")
    rows = []
    for old in state["consumed"]:
        if (
            not isinstance(old, dict)
            or not {"id", "setup_id", "evidence", "structure", "entered", "low", "high"}
            <= old.keys()
        ):
            raise ValueError("complete legacy consumed row required")
        entered = _legacy_time(old["entered"])
        low, high = old["low"], old["high"]
        if (
            any(type(v) not in (int, float) or not math.isfinite(v) for v in (low, high))
            or low <= 0
            or low > high
            or any(type(v) is int and abs(v) > 2**53 for v in (low, high))
        ):
            raise ValueError("finite representable consumed bounds required")
        structure = old["structure"]
        if structure is not None:
            _text(structure)
        rows.append(
            dict(
                region_id=_text(old["id"]),
                setup_id=_text(old["setup_id"]),
                evidence_id=_text(old["evidence"]),
                structure_id=structure or "",
                structure_was_null=structure is None,
                low=low,
                high=high,
                entered_utc=int(entered.timestamp()),
                entered_utc_text=entered.isoformat(),
            )
        )
    if len({r["region_id"] for r in rows}) != len(rows):
        raise ValueError("duplicate legacy region IDs unsupported")
    attempts = [
        dict(id=_text(i), setup_id=i, utc="", status="legacy_recorded") for i in state["attempts"]
    ]
    if len({r["id"] for r in attempts}) != len(attempts):
        raise ValueError("duplicate legacy attempts unsupported")
    close = None
    if state["last_close"] is not None:
        stamp = _legacy_time(state["last_close"])
        if stamp.second or stamp.minute % 5:
            raise ValueError("completed M5 watermark required")
        close = dict(
            original=state["last_close"],
            utc_text=stamp.isoformat(),
            utc_epoch=int(stamp.timestamp()),
            server_epoch=_server_close(stamp, clock_map),
            clock_map_id=clock_map["id"],
            clock_map_sha256=_hash(clock_map),
        )
    return dict(mode="Observe", consumed=rows, attempts=attempts, last_close=close)


def projection_bytes(projection, binding, source_home, reference_hash, source_hash):
    """CAZBinaryIO v1 field order; exact payload ends after clock-map hash."""
    parts = []

    def text(value):
        raw = value.encode("utf-8")
        if len(raw) > 1048576:
            raise ValueError("native text budget exceeded")
        parts.extend((struct.pack("<i", len(raw)), raw))

    text(PROJECTION_VERSION)
    for key in ("server", "login", "symbol", "magic"):
        text(binding[key])
    for item in (source_home, reference_hash, source_hash):
        text(item)
    parts.append(struct.pack("<i", len(projection["consumed"])))
    for row in projection["consumed"]:
        for key in ("region_id", "setup_id", "evidence_id", "structure_id"):
            text(row[key])
        parts.append(
            struct.pack(
                "<iddq", row["structure_was_null"], row["low"], row["high"], row["entered_utc"]
            )
        )
        text(row["entered_utc_text"])
    parts.append(struct.pack("<i", len(projection["attempts"])))
    for row in projection["attempts"]:
        for key in ("id", "setup_id", "utc", "status"):
            text(row[key])
    close = projection["last_close"]
    parts.append(struct.pack("<i", close is not None))
    text(_canonical(close["original"]).decode() if close else "null")
    text(close["utc_text"] if close else "")
    parts.append(
        struct.pack(
            "<qq", close["utc_epoch"] if close else 0, close["server_epoch"] if close else 0
        )
    )
    text(close["clock_map_id"] if close else "")
    text(close["clock_map_sha256"] if close else "")
    raw = b"".join(parts)
    if len(raw) > MAX_BYTES:
        raise ValueError("native migration byte budget exceeded")
    return raw


def _archive(raw, path):
    return dict(
        path=str(_path(path)),
        size=len(raw),
        sha256=_digest(raw),
        bytes_b64=base64.b64encode(raw).decode("ascii"),
    )


def _unarchive(record):
    if not isinstance(record, dict):
        raise ValueError("complete byte archive required")
    raw = base64.b64decode(record["bytes_b64"], validate=True)
    if len(raw) > MAX_BYTES or record["size"] != len(raw) or record["sha256"] != _digest(raw):
        raise ValueError("source archive hash mismatch")
    return raw


def _no_secrets(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if re.search(r"(^|_)(token|password|secret|credentials?)(_|$)", key, re.I):
                raise ValueError("credential-bearing source cannot be exported")
            _no_secrets(item)
    elif isinstance(value, list):
        for item in value:
            _no_secrets(item)


def build_migration(home, reference, output, *, dry_run=True, broker=None, clock_map=None):
    """Archive only declared legacy files; no credentials or account access."""
    home = _path(home)
    sources = {}
    documents = {}
    for name in SOURCE_NAMES:
        path = home / name
        if name not in ("config.json", "state.json") and not path.exists():
            continue
        raw = _bytes(path)
        document = _document(raw)
        _no_secrets(document)
        sources[name], documents[name] = _archive(raw, path), document
    config, state = documents["config.json"], documents["state.json"]
    binding = _binding(config)
    if _binding(state.get("binding")) != binding:
        raise ValueError("legacy config/state binding mismatch")
    reference_raw = _bytes(reference)
    if _digest(reference_raw) != REFERENCE_SHA256:
        raise ValueError("approved frozen reference bytes changed")
    _document(reference_raw)
    source_hash = _hash(sources)
    projection = _projection(state, clock_map)
    raw_projection = projection_bytes(projection, binding, str(home), REFERENCE_SHA256, source_hash)
    artifact = dict(
        schema=SCHEMA,
        state="prepared",
        binding=binding,
        source_home=str(home),
        sources=sources,
        source_archive_sha256=source_hash,
        legacy_state=state,
        reference=_archive(reference_raw, reference),
        clock_map=clock_map,
        projection_version=PROJECTION_VERSION,
        projection=projection,
        projection_bytes_b64=base64.b64encode(raw_projection).decode("ascii"),
        projection_sha256=_digest(raw_projection),
        created_at=datetime.now(UTC).isoformat(),
    )
    artifact["hash"] = _hash(artifact)
    if not dry_run:
        _immutable(output, _canonical(artifact))
    return artifact


def _validate_artifact(artifact):
    if (
        not isinstance(artifact, dict)
        or artifact.get("schema") != SCHEMA
        or artifact.get("projection_version") != PROJECTION_VERSION
        or artifact.get("state") != "prepared"
    ):
        raise ValueError("complete versioned prepared artifact required")
    if artifact.get("hash") != _hash({k: v for k, v in artifact.items() if k != "hash"}):
        raise ValueError("artifact hash changed")
    sources = artifact["sources"]
    if (
        not isinstance(sources, dict)
        or not {"config.json", "state.json"} <= sources.keys()
        or sources.keys() - set(SOURCE_NAMES)
    ):
        raise ValueError("complete declared sources required")
    if _hash(sources) != artifact["source_archive_sha256"]:
        raise ValueError("source archive hash changed")
    home = _path(artifact["source_home"])
    documents = {}
    for name, record in sources.items():
        if _path(record["path"]) != home / name:
            raise ValueError("source home identity mismatch")
        documents[name] = _document(_unarchive(record))
        _no_secrets(documents[name])
    state, config = documents["state.json"], documents["config.json"]
    binding = _binding(config)
    if (
        binding != artifact["binding"]
        or _binding(state.get("binding")) != binding
        or state != artifact["legacy_state"]
    ):
        raise ValueError("archive binding/state differs")
    reference_raw = _unarchive(artifact["reference"])
    if _digest(reference_raw) != REFERENCE_SHA256:
        raise ValueError("approved reference hash mismatch")
    projection = _projection(state, artifact["clock_map"])
    if projection != artifact["projection"]:
        raise ValueError("projection differs from original source")
    raw = projection_bytes(
        projection, binding, str(home), REFERENCE_SHA256, artifact["source_archive_sha256"]
    )
    if (
        base64.b64decode(artifact["projection_bytes_b64"], validate=True) != raw
        or _digest(raw) != artifact["projection_sha256"]
    ):
        raise ValueError("projection byte hash mismatch")
    if any(state.get(k) is not None for k in ("halt", "intent", "position", "amendment")):
        raise ValueError("halted, tracked or unknown execution; migration refused")
    manual = documents.get("manual-be.json")
    if manual is not None:
        if (
            manual.get("version") != 1
            or not isinstance(manual.get("records"), dict)
            or not isinstance(manual.get("commands"), list)
            or not isinstance(manual.get("events"), list)
        ):
            raise ValueError("complete manual registry required")
        expected = {k: binding[k] for k in ("server", "login", "magic")}
        mb = manual.get("binding")
        if mb is not None and ({k: str(mb.get(k)) for k in expected} != expected):
            raise ValueError("manual registry binding mismatch")
        if any(
            not isinstance(r, dict) or r.get("amendment") is not None
            for r in manual["records"].values()
        ):
            raise ValueError("manual amendment pending or unknown")
    return documents


def _strict_binding(value, extra=()):
    """Exact typed binding: no undeclared fields, base fields via _binding."""
    allowed = {"server", "login", "symbol", "magic"} | set(extra)
    if not isinstance(value, dict) or set(value) != allowed:
        raise ValueError("complete exact binding required")
    return _binding(value)


def _validate_broker(broker, binding, now):
    # Strict typed schema: every level rejects undeclared fields instead of
    # silently accepting them. Legacy _binding is deliberately not exact
    # (legacy config/state carry mode/live_authorized), so broker bindings
    # are checked exactly here.
    required = {
        "schema",
        "binding",
        "positions",
        "orders",
        "amendments",
        "halt",
        "connected",
        "history_complete",
        "observed_utc",
        "server_day",
        "clock",
        "daily",
    }
    if (
        not isinstance(broker, dict)
        or set(broker) != required
        or broker["schema"] != BROKER_SCHEMA
    ):
        raise ValueError("complete versioned supplied broker envelope required")
    if _strict_binding(broker["binding"]) != binding:
        raise ValueError("wrong account")
    if any(type(broker[k]) is not list or broker[k] for k in ("positions", "orders", "amendments")):
        raise ValueError("positions/orders/amendments unknown or nonempty")
    if (
        broker["halt"] is not None
        or broker["connected"] is not True
        or broker["history_complete"] is not True
    ):
        raise ValueError("broker disconnected/halted or incomplete history")
    observed = _utc(broker["observed_utc"])
    if not timedelta(0) <= now - observed <= timedelta(seconds=30):
        raise ValueError("broker envelope stale or future")
    clock = broker["clock"]
    if (
        not isinstance(clock, dict)
        or set(clock) != {"verified", "utc", "server_epoch", "offset", "source"}
        or clock.get("verified") is not True
        or type(clock["server_epoch"]) is not int
        or type(clock["offset"]) is not int
        or not isinstance(clock["source"], str)
        or not clock["source"]
    ):
        raise ValueError("complete verified clock evidence required")
    clock_utc = _utc(clock["utc"])
    if (
        not timedelta(0) <= now - clock_utc <= timedelta(seconds=30)
        or abs(clock["offset"]) > 86400
        or int(clock_utc.timestamp()) + clock["offset"] != clock["server_epoch"]
    ):
        raise ValueError("clock mapping/freshness mismatch")
    server_day = datetime.fromtimestamp(clock["server_epoch"], UTC).date().isoformat()
    current_day = (
        datetime.fromtimestamp(int(now.timestamp()) + clock["offset"], UTC).date().isoformat()
    )
    daily = broker["daily"]
    if not isinstance(daily, dict) or set(daily) != {
        "binding",
        "server_day",
        "captured_utc",
        "expires_utc",
        "ledger_sha256",
        "history_complete",
    }:
        raise ValueError("daily binding/day/ledger evidence incomplete")
    if (
        broker["server_day"] != server_day
        or current_day != server_day
        or daily.get("history_complete") is not True
        or daily.get("server_day") != server_day
        or _strict_binding(daily.get("binding"), extra=("program",)) != binding
        or not isinstance(daily["binding"].get("program"), str)
        or not daily["binding"]["program"]
        or type(daily.get("ledger_sha256")) is not str
        or not re.fullmatch("[a-f0-9]{64}", daily["ledger_sha256"])
    ):
        raise ValueError("daily binding/day/ledger evidence incomplete")
    captured, expires = _utc(daily.get("captured_utc")), _utc(daily.get("expires_utc"))
    if (
        not captured <= now < expires
        or now - captured > timedelta(hours=24)
        or expires - captured > timedelta(hours=24)
    ):
        raise ValueError("daily evidence expired/future")


def verify_migration(artifact, broker, *, now=None):
    """Read-only validation; a supplied envelope never certifies broker truth."""
    try:
        _validate_artifact(artifact)
        _validate_broker(broker, artifact["binding"], now or datetime.now(UTC))
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        return False, [str(exc)]
    return True, []


def binding_directory_hash(binding):
    """Bound native directory leaf: SHA256 of the CAZBinaryIO binding wire.

    AZStorageDirectory (Ownership.mqh) encodes each binding text as a
    little-endian int32 byte length followed by UTF-8 bytes, in
    server/login/symbol/magic order, and hashes the concatenation. The
    Python guard must reproduce those exact bytes, or a staged root
    would not be the directory the EA itself derives for the binding.
    """
    binding = _binding(binding)
    raw = b"".join(
        struct.pack("<i", len(binding[key].encode())) + binding[key].encode()
        for key in ("server", "login", "symbol", "magic")
    )
    return _digest(raw)


@contextmanager
def _staging_lock(root):
    """One Python stager at a time for a bound native directory.

    The native EA never takes this lock (it only reads staged files),
    so staging cannot deadlock against the EA's owner.bin session.
    On Windows this is a deny-sharing open, matching ownership_guard;
    elsewhere it is a non-blocking flock. A busy lock refuses, never waits.
    """
    path = root / "migration.guard.lock"
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create.restype = wintypes.HANDLE
        close = kernel.CloseHandle
        close.argtypes = (wintypes.HANDLE,)
        close.restype = wintypes.BOOL
        handle = create(str(path.resolve()), 0xC0000000, 0, None, 4, 0x80, None)
        if handle == wintypes.HANDLE(-1).value:
            raise RuntimeError("native staging guard busy or unavailable")
        try:
            yield
        finally:
            close(handle)
    else:
        import fcntl

        with path.open("a+b") as stream:
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError("native staging guard busy or unavailable") from exc
            try:
                yield
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


@contextmanager
def native_cutover_guard(home, binding, *, staged_root=None, artifact=None):
    """Shared cross-home execution guard.

    Yields the verified bound native directory ``AZ03-Native/<binding-hash>/``
    and, when ``artifact`` is given, stages its exact artifact bytes,
    projection bytes and staged marker there, immutably and in that order
    (the marker is the commit point: a crash before it leaves the root
    unstaged, a crash after it leaves a complete staged set).

    Guarantees, and what each one rests on:

    * At most one execution owner: the legacy home is fenced by
      apply_observe under ProcessLock + ownership_guard, and the native
      side admits only the EA holding owner.bin for this exact bound
      directory (Ownership.mqh terminal-global CAS plus file session).
      Python never opens owner.bin and never takes a session-held
      execution lock; staging is inert until the EA imports and the
      operator Panel-commits.
    * Bound root: the directory leaf must equal binding_directory_hash
      and its parent must be AZ03-Native, so no binding can stage into
      another binding's directory and no arbitrary path is accepted.
    * Staged root identity: apply_observe records the yielded root in
      the handoff as native_root, and finalize_observe refuses any
      receipt root that differs from it.
    * No silent restage: existing staged bytes that differ refuse;
      identical bytes resume idempotently. A halt file in the root
      refuses staging outright.
    * Platform root: on Windows the root is derived from
      %ProgramData%\\MetaQuotes\\Terminal\\Common\\Files. On any other
      platform the caller must supply staged_root explicitly (tests do);
      deriving a production root there would be a guess, so it refuses.
    """
    _path(home)
    binding = _binding(binding)
    digest = binding_directory_hash(binding)
    if staged_root is None:
        if os.name != "nt":
            raise ValueError(
                "native CommonFiles staged root unavailable on this platform; "
                "an explicit staged root is required"
            )
        program_data = os.environ.get("ProgramData")
        if not program_data:
            raise ValueError("ProgramData unavailable; native staged root refused")
        root = (
            Path(program_data)
            / "MetaQuotes"
            / "Terminal"
            / "Common"
            / "Files"
            / "AZ03-Native"
            / digest
        )
    else:
        root = _path(staged_root)
    if root.name != digest or root.parent.name != "AZ03-Native":
        raise ValueError("staged root is not the bound AZ03-Native native directory")
    root.mkdir(parents=True, exist_ok=True)
    with _staging_lock(root):
        if (root / "migration.halt").exists():
            raise ValueError("halt-marked native root refused")
        if artifact is not None:
            if _binding(artifact.get("binding")) != binding:
                raise ValueError("staged artifact binding differs from guard binding")
            _immutable(
                root / "migration.artifact.json", _canonical(artifact)
            )
            _immutable(
                root / "migration.projection.bin",
                base64.b64decode(artifact["projection_bytes_b64"], validate=True),
            )
            marker = dict(
                schema=SCHEMA,
                state="staged",
                binding=binding,
                artifact_hash=artifact["hash"],
                source_home=artifact["source_home"],
                source_archive_sha256=artifact["source_archive_sha256"],
                reference_sha256=REFERENCE_SHA256,
                projection_sha256=artifact["projection_sha256"],
                mode="Observe",
            )
            _immutable(root / "migration.staged.json", _canonical(marker))
        yield root


def _is_fenced_legacy_home(home):
    """True when the legacy home already shows fencing durable state.

    Fencing evidence is any of: ``migration-handoff.json``,
    ``migration-transaction.json``, or a ``migration-backups/``
    directory (created only by ``apply_observe``), or a
    ``config.json`` whose ``execution_owner`` is ``handoff_pending``
    or ``native``. A ``config.json`` that exists but cannot be
    parsed counts as fenced: its state is unknown, so a caller
    must not be allowed to claim the home is unfenced on the
    strength of an unreadable file. A missing home, or a home
    with none of these markers, is unfenced. This is a filesystem
    observation only; it says nothing about MT5 liveness.
    """
    try:
        home_path = Path(home)
    except (TypeError, ValueError):
        return False
    if not home_path.is_dir():
        return False
    if (
        (home_path / "migration-handoff.json").exists()
        or (home_path / "migration-transaction.json").exists()
        or (home_path / "migration-backups").exists()
    ):
        return True
    config_path = home_path / "config.json"
    if config_path.is_file():
        try:
            config = _document(config_path.read_bytes())
        except (ValueError, OSError):
            return True
        if isinstance(config, dict) and config.get("execution_owner") in (
            "handoff_pending",
            "native",
        ):
            return True
    return False


def _check_startup_kind_against_fenced_state(home, startup_kind):
    """ROUND8 Stage 2 kind-vs-fenced-state cross-check (before fencing).

    The two startup kinds are NOT symmetric with respect to fence
    state, and this check enforces exactly the asymmetry the EA
    guide defines, no more:

    * ``fresh_install_self_attach`` requires an UNFENCED home: the
      guide's stop point is "confirm the legacy home is NOT yet
      fenced" before the self-attach. A fresh-install attestation
      for an already-fenced home refuses, naming the resume kind.
    * ``running_ea_migration`` is allowed in BOTH states: it is
      the resume kind for an interrupted fence on a fenced home,
      and it is also the first-fence kind for an already-running
      EA whose home has not been fenced yet (guide step 4: "for
      an already-running EA migration (no fresh install, no
      re-attach)"). Fence state alone cannot distinguish those
      two running-EA cases, so refusing ``running_ea_migration``
      on an unfenced home would break the legitimate first-fence
      case and is deliberately NOT done. The artifact/broker
      gates still apply to both kinds after this check.

    Returns the observed fenced state. Raises ``ValueError`` with
    the startup-procedure message on the one provable mismatch
    (fresh kind on a fenced home).
    """
    fenced = _is_fenced_legacy_home(home)
    if startup_kind == "fresh_install_self_attach" and fenced:
        raise ValueError(
            "observe startup refused: no running Observe EA is established; "
            "stop before apply-observe, complete the Observe startup "
            f"self-attach procedure in {OBSERVE_STARTUP_PROCEDURE_REF}, and supply a fresh "
            "--observe-startup attestation for the bound EA: a "
            "fresh_install_self_attach attestation requires an unfenced legacy home, "
            "but this home is already fenced (migration-handoff, migration-transaction, "
            "migration-backups, or a handoff_pending/native config); resume an "
            "interrupted fence only with a fresh running_ea_migration attestation, "
            "never by deleting the handoff or halt/ledger files"
        )
    return fenced


def parse_observe_startup(raw):
    """Parse a startup attestation file's bytes/text, procedure-named.

    Returns the parsed JSON object (validation still belongs to
    ``_validate_observe_startup``). Malformed JSON, duplicate
    keys, or a non-object JSON value (list, string, number, null)
    raises ``ValueError`` naming the Observe startup self-attach
    procedure in ``docs/az03-mql5-ea.md`` and the actual JSON
    type found -- not the generic migration-loader message. This
    is the loader the apply-observe CLI should use for its
    ``--observe-startup`` file, so that a non-dict startup file
    refuses with the procedure message instead of a generic
    "migration object required" refusal; callers that already
    pass a parsed attestation to ``apply_observe`` get the same
    procedure-named refusal from ``_validate_observe_startup``
    for a non-dict value.
    """
    prefix = (
        "observe startup refused: no running Observe EA is established; "
        "stop before apply-observe, complete the Observe startup "
        f"self-attach procedure in {OBSERVE_STARTUP_PROCEDURE_REF}, and supply a fresh "
        "--observe-startup attestation for the bound EA"
    )
    try:
        value = json.loads(
            raw,
            object_pairs_hook=_pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")),
        )
    except (ValueError, UnicodeError, TypeError) as error:
        raise ValueError(
            prefix + f": startup attestation file could not be parsed: {error}"
        ) from error
    if not isinstance(value, dict):
        raise ValueError(
            prefix
            + f": startup attestation must be a JSON object, got {type(value).__name__}; "
            "write the attestation exactly as specified in the Observe startup "
            "self-attach procedure"
        )
    return value


def _validate_observe_startup(startup, binding, *, now=None, home=None):
    """Strict Observe startup attestation gate for apply_observe.

    Refuses (fail closed) on: no attestation; a non-object or
    strict-field violation (any unknown/missing field); a wrong
    schema, mode, or procedure reference; ``observe_running`` that
    is not exactly ``True`` (a truthy value is not an attestation);
    an unrecognised startup kind (the kind must name, explicitly,
    either a fresh-install self-attach or an already-running EA
    migration -- anything else, including a missing kind, is
    ambiguous and refuses); a binding that differs from the
    artifact binding; or a confirmation timestamp that is future
    or older than ``OBSERVE_STARTUP_MAX_AGE``. The fence is checked
    before any fencing or staging, so a refusal leaves the legacy
    home unfenced and unchanged. When ``home`` is given, the
    kind-vs-fenced-state cross-check
    (``_check_startup_kind_against_fenced_state``) runs last, so
    a fresh-install attestation for an already-fenced home
    refuses before any fencing; without ``home`` (direct
    attestation-only validation) that cross-check is skipped and
    ``apply_observe`` -- which always passes ``home`` -- is the
    enforcing caller.

    This gate does NOT prove MT5 liveness: an offline script cannot.
    It proves only that the operator supplied a fresh, binding-bound
    attestation naming the reviewed startup procedure. A fabricated
    attestation is possible for a dishonest operator, exactly as a
    fabricated broker envelope is; the broker-envelope and native
    import/commit gates still apply, and the attestation file itself
    must be retained with the migration evidence for review.
    """
    procedure = OBSERVE_STARTUP_PROCEDURE_REF
    prefix = (
        "observe startup refused: no running Observe EA is established; "
        "stop before apply-observe, complete the Observe startup "
        f"self-attach procedure in {procedure}, and supply a fresh "
        "--observe-startup attestation for the bound EA"
    )
    if startup is None:
        raise ValueError(prefix + ": no attestation supplied")
    if not isinstance(startup, dict):
        raise ValueError(
            prefix
            + f": attestation must be an object, got {type(startup).__name__}; "
            "write the attestation exactly as specified in the Observe startup "
            "self-attach procedure"
        )
    if set(startup) != {
        "schema",
        "binding",
        "mode",
        "observe_running",
        "startup_kind",
        "confirmed_utc",
        "procedure_ref",
    }:
        raise ValueError(prefix + ": attestation has missing or unknown fields")
    if startup["schema"] != OBSERVE_STARTUP_SCHEMA:
        raise ValueError(prefix + ": unsupported attestation schema")
    if startup["procedure_ref"] != OBSERVE_STARTUP_PROCEDURE_REF:
        raise ValueError(prefix + ": attestation does not name the reviewed startup procedure")
    if startup["mode"] != "Observe":
        raise ValueError(prefix + ": attestation mode is not Observe")
    if startup["observe_running"] is not True:
        raise ValueError(prefix + ": attestation does not state the Observe EA is running")
    if startup["startup_kind"] not in OBSERVE_STARTUP_KINDS:
        raise ValueError(
            prefix
            + ": startup kind must be fresh_install_self_attach or "
            "running_ea_migration; an ambiguous kind refuses"
        )
    try:
        attested = _binding(startup["binding"])
    except ValueError as error:
        raise ValueError(prefix + ": attestation binding invalid") from error
    try:
        expected = _binding(binding)
    except ValueError as error:
        raise ValueError(prefix + ": artifact binding invalid") from error
    if attested != expected:
        raise ValueError(prefix + ": attestation binding differs from artifact binding")
    try:
        confirmed = _utc(startup["confirmed_utc"])
    except ValueError as error:
        raise ValueError(prefix + ": attestation confirmation timestamp invalid") from error
    effective_now = now or datetime.now(UTC)
    if confirmed > effective_now:
        raise ValueError(prefix + ": attestation confirmation is in the future")
    if effective_now - confirmed > OBSERVE_STARTUP_MAX_AGE:
        raise ValueError(
            prefix + ": attestation confirmation is stale; re-check the running "
            "Observe EA and write a fresh attestation"
        )
    if home is not None:
        _check_startup_kind_against_fenced_state(home, startup["startup_kind"])
    return attested


def apply_observe(home, artifact, broker, *, now=None, observe_startup=None, native_root=None):
    """Crash-resumable local fencing. Native import remains a separate action.

    ``observe_startup`` is the strict startup attestation validated by
    ``_validate_observe_startup`` (see that function and the
    "Observe startup self-attach procedure" in docs/az03-mql5-ea.md).
    It is required on every call, including an idempotent resume
    after an interrupted fence: a call without a fresh attestation
    refuses before any file is fenced, staged, or changed, and
    before the az03_mt5 ownership/state imports are even loaded,
    so a startup refusal never depends on that import chain.
    """
    # Portable/user terminals may expose Common Files outside ProgramData.
    # An explicitly observed root still passes the exact binding-directory
    # and staging guards; it does not authorize import, commit or Live.
    guard_options = {} if native_root is None else {"staged_root": native_root}
    effective_now = now or datetime.now(UTC)
    artifact_binding = artifact.get("binding") if isinstance(artifact, dict) else None
    _validate_observe_startup(observe_startup, artifact_binding, now=effective_now, home=home)
    ok, errors = verify_migration(artifact, broker, now=effective_now)
    if not ok:
        raise ValueError("; ".join(errors))
    home = _path(home)
    if str(home) != artifact["source_home"]:
        raise ValueError("canonical source home differs")
    from az03_mt5.ownership import ownership_guard, read_owner
    from az03_mt5.state import ProcessLock
    with (
        ProcessLock(home / "bot.lock"),
        native_cutover_guard(
            home, artifact["binding"], artifact=artifact, **guard_options
        ) as staged_root,
        ownership_guard(home),
    ):
        # Recheck inside every exclusion. Source equality applies to raw bytes,
        # including whitespace; no semantic-equivalence shortcut.
        ok, errors = verify_migration(artifact, broker, now=effective_now)
        if not ok:
            raise ValueError("; ".join(errors))
        backup = home / "migration-backups" / artifact["hash"]
        transaction = home / "migration-transaction.json"
        config_raw = _bytes(home / "config.json")
        config = _document(config_raw)
        if _binding(config) != artifact["binding"]:
            raise ValueError("current home binding differs")
        handoff_path = home / "migration-handoff.json"
        expected_handoff = dict(
            schema=SCHEMA,
            state="fenced",
            binding=artifact["binding"],
            artifact_hash=artifact["hash"],
            source_home=str(home),
            source_archive_sha256=artifact["source_archive_sha256"],
            reference_sha256=REFERENCE_SHA256,
            projection_sha256=artifact["projection_sha256"],
            artifact_path=str(backup / "artifact.json"),
            projection_path=str(backup / "projection.bin"),
            # Cross-home identity: finalize_observe must be handed the
            # receipt from exactly this staged root, never another root.
            native_root=str(staged_root),
            mode="Observe",
        )
        tx = None
        if transaction.exists():
            tx = _document(_bytes(transaction))
            if tx.get("artifact_hash") != artifact["hash"] or tx.get("source_home") != str(home):
                raise ValueError("conflicting migration transaction")
        try:
            owner = read_owner(home)
        except ValueError:
            # Only migration may resume its own exact write-ahead contradiction.
            # All trading/control readers keep refusing this owner pair.
            if (
                tx is None
                or tx.get("state") != "prepared"
                or not handoff_path.exists()
                or _document(_bytes(handoff_path)) != expected_handoff
                or config_raw != _unarchive(artifact["sources"]["config.json"])
            ):
                raise
            owner = "python"
        if owner not in ("python", "handoff_pending"):
            raise ValueError("native already owns execution")
        if tx is None:
            if owner != "python":
                raise ValueError("missing migration transaction for fence")
            tx = dict(
                schema=SCHEMA,
                artifact_hash=artifact["hash"],
                source_home=str(home),
                state="prepared",
            )
        for name in SOURCE_NAMES:
            source = artifact["sources"].get(name)
            current = home / name
            if source is None:
                if current.exists():
                    raise ValueError("source changed since prepare")
                continue
            raw = _bytes(current)
            original = _unarchive(source)
            if name == "config.json" and owner == "handoff_pending":
                expected = _document(original)
                expected.update(
                    execution_owner="handoff_pending", mode="observe", live_authorized=False
                )
                if _document(raw) != expected or _bytes(backup / name) != original:
                    raise ValueError("fenced source changed")
            elif raw != original:
                raise ValueError("source changed since prepare")
            _immutable(backup / name, original)
        if _bytes(artifact["reference"]["path"]) != _unarchive(artifact["reference"]):
            raise ValueError("reference source changed")
        retained = backup / "artifact.json"
        payload = backup / "projection.bin"
        _immutable(retained, _canonical(artifact))
        _immutable(payload, base64.b64decode(artifact["projection_bytes_b64"], validate=True))
        _atomic_bytes(transaction, _canonical(tx))
        if handoff_path.exists():
            handoff = _document(_bytes(handoff_path))
            if handoff != {**expected_handoff, "state": handoff.get("state")} or handoff.get(
                "state"
            ) not in ("fenced", "staged"):
                raise ValueError("conflicting handoff")
            if handoff.get("state") == "staged":
                return handoff
        handoff = expected_handoff
        _validate_broker(broker, artifact["binding"], now or datetime.now(UTC))
        # Write-ahead handoff makes every interrupted owner pair refuse Python.
        _atomic_bytes(handoff_path, _canonical(handoff))
        config.update(execution_owner="handoff_pending", mode="observe", live_authorized=False)
        _atomic_bytes(home / "config.json", _canonical(config))
        tx["state"] = "fenced"
        _atomic_bytes(transaction, _canonical(tx))
        handoff["state"] = "staged"
        _atomic_bytes(handoff_path, _canonical(handoff))
        tx["state"] = "staged"
        _atomic_bytes(transaction, _canonical(tx))
        return handoff


class _Reader:
    """Bounded CAZBinaryIO primitive decoder for migration evidence only."""

    def __init__(self, raw):
        self.raw, self.at = raw, 0

    def number(self, kind):
        width = struct.calcsize(kind)
        if width > len(self.raw) - self.at:
            raise ValueError("truncated native migration evidence")
        result = struct.unpack_from(kind, self.raw, self.at)[0]
        self.at += width
        return result

    def text(self):
        size = self.number("<i")
        if size == -1:
            return None
        if not 0 <= size <= min(1048576, len(self.raw) - self.at):
            raise ValueError("invalid native text length")
        raw = self.raw[self.at : self.at + size]
        self.at += size
        try:
            return raw.decode("utf-8")
        except UnicodeError as exc:
            raise ValueError("invalid native UTF8") from exc

    def boolean(self):
        value = self.number("<i")
        if value not in (0, 1):
            raise ValueError("invalid native boolean")
        return value == 1


def _checkpoint(raw, artifact):
    io = _Reader(raw)
    if io.text() != "az03-migration-checkpoint-v1":
        raise ValueError("versioned native migration checkpoint required")
    fields = (
        "source_home",
        "artifact_hash",
        "reference_sha256",
        "source_archive_sha256",
        "projection_sha256",
        "phase",
    )
    result = {key: io.text() for key in fields}
    for key in ("imported_sequence", "import_generation", "commit_sequence", "commit_generation"):
        result[key] = io.number("<q")
    has_close = io.boolean()
    original, utc = io.text(), io.text()
    utc_epoch, server_epoch = io.number("<q"), io.number("<q")
    map_id, map_hash = io.text(), io.text()
    expected = dict(
        source_home=artifact["source_home"],
        artifact_hash=artifact["hash"],
        reference_sha256=REFERENCE_SHA256,
        source_archive_sha256=artifact["source_archive_sha256"],
        projection_sha256=artifact["projection_sha256"],
        phase="committed_native",
    )
    if any(result[k] != v for k, v in expected.items()) or io.at != len(raw):
        raise ValueError("native checkpoint identity/phase/length mismatch")
    if (
        not 0 < result["imported_sequence"] < result["commit_sequence"] < 2**53
        or not 0 < result["import_generation"] <= result["commit_generation"] < 2**53
    ):
        raise ValueError("native checkpoint commit lineage invalid")
    close = artifact["projection"]["last_close"]
    wanted = (
        close is not None,
        _canonical(close["original"]).decode() if close else "null",
        close["utc_text"] if close else "",
        close["utc_epoch"] if close else 0,
        close["server_epoch"] if close else 0,
        close["clock_map_id"] if close else "",
        close["clock_map_sha256"] if close else "",
    )
    if (has_close, original, utc, utc_epoch, server_epoch, map_id, map_hash) != wanted:
        raise ValueError("native checkpoint watermark differs from archive")
    return result


def _journal_records(raw, binding):
    records = {}
    at, prior_generation = 0, 0
    while at < len(raw):
        if len(raw) - at < 108:
            raise ValueError("incomplete native journal record")
        tag, sequence, generation, size = struct.unpack_from("<qqqi", raw, at)
        end = at + 108 + size
        if (
            tag != 0x415A30334A4E4C31
            or sequence != len(records) + 1
            or generation <= 0
            or generation < prior_generation
            or generation >= 2**53
            or not 0 < size <= MAX_BYTES
            or end > len(raw)
        ):
            raise ValueError("native journal record chain invalid")
        digest = raw[at + 28 : at + 92]
        payload = raw[at + 92 : end - 16]
        marker, committed = struct.unpack_from("<qq", raw, end - 16)
        if (
            digest != _digest(payload).encode()
            or marker != 0x415A3033434F4D31
            or committed != sequence
        ):
            raise ValueError("native journal checksum/commit invalid")
        # Exact fixed full-state prefix: AZEnvelope, state.id, AZJournalMetadata.
        # Checkpoint is the final v2 member. This does not reinterpret strategy.
        io = _Reader(payload)
        if (
            io.text() != "az03-native-v1"
            or io.text() != "state"
            or io.text() not in ("broker", "utc")
        ):
            raise ValueError("native journal state envelope invalid")
        actual = {key: io.text() for key in ("server", "login", "symbol", "magic")}
        io.boolean()
        io.text()
        io.text()
        if (
            actual != binding
            or io.number("<i") != 2
            or io.number("<q") != sequence
            or io.number("<q") != generation
        ):
            raise ValueError("native journal v2 binding/sequence/generation mismatch")
        records[sequence] = (generation, _digest(payload), payload)
        at, prior_generation = end, generation
    if not records:
        raise ValueError("committed native journal required")
    return records


def verify_native_commit(root, artifact, *, now=None):
    """Read existing journal-bound receipt. Never create or authorize one.

    Native full-state validity belongs to its journal reader; this verifier
    independently checks every retained record's bytes/chain, v2 prefix and
    exact migration tail, plus a fresh committed owner snapshot.
    """
    from az03_native.telemetry import read_snapshot

    root = _path(root)
    now = now or datetime.now(UTC)
    receipt_raw = _bytes(root / "migration.commit.json")
    receipt = _document(receipt_raw)
    marker = _document(_bytes(root / "migration.commit.json.commit"))
    expected = dict(
        schema="az03.migration.commit.v1",
        state="committed_native",
        mode="Observe",
        binding=artifact["binding"],
        source_home=artifact["source_home"],
        artifact_hash=artifact["hash"],
        reference_sha256=REFERENCE_SHA256,
        source_archive_sha256=artifact["source_archive_sha256"],
        projection_sha256=artifact["projection_sha256"],
    )
    if any(receipt.get(k) != v for k, v in expected.items()):
        raise ValueError("native receipt binding/hash/Observe mismatch")
    for key in ("owner_generation", "journal_sequence", "commit_sequence", "commit_generation"):
        if type(receipt.get(key)) is not int or not 0 < receipt[key] < 2**53:
            raise ValueError("native receipt sequence/generation invalid")
    if (
        marker.get("schema") != 1
        or marker.get("sha256") != _digest(receipt_raw)
        or marker.get("sequence") != receipt["journal_sequence"]
        or marker.get("owner_generation") != receipt["owner_generation"]
    ):
        raise ValueError("native receipt commit marker mismatch")
    tail = _bytes(root / "migration.checkpoint.bin")
    checkpoint = _checkpoint(tail, artifact)
    if receipt.get("checkpoint_sha256") != _digest(tail):
        raise ValueError("native receipt checkpoint checksum mismatch")
    records = _journal_records(_bytes(root / "journal.bin"), artifact["binding"])
    commit = records.get(checkpoint["commit_sequence"])
    published = records.get(receipt["journal_sequence"])
    if (
        commit is None
        or published is None
        or commit[0] != checkpoint["commit_generation"]
        or receipt["commit_sequence"] != checkpoint["commit_sequence"]
        or receipt["commit_generation"] != checkpoint["commit_generation"]
        or published[0] != receipt["owner_generation"]
        or records[max(records)][0] != receipt["owner_generation"]
        or published[1] != receipt.get("journal_payload_sha256")
        or receipt["journal_sequence"] < checkpoint["commit_sequence"]
        or receipt["owner_generation"] < checkpoint["commit_generation"]
        or any(
            not row[2].endswith(tail)
            for seq, row in records.items()
            if seq >= checkpoint["commit_sequence"]
        )
    ):
        raise ValueError("receipt lacks matching committed native journal checkpoint")
    # Freshness is the telemetry reader's 10-second rule: read_snapshot
    # marks a snapshot stale when its committed pair is older than 10s
    # (or its publication receipt is), so stale here refuses aged proof.
    snapshot = read_snapshot(root, artifact["binding"], now)
    data = snapshot.get("data")
    if (
        not snapshot["valid"]
        or snapshot["stale"]
        or not isinstance(data, dict)
        or data.get("owner_generation") != receipt["owner_generation"]
        or data.get("sequence", 0) < receipt["journal_sequence"]
        or data.get("sequence", 0) > max(records)
        or records[data["sequence"]][0] != receipt["owner_generation"]
        or data.get("effective_mode") != "Observe"
        or data.get("build_hash") != receipt.get("build_hash")
        or not re.fullmatch("[a-f0-9]{64}", str(receipt.get("build_hash")))
        or data.get("reference_hash") != REFERENCE_SHA256
    ):
        raise ValueError("fresh current-generation committed Observe snapshot required")
    account = data.get("account")
    if (
        not isinstance(account, dict)
        or account.get("complete") is not True
        or account.get("connected") is not True
        or not re.fullmatch("[a-f0-9]{64}", str(account.get("snapshot_digest")))
        or any(
            type(data.get(k)) is not list or data[k]
            for k in ("positions", "account_positions", "orders", "intents")
        )
    ):
        raise ValueError("complete flat current native inventory required")
    return receipt


def finalize_observe(home, receipt_root, *, now=None):
    """Reflect an existing explicit MT5 commit; never commit or authorize Live.

    No session-held native execution guard is acquired: Python is already
    fenced and this helper sends nothing. Missing native evidence refuses.
    """
    from az03_mt5.ownership import ownership_guard
    from az03_mt5.state import ProcessLock

    home, root = _path(home), _path(receipt_root)
    try:
        _bytes(home / "migration-handoff.json")
        with ProcessLock(home / "bot.lock"), ownership_guard(home):
            handoff = _document(_bytes(home / "migration-handoff.json"))
            transaction = _document(_bytes(home / "migration-transaction.json"))
            artifact = _document(_bytes(handoff["artifact_path"]))
            _validate_artifact(artifact)
            if (
                artifact["source_home"] != str(home)
                or handoff.get("artifact_hash") != artifact["hash"]
                or transaction.get("artifact_hash") != artifact["hash"]
                or transaction.get("source_home") != str(home)
                or handoff.get("state") not in ("staged", "imported_observe", "committed_native")
                or handoff.get("binding") != artifact["binding"]
                # Shared-guard identity: the receipt must come from the
                # exact root staged by apply-observe, never another root
                # that happens to hold a same-shaped receipt.
                or "native_root" not in handoff
                or _path(handoff["native_root"]) != root
            ):
                raise ValueError("local staged transaction differs from native commit")
            config = _document(_bytes(home / "config.json"))
            if config.get("execution_owner") not in ("handoff_pending", "native"):
                raise ValueError("Python is not already fenced")
            original = _document(_unarchive(artifact["sources"]["config.json"]))
            original.update(
                execution_owner=config["execution_owner"], mode="observe", live_authorized=False
            )
            if config != original:
                raise ValueError("fenced configuration changed")
            for name, source in artifact["sources"].items():
                if name != "config.json" and _bytes(home / name) != _unarchive(source):
                    raise ValueError("fenced source changed")
            receipt = verify_native_commit(root, artifact, now=now)
            current_receipt_sha = _digest(_bytes(root / "migration.commit.json"))
            # Restart republication is legitimate: it advances
            # journal_sequence/owner_generation/payload digest while
            # keeping the ORIGINAL commit identity. Only a changed
            # commit identity is a switched receipt and refuses here.
            if handoff.get("state") == "committed_native" and (
                handoff.get("commit_sequence") != receipt["commit_sequence"]
                or handoff.get("commit_generation") != receipt["commit_generation"]
            ):
                raise ValueError("already-reflected commit cannot switch commit identity")
            reflected = {
                **handoff,
                "state": "committed_native",
                "mode": "Observe",
                "native_receipt_root": str(root),
                "native_receipt_sha256": current_receipt_sha,
                "owner_generation": receipt["owner_generation"],
                "commit_sequence": receipt["commit_sequence"],
                "commit_generation": receipt["commit_generation"],
            }
            # Native files are immutable inputs here; only these local records
            # reflect the existing decision. Every interruption remains fenced.
            _atomic_bytes(home / "migration-handoff.json", _canonical(reflected))
            config.update(execution_owner="native", mode="observe", live_authorized=False)
            _atomic_bytes(home / "config.json", _canonical(config))
            transaction["state"] = "committed_native"
            _atomic_bytes(home / "migration-transaction.json", _canonical(transaction))
            return reflected
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        raise ValueError("native journal-bound receipt required: " + str(exc)) from exc
