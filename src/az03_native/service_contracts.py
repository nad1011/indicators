"""AZ03 native service wire mirrors and retired prototypes — S3 freeze.

NATIVE IS AUTHORITATIVE. The MQL5 files under mt5/Include/AZ03/Services/
and mt5/Include/AZ03/ServiceInputs.mqh define the frozen wire contracts;
nothing in this module is native runtime evidence and nothing here may be
cited as a second contract.

ALIGNED MIRRORS (tests in tests/test_az03_native_service_s3.py prove the
mirror against the native source and by round-trip):
- parse_calendar / validate_clock / validate_clock_against_map mirror
  Calendar.mqh and ClockEvidence.mqh (explicit-offset ISO dates with
  ASCII decimal digits only, current UTC week coverage, USD High rows
  inside the week only (out-of-week rows skipped, never clamped into
  a truncated in-week window) with +/-2 minute windows clamped to the
  week, currency exactly A-Z, two independent references, cached/slow/
  skew refusal, 600 second clock expiry, provisioned-map agreement
  within 2 seconds, and the AZMapTime map-validity checks: verified
  map with non-empty id/map_version/evidence id, valid non-overlapping
  covering row intervals, offset range, and mapped result inside the
  row interval).
- encode_service_snapshot / encode_service_bin / decode_service_bin mirror
  AZServiceCode in ServiceInputs.mqh field-for-field and the
  AZReadCommittedBinary wrapper ("az03-service-v1", length, lowercase hex,
  SHA-256, "COMMITTED").
- checkpoint_save / checkpoint_load mirror the loop's service-state.json
  envelope (exact schema/sha256/state_json keys, schema 1, SHA-256 of
  the body) and its exact 23-field body with per-field types and the
  256-event bound, as in native LoadCheckpoint. One native check has
  no mirror context and is therefore shape-only here: the checkpoint
  binding must match the loop binding in native Configure, while this
  mirror only checks the binding object shape (exactly server/login/
  symbol/magic, all strings). select_action mirrors the loop's fair cycle
  (collecting clock pair first, otherwise delivery -> clock -> calendar,
  at most one bounded request per iteration).

RETIRED PROTOTYPE-ONLY (kept only so pre-S3 S1 tests still import; do not
use as contract evidence): Outbox and telegram_text are in-memory stubs
that predate the native disk outbox and the native Telegram renderer.
Native Outbox.mqh (durable receipts, restart, 15-minute expiry, audited
rejection) and Telegram.mqh (proof-gated Vietnamese labels, 4096 cap) are
authoritative and differ from these stubs by design.
"""

import hashlib
import json
import re
import struct
from datetime import UTC, datetime

CALENDAR_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
CLOCK_SOURCE_ID = "cloudflare_trace+google_generate_204"
CLOCK_SOURCE_VERSION = "az03-clock-v1"


def redact_endpoint(endpoint: str) -> str:
    """Replace the Telegram bot token segment with [REDACTED]."""
    match = re.search(r"(/bot)[^/]+", endpoint)
    if not match:
        return endpoint
    return endpoint[: match.end(1)] + "[REDACTED]" + endpoint[match.end():]


def backoff_seconds(attempts: int, retry_after: int = 0) -> int:
    if retry_after > 0:
        return retry_after
    backoff = 1
    for _ in range(1, min(attempts, 7)):
        backoff = min(backoff * 2, 60)
    return backoff


def parse_credentials(text: str) -> dict:
    """Parse key=value credential text. Unknown/malformed lines fail.

    Callers must keep the previous credential set on failure; this
    function never mutates a stored set, it only returns a new one.
    """
    result = {}
    for line in text.splitlines():
        if "=" not in line:
            raise ValueError("service_credentials_malformed")
        key, value = line.split("=", 1)
        if key not in {"server", "login", "symbol", "magic", "bot_username", "chat_ref", "token"}:
            raise ValueError("service_credentials_malformed")
        result[key] = value
    required = {"server", "login", "bot_username", "chat_ref", "token"}
    if not required.issubset(result):
        raise ValueError("service_credentials_incomplete")
    return result


def binding_matches(a: dict, b: dict) -> bool:
    return all(a.get(k) == b.get(k) for k in ("server", "login", "symbol", "magic"))


class Outbox:
    """RETIRED prototype-only; native Outbox.mqh is authoritative.

    Legacy in-memory example; no persistence or native restart evidence.
    """

    def __init__(self):
        self.records = {}
        self.baseline_set = False

    def set_baseline(self):
        self.baseline_set = True

    def enqueue(self, record: dict) -> bool:
        if not self.baseline_set:
            raise ValueError("service_outbox_baseline")
        event_id = record.get("event_id")
        if not event_id:
            raise ValueError("service_outbox_malformed")
        if event_id in self.records:
            return True  # same-object duplicate only
        item = dict(
            record, status="pending", attempts=0,
            next_retry_server=record.get("created_server", 0),
        )
        self.records[event_id] = item
        return True

    def ack(self, event_id: str, status: str, now: int) -> dict:
        if event_id not in self.records:
            raise ValueError("service_outbox_unknown")
        item = self.records[event_id]
        if status == "sent":
            item["status"] = "sent"
        elif status == "rejected":
            item["status"] = "rejected"
        elif status == "uncertain":
            item["status"] = "uncertain"
            item["attempts"] += 1
            item["next_retry_server"] = now + backoff_seconds(item["attempts"])
        else:
            raise ValueError("service_outbox_status")
        return item

    def expire_old(self, now: int) -> list:
        expired = []
        for item in self.records.values():
            if item["status"] == "pending" and now - item.get("created_server", 0) > 900:
                item["status"] = "expired"
                expired.append(item["event_id"])
        return expired

    def status_summary(self) -> dict:
        summary = {"pending": 0, "sent": 0, "failed": 0, "uncertain": 0}
        for item in self.records.values():
            if item["status"] == "rejected":
                summary["failed"] += 1
            elif item["status"] in summary:
                summary[item["status"]] += 1
        return summary


def telegram_text(event_name: str, event_id: str) -> str:
    """RETIRED prototype-only; native Telegram.mqh is authoritative."""
    if event_name == "entry_rejected":
        raise ValueError("service_telegram_rejected")
    if not event_name:
        raise ValueError("service_telegram_event")
    return (event_name + ": " + event_id)[:4096]


def telegram_delivery_ok(http_status: int, body: str) -> bool:
    """Wire check: Telegram ok/result and exact positive signed-64 message ID."""
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    try:
        payload = json.loads(body, object_pairs_hook=unique_object)
    except (ValueError, TypeError):
        return False
    if (http_status != 200 or type(payload) is not dict
            or payload.get("ok") is not True or type(payload.get("result")) is not dict):
        return False
    message_id = payload["result"].get("message_id")
    return type(message_id) is int and 0 < message_id <= 9223372036854775807


class CalendarError(ValueError):
    """Calendar refusal; .status is 'empty' for an empty export, else 'failed'."""

    def __init__(self, code: str, status: str = "failed"):
        super().__init__(code)
        self.code = code
        self.status = status


def _is_ascii_digits(text: str) -> bool:
    """Native AZDigits: ASCII 0-9 only (Python isdigit/int accept Unicode digits)."""
    return len(text) > 0 and all("0" <= ch <= "9" for ch in text)


def _iso_to_utc(text: str) -> int:
    """Strict explicit-offset ISO-8601 to UTC epoch; timezone-less refused."""
    if type(text) is not str or len(text) not in (20, 25):
        raise CalendarError("service_calendar_timezone")
    if text[4] != "-" or text[7] != "-" or text[10] != "T" or text[13] != ":" or text[16] != ":":
        raise CalendarError("service_calendar_timezone")
    digits = text[0:4] + text[5:7] + text[8:10] + text[11:13] + text[14:16] + text[17:19]
    if not _is_ascii_digits(digits):
        raise CalendarError("service_calendar_timezone")
    year, month, day = int(text[0:4]), int(text[5:7]), int(text[8:10])
    hour, minute, second = int(text[11:13]), int(text[14:16]), int(text[17:19])
    if len(text) == 20:
        if text[19] != "Z":
            raise CalendarError("service_calendar_timezone")
        offset = 0
    else:
        if text[19] not in ("+", "-") or text[22] != ":":
            raise CalendarError("service_calendar_timezone")
        off_digits = text[20:22] + text[23:25]
        if not _is_ascii_digits(off_digits):
            raise CalendarError("service_calendar_timezone")
        off_hours, off_minutes = int(text[20:22]), int(text[23:25])
        if off_hours > 14 or off_minutes > 59 or (off_hours == 14 and off_minutes != 0):
            raise CalendarError("service_calendar_timezone")
        offset = off_hours * 3600 + off_minutes * 60
        if text[19] == "-":
            offset = -offset
    try:
        if second == 60:  # leap second, as accepted by the native parser
            base = datetime(year, month, day, hour, minute, 59, tzinfo=UTC)
            return int(base.timestamp()) + 1 - offset
        local = datetime(year, month, day, hour, minute, second, tzinfo=UTC)
    except ValueError:
        raise CalendarError("service_calendar_timezone") from None
    return int(local.timestamp()) - offset


def _week_monday(utc_epoch: int) -> int:
    days = utc_epoch // 86400
    dow_monday0 = (days + 3) % 7
    return (days - dow_monday0) * 86400


def parse_calendar(body: str, verified_utc: int, *, status: int = 200) -> dict:
    """Aligned mirror of AZParseCalendar in Calendar.mqh."""
    if status != 200:
        raise CalendarError("service_calendar_http")

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result

    try:
        rows = json.loads(body, object_pairs_hook=unique_object)
    except (ValueError, TypeError):
        raise CalendarError("service_calendar_malformed") from None
    if type(rows) is not list:
        raise CalendarError("service_calendar_malformed")
    monday = _week_monday(verified_utc)
    week_end = monday + 604800
    week_id = "ff-week-" + datetime.fromtimestamp(monday, UTC).strftime("%Y-%m-%d")
    if not rows:
        raise CalendarError("service_calendar_coverage", status="empty")
    if len(rows) > 10000:
        raise CalendarError("service_calendar_malformed")
    covered = False
    events = []
    for index, row in enumerate(rows):
        if type(row) is not dict or not set(row).issubset(
                {"title", "country", "date", "impact", "forecast", "previous"}):
            raise CalendarError("service_calendar_malformed")
        if not all(k in row for k in ("country", "date", "impact")):
            raise CalendarError("service_calendar_malformed")
        country, impact = row["country"], row["impact"]
        if (type(country) is not str or len(country) != 3
                or not all("A" <= ch <= "Z" for ch in country)):
            raise CalendarError("service_calendar_currency")
        if impact not in ("High", "Medium", "Low", "Holiday"):
            raise CalendarError("service_calendar_impact")
        event_utc = _iso_to_utc(row["date"])
        if monday <= event_utc < week_end:
            covered = True
        if country == "USD" and impact == "High":
            # Skip out-of-week rows before clamping (native Calendar.mqh):
            # a row up to 120 s outside the week must not become a
            # truncated in-week window, and it must not consume the cap.
            if not monday <= event_utc < week_end:
                continue
            if len(events) >= 256:
                raise CalendarError("service_calendar_malformed")
            start, end = max(event_utc - 120, monday), min(event_utc + 120, week_end)
            if start < end:
                events.append({"id": f"ff-usd-high-{event_utc}-{index}", "currency": "USD",
                               "from_utc": start, "until_utc": end})
    if not covered:
        raise CalendarError("service_calendar_coverage")
    return {"verified": True, "week_id": week_id, "source_id": CALENDAR_URL,
            "from_utc": monday, "until_utc": week_end, "verified_utc": verified_utc,
            "events": events, "event_count": len(events)}


def _sample_epochs(sample: dict) -> tuple:
    local_msc = sample.get("local_msc")
    reference_msc = sample.get("reference_msc")
    server_epoch = sample.get("server_epoch", local_msc // 1000 if local_msc else 0)
    reference_utc = sample.get("reference_utc", reference_msc // 1000 if reference_msc else 0)
    if local_msc is None:
        local_msc = server_epoch * 1000
    if reference_msc is None:
        reference_msc = reference_utc * 1000
    return server_epoch, reference_utc, local_msc, reference_msc


def validate_clock(samples: list) -> dict:
    """Aligned mirror of AZValidateClock in ClockEvidence.mqh."""
    if len(samples) < 2:
        raise ValueError("service_clock_source")
    sources = set()
    midpoints = []
    for sample in samples:
        source = sample.get("source")
        if source not in ("cloudflare_trace", "google_generate_204"):
            raise ValueError("service_clock_source")
        sources.add(source)
        if sample.get("cached"):
            raise ValueError("service_clock_cached")
        duration = sample.get("duration_msc", 0)
        if duration < 0 or duration > 3000:
            raise ValueError("service_clock_slow")
        server_epoch, reference_utc, local_msc, reference_msc = _sample_epochs(sample)
        if server_epoch <= 0 or reference_utc <= 0 or local_msc <= 0 or reference_msc <= 0:
            raise ValueError("service_clock_empty")
        midpoints.append((local_msc + reference_msc) // 2)
    if sources != {"cloudflare_trace", "google_generate_204"}:
        raise ValueError("service_clock_source")
    if max(midpoints) - min(midpoints) > 2000:
        raise ValueError("service_clock_skew")
    _, _, _, first_reference = _sample_epochs(samples[0])
    return {"verified": True, "verified_msc": first_reference,
            "expires_msc": first_reference + 600000,
            "source": CLOCK_SOURCE_ID, "source_id": CLOCK_SOURCE_ID,
            "source_version": CLOCK_SOURCE_VERSION}


def _map_time(server_epoch: int, clock_map: dict) -> int:
    """Mirror of AZMapTime in Clock.mqh: map validity, one covering row,
    and a mapped result inside that row's UTC interval."""
    if (not isinstance(clock_map, dict) or not clock_map.get("verified")
            or not clock_map.get("id") or not clock_map.get("map_version")):
        raise ValueError("clock_unverified")
    evidence_id = clock_map.get("evidence_id")
    if isinstance(evidence_id, (tuple, list)):
        evidence_present = len(evidence_id) >= 2 and bool(evidence_id[0]) and bool(evidence_id[1])
    else:
        evidence_present = isinstance(evidence_id, str) and len(evidence_id) > 0
    if not evidence_present:
        raise ValueError("clock_unverified")
    rows = clock_map.get("rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError("clock_unavailable")
    covering = None
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("clock_invalid")
        fields = ("server_from", "server_until", "utc_from", "utc_until", "offset_seconds")
        if any(type(row.get(field)) is not int for field in fields):
            raise ValueError("clock_invalid")
        epochs = (row["server_from"], row["server_until"], row["utc_from"], row["utc_until"])
        if any(epoch < 0 or epoch > 32535215999 for epoch in epochs):
            raise ValueError("clock_invalid")
        if (row["server_from"] >= row["server_until"] or row["utc_from"] >= row["utc_until"]
                or row["offset_seconds"] < -86400 or row["offset_seconds"] > 86400
                or not row.get("provenance") or not row.get("version")
                or row["server_from"] - row["offset_seconds"] != row["utc_from"]
                or row["server_until"] - row["offset_seconds"] != row["utc_until"]):
            raise ValueError("clock_invalid")
        if row["server_from"] <= server_epoch < row["server_until"]:
            if covering is not None:
                raise ValueError("clock_ambiguous")
            covering = row
    if covering is None:
        raise ValueError("clock_unavailable")
    mapped = server_epoch - covering["offset_seconds"]
    if (not covering["utc_from"] <= mapped < covering["utc_until"]
            or mapped < 0 or mapped > 32535215999):
        raise ValueError("clock_invalid")
    return mapped


def validate_clock_against_map(samples: list, clock_map: dict) -> dict:
    """Aligned mirror of AZValidateClockAgainstMap in ClockEvidence.mqh,
    including the AZMapTime validity checks in _map_time above."""
    evidence = validate_clock(samples)
    observed = 0
    for sample in samples:
        server_epoch, reference_utc, _, _ = _sample_epochs(sample)
        mapped = _map_time(server_epoch, clock_map)
        if abs(mapped - reference_utc) > 2:
            raise ValueError("service_clock_skew")
        observed = max(observed, server_epoch)
    evidence.update({"observed_server": observed, "expires_server": observed + 600,
                     "proof_id": f"az03-clock-{observed}-{clock_map['id']}",
                     "map_id": clock_map["id"], "map_version": clock_map["map_version"],
                     "offset_seconds": clock_map["offset_seconds"]})
    return evidence


# --- BinaryIO mirror (CAZBinaryIO in BinaryIO.mqh) and AZServiceCode mirror ---

def _b_text(value) -> bytes:
    if value is None:
        return struct.pack("<i", -1)
    encoded = value.encode("utf-8")
    if len(encoded) > 1048576:
        raise ValueError("binary_text_too_long")
    return struct.pack("<i", len(encoded)) + encoded


def _b_int(value: int) -> bytes:
    return struct.pack("<i", value)


def _b_long(value: int) -> bytes:
    return struct.pack("<q", value)


def _b_bool(value: bool) -> bytes:
    return struct.pack("<i", 1 if value else 0)


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def _take(self, size: int) -> bytes:
        if self.pos + size > len(self.data):
            raise ValueError("binary_truncated")
        chunk, self.pos = self.data[self.pos:self.pos + size], self.pos + size
        return chunk

    def integer(self) -> int:
        return struct.unpack("<i", self._take(4))[0]

    def long(self) -> int:
        return struct.unpack("<q", self._take(8))[0]

    def boolean(self) -> bool:
        value = self.integer()
        if value not in (0, 1):
            raise ValueError("binary_bool")
        return value == 1

    def text(self):
        size = self.integer()
        if size == -1:
            return None
        if size < 0 or size > 1048576:
            raise ValueError("binary_text_size")
        return self._take(size).decode("utf-8")

    def end(self):
        if self.pos != len(self.data):
            raise ValueError("binary_trailing")


def _enc_binding(binding: dict) -> bytes:
    return b"".join(_b_text(binding[k]) for k in ("server", "login", "symbol", "magic"))


def _dec_binding(reader: _Reader) -> dict:
    return {k: reader.text() for k in ("server", "login", "symbol", "magic")}


def _enc_optional_text(optional) -> bytes:
    present, value = optional
    return _b_bool(present) + (_b_text(value) if present else b"")


def _dec_optional_text(reader: _Reader):
    if reader.boolean():
        return (True, reader.text())
    return (False, "")


def _enc_envelope(envelope: dict) -> bytes:
    return (_b_text(envelope["version"]) + _b_text(envelope["kind"])
            + _b_text(envelope["time_basis"]) + _enc_binding(envelope["binding"])
            + _enc_optional_text(envelope["utc"]))


def _dec_envelope(reader: _Reader) -> dict:
    return {"version": reader.text(), "kind": reader.text(), "time_basis": reader.text(),
            "binding": _dec_binding(reader), "utc": _dec_optional_text(reader)}


def _enc_clock_row(row: dict) -> bytes:
    return (_b_long(row["server_from"]) + _b_long(row["server_until"])
            + _b_long(row["utc_from"]) + _b_long(row["utc_until"])
            + _b_int(row["offset_seconds"]) + _b_text(row["provenance"]) + _b_text(row["version"]))


def _dec_clock_row(reader: _Reader) -> dict:
    return {"server_from": reader.long(), "server_until": reader.long(),
            "utc_from": reader.long(), "utc_until": reader.long(),
            "offset_seconds": reader.integer(), "provenance": reader.text(),
            "version": reader.text()}


def _enc_ny_row(row: dict) -> bytes:
    return (_b_long(row["utc_from"]) + _b_long(row["utc_until"])
            + _b_int(row["offset_seconds"]) + _b_text(row["provenance"]) + _b_text(row["version"]))


def _dec_ny_row(reader: _Reader) -> dict:
    return {"utc_from": reader.long(), "utc_until": reader.long(),
            "offset_seconds": reader.integer(), "provenance": reader.text(),
            "version": reader.text()}


def _enc_clock_map(clock_map: dict) -> bytes:
    out = (_enc_envelope(clock_map["envelope"]) + _b_text(clock_map["id"])
           + _b_long(clock_map["server_from"]) + _b_long(clock_map["server_until"])
           + _b_int(clock_map["offset_seconds"]) + _b_bool(clock_map["verified"])
           + _enc_optional_text(clock_map["evidence_id"]) + _b_text(clock_map["map_version"]))
    out += _b_int(len(clock_map["rows"])) + b"".join(
        _enc_clock_row(r) for r in clock_map["rows"])
    out += _b_int(len(clock_map["ny_rows"])) + b"".join(
        _enc_ny_row(r) for r in clock_map["ny_rows"])
    return out


def _dec_clock_map(reader: _Reader) -> dict:
    clock_map = {"envelope": _dec_envelope(reader), "id": reader.text(),
                 "server_from": reader.long(), "server_until": reader.long(),
                 "offset_seconds": reader.integer(), "verified": reader.boolean(),
                 "evidence_id": _dec_optional_text(reader), "map_version": reader.text()}
    count = reader.integer()
    clock_map["rows"] = [_dec_clock_row(reader) for _ in range(count)]
    count = reader.integer()
    clock_map["ny_rows"] = [_dec_ny_row(reader) for _ in range(count)]
    return clock_map


def encode_service_snapshot(snapshot: dict) -> bytes:
    """Field order is AZServiceCode in ServiceInputs.mqh, verbatim."""
    calendar = snapshot["calendar"]
    out = (_enc_binding(snapshot["binding"]) + _b_text(snapshot["id"])
           + _b_long(snapshot["sequence"]) + _b_long(snapshot["produced_server"])
           + _b_long(snapshot["expires_server"]) + _b_text(snapshot["clock_status"])
           + _b_text(snapshot["calendar_status"]) + _enc_clock_map(snapshot["clock"])
           + _enc_binding(calendar["binding"]) + _b_text(calendar["id"])
           + _b_text(calendar["source_id"]) + _b_long(calendar["from_utc"])
           + _b_long(calendar["until_utc"]))
    out += _b_int(len(calendar["events"]))
    for event in calendar["events"]:
        out += (_b_text(event["id"]) + _b_text(event["currency"])
                + _b_long(event["from_utc"]) + _b_long(event["until_utc"]))
    out += (_b_text(snapshot["clock_proof_id"]) + _b_text(snapshot["clock_source_id"])
            + _b_text(snapshot["clock_source_version"]) + _b_text(snapshot["config_id"])
            + _b_text(snapshot["config_version"]) + _b_long(snapshot["clock_observed_server"])
            + _b_long(snapshot["clock_expires_server"]))
    return out


def decode_service_snapshot(data: bytes) -> dict:
    reader = _Reader(data)
    snapshot = {"binding": _dec_binding(reader), "id": reader.text(),
                "sequence": reader.long(), "produced_server": reader.long(),
                "expires_server": reader.long(), "clock_status": reader.text(),
                "calendar_status": reader.text(), "clock": _dec_clock_map(reader)}
    calendar = {"binding": _dec_binding(reader), "id": reader.text(),
                "source_id": reader.text(), "from_utc": reader.long(),
                "until_utc": reader.long()}
    count = reader.integer()
    calendar["events"] = [{"id": reader.text(), "currency": reader.text(),
                           "from_utc": reader.long(), "until_utc": reader.long()}
                          for _ in range(count)]
    snapshot["calendar"] = calendar
    snapshot.update({"clock_proof_id": reader.text(), "clock_source_id": reader.text(),
                     "clock_source_version": reader.text(), "config_id": reader.text(),
                     "config_version": reader.text(),
                     "clock_observed_server": reader.long(),
                     "clock_expires_server": reader.long()})
    reader.end()
    return snapshot


def encode_service_bin(snapshot: dict) -> bytes:
    """AZReadCommittedBinary wrapper for format 'az03-service-v1'."""
    payload = encode_service_snapshot(snapshot)
    digest = hashlib.sha256(payload).hexdigest()
    return (_b_text("az03-service-v1") + _b_int(len(payload)) + _b_text(payload.hex())
            + _b_text(digest) + _b_text("COMMITTED"))


def decode_service_bin(data: bytes) -> dict:
    """Verify the wrapper, then decode the snapshot; any mismatch fails."""
    reader = _Reader(data)
    if reader.text() != "az03-service-v1":
        raise ValueError("service_bin_format")
    size = reader.integer()
    if size <= 0 or size > 1048576:
        raise ValueError("service_bin_size")
    hex_payload = reader.text()
    if len(hex_payload) != size * 2:
        raise ValueError("service_bin_hex")
    try:
        payload = bytes.fromhex(hex_payload)
    except ValueError:
        raise ValueError("service_bin_hex") from None
    if payload.hex() != hex_payload:
        raise ValueError("service_bin_hex")
    digest = reader.text()
    if digest != hashlib.sha256(payload).hexdigest():
        raise ValueError("service_bin_checksum")
    if reader.text() != "COMMITTED":
        raise ValueError("service_bin_marker")
    reader.end()
    return decode_service_snapshot(payload)


def checkpoint_save(state: dict) -> str:
    """Loop service-state.json envelope: {schema:1, sha256, state_json}."""
    body = json.dumps(state, separators=(",", ":"), ensure_ascii=False)
    return json.dumps({"schema": 1, "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                       "state_json": body}, separators=(",", ":"), ensure_ascii=False)


_CHECKPOINT_INT_FIELDS = {
    "sequence", "produced_server", "expires_server", "next_calendar_server",
    "next_clock_server", "next_config_server", "calendar_from_utc",
    "calendar_until_utc", "calendar_verified_utc", "calendar_server_at_fetch",
    "clock_observed_server", "clock_expires_server",
}
_CHECKPOINT_STR_FIELDS = {
    "digest", "config_id", "config_version", "calendar_id", "calendar_source_id",
    "calendar_status", "clock_status", "clock_proof_id", "clock_map_digest",
}
_CHECKPOINT_FIELDS = (
    _CHECKPOINT_INT_FIELDS | _CHECKPOINT_STR_FIELDS | {"binding", "calendar_events"}
)


def checkpoint_load(envelope_text: str) -> dict:
    """Mirror of native LoadCheckpoint: exact envelope keys, schema 1,
    SHA-256 of the body, exact 23-field body, per-field types, a
    non-negative sequence, and at most 256 calendar events with exact
    event keys/types. The native binding-match against the loop binding
    has no mirror context, so the binding is shape-checked only."""
    try:
        envelope = json.loads(envelope_text)
        body = envelope["state_json"]
    except (ValueError, TypeError, KeyError, AttributeError):
        raise ValueError("service_state_corrupt") from None
    if (not isinstance(envelope, dict) or set(envelope) != {"schema", "sha256", "state_json"}
            or not isinstance(body, str) or envelope.get("schema") != 1
            or envelope.get("sha256") != hashlib.sha256(body.encode("utf-8")).hexdigest()):
        raise ValueError("service_state_corrupt")
    try:
        state = json.loads(body)
    except (ValueError, TypeError):
        raise ValueError("service_state_corrupt") from None
    if not isinstance(state, dict) or set(state) != _CHECKPOINT_FIELDS:
        raise ValueError("service_state_corrupt")
    if any(type(state[field]) is not int for field in _CHECKPOINT_INT_FIELDS):
        raise ValueError("service_state_corrupt")
    if any(type(state[field]) is not str for field in _CHECKPOINT_STR_FIELDS):
        raise ValueError("service_state_corrupt")
    if state["sequence"] < 0:
        raise ValueError("service_state_corrupt")
    binding = state["binding"]
    if (not isinstance(binding, dict) or set(binding) != {"server", "login", "symbol", "magic"}
            or any(type(binding[field]) is not str for field in binding)):
        raise ValueError("service_state_corrupt")
    events = state["calendar_events"]
    if not isinstance(events, list) or len(events) > 256:
        raise ValueError("service_state_corrupt")
    for event in events:
        if (not isinstance(event, dict)
                or set(event) != {"id", "currency", "from_utc", "until_utc"}
                or type(event["id"]) is not str or type(event["currency"]) is not str
                or type(event["from_utc"]) is not int or type(event["until_utc"]) is not int):
            raise ValueError("service_state_corrupt")
    return state


def select_action(*, collecting: bool, due_delivery: bool, due_clock: bool,
                  due_calendar: bool, last_served: str) -> str:
    """Fair loop selection mirror: collecting pair first, else the cycle
    delivery -> clock -> calendar starting after the last served kind."""
    if collecting:
        return "clock"
    cycle = ["delivery", "clock", "calendar"]
    due = {"delivery": due_delivery, "clock": due_clock, "calendar": due_calendar}
    start = cycle.index(last_served) + 1 if last_served in cycle else 0
    for offset in range(3):
        kind = cycle[(start + offset) % 3]
        if due[kind]:
            return kind
    return "idle"
