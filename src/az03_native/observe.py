"""Task 15: real Observe producer format, genuine evidence adapters, and
a separate explicit activation check.

This module is the *reference* producer and the verifier-side adapter set.
It runs on this Linux VM only against explicitly labelled test fixtures:
no MT5, broker, or market data exists here, so no record produced by this
module on this VM is real Observe evidence, and no fixture set may be
presented as such. The wire format below is the contract a future MT5
lane writer must emit byte-for-byte; until that writer runs in a real
MT5/Windows lane and its records pass these adapters, Live stays disabled
and the native Controller Tester-only guard must not be relaxed.

Evidence format (directory ``observe/``):

* ``manifest.json`` -- schema ``az03-observe-v1``, producer version,
  binding (server/login/symbol/magic), build hash, config id/version,
  reference hash, migration commit identity (receipt SHA-256, commit
  sequence/generation from Task 14), heartbeat interval, first server
  epoch. ``manifest.commit.json`` is ``{"schema": 1, "sha256": <sha256
  of manifest.json>}``.
* ``records.jsonl`` -- one canonical JSON record per line, chained:
  ``sha256`` is SHA-256 of the canonical JSON of the record without the
  ``sha256`` field, and ``prev_sha256`` is the previous record's
  ``sha256`` (``"0" * 64`` for the first record). Every record repeats
  the full binding evidence: binding, build hash, config id/version,
  reference hash, migration commit identity, and clock evidence
  (``clock_proof_id``, ``clock_map_id``, ``clock_expires_server``).
  Clock evidence is S3 clock proof, never machine UTC: a record whose
  clock has expired at its server epoch is refused by the producer and
  by the verifier.

Record kinds: ``start`` (``restarted`` flag), ``heartbeat``,
``stop``, ``gap`` (``gap_from_server``, ``gap_to_server``, ``reason``),
``rollover``, ``accepted_setup`` (``setup_id``).

Restart handling: reopening a root whose last record is not ``stop``
appends a ``gap`` record from the last server epoch to the resume
server epoch with reason ``restart_unclosed`` before the new ``start``
record, so a restart gap is recorded as a gap and never silently
filled. A clean restart (last record ``stop``) appends only ``start``
with ``restarted: true``; the uncovered interval between ``stop`` and
``start`` simply has no heartbeat coverage. That uncovered interval
does not by itself disqualify the day: intervals within the encoded
tolerance may still let the day count; longer intervals fail the
edge/max-gap checks (see ``_complete_days``: a gap between coverage
points up to ``2 * heartbeat_interval + 60`` s is tolerated, the same
tolerance as a missed heartbeat, so e.g. a 900 s midday stop-to-resume
gap still lets that day count).

Session state machine (enforced identically by the producer and by
``_verify_chain``): a session is closed before the first ``start``
and after every ``stop``. ``heartbeat``, ``rollover``,
``accepted_setup``, ``stop``, and ``gap`` are refused while closed,
so records written after a stop can never count toward a complete
day; a second ``stop`` is refused as a stop while closed. A
non-first ``start`` is refused by the producer unless it comes from
``resume()``; in the chain a non-first ``start`` must carry
``restarted: true`` and must follow either a ``stop`` (clean
restart) or a ``gap`` (unclosed restart). A ``gap`` does not close
the session on its own: a mid-session gap may instead be followed
by continuing coverage records (the overlapped day then cannot
count as complete), but a chain ending in a ``gap`` with no
following record is refused, and a ``gap`` may not follow another
``gap``. A ``gap`` record must be anchored: its
``gap_from_server`` must equal the previous record's server epoch.

Gap-ended load limitation (documentation, outstanding work):
``_verify_chain`` refuses chains ending in a gap, so
``ObserveProducer.open()`` and ``resume()`` both raise on a
gap-ended root -- the ``gap_pending`` branch in ``open()`` is
unreachable -- even though the verifier accepts gap-to-heartbeat
and gap-to-start as intermediate transitions. Within one live
producer instance gap-to-heartbeat works; after any restart it
dead-ends. A gap-ended root must therefore be continued in the
same producer session (equivalently, the load path does not yet
tolerate a trailing gap as intermediate state). Suggested future
fix, not implemented here: give ``open()`` a load path tolerating
a trailing gap as intermediate state, distinct from final-chain
validation, which must still refuse a chain ending in a gap.

Clock evidence limits (documented, not silently assumed): a record's
clock proof must be unexpired at its server epoch and must expire
no later than 600 s after that epoch, matching the S3 proof window
(``validate_clock`` issues proofs expiring 600 s after observation).
The ``clock_proof_id``/``clock_map_id`` strings on records are
unverified references: they are NOT cryptographically bound here to
the clock adapter's proof for the certification moment, because a
single certification-time proof cannot cover records spanning
multiple days, each of which carries its own short-lived proof.
The MT5 writer must therefore emit, per record, proofs validated by
the same S3 check; a forged proof id with a conforming expiry
window is not detected by this module alone.

Coverage rules (encoded in :func:`evaluate_observe`, not asserted by
an operator): a server-epoch day ``[d*86400, (d+1)*86400)`` counts
only when start/heartbeat/stop coverage points inside the day start
within 1800 s of the day start, end within 1800 s of the day end, have
no internal gap larger than ``2 * heartbeat_interval + 60`` seconds,
and are not overlapped by any ``gap`` record. Release certification
requires at least 2 such complete days, at least 1 ``rollover``
record, and at least 1 ``accepted_setup`` record whose server epoch
lies inside a complete day, all under one binding/build/config/
reference/migration identity. The rollover is deliberately NOT
required to lie inside a complete day: it marks a server-day
boundary event and may sit on the boundary itself. Odd days, restart
gaps, and synthetic data do not count; a window without an accepted
setup must be extended, never backfilled.

Adapters are read-only and never accept a bare Boolean: each one
re-reads real evidence files/values and recomputes its checks.
``certify()`` consults them; a missing, stale, tampered, wrong-binding,
wrong-build, wrong-generation, unsigned, or hash-mismatched input
refuses. ``request_activation()`` is a separate, explicit, bound
capability check: it never mutates anything and never activates an
EA by itself. Passing it is necessary but not sufficient for Live in
MT5 while the Controller Tester-only guard stands.
"""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from az03_native.service_contracts import CALENDAR_URL, validate_clock_against_map

SCHEMA = "az03-observe-v1"
PRODUCER_VERSION = "az03-observe-producer-v1"
DAY_SECONDS = 86400
DAY_EDGE_SECONDS = 1800
KINDS = ("start", "heartbeat", "stop", "gap", "rollover", "accepted_setup")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_DIGITS = re.compile(r"[0-9]+\Z")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def _strict_json(raw, name):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key in {name}: {key}")
            result[key] = value
        return result

    def bad_constant(value):
        raise ValueError(f"nonfinite JSON value in {name}: {value}")

    try:
        return json.loads(
            raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=bad_constant
        )
    except (ValueError, UnicodeError) as error:
        raise ValueError(f"malformed JSON in {name}: {error}") from error


def _binding_valid(binding):
    return (
        isinstance(binding, dict)
        and set(binding) == {"server", "login", "symbol", "magic"}
        and all(isinstance(binding[k], str) and binding[k].strip() for k in binding)
        and _DIGITS.fullmatch(binding["login"]) is not None
        and _DIGITS.fullmatch(binding["magic"]) is not None
    )


def _is_hex64(value):
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None


def _check_clock(clock, server_epoch):
    """Clock evidence on one record: S3 proof identity, not machine UTC.

    The proof must be unexpired at the record epoch and must expire
    within the 600 s S3 proof window after it; an expiry years in the
    future is refused. Proof/map id strings themselves are unverified
    references (see the module docstring); only the expiry window is
    bound here.
    """
    if not isinstance(clock, dict):
        raise ValueError("clock evidence must be an object")
    if not isinstance(clock.get("proof_id"), str) or not clock["proof_id"]:
        raise ValueError("clock proof id required")
    if not isinstance(clock.get("map_id"), str) or not clock["map_id"]:
        raise ValueError("clock map id required")
    expires = clock.get("expires_server")
    if type(expires) is not int or expires <= server_epoch:
        raise ValueError("clock proof expired at record server epoch")
    if expires > server_epoch + 600:
        raise ValueError("clock proof expiry exceeds the 600s proof window")
    return {"proof_id": clock["proof_id"], "map_id": clock["map_id"], "expires_server": expires}


def _check_migration(migration):
    if not isinstance(migration, dict):
        raise ValueError("migration identity must be an object")
    if set(migration) != {"receipt_sha256", "commit_sequence", "commit_generation"}:
        raise ValueError("migration identity requires receipt hash and commit sequence/generation")
    if not _is_hex64(migration["receipt_sha256"]):
        raise ValueError("migration receipt hash must be 64 lowercase hex")
    for key in ("commit_sequence", "commit_generation"):
        if type(migration[key]) is not int or not 0 < migration[key] < 2**53:
            raise ValueError("migration commit sequence/generation must be a positive integer")
    return dict(migration)


def _record_fields(record):
    """Validate one chained record's shape and binding evidence."""
    if not isinstance(record, dict):
        raise ValueError("observe record must be an object")
    required = {
        "schema",
        "sequence",
        "kind",
        "server_epoch",
        "binding",
        "build_hash",
        "config_id",
        "config_version",
        "reference_hash",
        "migration",
        "clock_proof_id",
        "clock_map_id",
        "clock_expires_server",
        "prev_sha256",
        "sha256",
    }
    if record.get("schema") != SCHEMA:
        raise ValueError("observe record schema mismatch")
    if record.get("kind") not in KINDS:
        raise ValueError("unknown observe record kind")
    if type(record.get("sequence")) is not int or record["sequence"] <= 0:
        raise ValueError("observe record sequence must be a positive integer")
    if type(record.get("server_epoch")) is not int or record["server_epoch"] <= 0:
        raise ValueError("observe record server epoch must be a positive integer")
    if not _binding_valid(record.get("binding")):
        raise ValueError("observe record binding invalid")
    for key in ("build_hash", "reference_hash"):
        if not _is_hex64(record.get(key)):
            raise ValueError(f"observe record {key} must be 64 lowercase hex")
    if not isinstance(record.get("config_id"), str) or not record["config_id"]:
        raise ValueError("observe record config id required")
    if not isinstance(record.get("config_version"), str) or not record["config_version"]:
        raise ValueError("observe record config version required")
    if not _is_hex64(record.get("prev_sha256")) or not _is_hex64(record.get("sha256")):
        raise ValueError("observe record chain hashes must be 64 lowercase hex")
    _check_migration(record["migration"])
    _check_clock(
        {
            "proof_id": record["clock_proof_id"],
            "map_id": record["clock_map_id"],
            "expires_server": record["clock_expires_server"],
        },
        record["server_epoch"],
    )
    kind = record["kind"]
    if kind == "start" and type(record.get("restarted")) is not bool:
        raise ValueError("start record requires a boolean restarted flag")
    if kind == "gap":
        if (
            type(record.get("gap_from_server")) is not int
            or type(record.get("gap_to_server")) is not int
            or not record["gap_from_server"] < record["gap_to_server"]
            or record["gap_to_server"] != record["server_epoch"]
            or not isinstance(record.get("reason"), str)
            or not record["reason"]
        ):
            raise ValueError("gap record requires a non-empty from/to interval ending at its epoch")
    if kind == "accepted_setup" and (
        not isinstance(record.get("setup_id"), str) or not record["setup_id"]
    ):
        raise ValueError("accepted setup record requires a setup id")
    allowed = required | {"restarted", "gap_from_server", "gap_to_server", "reason", "setup_id"}
    if not set(record) <= allowed:
        raise ValueError("observe record has unknown fields")
    # Kind-specific extras: a flag/field belonging to another kind is
    # not silently carried on this record.
    if kind != "start" and "restarted" in record:
        raise ValueError("restarted flag is only allowed on a start record")
    if kind != "gap" and (
        "gap_from_server" in record or "gap_to_server" in record or "reason" in record
    ):
        raise ValueError("gap fields are only allowed on a gap record")
    if kind != "accepted_setup" and "setup_id" in record:
        raise ValueError("setup id is only allowed on an accepted setup record")
    return record


def _verify_chain(root):
    """Read and fully verify manifest + chained records. Read-only."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError("observe root is not a directory")
    manifest_path = root / "manifest.json"
    marker_path = root / "manifest.commit.json"
    records_path = root / "records.jsonl"
    if not manifest_path.is_file() or not marker_path.is_file() or not records_path.is_file():
        raise ValueError("observe manifest, commit marker, or records file missing")
    manifest_raw = manifest_path.read_bytes()
    manifest = _strict_json(manifest_raw, "observe manifest")
    marker = _strict_json(marker_path.read_bytes(), "observe manifest marker")
    if (
        not isinstance(manifest, dict)
        or not isinstance(marker, dict)
        or marker.get("schema") != 1
        or marker.get("sha256") != _digest(manifest_raw)
    ):
        raise ValueError("observe manifest commit marker mismatch")
    if set(manifest) != {
        "schema",
        "producer_version",
        "binding",
        "build_hash",
        "config_id",
        "config_version",
        "reference_hash",
        "migration",
        "heartbeat_interval_seconds",
        "started_server",
    }:
        raise ValueError("observe manifest has unknown or missing fields")
    if manifest.get("schema") != SCHEMA or manifest.get("producer_version") != PRODUCER_VERSION:
        raise ValueError("observe manifest schema/producer mismatch")
    if not _binding_valid(manifest.get("binding")):
        raise ValueError("observe manifest binding invalid")
    for key in ("build_hash", "reference_hash"):
        if not _is_hex64(manifest.get(key)):
            raise ValueError(f"observe manifest {key} must be 64 lowercase hex")
    if not isinstance(manifest.get("config_id"), str) or not manifest["config_id"]:
        raise ValueError("observe manifest config id required")
    if not isinstance(manifest.get("config_version"), str) or not manifest["config_version"]:
        raise ValueError("observe manifest config version required")
    migration = _check_migration(manifest.get("migration"))
    interval = manifest.get("heartbeat_interval_seconds")
    if type(interval) is not int or not 60 <= interval <= 3600:
        raise ValueError("observe heartbeat interval must be 60..3600 seconds")
    if type(manifest.get("started_server")) is not int or manifest["started_server"] <= 0:
        raise ValueError("observe manifest started server epoch required")
    raw = records_path.read_bytes()
    if not raw or not raw.endswith(b"\n"):
        raise ValueError("observe records are empty or not newline terminated")
    raw_lines = raw.splitlines()
    records = []
    prev = "0" * 64
    last_server = 0
    # Session state machine (mirrors ObserveProducer): "closed" before
    # the first start and after every stop; "open" inside a session;
    # "gap_pending" after a gap. A gap does not close the session: a
    # mid-session operator gap may be followed by continuing
    # heartbeats (the overlapped day then cannot count as complete),
    # and a restart gap may be followed by a restarted start. A gap
    # may not follow another gap, and a chain ending in a gap is
    # refused. Equal server epochs are allowed: rollover/
    # accepted_setup are co-timed annotations at a coverage epoch, so
    # monotonicity is non-decreasing, not strictly increasing.
    session = "closed"
    for index, line in enumerate(raw_lines):
        record = _record_fields(_strict_json(line, "observe record"))
        if record["sequence"] != index + 1:
            raise ValueError("observe record sequence is not contiguous")
        if record["prev_sha256"] != prev:
            raise ValueError("observe record chain link mismatch")
        body = {k: v for k, v in record.items() if k != "sha256"}
        if _digest(_canonical(body)) != record["sha256"]:
            raise ValueError("observe record digest mismatch")
        if (
            record["binding"] != manifest["binding"]
            or record["build_hash"] != manifest["build_hash"]
            or record["config_id"] != manifest["config_id"]
            or record["config_version"] != manifest["config_version"]
            or record["reference_hash"] != manifest["reference_hash"]
            or record["migration"] != migration
        ):
            raise ValueError("observe record binding evidence differs from manifest")
        if record["server_epoch"] < last_server:
            raise ValueError("observe record server epoch moved backwards")
        kind = record["kind"]
        if kind == "start":
            if index == 0:
                if record.get("restarted") is not False:
                    raise ValueError("first observe record must be an initial start")
            elif record.get("restarted") is not True:
                raise ValueError(
                    "non-first observe start must be a resumed start (restarted: true)"
                )
            if session == "open":
                raise ValueError("observe start requires a closed session")
            session = "open"
        elif kind == "gap":
            if session != "open":
                raise ValueError("observe gap requires an open session")
            if records and record["gap_from_server"] != records[-1]["server_epoch"]:
                raise ValueError("observe gap is not anchored to the previous record epoch")
            session = "gap_pending"
        elif kind == "stop":
            if session not in ("open", "gap_pending"):
                raise ValueError("observe stop requires an open session")
            session = "closed"
        else:  # heartbeat, rollover, accepted_setup
            if session not in ("open", "gap_pending"):
                raise ValueError(f"observe {kind} requires an open session")
            session = "open"
        last_server = record["server_epoch"]
        prev = record["sha256"]
        records.append(record)
    if session == "gap_pending":
        raise ValueError("observe chain ends with a gap awaiting a restarted start")
    if records[0]["kind"] != "start" or records[0].get("restarted") is not False:
        raise ValueError("first observe record must be an initial start")
    if records[0]["server_epoch"] != manifest["started_server"]:
        raise ValueError("observe manifest started epoch differs from first record")
    return manifest, records


def _complete_days(records, interval):
    """Days whose coverage points satisfy the encoded completeness rule."""
    max_gap = 2 * interval + 60
    points = sorted(
        r["server_epoch"] for r in records if r["kind"] in ("start", "heartbeat", "stop")
    )
    gaps = [(r["gap_from_server"], r["gap_to_server"]) for r in records if r["kind"] == "gap"]
    complete = []
    if not points:
        return complete
    days = {epoch // DAY_SECONDS for epoch in points}
    for day in sorted(days):
        start, end = day * DAY_SECONDS, (day + 1) * DAY_SECONDS
        inside = [p for p in points if start <= p < end]
        if not inside:
            continue
        if inside[0] > start + DAY_EDGE_SECONDS or inside[-1] < end - DAY_EDGE_SECONDS:
            continue
        if any(inside[i + 1] - inside[i] > max_gap for i in range(len(inside) - 1)):
            continue
        if any(gap_from < end and gap_to > start for gap_from, gap_to in gaps):
            continue
        complete.append(day)
    return complete


def _result(status, reasons, details=None):
    return {"status": status, "reasons": list(reasons), "details": details or {}}


def evaluate_observe(root, expected):
    """Verify producer records and encoded coverage rules. Read-only.

    ``expected`` carries binding, build_hash, config_id, config_version,
    reference_hash, and migration identity. Any mismatch refuses.
    """
    try:
        if not isinstance(expected, dict):
            raise ValueError("observe expected identity must be an object")
        if not _binding_valid(expected.get("binding")):
            raise ValueError("observe expected binding invalid")
        for key in ("build_hash", "reference_hash"):
            if not _is_hex64(expected.get(key)):
                raise ValueError(f"observe expected {key} must be 64 lowercase hex")
        if not isinstance(expected.get("config_id"), str) or not expected["config_id"]:
            raise ValueError("observe expected config id required")
        if not isinstance(expected.get("config_version"), str) or not expected["config_version"]:
            raise ValueError("observe expected config version required")
        migration = _check_migration(expected.get("migration"))
        manifest, records = _verify_chain(root)
        if (
            manifest["binding"] != expected["binding"]
            or manifest["build_hash"] != expected["build_hash"]
            or manifest["config_id"] != expected["config_id"]
            or manifest["config_version"] != expected["config_version"]
            or manifest["reference_hash"] != expected["reference_hash"]
            or manifest["migration"] != migration
        ):
            raise ValueError("observe evidence identity differs from expected identity")
        complete = _complete_days(records, manifest["heartbeat_interval_seconds"])
        complete_set = set(complete)
        rollovers = [r for r in records if r["kind"] == "rollover"]
        setups = [r for r in records if r["kind"] == "accepted_setup"]
        setups_in_complete = [
            r for r in setups if (r["server_epoch"] // DAY_SECONDS) in complete_set
        ]
        details = {
            "record_count": len(records),
            "complete_days": [day * DAY_SECONDS for day in complete],
            "complete_day_count": len(complete),
            "rollover_count": len(rollovers),
            "accepted_setup_count": len(setups),
            "accepted_setup_in_complete_day_count": len(setups_in_complete),
            "first_server": records[0]["server_epoch"],
            "last_server": records[-1]["server_epoch"],
            "heartbeat_interval_seconds": manifest["heartbeat_interval_seconds"],
        }
        reasons = []
        if len(complete) < 2:
            reasons.append(f"only {len(complete)} complete server trading day(s); need at least 2")
        if not rollovers:
            reasons.append("no rollover record")
        if not setups_in_complete:
            if setups:
                reasons.append("accepted setup is not inside a complete server trading day")
            else:
                reasons.append("no accepted setup record")
        if reasons:
            return _result("failed", reasons, details)
        return _result("passed", [], details)
    except (ValueError, OSError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def evaluate_clock(clock_input, *, now_server=None):
    """Genuine S3 clock adapter: recompute proof, never trust a flag.

    ``clock_input`` must carry raw ``samples`` and ``clock_map``; a bare
    ``{"verified": true}`` has neither and refuses. When ``now_server``
    is given, the proof must still be unexpired at that server epoch.

    WARNING: callers MUST pass an integer ``now_server`` explicitly.
    ``now_server=None`` means no expiry check is performed by this
    function itself; only the two gated call sites -- ``certify()``
    and ``request_activation()`` -- enforce ``now_server``. A
    standalone ``evaluate_clock(now_server=None)`` call therefore
    still skips expiry, by design of this function's signature, and
    must not be relied on as an expiry gate on its own.
    """
    try:
        if not isinstance(clock_input, dict):
            raise ValueError("clock evidence must be an object")
        samples = clock_input.get("samples")
        clock_map = clock_input.get("clock_map")
        if not isinstance(samples, list) or not isinstance(clock_map, dict):
            raise ValueError("clock evidence requires raw samples and a clock map")
        proof = validate_clock_against_map(samples, clock_map)
        if now_server is not None:
            if type(now_server) is not int:
                raise ValueError("clock now_server must be an integer")
            if proof["expires_server"] <= now_server:
                raise ValueError("clock proof expired at certification server epoch")
        return _result(
            "passed",
            [],
            {
                "proof_id": proof["proof_id"],
                "map_id": proof["map_id"],
                "observed_server": proof["observed_server"],
                "expires_server": proof["expires_server"],
            },
        )
    except (ValueError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def evaluate_calendar(calendar_input, *, now_utc):
    """Genuine S3 calendar adapter: recompute week/windows/freshness.

    ``calendar_input`` must be a parsed calendar evidence object in the
    shape :func:`parse_calendar` returns. Week id, week span, event
    windows, and freshness at ``now_utc`` are recomputed; a bare
    coverage flag refuses. The week start must be a Monday at 00:00
    UTC. Parsed events carry no ``impact`` field: ``parse_calendar``
    only emits USD High events, and that filtering is re-checked
    here through the emitted shape itself -- each event must be
    exactly the ``parse_calendar`` event shape, its id must be the
    ``ff-usd-high-<event_utc>-<index>`` id that shape assigns only
    to USD High rows, and its window must be exactly that event's
    +/-120 s window clamped to the week. A crafted USD Medium/Low
    window, or any event with an extra field, cannot pass as a
    parsed USD High event without minting a conforming id: a
    hand-crafted event minting a
    ``ff-usd-high-<medium-event-utc>-<any digits>`` id with the
    matching +/-120 s window PASSES ``evaluate_calendar``, because
    the parsed shape (``{id, currency, from_utc, until_utc}``, no
    impact field) carries no impact to re-derive from, and the id
    suffix is unchecked (only prefix + event epoch checked). That
    id-minting is operator forgery outside the adapter trust
    boundary, not a certification bypass within it, and shape
    enforcement itself is met. Future hardening (not implemented
    here, documentation only): have ``evaluate_calendar`` take the
    raw feed body and call ``parse_calendar`` internally instead of
    trusting pre-parsed input.
    """
    try:
        if not isinstance(calendar_input, dict):
            raise ValueError("calendar evidence must be an object")
        if calendar_input.get("verified") is not True:
            raise ValueError("calendar evidence is not marked verified")
        from_utc = calendar_input.get("from_utc")
        until_utc = calendar_input.get("until_utc")
        verified_utc = calendar_input.get("verified_utc")
        if (
            type(from_utc) is not int
            or type(until_utc) is not int
            or type(verified_utc) is not int
            or until_utc != from_utc + 7 * DAY_SECONDS
            or not from_utc <= verified_utc < until_utc
        ):
            raise ValueError("calendar week span or verified time invalid")
        if datetime.fromtimestamp(from_utc, UTC).weekday() != 0:
            raise ValueError("calendar week start is not a Monday")
        if from_utc % DAY_SECONDS != 0:
            raise ValueError("calendar week start is not midnight UTC")
        monday = datetime.fromtimestamp(from_utc, UTC).strftime("%Y-%m-%d")
        if calendar_input.get("week_id") != "ff-week-" + monday:
            raise ValueError("calendar week id does not match its week start")
        if calendar_input.get("source_id") != CALENDAR_URL:
            raise ValueError("calendar source id mismatch")
        events = calendar_input.get("events")
        if not isinstance(events, list) or calendar_input.get("event_count") != len(events):
            raise ValueError("calendar event count mismatch")
        for event in events:
            if not isinstance(event, dict):
                raise ValueError("calendar event must be an object")
            if set(event) != {"id", "currency", "from_utc", "until_utc"}:
                raise ValueError("calendar event is not the parsed USD High event shape")
            # The row index suffix is the index in the raw feed rows,
            # not the position in the filtered event list, so only the
            # prefix and the event epoch are checked here.
            match = re.fullmatch(r"ff-usd-high-([0-9]+)-([0-9]+)", event.get("id") or "")
            if match is None:
                raise ValueError("calendar event id is not a parsed USD High event id")
            event_utc = int(match.group(1))
            if (
                event.get("currency") != "USD"
                or type(event.get("from_utc")) is not int
                or type(event.get("until_utc")) is not int
                or not from_utc <= event_utc < until_utc
                or event["from_utc"] != max(event_utc - 120, from_utc)
                or event["until_utc"] != min(event_utc + 120, until_utc)
            ):
                raise ValueError("calendar event window is not its parsed USD High window")
        if type(now_utc) is not int or not from_utc <= now_utc < until_utc:
            raise ValueError("calendar evidence is stale for the certification week")
        return _result(
            "passed",
            [],
            {
                "week_id": calendar_input["week_id"],
                "from_utc": from_utc,
                "until_utc": until_utc,
                "verified_utc": verified_utc,
                "event_count": len(events),
            },
        )
    except (ValueError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def evaluate_migration(root, artifact, *, now=None):
    """Genuine Task 14 adapter: journal-bound receipt, never self-declared."""
    try:
        from az03_native.migration import verify_native_commit

        receipt = verify_native_commit(root, artifact, now=now)
        return _result(
            "passed",
            [],
            {
                "commit_sequence": receipt["commit_sequence"],
                "commit_generation": receipt["commit_generation"],
                "owner_generation": receipt["owner_generation"],
                "journal_sequence": receipt["journal_sequence"],
                "state": receipt["state"],
                "mode": receipt["mode"],
            },
        )
    except (ValueError, OSError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def evaluate_monitor(root, binding, *, now):
    """Genuine monitor adapter: fresh valid snapshot + service status.

    Uses the read-only telemetry readers. A stale snapshot, a stale
    service status, event-tail errors, or a binding mismatch refuses;
    last-good display data is never presented as fresh evidence.
    """
    try:
        from az03_native.telemetry import read_events, read_service_status, read_snapshot

        snapshot = read_snapshot(root, binding, now)
        services = read_service_status(root, binding, now)
        events = read_events(root, limit=150, binding=binding)
        reasons = []
        if not snapshot["valid"] or snapshot["stale"] or snapshot["errors"]:
            reasons.append("monitor snapshot is invalid, stale, or has errors")
        if not services["valid"] or services["stale"] or services["errors"]:
            reasons.append("monitor service status is invalid, stale, or has errors")
        if events["errors"]:
            reasons.append("monitor event tail has errors")
        if reasons:
            return _result("failed", reasons, {})
        data = snapshot["data"]
        return _result(
            "passed",
            [],
            {
                "sequence": data.get("sequence"),
                "owner_generation": data.get("owner_generation"),
                "age_seconds": snapshot["age_seconds"],
            },
        )
    except (ValueError, OSError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


def evaluate_review(review, expected_files, *, now=None):
    """Genuine final-review adapter: identity, date, scope, verdict,
    signature presence, and exact source hashes reviewed.

    A missing, unsigned, or undated review refuses, as does any review
    whose source hashes differ from the current source closure. A bare
    ``{"reviewed": true}`` has none of these fields and refuses.
    Signature *presence* is checked here; cryptographic signature
    verification against a reviewer key is outstanding operator work
    and must not be claimed from this check alone.
    ``expected_files=None`` means no source closure is available to
    compare against (the caller has no passed sources gate); it is
    NOT a verification that the hashes are correct, and a
    certificate with a failed sources gate fails overall regardless.
    """
    try:
        if not isinstance(review, dict):
            raise ValueError("review must be an object")
        if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
            raise ValueError("review reviewer identity required")
        date_text = review.get("date")
        if not isinstance(date_text, str):
            raise ValueError("review date required")
        try:
            day = datetime.strptime(date_text, "%Y-%m-%d").replace(tzinfo=UTC)
        except ValueError as error:
            raise ValueError("review date must be YYYY-MM-DD") from error
        today = (now or datetime.now(UTC)).date()
        if day.date() > today:
            raise ValueError("review date is in the future")
        scope = review.get("scope")
        if isinstance(scope, str):
            scope_ok = bool(scope.strip())
        elif isinstance(scope, list):
            scope_ok = bool(scope) and all(isinstance(s, str) and s.strip() for s in scope)
        else:
            scope_ok = False
        if not scope_ok:
            raise ValueError("review scope required")
        if review.get("verdict") != "approved":
            raise ValueError("review verdict must be approved")
        if not isinstance(review.get("signature"), str) or not review["signature"].strip():
            raise ValueError("review signature required")
        hashes = review.get("source_hashes")
        if not isinstance(hashes, dict) or not hashes:
            raise ValueError("review source hashes required")
        if any(not _is_hex64(v) for v in hashes.values()):
            raise ValueError("review source hashes must be 64 lowercase hex")
        if expected_files is not None and hashes != expected_files:
            raise ValueError("review source hashes do not match current source closure")
        return _result(
            "passed",
            [],
            {"reviewer": review["reviewer"], "date": date_text, "files_reviewed": len(hashes)},
        )
    except (ValueError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})


class ObserveProducer:
    """Append-only producer for the format verified by :func:`_verify_chain`.

    On this VM this class is exercised only with test fixtures. In the
    MT5 lane the same record schema must be emitted by the native
    writer; the Python producer must never be pointed at a real
    account and its output must never be labelled real Observe evidence
    unless it was produced by that lane.
    """

    def __init__(self, root, manifest):
        self.root = Path(root)
        self.manifest = manifest
        self._records = None
        # Session state machine, mirroring _verify_chain: "closed"
        # before the first start and after every stop, "open" inside
        # a session, "gap_pending" after a gap awaiting its restart.
        self._session = "closed"

    @classmethod
    def create(
        cls,
        root,
        *,
        binding,
        build_hash,
        config_id,
        config_version,
        reference_hash,
        migration,
        heartbeat_interval_seconds=300,
    ):
        root = Path(root)
        if root.exists():
            raise ValueError("observe root already exists; open it instead of recreating")
        if not _binding_valid(binding):
            raise ValueError("observe binding invalid")
        for key, value in (("build_hash", build_hash), ("reference_hash", reference_hash)):
            if not _is_hex64(value):
                raise ValueError(f"observe {key} must be 64 lowercase hex")
        if not isinstance(config_id, str) or not config_id:
            raise ValueError("observe config id required")
        if not isinstance(config_version, str) or not config_version:
            raise ValueError("observe config version required")
        migration = _check_migration(migration)
        interval_ok = type(heartbeat_interval_seconds) is int
        interval_ok = interval_ok and 60 <= heartbeat_interval_seconds <= 3600
        if not interval_ok:
            raise ValueError("observe heartbeat interval must be 60..3600 seconds")
        root.mkdir(parents=True)
        manifest = {
            "schema": SCHEMA,
            "producer_version": PRODUCER_VERSION,
            "binding": dict(binding),
            "build_hash": build_hash,
            "config_id": config_id,
            "config_version": config_version,
            "reference_hash": reference_hash,
            "migration": migration,
            "heartbeat_interval_seconds": heartbeat_interval_seconds,
            "started_server": 0,
        }
        producer = cls(root, manifest)
        producer._manifest_written = False
        return producer

    @classmethod
    def open(cls, root, *, expected=None):
        root = Path(root)
        manifest, records = _verify_chain(root)
        if expected is not None:
            if not isinstance(expected, dict):
                raise ValueError("observe expected identity must be an object")
            if (
                manifest["binding"] != expected.get("binding")
                or manifest["build_hash"] != expected.get("build_hash")
                or manifest["config_id"] != expected.get("config_id")
                or manifest["config_version"] != expected.get("config_version")
                or manifest["reference_hash"] != expected.get("reference_hash")
                or manifest["migration"] != _check_migration(expected.get("migration"))
            ):
                raise ValueError("observe root identity differs from expected identity")
        producer = cls(root, manifest)
        producer._manifest_written = True
        producer._last = records[-1]
        last_kind = records[-1]["kind"]
        producer._session = (
            "closed" if last_kind == "stop" else "gap_pending" if last_kind == "gap" else "open"
        )
        return producer

    def _write_manifest(self):
        raw = _canonical(self.manifest)
        (self.root / "manifest.json").write_bytes(raw)
        marker = {"schema": 1, "sha256": _digest(raw)}
        (self.root / "manifest.commit.json").write_bytes(_canonical(marker))
        if not (self.root / "records.jsonl").exists():
            (self.root / "records.jsonl").write_bytes(b"")
        self._manifest_written = True

    def _append(self, kind, server_epoch, clock, extra=None, _resume_start=False):
        clock = _check_clock(clock, server_epoch)
        first_record = not getattr(self, "_manifest_written", False)
        if first_record:
            if kind != "start":
                raise ValueError("first observe record must be start")
            if self.manifest["started_server"] != 0:
                raise ValueError("observe producer already started")
            self.manifest["started_server"] = server_epoch
            self._write_manifest()
            prev = "0" * 64
            sequence = 1
            last_server = 0
        elif getattr(self, "_last", None) is not None:
            # Trusted writer fast path: the verifier re-checks the whole
            # chain on read, so the producer need not re-parse it per append.
            prev = self._last["sha256"]
            sequence = self._last["sequence"] + 1
            last_server = self._last["server_epoch"]
        else:
            _, records = _verify_chain(self.root)
            prev = records[-1]["sha256"]
            sequence = len(records) + 1
            last_server = records[-1]["server_epoch"]
            last_kind = records[-1]["kind"]
            self._session = (
                "closed" if last_kind == "stop" else "gap_pending" if last_kind == "gap" else "open"
            )
            self._last = records[-1]
        # Session state machine (mirrors _verify_chain). A non-first
        # start is refused here: only resume() may reopen a session,
        # and only as a restarted start from a closed or gap_pending
        # state. A gap requires an open session and moves to
        # gap_pending, from which coverage records may continue the
        # session or a resumed start may reopen it. Everything else
        # requires an open or gap_pending session, so a
        # heartbeat/rollover/accepted_setup/stop after a stop, and a
        # second stop, are all refused at write time.
        if not first_record and kind == "start":
            if not _resume_start:
                raise ValueError("observe start after the first record must use resume()")
            if self._session == "open":
                raise ValueError("observe start requires a closed session")
            if extra is None or extra.get("restarted") is not True:
                raise ValueError("resumed observe start requires restarted: true")
        elif not first_record and kind == "gap":
            if self._session != "open":
                raise ValueError("observe gap requires an open session")
        elif not first_record and self._session not in ("open", "gap_pending"):
            raise ValueError(f"observe {kind} requires an open session")
        if server_epoch < last_server:
            raise ValueError("observe server epoch moved backwards")
        record = {
            "schema": SCHEMA,
            "sequence": sequence,
            "kind": kind,
            "server_epoch": server_epoch,
            "binding": dict(self.manifest["binding"]),
            "build_hash": self.manifest["build_hash"],
            "config_id": self.manifest["config_id"],
            "config_version": self.manifest["config_version"],
            "reference_hash": self.manifest["reference_hash"],
            "migration": dict(self.manifest["migration"]),
            "clock_proof_id": clock["proof_id"],
            "clock_map_id": clock["map_id"],
            "clock_expires_server": clock["expires_server"],
            "prev_sha256": prev,
        }
        if extra:
            record.update(extra)
        record["sha256"] = _digest(_canonical(record))
        _record_fields(record)
        with (self.root / "records.jsonl").open("ab") as stream:
            stream.write(_canonical(record) + b"\n")
        self._last = record
        if kind == "start":
            self._session = "open"
        elif kind == "stop":
            self._session = "closed"
        elif kind == "gap":
            self._session = "gap_pending"
        else:  # heartbeat, rollover, accepted_setup: continue the session
            self._session = "open"
        return record

    def start(self, server_epoch, clock):
        return self._append("start", server_epoch, clock, {"restarted": False})

    def heartbeat(self, server_epoch, clock):
        if not getattr(self, "_manifest_written", False):
            raise ValueError("observe producer has not started")
        return self._append("heartbeat", server_epoch, clock)

    def stop(self, server_epoch, clock):
        return self._append("stop", server_epoch, clock)

    def record_gap(self, gap_from_server, gap_to_server, reason, clock):
        if type(gap_from_server) is not int or type(gap_to_server) is not int:
            raise ValueError("gap interval must be integer server epochs")
        last = getattr(self, "_last", None)
        if last is not None and gap_from_server != last["server_epoch"]:
            raise ValueError("observe gap is not anchored to the previous record epoch")
        return self._append(
            "gap",
            gap_to_server,
            clock,
            {
                "gap_from_server": gap_from_server,
                "gap_to_server": gap_to_server,
                "reason": reason,
            },
        )

    def record_rollover(self, server_epoch, clock):
        return self._append("rollover", server_epoch, clock)

    def record_accepted_setup(self, server_epoch, clock, setup_id):
        return self._append("accepted_setup", server_epoch, clock, {"setup_id": setup_id})

    def resume(self, server_epoch, clock):
        """Restart: record the unclosed gap, never silently fill it."""
        _, records = _verify_chain(self.root)
        last = records[-1]
        if last["kind"] != "stop":
            if server_epoch < last["server_epoch"]:
                raise ValueError("observe resume server epoch moved backwards")
            self.record_gap(last["server_epoch"], server_epoch, "restart_unclosed", clock)
        return self._append(
            "start", server_epoch, clock, {"restarted": True}, _resume_start=True
        )


def request_activation(certification, capability, *, now_server=None):
    """Separate explicit activation check. Pure: never mutates inputs.

    ``capability`` must name the exact operator action, the bound
    binary/config/reference/binding, a positive generation, and an
    expiry. Certification must already be ``passed`` with
    ``live_activation_allowed`` true. ``now_server`` is required and
    must be an integer: omitting it must not skip the expiry check,
    so an omitted or non-integer value refuses. This check alone does
    not make the MT5 EA live: the native Controller guard still
    refuses production Live until its replacement evidence path is
    verified on Windows/MT5.
    """
    reasons = []
    try:
        if not isinstance(certification, dict) or not isinstance(capability, dict):
            raise ValueError("certification and capability must be objects")
        if type(now_server) is not int:
            reasons.append("current server epoch (now_server) is required to check expiry")
        cert_ok = certification.get("status") == "passed"
        cert_ok = cert_ok and certification.get("live_activation_allowed") is True
        if not cert_ok:
            reasons.append("certification is not passed with live activation allowed")
        bindings = certification.get("artifact_bindings") or {}
        observation = bindings.get("observation") or {}
        if capability.get("operator_action") != "activate_live":
            reasons.append("explicit activate_live operator action required")
        if capability.get("operator_confirmed") is not True:
            reasons.append("explicit operator confirmation required")
        if not _binding_valid(capability.get("binding")):
            reasons.append("capability binding invalid")
        elif bindings.get("binding") is not None and capability["binding"] != bindings["binding"]:
            reasons.append("capability binding differs from certified binding")
        certified_build = bindings.get("build_hash")
        build_differs = certified_build is not None
        build_differs = build_differs and capability.get("build_hash") != certified_build
        if not _is_hex64(capability.get("build_hash")):
            reasons.append("capability build hash invalid")
        elif build_differs:
            reasons.append("capability build hash differs from certified")
        expected = observation.get("expected") or {}
        for key in ("config_id", "config_version", "reference_hash"):
            if expected and capability.get(key) != expected.get(key):
                reasons.append(f"capability {key} differs from certified observation identity")
        if type(capability.get("generation")) is not int or capability["generation"] <= 0:
            reasons.append("capability generation must be a positive integer")
        if type(capability.get("expires_server")) is not int:
            reasons.append("capability expiry must be a server epoch integer")
        elif type(now_server) is int and capability["expires_server"] <= now_server:
            reasons.append("capability expired at current server epoch")
        if reasons:
            return {"allowed": False, "reasons": reasons, "capability": None}
        return {
            "allowed": True,
            "reasons": [],
            "capability": {
                "operator_action": "activate_live",
                "binding": dict(capability["binding"]),
                "build_hash": capability["build_hash"],
                "config_id": capability.get("config_id"),
                "config_version": capability.get("config_version"),
                "reference_hash": capability.get("reference_hash"),
                "generation": capability["generation"],
                "expires_server": capability["expires_server"],
            },
        }
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        return {"allowed": False, "reasons": [str(error)], "capability": None}
