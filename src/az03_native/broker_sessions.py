"""Task 15 (broker_trading_days): broker/symbol session evidence adapter.

A calendar-day heartbeat does NOT prove a trading day, and neither does a
caller Boolean, a caller-supplied day list, or a Mon-Fri/weekend guess.
This module verifies broker-observed session evidence produced by the
native writer in ``mt5/Include/AZ03/BrokerSessions.mqh``. It is a
read-only verifier: it never accepts a bare flag and never trusts the
producer's verdict. Every check below is recomputed from the evidence
files themselves.

Native evidence format (directory ``broker_sessions/``):

* ``manifest.json`` -- schema ``az03-broker-sessions-v1``, producer
  version, binding, build hash, config id/version, reference hash, and
  migration commit identity (the same identity the Observe bundle
  carries). ``manifest.commit.json`` is
  ``{"schema": 1, "sha256": <sha256 of manifest.json>}``.
* ``records.jsonl`` -- one canonical JSON record per completed server
  day, chained exactly like Observe records: ``sha256`` is SHA-256 of
  the canonical JSON of the record without the ``sha256`` field, and
  ``prev_sha256`` is the previous record's ``sha256`` (``"0" * 64``
  for the first record).

One record carries, for one broker-local server day:

* ``day_start_server`` -- the broker server epoch of that day's local
  midnight, as computed natively from ``TimeTradeServer`` time via
  ``TimeToStruct``/``StructToTime`` (never machine UTC).
* ``weekday`` / ``date`` -- the broker-local weekday (MQL5
  ``day_of_week``: 0 is Sunday) and local date string recorded by the
  producer. These are LABELS, not evidence: the adapter checks only
  that they parse and are in range. It cannot re-derive broker-local
  weekday/date from an epoch without the broker's timezone rule, so
  the trading-day verdict never depends on them. A weekend is
  detected because the broker reports no trade sessions for it, not
  because the label says Saturday.
* ``trade_sessions`` / ``quote_sessions`` -- the windows returned by
  the broker itself via ``SymbolInfoSessionTrade`` /
  ``SymbolInfoSessionQuote`` for that weekday, each as
  ``{"index", "raw_from", "raw_to", "start_server", "end_server"}``.
  ``raw_from``/``raw_to`` are the datetimes exactly as returned by
  the broker API; ``start_server``/``end_server`` are the producer's
  canonical absolute server epochs for that day: the time-of-day of
  each raw value applied to ``day_start_server``, plus 86400 s on the
  end when the end would otherwise not exceed the start (an overnight
  session). The adapter recomputes this canonicalization from the raw
  values and refuses any record whose canonical epochs are
  inconsistent with its raw values, even with a recomputed hash
  chain. A fully consistent re-write (raw values and canonical
  epochs moved together, chain recomputed) within the coverage
  tolerances is indistinguishable from genuine evidence; see the
  authenticity limit below.
* ``tick_first_server`` / ``tick_last_server`` / ``tick_count`` --
  the first/last broker tick server epochs the native writer observed
  for that day (from ``SymbolInfoTick``) and how many ticks it counted.
  ``null``/``null``/``0`` when the writer saw no tick that day.
  A full holiday closure has no ticks; a weekend normally has neither
  sessions nor ticks.
* ``captured_server`` -- the ``TimeTradeServer`` epoch at which the
  native writer finalized the day record, with the same S3 clock
  evidence fields Observe records carry (``clock_proof_id``,
  ``clock_map_id``, ``clock_expires_server`` with the 600 s window).

Bounds (all fail closed):

* at most 31 day records, at most 8 sessions per kind per day, at most
  32*86400 s from the first to the last day start, at most 256 KiB of
  session records, at most 64 KiB of manifest, sessions at most 86400 s
  long, day records strictly increasing in ``day_start_server``.
* a day record may only be finalized after its sessions end (and, for
  a session-less day, after 82800 s past its start, the shortest
  possible broker-local day under a DST shift).
* evidence must not be captured in the future relative to the
  certification server epoch, and must be certified within 90 days of
  its newest capture; older evidence is stale for certification.

Verification algorithm (:func:`evaluate_broker_sessions`):

1. Re-verify the session manifest/marker/chain (hashes, sequence,
   identity against ``expected`` and against the Observe manifest).
2. Re-verify the Observe chain itself and take its coverage points
   (``start``/``heartbeat``/``stop`` epochs) and its gap intervals.
3. A day counts as a verified broker trading day only when ALL hold:
   it has at least one trade session; every trade session is covered
   by the union of that day's quote sessions; every trade session is
   covered by Observe points (first point within 1800 s of the session
   start, last point within 1800 s of the session end, no internal
   coverage gap larger than ``2 * heartbeat_interval + 60`` s, no
   Observe gap overlapping the session); and broker ticks span the
   day's trade sessions (first tick within 1800 s of the first session
   start, last tick within 1800 s of the last session end, capped at
   the day boundary for an overnight session tail).
4. The gate passes only with at least 2 verified trading days and at
   least 1 accepted setup whose server epoch lies inside a verified
   trading day's trade session window.

What this gate cannot prove (stated plainly): it verifies integrity,
internal consistency, Observe coverage, and tick span of the supplied
bundle; it cannot prove the bundle itself came from the real broker,
because no verifier can distinguish a faithfully recorded broker
session from a fabricated one without an independent broker feed.
Authenticity rests on the native lane running against the real bound
broker account, which is why the session identity must equal the
Observe/migration/monitor identity. In particular, a consistent
within-tolerance window shift (raw and canonical values moved
together, chain recomputed; +900 s passes, +3600 s fails only on
tick span, not on window authentication) is a special case of this
limit, not a separate bypass; the shipped tamper test covers only
the canonical-inconsistent case. A one-off holiday that the broker
still reports as a normal weekly session AND that still shows ticks
and heartbeats is indistinguishable from a trading day by this data
alone; a closure that removes sessions, removes ticks, or interrupts
coverage fails here. The native writer is not compiled or run on
Linux, so no native result is claimed from this module.
"""

import re
from datetime import datetime
from pathlib import Path

from az03_native.observe import (
    DAY_SECONDS,
    _binding_valid,
    _canonical,
    _check_clock,
    _check_migration,
    _digest,
    _is_hex64,
    _strict_json,
    _verify_chain,
)
from az03_native.service_contracts import certify_operating_coverage

SCHEMA = "az03-broker-sessions-v1"
PRODUCER_VERSION = "az03-broker-sessions-producer-v1"
MAX_DAYS = 31
MAX_SESSIONS_PER_DAY_PER_KIND = 8
MAX_SPAN_SECONDS = 32 * DAY_SECONDS
MAX_RECORDS_BYTES = 262144
MAX_MANIFEST_BYTES = 65536
MAX_SESSION_SECONDS = DAY_SECONDS
MIN_DAY_FINALIZE_SECONDS = 82800
SESSION_EDGE_SECONDS = 1800
TICK_EDGE_SECONDS = 1800
MAX_CERTIFICATION_AGE_SECONDS = 90 * DAY_SECONDS
MIN_TRADING_DAYS = 2
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")


def _result(status, reasons, details=None):
    return {"status": status, "reasons": list(reasons), "details": details or {}}


def _second_of_day(raw):
    return raw % DAY_SECONDS


def _canonical_session(day_start, raw_from, raw_to):
    """Absolute session epochs for one broker day, recomputed from raw values."""
    start = day_start + _second_of_day(raw_from)
    end = day_start + _second_of_day(raw_to)
    if end <= start:
        end += DAY_SECONDS
    return start, end


def _check_sessions(value, day_start, kind):
    if not isinstance(value, list) or len(value) > MAX_SESSIONS_PER_DAY_PER_KIND:
        raise ValueError(f"{kind} sessions must be a list of at most 8 windows")
    sessions = []
    for position, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != {
            "index", "raw_from", "raw_to", "start_server", "end_server",
        }:
            raise ValueError(f"{kind} session requires index/raw/canonical epochs only")
        if item["index"] != position:
            raise ValueError(f"{kind} session indexes must be contiguous from 0")
        for key in ("raw_from", "raw_to"):
            if type(item[key]) is not int or not 0 <= item[key] < 2**53:
                raise ValueError(f"{kind} session raw epoch must be a non-negative integer")
        start, end = _canonical_session(day_start, item["raw_from"], item["raw_to"])
        if item["start_server"] != start or item["end_server"] != end:
            raise ValueError(f"{kind} session canonical epochs differ from raw broker values")
        if not 0 < end - start <= MAX_SESSION_SECONDS:
            raise ValueError(f"{kind} session duration must be positive and at most 86400s")
        if sessions and start < sessions[-1]["end_server"]:
            raise ValueError(f"{kind} sessions must not overlap")
        sessions.append(dict(item))
    return sessions


def _record_fields(record):
    if not isinstance(record, dict):
        raise ValueError("broker session record must be an object")
    required = {
        "schema", "sequence", "day_start_server", "weekday", "date", "binding",
        "build_hash", "config_id", "config_version", "reference_hash", "migration",
        "captured_server", "trade_sessions", "quote_sessions", "tick_first_server",
        "tick_last_server", "tick_count", "clock_proof_id", "clock_map_id",
        "clock_expires_server", "prev_sha256", "sha256",
    }
    if record.get("schema") != SCHEMA:
        raise ValueError("broker session record schema mismatch")
    if type(record.get("sequence")) is not int or record["sequence"] <= 0:
        raise ValueError("broker session record sequence must be a positive integer")
    if type(record.get("day_start_server")) is not int or record["day_start_server"] <= 0:
        raise ValueError("broker session day start must be a positive integer")
    if record["day_start_server"] % DAY_SECONDS or record["day_start_server"] >= 2**53:
        raise ValueError("broker session day start must be a server-calendar midnight")
    if type(record.get("weekday")) is not int or not 0 <= record["weekday"] <= 6:
        raise ValueError("broker session weekday must be 0..6")
    date = record.get("date")
    if not isinstance(date, str) or _DATE.fullmatch(date) is None:
        raise ValueError("broker session date must be YYYY-MM-DD")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError as error:
        raise ValueError("broker session date is not a real calendar date") from error
    if not _binding_valid(record.get("binding")):
        raise ValueError("broker session record binding invalid")
    for key in ("build_hash", "reference_hash"):
        if not _is_hex64(record.get(key)):
            raise ValueError(f"broker session record {key} must be 64 lowercase hex")
    if not isinstance(record.get("config_id"), str) or not record["config_id"]:
        raise ValueError("broker session record config id required")
    if not isinstance(record.get("config_version"), str) or not record["config_version"]:
        raise ValueError("broker session record config version required")
    if not _is_hex64(record.get("prev_sha256")) or not _is_hex64(record.get("sha256")):
        raise ValueError("broker session record chain hashes must be 64 lowercase hex")
    _check_migration(record["migration"])
    if type(record.get("captured_server")) is not int or record["captured_server"] <= 0:
        raise ValueError("broker session captured server epoch required")
    _check_clock(
        {
            "proof_id": record["clock_proof_id"],
            "map_id": record["clock_map_id"],
            "expires_server": record["clock_expires_server"],
        },
        record["captured_server"],
    )
    day_start = record["day_start_server"]
    trade = _check_sessions(record["trade_sessions"], day_start, "trade")
    quote = _check_sessions(record["quote_sessions"], day_start, "quote")
    count = record["tick_count"]
    first, last = record["tick_first_server"], record["tick_last_server"]
    if type(count) is not int or count < 0:
        raise ValueError("broker session tick count must be a non-negative integer")
    if count == 0:
        if first is not None or last is not None:
            raise ValueError("broker session with no ticks must carry null tick epochs")
    else:
        if (
            type(first) is not int
            or type(last) is not int
            or not day_start <= first <= last < day_start + DAY_SECONDS
        ):
            raise ValueError("broker session tick span must lie inside its server day")
    if set(record) != required:
        raise ValueError("broker session record has unknown or missing fields")
    captured = record["captured_server"]
    if captured < day_start + MIN_DAY_FINALIZE_SECONDS:
        raise ValueError("broker session day record was finalized before the day ended")
    for session in trade + quote:
        if captured < session["end_server"]:
            raise ValueError("broker session day record was finalized before a session ended")
    return record, trade, quote


def _verify_sessions_chain(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("broker sessions root is not a directory")
    manifest_path = root / "manifest.json"
    marker_path = root / "manifest.commit.json"
    records_path = root / "records.jsonl"
    if not manifest_path.is_file() or not marker_path.is_file() or not records_path.is_file():
        raise ValueError("broker sessions manifest, commit marker, or records file missing")
    manifest_raw = manifest_path.read_bytes()
    if len(manifest_raw) > MAX_MANIFEST_BYTES:
        raise ValueError("broker sessions manifest exceeds 64 KiB")
    manifest = _strict_json(manifest_raw, "broker sessions manifest")
    marker = _strict_json(marker_path.read_bytes(), "broker sessions manifest marker")
    if (
        not isinstance(manifest, dict)
        or not isinstance(marker, dict)
        or marker.get("schema") != 1
        or marker.get("sha256") != _digest(manifest_raw)
    ):
        raise ValueError("broker sessions manifest commit marker mismatch")
    if set(manifest) != {
        "schema", "producer_version", "binding", "build_hash", "config_id",
        "config_version", "reference_hash", "migration",
    }:
        raise ValueError("broker sessions manifest has unknown or missing fields")
    if manifest.get("schema") != SCHEMA or manifest.get("producer_version") != PRODUCER_VERSION:
        raise ValueError("broker sessions manifest schema/producer mismatch")
    if not _binding_valid(manifest.get("binding")):
        raise ValueError("broker sessions manifest binding invalid")
    for key in ("build_hash", "reference_hash"):
        if not _is_hex64(manifest.get(key)):
            raise ValueError(f"broker sessions manifest {key} must be 64 lowercase hex")
    if not isinstance(manifest.get("config_id"), str) or not manifest["config_id"]:
        raise ValueError("broker sessions manifest config id required")
    if not isinstance(manifest.get("config_version"), str) or not manifest["config_version"]:
        raise ValueError("broker sessions manifest config version required")
    migration = _check_migration(manifest.get("migration"))
    raw = records_path.read_bytes()
    if len(raw) > MAX_RECORDS_BYTES:
        raise ValueError("broker sessions records exceed 256 KiB")
    if not raw or not raw.endswith(b"\n"):
        raise ValueError("broker sessions records are empty or not newline terminated")
    records = []
    prev = "0" * 64
    last_day = 0
    for index, line in enumerate(raw.splitlines()):
        record, trade, quote = _record_fields(_strict_json(line, "broker session record"))
        if record["sequence"] != index + 1:
            raise ValueError("broker session record sequence is not contiguous")
        if record["prev_sha256"] != prev:
            raise ValueError("broker session record chain link mismatch")
        body = {k: v for k, v in record.items() if k != "sha256"}
        if _digest(_canonical(body)) != record["sha256"]:
            raise ValueError("broker session record digest mismatch")
        if (
            record["binding"] != manifest["binding"]
            or record["build_hash"] != manifest["build_hash"]
            or record["config_id"] != manifest["config_id"]
            or record["config_version"] != manifest["config_version"]
            or record["reference_hash"] != manifest["reference_hash"]
            or record["migration"] != migration
        ):
            raise ValueError("broker session record binding evidence differs from manifest")
        if record["day_start_server"] <= last_day:
            raise ValueError("broker session day starts must strictly increase")
        last_day = record["day_start_server"]
        prev = record["sha256"]
        records.append((record, trade, quote))
    if len(records) > MAX_DAYS:
        raise ValueError("broker sessions evidence exceeds 31 day records")
    if records[-1][0]["day_start_server"] - records[0][0]["day_start_server"] > MAX_SPAN_SECONDS:
        raise ValueError("broker sessions evidence spans more than 32 days")
    return manifest, records


def _covered_by_union(start, end, windows):
    """True when [start, end] lies inside the union of merged windows."""
    merged = []
    for window in sorted(windows):
        if merged and window[0] <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], window[1])
        else:
            merged.append([window[0], window[1]])
    return any(low <= start and end <= high for low, high in merged)


def _session_covered(start, end, points, gaps, max_gap):
    """Observe coverage of one trade session window, mirroring calendar days."""
    inside = [p for p in points if start <= p <= end]
    if not inside:
        return "no Observe coverage inside trade session"
    if inside[0] > start + SESSION_EDGE_SECONDS:
        return "Observe coverage starts too late inside trade session"
    if inside[-1] < end - SESSION_EDGE_SECONDS:
        return "Observe coverage ends too early inside trade session"
    if any(inside[i + 1] - inside[i] > max_gap for i in range(len(inside) - 1)):
        return "Observe coverage gap inside trade session"
    if any(gap_from < end and gap_to > start for gap_from, gap_to in gaps):
        return "Observe gap overlaps trade session"
    return None


def session_operating_coverage_accepted(coverage, evidence, *, store=None, lineages=None):
    """Task 2 Task C evidence gate, broker-day-shaped (ROUND14 Task 5).

    A broker trading day's operating coverage is certified by the same
    shared gate as Observe coverage: lease-v1 evidence with a proof head
    covering every row reference AND a bound store/lineage replay to
    that exact coverage. Without store/lineages it fails closed.
    Historical v1 evidence refuses, so a day qualified under the old
    clock never becomes operating-qualified by relabelling. Clock gaps
    are handled separately by ``_session_covered``: a gap overlapping
    the session still disqualifies the day even when this gate accepts.
    """
    accepted, reasons = certify_operating_coverage(
        coverage, evidence, store=store, lineages=lineages)
    return accepted, reasons


def evaluate_broker_sessions(sessions_root, observe_root, expected, *, now_server):
    """Verify broker session evidence against Observe coverage. Read-only.

    ``expected`` carries binding, build_hash, config_id, config_version,
    reference_hash, and migration identity. Any mismatch refuses. A bare
    Boolean, a caller-supplied day list, or a weekday guess has none of
    the files this adapter re-reads and refuses. Passing proves at least
    2 broker trading days with full session coverage plus an accepted
    setup inside a verified trading day; it does not prove the bundle
    came from the real broker (see the module docstring).
    """
    try:
        if type(now_server) is not int:
            raise ValueError("broker sessions now_server must be an integer server epoch")
        if not isinstance(expected, dict):
            raise ValueError("broker sessions expected identity must be an object")
        if not _binding_valid(expected.get("binding")):
            raise ValueError("broker sessions expected binding invalid")
        for key in ("build_hash", "reference_hash"):
            if not _is_hex64(expected.get(key)):
                raise ValueError(f"broker sessions expected {key} must be 64 lowercase hex")
        if not isinstance(expected.get("config_id"), str) or not expected["config_id"]:
            raise ValueError("broker sessions expected config id required")
        if not isinstance(expected.get("config_version"), str) or not expected["config_version"]:
            raise ValueError("broker sessions expected config version required")
        migration = _check_migration(expected.get("migration"))
        if sessions_root is None or observe_root is None:
            raise ValueError("broker sessions and observe roots are required")
        manifest, day_records = _verify_sessions_chain(sessions_root)
        if (
            manifest["binding"] != expected["binding"]
            or manifest["build_hash"] != expected["build_hash"]
            or manifest["config_id"] != expected["config_id"]
            or manifest["config_version"] != expected["config_version"]
            or manifest["reference_hash"] != expected["reference_hash"]
            or manifest["migration"] != migration
        ):
            raise ValueError("broker sessions evidence identity differs from expected identity")
        observe_manifest, observe_records = _verify_chain(observe_root)
        if (
            observe_manifest["binding"] != expected["binding"]
            or observe_manifest["build_hash"] != expected["build_hash"]
            or observe_manifest["config_id"] != expected["config_id"]
            or observe_manifest["config_version"] != expected["config_version"]
            or observe_manifest["reference_hash"] != expected["reference_hash"]
            or observe_manifest["migration"] != migration
        ):
            raise ValueError("observe evidence identity differs from expected identity")
        interval = observe_manifest["heartbeat_interval_seconds"]
        max_gap = 2 * interval + 60
        points = sorted(
            r["server_epoch"] for r in observe_records
            if r["kind"] in ("start", "heartbeat", "stop")
        )
        gaps = []
        for index, record in enumerate(observe_records):
            if record["kind"] != "gap":
                continue
            gap_to = record["gap_to_server"]
            for following in observe_records[index + 1:]:
                if following["kind"] in ("start", "heartbeat", "stop"):
                    gap_to = following["server_epoch"]
                    break
            gaps.append((record["gap_from_server"], gap_to))
        captured = [record["captured_server"] for record, _, _ in day_records]
        if max(captured) > now_server:
            raise ValueError("broker sessions evidence captured after certification server epoch")
        if now_server - max(captured) > MAX_CERTIFICATION_AGE_SECONDS:
            raise ValueError("broker sessions evidence is stale for certification")
        days = []
        verified = []
        for record, trade, quote in day_records:
            day_start = record["day_start_server"]
            reasons = []
            if not trade:
                reasons.append("broker reports no trade session for this day")
            else:
                quote_windows = [(s["start_server"], s["end_server"]) for s in quote]
                for session in trade:
                    start, end = session["start_server"], session["end_server"]
                    if not _covered_by_union(start, end, quote_windows):
                        reasons.append("trade session is not covered by broker quote sessions")
                        break
                for session in trade:
                    problem = _session_covered(
                        session["start_server"], session["end_server"], points, gaps, max_gap,
                    )
                    if problem is not None:
                        reasons.append(problem)
                        break
                first_start = min(s["start_server"] for s in trade)
                last_end = max(s["end_server"] for s in trade)
                tick_horizon = min(last_end, day_start + DAY_SECONDS)
                if (
                    record["tick_count"] <= 0
                    or record["tick_first_server"] > first_start + TICK_EDGE_SECONDS
                    or record["tick_last_server"] < tick_horizon - TICK_EDGE_SECONDS
                ):
                    reasons.append("broker tick span does not cover the trade sessions")
            days.append({
                "day_start_server": day_start,
                "weekday": record["weekday"],
                "date": record["date"],
                "trade_session_count": len(trade),
                "quote_session_count": len(quote),
                "tick_count": record["tick_count"],
                "verified": not reasons,
                "reasons": reasons,
            })
            if not reasons:
                verified.append((record, trade))
        trading_days = [record["day_start_server"] for record, _ in verified]
        setups = [r for r in observe_records if r["kind"] == "accepted_setup"]
        setups_in_trading_day = [
            r for r in setups
            if any(
                session["start_server"] <= r["server_epoch"] <= session["end_server"]
                for _, trade in verified for session in trade
            )
        ]
        details = {
            "identity": {key: manifest[key] for key in (
                "binding", "build_hash", "config_id", "config_version",
                "reference_hash", "migration",
            )},
            "record_count": len(day_records),
            "days": days,
            "trading_days": trading_days,
            "trading_day_count": len(trading_days),
            "accepted_setup_count": len(setups),
            "accepted_setup_in_trading_day_count": len(setups_in_trading_day),
            "first_captured_server": min(captured),
            "last_captured_server": max(captured),
            "heartbeat_interval_seconds": interval,
        }
        reasons = []
        if len(trading_days) < MIN_TRADING_DAYS:
            reasons.append(
                f"only {len(trading_days)} verified broker trading day(s); need at least 2",
            )
        if not setups_in_trading_day:
            if setups:
                reasons.append("accepted setup is not inside a verified broker trading day")
            else:
                reasons.append("no accepted setup record")
        if reasons:
            return _result("failed", reasons, details)
        return _result("passed", [], details)
    except (ValueError, OSError, TypeError, KeyError) as error:
        return _result("failed", [str(error)], {})
