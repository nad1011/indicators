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
import secrets
import struct
import time
import uuid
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

    def octets(self, maximum: int) -> bytes:
        size = self.integer()
        if size < 0 or size > maximum:
            raise ValueError("operating_record_size")
        return self._take(size)

    def end(self):
        if self.pos != len(self.data):
            raise ValueError("binary_trailing")


def _enc_binding(binding: dict) -> bytes:
    return b"".join(_b_text(binding[k]) for k in ("server", "login", "symbol", "magic"))


def _dec_binding(reader: _Reader) -> dict:
    return {k: reader.text() for k in ("server", "login", "symbol", "magic")}


def _enc_optional_text(optional) -> bytes:
    # ROUND16 Section A (F2 resolution) — CANONICAL encoding, byte-identical
    # to native AZStateCodeAZOptionalText (StateCodec.mqh, UNCHANGED):
    # Bool(present) AND Text(value) are ALWAYS emitted, so an absent
    # optional is Bool(false) + Text("") = 8 zero bytes, never a bare Bool.
    # The native struct default is present=false, value="", so canonical
    # absent bytes are exactly the native default-absent bytes. Present
    # bytes are unchanged from the old Python encoder.
    present, value = optional
    return _b_bool(present) + _b_text(value)


def _dec_optional_text(reader: _Reader):
    # Canonical decoder: always consume the Text, matching native.
    # A present=False value is preserved verbatim (native struct semantics);
    # canonical producers always write "" for absent, so (False, "") is the
    # canonical absent value and round-trips byte-identically.
    if reader.boolean():
        return (True, reader.text())
    return (False, reader.text())


def _enc_optional_text_legacy(optional) -> bytes:
    # LEGACY Python-only format (pre-ROUND16): Bool(present) plus Text
    # ONLY when present. Preserved ONLY so old Python-encoded sidecars
    # remain decodable (see _dec_optional_text_legacy). No production
    # encoder path uses this: it is NOT native-decodable when absent
    # (a native decode reads the following field's bytes as a Text
    # length), so legacy bytes must be migrated by legacy-decode then
    # canonical re-encode, never sent to native as-is.
    present, value = optional
    return _b_bool(present) + (_b_text(value) if present else b"")


def _dec_optional_text_legacy(reader: _Reader):
    # Legacy decoder: consumes no Text bytes when absent, matching the
    # old Python encoder. Only valid on a stream produced by the legacy
    # encoder (see decode_clock_map_legacy); applying it to canonical
    # bytes misaligns every following field.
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


def _enc_envelope_legacy(envelope: dict) -> bytes:
    return (_b_text(envelope["version"]) + _b_text(envelope["kind"])
            + _b_text(envelope["time_basis"]) + _enc_binding(envelope["binding"])
            + _enc_optional_text_legacy(envelope["utc"]))


def _dec_envelope_legacy(reader: _Reader) -> dict:
    return {"version": reader.text(), "kind": reader.text(), "time_basis": reader.text(),
            "binding": _dec_binding(reader), "utc": _dec_optional_text_legacy(reader)}


def _enc_clock_map_legacy(clock_map: dict) -> bytes:
    out = (_enc_envelope_legacy(clock_map["envelope"]) + _b_text(clock_map["id"])
           + _b_long(clock_map["server_from"]) + _b_long(clock_map["server_until"])
           + _b_int(clock_map["offset_seconds"]) + _b_bool(clock_map["verified"])
           + _enc_optional_text_legacy(clock_map["evidence_id"])
           + _b_text(clock_map["map_version"]))
    out += _b_int(len(clock_map["rows"])) + b"".join(
        _enc_clock_row(r) for r in clock_map["rows"])
    out += _b_int(len(clock_map["ny_rows"])) + b"".join(
        _enc_ny_row(r) for r in clock_map["ny_rows"])
    return out


def _dec_clock_map_legacy(reader: _Reader) -> dict:
    clock_map = {"envelope": _dec_envelope_legacy(reader), "id": reader.text(),
                 "server_from": reader.long(), "server_until": reader.long(),
                 "offset_seconds": reader.integer(), "verified": reader.boolean(),
                 "evidence_id": _dec_optional_text_legacy(reader), "map_version": reader.text()}
    count = reader.integer()
    clock_map["rows"] = [_dec_clock_row(reader) for _ in range(count)]
    count = reader.integer()
    clock_map["ny_rows"] = [_dec_ny_row(reader) for _ in range(count)]
    return clock_map


def encode_clock_map(clock_map: dict) -> bytes:
    """Canonical (native-identical) clock-map bytes. See _enc_optional_text."""
    return _enc_clock_map(clock_map)


def decode_clock_map(data: bytes) -> dict:
    """Canonical clock-map decode; trailing bytes are refused (binary_trailing)."""
    reader = _Reader(data)
    clock_map = _dec_clock_map(reader)
    reader.end()
    return clock_map


def encode_clock_map_legacy(clock_map: dict) -> bytes:
    """Legacy Python-only clock-map bytes (absent optionals omit Text).

    Decodable only by decode_clock_map_legacy / the old Python decoder;
    NOT native-decodable when any optional is absent. Kept so retained
    old Python sidecars can be read and migrated (legacy decode, then
    canonical re-encode), never for new cross-language bytes."""
    return _enc_clock_map_legacy(clock_map)


def decode_clock_map_legacy(data: bytes) -> dict:
    """Legacy Python-only clock-map decode; trailing bytes are refused."""
    reader = _Reader(data)
    clock_map = _dec_clock_map_legacy(reader)
    reader.end()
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


# --- OPERATING CLOCK (approved design 2026-10-30, option 2) ---
# Python mirror of mt5/Include/AZ03/OperatingClock.mqh, ServiceInputs.mqh
# (service-v2 codec) and Services/ClockEvidence.mqh (lease acquisition).
# NATIVE IS AUTHORITATIVE. Nothing here grants operating capability, Live
# authority, or a release; native Accept/Confirm/runtime checks are the
# gate. Old az03-clock-v1 evidence never certifies operating coverage:
# the lease source version is az03-clock-lease-v1 and the service wrapper
# is az03-service-v2. Fixed policy limits are 600/300/3000 and are not
# operator-tunable.

LEASE_MAX_SECONDS = 600
RENEW_SECONDS = 300
FAILURE_RETRY_SECONDS = 60
MAX_OBSERVATION_GAP_MSC = 3000
MAX_QUOTE_STALE_MSC = 3000
MAX_OFFSET_DISAGREEMENT_MSC = 2000
CLOCK_LEASE_SOURCE_VERSION = "az03-clock-lease-v1"
SERVICE_WRAPPER_V2 = "az03-service-v2"
CANDIDATE_OFFSETS = (7200, 10800)
PROOF_BATCH_MAX_RECORDS = 256
PROOF_RECORD_MAX_BYTES = 65536
PROOF_MAX_RECORDS = 1048576
PROOF_MAX_BYTES = 1073741824
COVERAGE_MAX_ROWS = 512
PROOF_BATCH_WRAPPER = "az03-clock-proof-batch-v2"
PROOF_HEAD_WRAPPER = "az03-clock-proof-head-v2"
STATE_TRAILER_MAGIC = b"AZ03-OPERATING-TRAILER-V1"
STATE_TRAILER_FORMAT = "az03-state-operating-trailer-v1"


def _b_double(value: float) -> bytes:
    return struct.pack("<d", float(value))


def _reader_double(reader: _Reader) -> float:
    return struct.unpack("<d", reader._take(8))[0]


def _is_hex64(value) -> bool:
    return type(value) is str and len(value) == 64 and all(
        ch in "0123456789abcdef" for ch in value)


def _require_fields(value: dict, fields, where: str):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError(f"operating_{where}_fields")


def _enc_lease_policy(policy: dict) -> bytes:
    return (_enc_binding(policy["binding"]) + _b_text(policy["id"])
            + _b_text(policy["config_id"]) + _b_text(policy["config_version"])
            + _b_text(policy["build_hash"]) + _b_text(policy["reference_hash"])
            + _b_text(policy["historical_digest"]) + _b_long(policy["generation"])
            + _b_int(policy["offset_seconds"]) + _b_int(policy["max_lease_seconds"])
            + _b_int(policy["renew_seconds"]) + _b_int(policy["max_observation_gap_msc"])
            + _b_bool(policy["confirmed"]))


def _dec_lease_policy(reader: _Reader) -> dict:
    return {"binding": _dec_binding(reader), "id": reader.text(),
            "config_id": reader.text(), "config_version": reader.text(),
            "build_hash": reader.text(), "reference_hash": reader.text(),
            "historical_digest": reader.text(), "generation": reader.long(),
            "offset_seconds": reader.integer(), "max_lease_seconds": reader.integer(),
            "renew_seconds": reader.integer(),
            "max_observation_gap_msc": reader.integer(),
            "confirmed": reader.boolean()}


def _enc_lease(lease: dict) -> bytes:
    return (_enc_binding(lease["binding"]) + _b_text(lease["id"])
            + _b_text(lease["policy_id"]) + _b_text(lease["historical_digest"])
            + _b_text(lease["source_id"]) + _b_text(lease["source_version"])
            + _b_text(lease["previous_digest"]) + _b_text(lease["service_instance"])
            + _b_text(lease["consumer_instance"]) + _b_text(lease["challenge_nonce"])
            + _b_long(lease["policy_generation"]) + _b_long(lease["sequence"])
            + _b_long(lease["observed_server"]) + _b_long(lease["observed_utc"])
            + _b_long(lease["expires_server"]) + _b_long(lease["expires_utc"])
            + _b_long(lease["pair_uptime_msc"]) + _b_int(lease["offset_seconds"])
            + _b_text(lease["cloudflare_sample_digest"])
            + _b_text(lease["google_sample_digest"])
            + _b_text(lease["quote_sample_digest"]))


def _dec_lease(reader: _Reader) -> dict:
    return {"binding": _dec_binding(reader), "id": reader.text(),
            "policy_id": reader.text(), "historical_digest": reader.text(),
            "source_id": reader.text(), "source_version": reader.text(),
            "previous_digest": reader.text(), "service_instance": reader.text(),
            "consumer_instance": reader.text(), "challenge_nonce": reader.text(),
            "policy_generation": reader.long(), "sequence": reader.long(),
            "observed_server": reader.long(), "observed_utc": reader.long(),
            "expires_server": reader.long(), "expires_utc": reader.long(),
            "pair_uptime_msc": reader.long(), "offset_seconds": reader.integer(),
            "cloudflare_sample_digest": reader.text(),
            "google_sample_digest": reader.text(),
            "quote_sample_digest": reader.text()}


def _enc_coverage(coverage: dict) -> bytes:
    out = (_enc_binding(coverage["binding"]) + _b_text(coverage["historical_digest"])
           + _b_text(coverage["previous_digest"]) + _b_text(coverage["digest"])
           + _b_long(coverage["policy_generation"]) + _b_long(coverage["sequence"]))
    out += _b_int(len(coverage["rows"])) + b"".join(
        _enc_clock_row(r) for r in coverage["rows"])
    out += _b_int(len(coverage["row_proof_records"])) + b"".join(
        _b_long(v) for v in coverage["row_proof_records"])
    out += _b_int(len(coverage["proof_chain_digests"])) + b"".join(
        _b_text(v) for v in coverage["proof_chain_digests"])
    return out


def _dec_coverage(reader: _Reader) -> dict:
    coverage = {"binding": _dec_binding(reader), "historical_digest": reader.text(),
                "previous_digest": reader.text(), "digest": reader.text(),
                "policy_generation": reader.long(), "sequence": reader.long()}
    count = reader.integer()
    coverage["rows"] = [_dec_clock_row(reader) for _ in range(count)]
    count = reader.integer()
    coverage["row_proof_records"] = [reader.long() for _ in range(count)]
    count = reader.integer()
    coverage["proof_chain_digests"] = [reader.text() for _ in range(count)]
    return coverage


def _enc_proof_head_fields(head: dict) -> bytes:
    return (_enc_binding(head["binding"]) + _b_long(head["first_sequence"])
            + _b_long(head["last_sequence"]) + _b_text(head["last_digest"])
            + _b_text(head["last_batch_name"]) + _b_text(head["last_batch_sha256"])
            + _b_long(head["retained_record_count"])
            + _b_long(head["retained_byte_count"]))


def _enc_proof_head(head: dict) -> bytes:
    return _enc_proof_head_fields(head) + _b_text(head["manifest_digest"])


def _dec_proof_head(reader: _Reader) -> dict:
    return {"binding": _dec_binding(reader), "first_sequence": reader.long(),
            "last_sequence": reader.long(), "last_digest": reader.text(),
            "last_batch_name": reader.text(), "last_batch_sha256": reader.text(),
            "retained_record_count": reader.long(),
            "retained_byte_count": reader.long(),
            "manifest_digest": reader.text()}


def _enc_lineage(lineage: dict) -> bytes:
    return (_b_text(lineage["id"]) + _b_text(lineage["historical_digest"])
            + _enc_clock_map(lineage["historical"]) + _enc_lease_policy(lineage["policy"])
            + _enc_coverage(lineage["coverage"]) + _enc_proof_head(lineage["proof_head"])
            + _b_text(lineage["transition_digest"]))


def _dec_lineage(reader: _Reader) -> dict:
    return {"id": reader.text(), "historical_digest": reader.text(),
            "historical": _dec_clock_map(reader), "policy": _dec_lease_policy(reader),
            "coverage": _dec_coverage(reader), "proof_head": _dec_proof_head(reader),
            "transition_digest": reader.text()}


def _enc_checkpoint(checkpoint: dict) -> bytes:
    out = (_enc_lease_policy(checkpoint["policy"]) + _enc_lease(checkpoint["lease"])
           + _enc_coverage(checkpoint["coverage"])
           + _enc_proof_head(checkpoint["proof_head"]))
    out += _b_int(len(checkpoint["lineages"])) + b"".join(
        _enc_lineage(item) for item in checkpoint["lineages"])
    out += (_b_text(checkpoint["lineage_root"]) + _b_long(checkpoint["last_server"])
            + _b_long(checkpoint["last_utc"])
            + _b_long(checkpoint["accepted_service_sequence"]))
    return out


def _dec_checkpoint(reader: _Reader) -> dict:
    checkpoint = {"policy": _dec_lease_policy(reader), "lease": _dec_lease(reader),
                  "coverage": _dec_coverage(reader),
                  "proof_head": _dec_proof_head(reader)}
    count = reader.integer()
    checkpoint["lineages"] = [_dec_lineage(reader) for _ in range(count)]
    checkpoint.update({"lineage_root": reader.text(), "last_server": reader.long(),
                       "last_utc": reader.long(),
                       "accepted_service_sequence": reader.long()})
    return checkpoint


def encode_checkpoint(checkpoint: dict) -> bytes:
    return _enc_checkpoint(checkpoint)


def decode_checkpoint(data: bytes) -> dict:
    reader = _Reader(data)
    result = _dec_checkpoint(reader)
    reader.end()
    return result


def lease_policy(*, binding, policy_id, config_id, config_version, build_hash,
                 reference_hash, historical_digest, generation, offset_seconds,
                 confirmed):
    return {"binding": dict(binding), "id": policy_id, "config_id": config_id,
            "config_version": config_version, "build_hash": build_hash,
            "reference_hash": reference_hash, "historical_digest": historical_digest,
            "generation": generation, "offset_seconds": offset_seconds,
            "max_lease_seconds": LEASE_MAX_SECONDS, "renew_seconds": RENEW_SECONDS,
            "max_observation_gap_msc": MAX_OBSERVATION_GAP_MSC,
            "confirmed": confirmed}


def validate_lease_policy(policy: dict) -> dict:
    _require_fields(policy, ("binding", "id", "config_id", "config_version",
                             "build_hash", "reference_hash", "historical_digest",
                             "generation", "offset_seconds", "max_lease_seconds",
                             "renew_seconds", "max_observation_gap_msc",
                             "confirmed"), "policy")
    if (type(policy["binding"]) is not dict
            or set(policy["binding"]) != {"server", "login", "symbol", "magic"}
            or any(type(v) is not str or not v for v in policy["binding"].values())):
        raise ValueError("operating_policy_binding")
    if (not policy["id"] or not policy["config_id"] or not policy["config_version"]
            or not _is_hex64(policy["build_hash"])
            or not _is_hex64(policy["reference_hash"])
            or not _is_hex64(policy["historical_digest"])):
        raise ValueError("operating_policy_identity")
    if (type(policy["generation"]) is not int or policy["generation"] < 1
            or policy["offset_seconds"] not in CANDIDATE_OFFSETS
            or policy["max_lease_seconds"] != LEASE_MAX_SECONDS
            or policy["renew_seconds"] != RENEW_SECONDS
            or policy["max_observation_gap_msc"] != MAX_OBSERVATION_GAP_MSC
            or type(policy["confirmed"]) is not bool):
        raise ValueError("operating_policy_limits")
    return policy


def clock_map_digest(clock_map: dict) -> str:
    return hashlib.sha256(_enc_clock_map(clock_map)).hexdigest()


def policy_digest(policy: dict) -> str:
    return hashlib.sha256(_enc_lease_policy(policy)).hexdigest()


def lease_digest(lease: dict) -> str:
    return hashlib.sha256(_enc_lease(lease)).hexdigest()


def _sample_digest(sample: dict) -> str:
    text = (f"{sample['source']}|{sample['server_epoch']}|"
            f"{sample['reference_utc']}|{sample['duration_msc']}")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_sample(sample: dict):
    if type(sample) is not dict:
        raise ValueError("operating_clock_sample")
    source = sample.get("source")
    if source not in ("cloudflare_trace", "google_generate_204"):
        raise ValueError("operating_clock_source")
    expected = 204 if source == "google_generate_204" else 200
    if sample.get("status") != expected:
        raise ValueError("operating_clock_http")
    if sample.get("cached"):
        raise ValueError("operating_clock_cached")
    duration = sample.get("duration_msc")
    if type(duration) is not int or duration < 0 or duration > 3000:
        raise ValueError("operating_clock_slow")
    if (type(sample.get("server_epoch")) is not int or sample["server_epoch"] <= 0
            or type(sample.get("reference_utc")) is not int
            or sample["reference_utc"] <= 0):
        raise ValueError("operating_clock_empty")


def validate_lease(samples, before_quote, after_quote, *, policy, historical,
                   binding, service_instance, consumer_instance, challenge_nonce,
                   pair_uptime_msc, observed_utc, sequence, previous_digest):
    """Two-source lease acquisition mirror of ClockEvidence lease acquisition.

    No caller-supplied now is accepted: expiry is derived from the pair's
    normalized observed_utc (600 s half-open). Exactly one candidate offset
    from {7200, 10800} must fit both UTC references and both bracketing
    quotes within 2000 ms, and it must equal the authorized policy offset.
    """
    validate_lease_policy(policy)
    if not isinstance(samples, list) or len(samples) != 2:
        raise ValueError("operating_clock_source")
    for sample in samples:
        _validate_sample(sample)
    sources = {sample["source"] for sample in samples}
    if sources != {"cloudflare_trace", "google_generate_204"}:
        raise ValueError("operating_clock_source")
    midpoints = [(s["server_epoch"] * 1000 + s["reference_utc"] * 1000) // 2
                 for s in samples]
    if max(midpoints) - min(midpoints) > MAX_OFFSET_DISAGREEMENT_MSC:
        raise ValueError("operating_clock_skew")
    if type(observed_utc) is not int or observed_utc <= 0:
        raise ValueError("operating_clock_empty")
    for sample in samples:
        if abs(sample["reference_utc"] - observed_utc) > 2:
            raise ValueError("operating_clock_skew")
        mapped = _map_time(sample["server_epoch"], historical)
        if abs(mapped - sample["reference_utc"]) > 2:
            raise ValueError("operating_clock_skew")
    for quote in (before_quote, after_quote):
        if (type(quote) is not dict or type(quote.get("server_epoch")) is not int
                or quote["server_epoch"] <= 0 or not quote.get("bid", 0) > 0
                or not quote.get("ask", 0) >= quote["bid"]):
            raise ValueError("operating_quote")
    if (before_quote["server_epoch"] > min(s["server_epoch"] for s in samples)
            or after_quote["server_epoch"] < max(s["server_epoch"] for s in samples)):
        raise ValueError("operating_quote_bracket")
    fitting = []
    for candidate in CANDIDATE_OFFSETS:
        ok = True
        for sample in samples:
            if abs((sample["server_epoch"] - candidate) - sample["reference_utc"]) > 2:
                ok = False
        for quote in (before_quote, after_quote):
            if abs(quote["server_epoch"] - (observed_utc + candidate)) > 2:
                ok = False
        if ok:
            fitting.append(candidate)
    if len(fitting) != 1 or fitting[0] != policy["offset_seconds"]:
        raise ValueError("operating_offset_ambiguous_or_unauthorized")
    if policy["historical_digest"] != clock_map_digest(historical):
        raise ValueError("operating_policy_map_digest")
    if not binding_matches(binding, policy["binding"]):
        raise ValueError("operating_policy_binding")
    if (not service_instance or not consumer_instance or not challenge_nonce
            or type(sequence) is not int or sequence < 1
            or type(previous_digest) is not str
            or type(pair_uptime_msc) is not int or pair_uptime_msc < 0):
        raise ValueError("operating_lease_identity")
    observed_server = max(s["server_epoch"] for s in samples)
    by_source = {s["source"]: s for s in samples}
    quote_text = f"{before_quote['server_epoch']}|{after_quote['server_epoch']}"
    return {"binding": dict(binding),
            "id": f"az03-clock-lease-{observed_utc}-{policy['id']}",
            "policy_id": policy["id"], "historical_digest": policy["historical_digest"],
            "source_id": CLOCK_SOURCE_ID, "source_version": CLOCK_LEASE_SOURCE_VERSION,
            "previous_digest": previous_digest, "service_instance": service_instance,
            "consumer_instance": consumer_instance, "challenge_nonce": challenge_nonce,
            "policy_generation": policy["generation"], "sequence": sequence,
            "observed_server": observed_server, "observed_utc": observed_utc,
            "expires_server": observed_server + LEASE_MAX_SECONDS,
            "expires_utc": observed_utc + LEASE_MAX_SECONDS,
            "pair_uptime_msc": pair_uptime_msc, "offset_seconds": policy["offset_seconds"],
            "cloudflare_sample_digest": _sample_digest(by_source["cloudflare_trace"]),
            "google_sample_digest": _sample_digest(by_source["google_generate_204"]),
            "quote_sample_digest": hashlib.sha256(quote_text.encode("utf-8")).hexdigest()}


def validate_lease_structural(lease: dict, policy: dict) -> dict:
    """Stage-time lease checks that need no fresh samples: identity, fixed
    600 s span, source version, offset and map/policy binding. Freshness is
    rechecked at Confirm by the runtime, never by this function."""
    _require_fields(lease, ("binding", "id", "policy_id", "historical_digest",
                            "source_id", "source_version", "previous_digest",
                            "service_instance", "consumer_instance",
                            "challenge_nonce", "policy_generation", "sequence",
                            "observed_server", "observed_utc", "expires_server",
                            "expires_utc", "pair_uptime_msc", "offset_seconds",
                            "cloudflare_sample_digest", "google_sample_digest",
                            "quote_sample_digest"), "lease")
    validate_lease_policy(policy)
    if (lease["source_id"] != CLOCK_SOURCE_ID
            or lease["source_version"] != CLOCK_LEASE_SOURCE_VERSION
            or lease["policy_id"] != policy["id"]
            or lease["policy_generation"] != policy["generation"]
            or lease["historical_digest"] != policy["historical_digest"]
            or lease["offset_seconds"] != policy["offset_seconds"]
            or lease["expires_utc"] != lease["observed_utc"] + LEASE_MAX_SECONDS
            or lease["expires_server"] != lease["observed_server"] + LEASE_MAX_SECONDS
            or lease["observed_utc"] <= 0 or lease["observed_server"] <= 0
            or lease["sequence"] < 1 or lease["pair_uptime_msc"] < 0
            or not lease["service_instance"] or not lease["consumer_instance"]
            or not lease["challenge_nonce"] or not lease["id"]):
        raise ValueError("operating_lease_structural")
    return lease


class ClockRuntime:
    """Mirror of native CAZClockRuntime (OperatingClock.mqh).

    Process-local only: it is never saved, restored, or fed a caller UTC.
    The monotonic source is injected for tests; production uses the host
    uptime counter. A lower counter, a changed process marker, or a stale
    frame/quote invalidates the anchor; only Accept can install a new one.

    ROUND14 Task 4 gap-preserving behaviour (mirrors the native fix):
    Accept preserves the previous successful-check uptime for the SAME
    pair -- a fresh frame from the old pair cannot clear an already
    observed 3001 ms check gap; the gap stays uncovered until a fresh
    pair is accepted. A fresh pair resets the check clock. A separate
    max-uptime watermark keeps clock-jump detection working even when
    the last successful check is older than the newest frame. When an
    observation source is bound (bind_observation_source), Now
    independently re-reads the bound quote and the stable process
    marker from that source; a supplied quote that does not match the
    fresh observation cannot supply authority.
    """

    def __init__(self, monotonic=None):
        self._monotonic = monotonic or (lambda: time.monotonic_ns() // 1000000)
        self._challenge = None
        self._anchor = None
        self._source = None

    @property
    def anchored(self) -> bool:
        return self._anchor is not None

    def bind_observation_source(self, source) -> None:
        """Bind an IAZClockObservationSource mirror (quote(binding),
        uptime_msc(), process_marker()). None clears the binding."""
        self._source = source

    def observation_source_bound(self) -> bool:
        return self._source is not None

    def init(self, binding, owner_generation: int) -> dict:
        if type(owner_generation) is not int or owner_generation < 0:
            raise ValueError("operating_runtime_owner")
        challenge = {"binding": dict(binding), "owner_generation": owner_generation,
                     "consumer_instance": uuid.uuid4().hex,
                     "nonce": secrets.token_hex(16),
                     "issued_uptime_msc": self._monotonic()}
        self._challenge = challenge
        self._anchor = None
        return dict(challenge)

    def accept(self, frame: dict, marker: dict) -> bool:
        if self._challenge is None:
            raise ValueError("operating_runtime_uninitialized")
        now = self._monotonic()
        if (type(frame) is not dict or type(marker) is not dict
                or marker.get("service_instance") != frame.get("service_instance")
                or not frame.get("service_instance")
                or frame.get("consumer_instance") != self._challenge["consumer_instance"]
                or frame.get("challenge_nonce") != self._challenge["nonce"]
                or not binding_matches(marker.get("binding", {}),
                                       self._challenge["binding"])):
            raise ValueError("operating_runtime_challenge")
        produced = frame.get("produced_uptime_msc")
        pair = frame.get("pair_uptime_msc")
        started = marker.get("started_uptime_msc")
        head = frame.get("proof_head", {})
        if (type(produced) is not int or type(pair) is not int
                or type(started) is not int or produced < pair or pair < started
                or now < produced or now - produced > MAX_OBSERVATION_GAP_MSC
                or now - pair >= LEASE_MAX_SECONDS * 1000
                or type(head) is not dict or type(head.get("last_sequence")) is not int
                or head["last_sequence"] < 1 or not _is_hex64(head.get("last_digest", ""))):
            raise ValueError("operating_runtime_freshness")
        lease = frame.get("lease")
        if lease is not None:
            if (lease.get("pair_uptime_msc") != pair
                    or lease.get("service_instance") != frame["service_instance"]
                    or lease.get("consumer_instance") != frame["consumer_instance"]
                    or lease.get("challenge_nonce") != frame["challenge_nonce"]):
                raise ValueError("operating_runtime_lease")
        if self._source is not None:
            try:
                source_marker = self._source.process_marker()
            except Exception as exc:
                raise ValueError("operating_runtime_marker") from exc
            if (source_marker.get("service_instance") != marker.get("service_instance")
                    or source_marker.get("started_uptime_msc")
                    != marker.get("started_uptime_msc")
                    or not binding_matches(source_marker.get("binding", {}),
                                           marker.get("binding", {}))):
                raise ValueError("operating_runtime_marker")
        previous = self._anchor
        if previous is not None and now < previous["max_uptime_msc"]:
            raise ValueError("operating_runtime_clock_jump")
        if (previous is not None
                and previous["pair_uptime_msc"] == pair
                and previous["service_instance"] == frame["service_instance"]):
            # Same pair: preserve the previous successful-check uptime
            # and any observed gap. A fresh frame cannot revive it.
            last_check = previous["last_check_uptime_msc"]
            gap = previous["gap_observed"]
            max_uptime = max(previous["max_uptime_msc"], now)
        else:
            last_check = now
            gap = False
            max_uptime = now
        self._anchor = {"service_instance": frame["service_instance"],
                        "pair_uptime_msc": pair, "produced_uptime_msc": produced,
                        "last_check_uptime_msc": last_check,
                        "max_uptime_msc": max_uptime, "gap_observed": gap,
                        "marker": dict(marker)}
        return True

    def now(self, lease: dict, quote: dict, marker: dict) -> int:
        if self._anchor is None or self._challenge is None:
            raise ValueError("operating_runtime_unanchored")
        now = self._monotonic()
        if (type(marker) is not dict
                or marker.get("service_instance") != self._anchor["service_instance"]
                or not binding_matches(marker.get("binding", {}),
                                       self._challenge["binding"])):
            self._anchor = None
            raise ValueError("operating_runtime_marker")
        if now < self._anchor["max_uptime_msc"]:
            self._anchor = None
            raise ValueError("operating_runtime_clock_jump")
        if self._anchor["gap_observed"]:
            raise ValueError("operating_runtime_stale_check")
        if now - self._anchor["last_check_uptime_msc"] > MAX_OBSERVATION_GAP_MSC:
            self._anchor["gap_observed"] = True
            raise ValueError("operating_runtime_stale_check")
        if (now - self._anchor["produced_uptime_msc"] > MAX_OBSERVATION_GAP_MSC
                or now - self._anchor["pair_uptime_msc"] >= LEASE_MAX_SECONDS * 1000):
            raise ValueError("operating_runtime_freshness")
        validate_lease_structural(lease, {"binding": dict(lease["binding"]),
                                          "id": lease["policy_id"],
                                          "config_id": "x", "config_version": "x",
                                          "build_hash": "a" * 64,
                                          "reference_hash": "b" * 64,
                                          "historical_digest": lease["historical_digest"],
                                          "generation": lease["policy_generation"],
                                          "offset_seconds": lease["offset_seconds"],
                                          "max_lease_seconds": LEASE_MAX_SECONDS,
                                          "renew_seconds": RENEW_SECONDS,
                                          "max_observation_gap_msc": MAX_OBSERVATION_GAP_MSC,
                                          "confirmed": True})
        if (not binding_matches(lease.get("binding", {}), self._challenge["binding"])
                or lease["service_instance"] != self._anchor["service_instance"]
                or lease["consumer_instance"] != self._challenge["consumer_instance"]
                or lease["challenge_nonce"] != self._challenge["nonce"]
                or lease["pair_uptime_msc"] != self._anchor["pair_uptime_msc"]):
            raise ValueError("operating_runtime_lease")
        if self._source is not None:
            try:
                fresh = self._source.quote(self._challenge["binding"])
                source_marker = self._source.process_marker()
            except Exception as exc:
                raise ValueError("operating_quote_source_mismatch") from exc
            if (source_marker.get("service_instance")
                    != self._anchor["marker"].get("service_instance")
                    or source_marker.get("started_uptime_msc")
                    != self._anchor["marker"].get("started_uptime_msc")):
                self._anchor = None
                raise ValueError("operating_runtime_marker")
            if (type(quote) is dict
                    and (fresh.get("server_msc", fresh.get("server_epoch", 0) * 1000) // 1000
                         != quote.get("server_epoch")
                         or fresh.get("bid") != quote.get("bid")
                         or fresh.get("ask") != quote.get("ask"))):
                raise ValueError("operating_quote_source_mismatch")
            if hasattr(self._source, "uptime_msc"):
                try:
                    source_now = self._source.uptime_msc()
                except Exception:
                    source_now = None
                if source_now is not None and source_now < self._anchor["max_uptime_msc"]:
                    self._anchor = None
                    raise ValueError("operating_runtime_clock_jump")
        derived = lease["observed_utc"] * 1000 + (now - lease["pair_uptime_msc"])
        if derived < lease["observed_utc"] * 1000 or derived >= lease["expires_utc"] * 1000:
            raise ValueError("operating_lease_expired")
        if type(quote) is not dict or type(quote.get("server_epoch")) is not int:
            raise ValueError("operating_quote")
        quote_msc = quote.get("server_msc", quote["server_epoch"] * 1000)
        quote_utc_msc = quote_msc - lease["offset_seconds"] * 1000
        if (abs(quote_utc_msc - derived) > MAX_OFFSET_DISAGREEMENT_MSC
                or derived - quote_utc_msc > MAX_QUOTE_STALE_MSC
                or not quote.get("bid", 0) > 0 or not quote.get("ask", 0) >= quote["bid"]):
            raise ValueError("operating_quote_stale")
        self._anchor["last_check_uptime_msc"] = now
        self._anchor["max_uptime_msc"] = max(self._anchor["max_uptime_msc"], now)
        return derived


def _empty_lease() -> dict:
    return {"binding": {"server": "", "login": "", "symbol": "", "magic": ""},
            "id": "", "policy_id": "", "historical_digest": "", "source_id": "",
            "source_version": "", "previous_digest": "", "service_instance": "",
            "consumer_instance": "", "challenge_nonce": "", "policy_generation": 0,
            "sequence": 0, "observed_server": 0, "observed_utc": 0,
            "expires_server": 0, "expires_utc": 0, "pair_uptime_msc": 0,
            "offset_seconds": 0, "cloudflare_sample_digest": "",
            "google_sample_digest": "", "quote_sample_digest": ""}


def _empty_coverage() -> dict:
    return {"binding": {"server": "", "login": "", "symbol": "", "magic": ""},
            "historical_digest": "", "previous_digest": "", "digest": "",
            "policy_generation": 0, "sequence": 0, "rows": [],
            "row_proof_records": [], "proof_chain_digests": []}


def _empty_proof_head() -> dict:
    return {"binding": {"server": "", "login": "", "symbol": "", "magic": ""},
            "first_sequence": 0, "last_sequence": 0, "last_digest": "",
            "last_batch_name": "", "last_batch_sha256": "",
            "retained_record_count": 0, "retained_byte_count": 0, "manifest_digest": ""}


def service_snapshot_v2_fields(snapshot: dict, *, lease, coverage, proof_head,
                               service_instance, consumer_instance,
                               challenge_nonce, produced_uptime_msc,
                               pair_uptime_msc) -> dict:
    result = dict(snapshot)
    result.update({"service_instance": service_instance,
                   "consumer_instance": consumer_instance,
                   "challenge_nonce": challenge_nonce,
                   "produced_uptime_msc": produced_uptime_msc,
                   "pair_uptime_msc": pair_uptime_msc,
                   "lease": lease if lease is not None else _empty_lease(),
                   "coverage": coverage if coverage is not None else _empty_coverage(),
                   "proof_head": proof_head if proof_head is not None else _empty_proof_head()})
    return result


def _dec_service_snapshot_fields(reader: _Reader) -> dict:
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
    return snapshot


def _enc_service_snapshot_fields(snapshot: dict) -> bytes:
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


def _wrap_committed(fmt: str, payload: bytes) -> bytes:
    if len(_b_text(fmt)) + 89 + 2 * len(payload) > 1048576:
        raise ValueError("operating_wrapper_size")
    digest = hashlib.sha256(payload).hexdigest()
    wrapped = (_b_text(fmt) + _b_int(len(payload)) + _b_text(payload.hex())
               + _b_text(digest) + _b_text("COMMITTED"))
    if len(wrapped) > 1048576:
        raise ValueError("operating_wrapper_size")
    return wrapped


def _unwrap_committed(data: bytes, fmt: str) -> bytes:
    if len(data) > 1048576:
        raise ValueError("operating_wrapper_size")
    reader = _Reader(data)
    tag = reader.text()
    if (fmt in (PROOF_BATCH_WRAPPER, PROOF_HEAD_WRAPPER)
            and tag in ("az03-clock-proof-batch-v1", "az03-clock-proof-head-v1")):
        raise ValueError("operating_proof_prototype_version")
    if tag != fmt:
        raise ValueError("operating_wrapper_format")
    size = reader.integer()
    if size <= 0 or size > 1048576:
        raise ValueError("operating_wrapper_size")
    hex_payload = reader.text()
    if len(hex_payload) != size * 2:
        raise ValueError("operating_wrapper_hex")
    try:
        payload = bytes.fromhex(hex_payload)
    except ValueError:
        raise ValueError("operating_wrapper_hex") from None
    if payload.hex() != hex_payload:
        raise ValueError("operating_wrapper_hex")
    digest = reader.text()
    if digest != hashlib.sha256(payload).hexdigest():
        raise ValueError("operating_wrapper_checksum")
    if reader.text() != "COMMITTED":
        raise ValueError("operating_wrapper_marker")
    reader.end()
    return payload


def encode_service_bin_v2(snapshot: dict) -> bytes:
    payload = (_enc_service_snapshot_fields(snapshot)
               + _b_text(snapshot["service_instance"])
               + _b_text(snapshot["consumer_instance"])
               + _b_text(snapshot["challenge_nonce"])
               + _b_long(snapshot["produced_uptime_msc"])
               + _b_long(snapshot["pair_uptime_msc"])
               + _enc_lease(snapshot["lease"])
               + _enc_coverage(snapshot["coverage"])
               + _enc_proof_head(snapshot["proof_head"]))
    return _wrap_committed(SERVICE_WRAPPER_V2, payload)


def decode_service_bin_v2(data: bytes) -> dict:
    payload = _unwrap_committed(data, SERVICE_WRAPPER_V2)
    reader = _Reader(payload)
    snapshot = _dec_service_snapshot_fields(reader)
    snapshot.update({"service_instance": reader.text(),
                     "consumer_instance": reader.text(),
                     "challenge_nonce": reader.text(),
                     "produced_uptime_msc": reader.long(),
                     "pair_uptime_msc": reader.long(),
                     "lease": _dec_lease(reader),
                     "coverage": _dec_coverage(reader),
                     "proof_head": _dec_proof_head(reader)})
    reader.end()
    return snapshot


# --- ROUND14 Task A / C1b: candidate/export/transition sidecar codecs ---
# Codec shape ONLY. Nothing here reads a journal, stages or confirms a
# policy, grants readiness, or resolves authority: an authority
# descriptor is a lookup shape, and a candidate result is evidence-local
# (clock_status "candidate", evidence-local sequence 1, zero coverage).
# Matching a result against a live request/challenge, checking that an
# authority descriptor still names the latest committed checkpoint, and
# the Task 4 ceremony behavior are caller-context work, not codec work.
# clock-policy-v1 payload bytes are exactly _enc_lease_policy of a
# confirmed policy and are unchanged by this section.

CANDIDATE_REQUEST_WRAPPER = "az03-clock-candidate-request-v1"
CANDIDATE_RESULT_WRAPPER = "az03-clock-candidate-result-v1"
POLICY_AUTHORITY_WRAPPER = "az03-clock-policy-authority-v1"
CANDIDATE_ACTIONS = ("clock_lease_policy", "clock_recovery")


def _enc_challenge(challenge: dict) -> bytes:
    return (_enc_binding(challenge["binding"])
            + _b_long(challenge["owner_generation"])
            + _b_text(challenge["consumer_instance"])
            + _b_text(challenge["nonce"])
            + _b_long(challenge["issued_uptime_msc"]))


def _dec_challenge(reader: _Reader) -> dict:
    return {"binding": _dec_binding(reader),
            "owner_generation": reader.long(),
            "consumer_instance": reader.text(), "nonce": reader.text(),
            "issued_uptime_msc": reader.long()}


def _enc_recovery_proposal(proposal: dict) -> bytes:
    return (_enc_clock_map(proposal["historical"])
            + _enc_lease_policy(proposal["policy"])
            + _enc_lease(proposal["candidate_lease"])
            + _enc_proof_head(proposal["proof_head"]))


def _dec_recovery_proposal(reader: _Reader) -> dict:
    return {"historical": _dec_clock_map(reader),
            "policy": _dec_lease_policy(reader),
            "candidate_lease": _dec_lease(reader),
            "proof_head": _dec_proof_head(reader)}


def _validate_binding_shape(binding: dict) -> None:
    if (type(binding) is not dict
            or set(binding) != {"server", "login", "symbol", "magic"}
            or any(type(v) is not str or not v for v in binding.values())):
        raise ValueError("operating_binding")


def _validate_clock_map_shape(clock_map: dict) -> None:
    _require_fields(clock_map, ("envelope", "id", "server_from", "server_until",
                                "offset_seconds", "verified", "evidence_id",
                                "map_version", "rows", "ny_rows"), "map")
    envelope = clock_map["envelope"]
    _require_fields(envelope, ("version", "kind", "time_basis", "binding",
                               "utc"), "map_envelope")
    _validate_binding_shape(envelope["binding"])
    for row in clock_map["rows"]:
        _require_fields(row, ("server_from", "server_until", "utc_from",
                              "utc_until", "offset_seconds", "provenance",
                              "version"), "map_row")
    for row in clock_map["ny_rows"]:
        _require_fields(row, ("utc_from", "utc_until", "offset_seconds",
                              "provenance", "version"), "map_ny_row")


def _validate_challenge_shape(challenge: dict) -> None:
    _require_fields(challenge, ("binding", "owner_generation",
                                "consumer_instance", "nonce",
                                "issued_uptime_msc"), "challenge")
    _validate_binding_shape(challenge["binding"])
    if (type(challenge["owner_generation"]) is not int
            or challenge["owner_generation"] < 0
            or not challenge["consumer_instance"]
            or not challenge["nonce"]
            or type(challenge["issued_uptime_msc"]) is not int
            or challenge["issued_uptime_msc"] < 0):
        raise ValueError("operating_challenge")


def _validate_candidate_request(request: dict) -> None:
    _require_fields(request, ("binding", "request_id", "action", "challenge",
                              "staged_journal_sequence",
                              "staged_owner_generation", "expires_uptime_msc",
                              "staged_state_digest", "historical",
                              "policy"), "candidate_request")
    _validate_binding_shape(request["binding"])
    if type(request["request_id"]) is not str or not request["request_id"]:
        raise ValueError("operating_candidate_request_id")
    if request["action"] not in CANDIDATE_ACTIONS:
        raise ValueError("operating_candidate_action")
    _validate_challenge_shape(request["challenge"])
    if request["challenge"]["binding"] != request["binding"]:
        raise ValueError("operating_candidate_binding")
    if (type(request["staged_journal_sequence"]) is not int
            or request["staged_journal_sequence"] < 0
            or type(request["staged_owner_generation"]) is not int
            or request["staged_owner_generation"] < 0
            or request["staged_owner_generation"]
            != request["challenge"]["owner_generation"]
            or type(request["expires_uptime_msc"]) is not int
            or request["expires_uptime_msc"] <= 0
            or type(request["staged_state_digest"]) is not str
            or not request["staged_state_digest"]):
        raise ValueError("operating_candidate_stage")
    # Expiry is Stage uptime + 60000 ms; the codec holds no Stage uptime,
    # so exact Stage-lifetime verification stays Task 4. The codec only
    # refuses a non-positive expiry here.
    _validate_clock_map_shape(request["historical"])
    if request["historical"]["envelope"]["binding"] != request["binding"]:
        raise ValueError("operating_candidate_binding")
    validate_lease_policy(request["policy"])
    if request["policy"]["confirmed"] is not False:
        raise ValueError("operating_candidate_unconfirmed")
    if request["policy"]["binding"] != request["binding"]:
        raise ValueError("operating_candidate_binding")
    if request["policy"]["historical_digest"] != clock_map_digest(request["historical"]):
        raise ValueError("operating_candidate_history")


def _enc_service_snapshot_v2(snapshot: dict) -> bytes:
    return (_enc_service_snapshot_fields(snapshot)
            + _b_text(snapshot["service_instance"])
            + _b_text(snapshot["consumer_instance"])
            + _b_text(snapshot["challenge_nonce"])
            + _b_long(snapshot["produced_uptime_msc"])
            + _b_long(snapshot["pair_uptime_msc"])
            + _enc_lease(snapshot["lease"])
            + _enc_coverage(snapshot["coverage"])
            + _enc_proof_head(snapshot["proof_head"]))


def _dec_service_snapshot_v2(reader: _Reader) -> dict:
    snapshot = _dec_service_snapshot_fields(reader)
    snapshot.update({"service_instance": reader.text(),
                     "consumer_instance": reader.text(),
                     "challenge_nonce": reader.text(),
                     "produced_uptime_msc": reader.long(),
                     "pair_uptime_msc": reader.long(),
                     "lease": _dec_lease(reader),
                     "coverage": _dec_coverage(reader),
                     "proof_head": _dec_proof_head(reader)})
    return snapshot


def _validate_candidate_result(result: dict) -> None:
    _require_fields(result, ("binding", "request_id", "request_digest",
                             "frame"), "candidate_result")
    _validate_binding_shape(result["binding"])
    if type(result["request_id"]) is not str or not result["request_id"]:
        raise ValueError("operating_candidate_request_id")
    if not _is_hex64(result["request_digest"]):
        raise ValueError("operating_candidate_digest")
    frame = result["frame"]
    _require_fields(frame, ("binding", "id", "sequence", "produced_server",
                            "expires_server", "clock_status",
                            "calendar_status", "clock", "calendar",
                            "clock_proof_id", "clock_source_id",
                            "clock_source_version", "config_id",
                            "config_version", "clock_observed_server",
                            "clock_expires_server", "service_instance",
                            "consumer_instance", "challenge_nonce",
                            "produced_uptime_msc", "pair_uptime_msc", "lease",
                            "coverage", "proof_head"), "candidate_frame")
    if frame["binding"] != result["binding"]:
        raise ValueError("operating_candidate_binding")
    if frame["clock_status"] != "candidate":
        raise ValueError("operating_candidate_status")
    if frame["sequence"] != 1:
        raise ValueError("operating_candidate_sequence")
    coverage = frame["coverage"]
    _require_fields(coverage, ("binding", "historical_digest",
                               "previous_digest", "digest",
                               "policy_generation", "sequence", "rows",
                               "row_proof_records",
                               "proof_chain_digests"), "candidate_coverage")
    if (coverage["rows"] or coverage["row_proof_records"]
            or coverage["proof_chain_digests"]):
        raise ValueError("operating_candidate_coverage")
    _validate_clock_map_shape(frame["clock"])
    if frame["clock"]["envelope"]["binding"] != result["binding"]:
        raise ValueError("operating_candidate_binding")
    if (not frame["service_instance"] or not frame["consumer_instance"]
            or not frame["challenge_nonce"]
            or type(frame["pair_uptime_msc"]) is not int
            or frame["pair_uptime_msc"] <= 0
            or frame["produced_uptime_msc"] < frame["pair_uptime_msc"]):
        raise ValueError("operating_candidate_frame")
    _require_fields(frame["lease"], ("binding", "id", "policy_id",
                                     "historical_digest", "source_id",
                                     "source_version", "previous_digest",
                                     "service_instance", "consumer_instance",
                                     "challenge_nonce", "policy_generation",
                                     "sequence", "observed_server",
                                     "observed_utc", "expires_server",
                                     "expires_utc", "pair_uptime_msc",
                                     "offset_seconds",
                                     "cloudflare_sample_digest",
                                     "google_sample_digest",
                                     "quote_sample_digest"), "candidate_lease")
    _require_fields(frame["proof_head"], ("binding", "first_sequence",
                                          "last_sequence", "last_digest",
                                          "last_batch_name",
                                          "last_batch_sha256",
                                          "retained_record_count",
                                          "retained_byte_count",
                                          "manifest_digest"), "candidate_head")


def _validate_policy_authority(authority: dict) -> None:
    _require_fields(authority, ("binding", "authorization_sequence",
                                "authorization_owner_generation",
                                "authorization_record_digest",
                                "policy_digest"), "policy_authority")
    _validate_binding_shape(authority["binding"])
    if (type(authority["authorization_sequence"]) is not int
            or authority["authorization_sequence"] <= 0
            or type(authority["authorization_owner_generation"]) is not int
            or authority["authorization_owner_generation"] < 0
            or not _is_hex64(authority["authorization_record_digest"])
            or not _is_hex64(authority["policy_digest"])):
        raise ValueError("operating_policy_authority")


def _validate_transition_descriptor(descriptor: dict) -> None:
    _require_fields(descriptor, ("binding", "request_digest",
                                 "old_authorization_sequence",
                                 "old_authorization_record_digest",
                                 "proposal", "transition"),
                    "transition_descriptor")
    _validate_binding_shape(descriptor["binding"])
    if not _is_hex64(descriptor["request_digest"]):
        raise ValueError("operating_transition_digest")
    if (type(descriptor["old_authorization_sequence"]) is not int
            or descriptor["old_authorization_sequence"] <= 0
            or not _is_hex64(descriptor["old_authorization_record_digest"])):
        raise ValueError("operating_transition_authority")
    proposal = descriptor["proposal"]
    _require_fields(proposal, ("historical", "policy", "candidate_lease",
                               "proof_head"), "recovery_proposal")
    _validate_clock_map_shape(proposal["historical"])
    if proposal["historical"]["envelope"]["binding"] != descriptor["binding"]:
        raise ValueError("operating_transition_binding")
    validate_lease_policy(proposal["policy"])
    if proposal["policy"]["confirmed"] is not False:
        raise ValueError("operating_transition_unconfirmed")
    if proposal["policy"]["binding"] != descriptor["binding"]:
        raise ValueError("operating_transition_binding")
    if proposal["policy"]["historical_digest"] != clock_map_digest(proposal["historical"]):
        raise ValueError("operating_transition_history")
    if proposal["candidate_lease"]["binding"] != descriptor["binding"]:
        raise ValueError("operating_transition_binding")
    if proposal["proof_head"]["binding"] != descriptor["binding"]:
        raise ValueError("operating_transition_binding")
    transition = descriptor["transition"]
    _require_fields(transition, ("binding", "old_lineage_root",
                                 "new_lineage_root", "old_historical_digest",
                                 "new_historical_digest",
                                 "old_policy_generation",
                                 "new_policy_generation",
                                 "old_proof_sequence", "old_proof_digest",
                                 "new_policy_digest",
                                 "candidate_lease_digest",
                                 "preserved_state_digest",
                                 "consumed_mapping_digest"),
                    "transition_proof")
    if transition["binding"] != descriptor["binding"]:
        raise ValueError("operating_transition_binding")
    if (not transition["old_lineage_root"]
            or not transition["new_lineage_root"]
            or not _is_hex64(transition["old_historical_digest"])
            or not _is_hex64(transition["old_proof_digest"])
            or not _is_hex64(transition["preserved_state_digest"])
            or not _is_hex64(transition["consumed_mapping_digest"])
            or transition["new_historical_digest"]
            != clock_map_digest(proposal["historical"])
            or transition["new_policy_digest"]
            != policy_digest(proposal["policy"])
            or transition["candidate_lease_digest"]
            != lease_digest(proposal["candidate_lease"])):
        raise ValueError("operating_transition_proof")


def encode_candidate_request(request: dict) -> bytes:
    _validate_candidate_request(request)
    return (_enc_binding(request["binding"])
            + _b_text(request["request_id"]) + _b_text(request["action"])
            + _enc_challenge(request["challenge"])
            + _b_long(request["staged_journal_sequence"])
            + _b_long(request["staged_owner_generation"])
            + _b_long(request["expires_uptime_msc"])
            + _b_text(request["staged_state_digest"])
            + _enc_clock_map(request["historical"])
            + _enc_lease_policy(request["policy"]))


def decode_candidate_request(data: bytes) -> dict:
    reader = _Reader(data)
    request = {"binding": _dec_binding(reader), "request_id": reader.text(),
               "action": reader.text(), "challenge": _dec_challenge(reader),
               "staged_journal_sequence": reader.long(),
               "staged_owner_generation": reader.long(),
               "expires_uptime_msc": reader.long(),
               "staged_state_digest": reader.text(),
               "historical": _dec_clock_map(reader),
               "policy": _dec_lease_policy(reader)}
    reader.end()
    _validate_candidate_request(request)
    return request


def candidate_request_digest(request: dict) -> str:
    return hashlib.sha256(encode_candidate_request(request)).hexdigest()


def encode_candidate_request_file(request: dict) -> bytes:
    return _wrap_committed(CANDIDATE_REQUEST_WRAPPER,
                           encode_candidate_request(request))


def decode_candidate_request_file(data: bytes) -> dict:
    return decode_candidate_request(
        _unwrap_committed(data, CANDIDATE_REQUEST_WRAPPER))


def encode_candidate_result(result: dict) -> bytes:
    _validate_candidate_result(result)
    return (_enc_binding(result["binding"])
            + _b_text(result["request_id"])
            + _b_text(result["request_digest"])
            + _enc_service_snapshot_v2(result["frame"]))


def decode_candidate_result(data: bytes) -> dict:
    reader = _Reader(data)
    result = {"binding": _dec_binding(reader), "request_id": reader.text(),
              "request_digest": reader.text(),
              "frame": _dec_service_snapshot_v2(reader)}
    reader.end()
    _validate_candidate_result(result)
    return result


def encode_candidate_result_file(result: dict) -> bytes:
    return _wrap_committed(CANDIDATE_RESULT_WRAPPER,
                           encode_candidate_result(result))


def decode_candidate_result_file(data: bytes) -> dict:
    return decode_candidate_result(
        _unwrap_committed(data, CANDIDATE_RESULT_WRAPPER))


def encode_policy_authority(authority: dict) -> bytes:
    _validate_policy_authority(authority)
    return (_enc_binding(authority["binding"])
            + _b_long(authority["authorization_sequence"])
            + _b_long(authority["authorization_owner_generation"])
            + _b_text(authority["authorization_record_digest"])
            + _b_text(authority["policy_digest"]))


def decode_policy_authority(data: bytes) -> dict:
    reader = _Reader(data)
    authority = {"binding": _dec_binding(reader),
                 "authorization_sequence": reader.long(),
                 "authorization_owner_generation": reader.long(),
                 "authorization_record_digest": reader.text(),
                 "policy_digest": reader.text()}
    reader.end()
    _validate_policy_authority(authority)
    return authority


def encode_policy_authority_file(authority: dict) -> bytes:
    return _wrap_committed(POLICY_AUTHORITY_WRAPPER,
                           encode_policy_authority(authority))


def decode_policy_authority_file(data: bytes) -> dict:
    return decode_policy_authority(
        _unwrap_committed(data, POLICY_AUTHORITY_WRAPPER))


def encode_transition_descriptor(descriptor: dict) -> bytes:
    _validate_transition_descriptor(descriptor)
    return (_enc_binding(descriptor["binding"])
            + _b_text(descriptor["request_digest"])
            + _b_long(descriptor["old_authorization_sequence"])
            + _b_text(descriptor["old_authorization_record_digest"])
            + _enc_recovery_proposal(descriptor["proposal"])
            + _enc_transition_proof(descriptor["transition"]))


def decode_transition_descriptor(data: bytes) -> dict:
    reader = _Reader(data)
    descriptor = {"binding": _dec_binding(reader),
                  "request_digest": reader.text(),
                  "old_authorization_sequence": reader.long(),
                  "old_authorization_record_digest": reader.text(),
                  "proposal": _dec_recovery_proposal(reader),
                  "transition": _dec_transition_proof(reader)}
    reader.end()
    _validate_transition_descriptor(descriptor)
    return descriptor


def transition_descriptor_digest(descriptor: dict) -> str:
    return hashlib.sha256(encode_transition_descriptor(descriptor)).hexdigest()


def transition_lineage_id(descriptor: dict) -> str:
    return "transition-" + transition_descriptor_digest(descriptor)


# --- I2 proof records, batches, heads and replay ---

def _enc_quote_proof(payload: dict) -> bytes:
    return (_b_text(payload["symbol"]) + _b_long(payload["server_msc"])
            + _b_long(payload["observed_uptime_msc"])
            + _b_long(payload["active_lease_record"])
            + _b_double(payload["bid"]) + _b_double(payload["ask"]))


def _dec_quote_proof(reader: _Reader) -> dict:
    return {"symbol": reader.text(), "server_msc": reader.long(),
            "observed_uptime_msc": reader.long(),
            "active_lease_record": reader.long(),
            "bid": _reader_double(reader), "ask": _reader_double(reader)}


def _enc_http_proof(payload: dict) -> bytes:
    return (_b_text(payload["source"]) + _b_int(payload["status"])
            + _b_text(payload["response_headers"])
            + _b_text(payload["response_body_sha256"])
            + _b_long(payload["request_start_uptime_msc"])
            + _b_long(payload["request_end_uptime_msc"])
            + _enc_quote_proof(payload["before"]) + _enc_quote_proof(payload["after"]))


def _dec_http_proof(reader: _Reader) -> dict:
    return {"source": reader.text(), "status": reader.integer(),
            "response_headers": reader.text(),
            "response_body_sha256": reader.text(),
            "request_start_uptime_msc": reader.long(),
            "request_end_uptime_msc": reader.long(),
            "before": _dec_quote_proof(reader), "after": _dec_quote_proof(reader)}


def _enc_step_proof(payload: dict) -> bytes:
    return (_b_long(payload["from_quote_record"]) + _b_long(payload["to_quote_record"])
            + _b_long(payload["lease_record"]) + _enc_clock_row(payload["row"]))


def _dec_step_proof(reader: _Reader) -> dict:
    return {"from_quote_record": reader.long(), "to_quote_record": reader.long(),
            "lease_record": reader.long(), "row": _dec_clock_row(reader)}


def _enc_coalesce_proof(payload: dict) -> bytes:
    out = _b_text(payload["prior_coverage_digest"])
    out += _b_int(len(payload["step_records"])) + b"".join(
        _b_long(v) for v in payload["step_records"])
    return out + _enc_clock_row(payload["row"])


def encode_payload(kind: str, payload: dict) -> bytes:
    if kind == "quote":
        return _enc_quote_proof(payload)
    if kind == "http":
        return _enc_http_proof(payload)
    if kind == "lease":
        return _enc_lease(payload["lease"]) + _b_long(payload["cloudflare_http_record"]) \
            + _b_long(payload["google_http_record"])
    if kind == "step":
        return _enc_step_proof(payload)
    if kind == "coalesce":
        return _enc_coalesce_proof(payload)
    if kind == "transition":
        return _enc_transition_proof(payload)
    raise ValueError("operating_proof_kind")


def decode_payload(kind: str, data: bytes) -> dict:
    reader = _Reader(data)
    if kind == "quote":
        result = _dec_quote_proof(reader)
    elif kind == "http":
        result = _dec_http_proof(reader)
    elif kind == "lease":
        result = {"lease": _dec_lease(reader),
                  "cloudflare_http_record": reader.long(),
                  "google_http_record": reader.long()}
    elif kind == "step":
        result = _dec_step_proof(reader)
    elif kind == "coalesce":
        # Coalesce field order: prior digest, step records, row.
        prior = reader.text()
        count = reader.integer()
        steps = [reader.long() for _ in range(count)]
        result = {"prior_coverage_digest": prior, "step_records": steps,
                  "row": _dec_clock_row(reader)}
    elif kind == "transition":
        result = _dec_transition_proof(reader)
    else:
        raise ValueError("operating_proof_kind")
    reader.end()
    return result


def _record_canonical(record: dict, *, with_digest: bool) -> bytes:
    payload = record["payload"]
    payload_bytes = payload if type(payload) is bytes else encode_payload(record["kind"], payload)
    out = (_enc_binding(record["binding"]) + _b_long(record["sequence"])
           + _b_text(record["lineage_id"]) + _b_text(record["kind"])
           + _b_text(record["previous_digest"]) + _b_int(len(payload_bytes)) + payload_bytes)
    if with_digest:
        out += _b_text(record["digest"])
    if len(out) + (0 if with_digest else 68) > PROOF_RECORD_MAX_BYTES:
        raise ValueError("operating_record_size")
    return out


def encode_proof_record(record: dict) -> dict:
    _require_fields(record, ("binding", "sequence", "lineage_id", "kind",
                             "previous_digest", "payload"), "record")
    if type(record["sequence"]) is not int or record["sequence"] < 1:
        raise ValueError("operating_record_sequence")
    payload_bytes = (record["payload"] if type(record["payload"]) is bytes
                     else encode_payload(record["kind"], record["payload"]))
    if len(payload_bytes) > PROOF_RECORD_MAX_BYTES:
        raise ValueError("operating_record_size")
    result = dict(record)
    result["digest"] = hashlib.sha256(
        _record_canonical({**record, "digest": ""}, with_digest=False)).hexdigest()
    return result


def decode_proof_record(data: bytes) -> dict:
    reader = _Reader(data)
    record = {"binding": _dec_binding(reader), "sequence": reader.long(),
              "lineage_id": reader.text(), "kind": reader.text(),
              "previous_digest": reader.text()}
    payload_bytes = reader.octets(PROOF_RECORD_MAX_BYTES)
    record["digest"] = reader.text()
    reader.end()
    if len(data) > PROOF_RECORD_MAX_BYTES:
        raise ValueError("operating_record_size")
    expected = hashlib.sha256(
        _record_canonical({**record, "payload": payload_bytes},
                          with_digest=False)).hexdigest()
    if expected != record["digest"]:
        raise ValueError("operating_record_digest")
    record["payload"] = decode_payload(record["kind"], payload_bytes)
    return record


def proof_batch_name(sha256: str) -> str:
    if (not isinstance(sha256, str) or len(sha256) != 64
            or any(ch not in "0123456789abcdef" for ch in sha256)):
        raise ValueError("operating_batch_name")
    return f"v2-{sha256}.bin"


def proof_path_capacity(absolute_home: str) -> bool:
    # Windows MQL counts UTF16 code units, including the complete Common/Files root.
    from pathlib import PureWindowsPath

    if not absolute_home or not absolute_home.endswith(("/", "\\")):
        return False
    if not PureWindowsPath(absolute_home).is_absolute():
        return False
    units = len(absolute_home.encode("utf-16-le")) // 2
    # Build6230 FileMove truncated canonical259-unit artifact destinations.
    # Preserve complete hash names and refuse before native publication.
    return all(units + suffix <= 258 for suffix in (83, 86, 20))


def utf16_units(text: str) -> int:
    """Windows UTF16 code units of a string (supplementary chars count 2)."""
    return len(text.encode("utf-16-le")) // 2


def resolve_proof_home(home: str, common_data_path=None) -> str:
    """Resolve a store/writer home to its physical path, for capacity
    checks only (never used as an I/O path -- native I/O stays relative
    with FILE_COMMON). Mirrors native AZOperatingResolvedProofHome in
    mt5/Include/AZ03/OperatingClock.mqh exactly: absolute homes resolve
    to themselves (separators normalized to backslashes); relative homes
    resolve to ``<common>\\Files\\<home>``. Relative homes must end with
    a separator, must not be rooted or drive-qualified, and must not
    contain a ``..`` segment (refused, never normalized away). Raises
    ValueError("operating_path_capacity") on any refusal."""
    if not isinstance(home, str) or not home:
        raise ValueError("operating_path_capacity")
    from pathlib import PureWindowsPath

    normalized = home.replace("/", "\\")
    if not normalized.endswith("\\"):
        raise ValueError("operating_path_capacity")
    if PureWindowsPath(normalized).is_absolute():
        return normalized
    if normalized.startswith("\\") or ":" in normalized:
        raise ValueError("operating_path_capacity")
    segments = [seg for seg in normalized.split("\\") if seg]
    if not segments or any(seg == ".." for seg in segments):
        raise ValueError("operating_path_capacity")
    if not common_data_path:
        raise ValueError("operating_path_capacity")
    common = str(common_data_path).replace("/", "\\").rstrip("\\")
    if not common:
        raise ValueError("operating_path_capacity")
    return common + "\\Files\\" + "\\".join(segments) + "\\"


def proof_home_capacity(home: str, common_data_path=None) -> bool:
    """Store-boundary preflight for absolute AND relative homes:
    resolve, then apply the 258-unit bound. Mirrors native
    AZOperatingProofHomeCapacity. Relative homes previously skipped the
    native Writer's absolute-only preflight; this closes that gap."""
    try:
        resolved = resolve_proof_home(home, common_data_path)
    except ValueError:
        return False
    return proof_path_capacity(resolved)


def tester_storage_root_valid(root: str) -> bool:
    """Mirror of the tester branches of native AZStorageDirectory in
    mt5/Include/AZ03/Ownership.mqh, for fixture validation only. Accepts
    the exact 43-character ``AZ03-Test/<32hex>/`` root and the ROUND16
    P3 tester-only short root ``AZ03-T/<32hex>/`` (40 characters).
    The production root ``AZ03-Native/`` is NOT a tester root and is
    refused here; the native non-Tester branch is unchanged."""
    if not isinstance(root, str):
        return False
    if len(root) == 43 and root.startswith("AZ03-Test/") and root.endswith("/"):
        nonce = root[10:42]
    elif len(root) == 40 and root.startswith("AZ03-T/") and root.endswith("/"):
        nonce = root[7:39]
    else:
        return False
    return len(nonce) == 32 and all(ch in "0123456789abcdef" for ch in nonce)


def tester_storage_directory(root: str, binding_hash: str) -> str:
    """Tester owner directory for a validated tester root and a full
    64-hex binding hash: ``root + hash + "/"`` (108 chars under the
    43-char root, 105 under the 40-char short root)."""
    if not tester_storage_root_valid(root):
        raise ValueError("storage_namespace")
    if (not isinstance(binding_hash, str) or len(binding_hash) != 64
            or any(ch not in "0123456789abcdef" for ch in binding_hash)):
        raise ValueError("storage_namespace")
    return root + binding_hash + "/"


def encode_proof_batch(records, *, previous_name: str, previous_sha: str):
    if not records or len(records) > PROOF_BATCH_MAX_RECORDS:
        raise ValueError("operating_batch_size")
    first, last = records[0], records[-1]
    payload = (_enc_binding(first["binding"]) + _b_long(first["sequence"])
               + _b_long(last["sequence"]) + _b_text(previous_name)
               + _b_text(previous_sha) + _b_int(len(records)))
    for record in records:
        payload += _record_canonical(record, with_digest=True)
    wrapped = _wrap_committed(PROOF_BATCH_WRAPPER, payload)
    name = proof_batch_name(hashlib.sha256(wrapped).hexdigest())
    return name, wrapped


def decode_proof_batch(data: bytes) -> dict:
    payload = _unwrap_committed(data, PROOF_BATCH_WRAPPER)
    reader = _Reader(payload)
    batch = {"binding": _dec_binding(reader), "first_sequence": reader.long(),
             "last_sequence": reader.long(), "previous_batch_name": reader.text(),
             "previous_batch_sha256": reader.text()}
    count = reader.integer()
    if count <= 0 or count > PROOF_BATCH_MAX_RECORDS:
        raise ValueError("operating_batch_size")
    records = []
    for _ in range(count):
        rec = {"binding": _dec_binding(reader), "sequence": reader.long(),
               "lineage_id": reader.text(), "kind": reader.text(),
               "previous_digest": reader.text()}
        payload_bytes = reader.octets(PROOF_RECORD_MAX_BYTES)
        rec["digest"] = reader.text()
        expected = hashlib.sha256(
            _record_canonical({**rec, "payload": payload_bytes},
                              with_digest=False)).hexdigest()
        if expected != rec["digest"]:
            raise ValueError("operating_record_digest")
        rec["payload"] = decode_payload(rec["kind"], payload_bytes)
        records.append(rec)
    reader.end()
    batch["records"] = records
    if (records[0]["sequence"] != batch["first_sequence"]
            or records[-1]["sequence"] != batch["last_sequence"]):
        raise ValueError("operating_batch_sequence")
    return batch


def encode_proof_head(head: dict):
    _require_fields(head, ("binding", "first_sequence", "last_sequence",
                           "last_digest", "last_batch_name", "last_batch_sha256",
                           "retained_record_count", "retained_byte_count"),
                    "head")
    manifest = hashlib.sha256(_enc_proof_head_fields(head)).hexdigest()
    full = dict(head, manifest_digest=manifest)
    return _wrap_committed(PROOF_HEAD_WRAPPER, _enc_proof_head(full)), full


def decode_proof_head(data: bytes) -> dict:
    payload = _unwrap_committed(data, PROOF_HEAD_WRAPPER)
    reader = _Reader(payload)
    head = _dec_proof_head(reader)
    reader.end()
    expected = hashlib.sha256(_enc_proof_head_fields(head)).hexdigest()
    if expected != head["manifest_digest"]:
        raise ValueError("operating_head_digest")
    return head


class MemoryProofStore:
    """In-memory IAZClockProofStore mirror for tests and tooling."""

    def __init__(self):
        self.batches = {}
        self.artifacts = {}

    def put_batch(self, name: str, data: bytes):
        self.batches[name] = data

    def put_artifact(self, sha256: str, data: bytes):
        if hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError("operating_artifact_sha")
        # Content-addressed immutability (mirrors FileProofStore and
        # the native store): a different payload under an existing
        # address refuses instead of silently replacing it.
        existing = self.artifacts.get(sha256)
        if existing is not None and existing != data:
            raise ValueError("operating_artifact_sha")
        self.artifacts[sha256] = data

    def read_batch(self, name: str) -> bytes:
        if name not in self.batches:
            raise ValueError("operating_batch_missing")
        return self.batches[name]

    def read_artifact(self, sha256: str) -> bytes:
        if sha256 not in self.artifacts:
            raise ValueError("operating_artifact_missing")
        data = self.artifacts[sha256]
        if hashlib.sha256(data).hexdigest() != sha256:
            raise ValueError("operating_artifact_sha")
        return data


def _enc_transition_proof(proof: dict) -> bytes:
    return (_enc_binding(proof["binding"]) + _b_text(proof["old_lineage_root"])
            + _b_text(proof["new_lineage_root"])
            + _b_text(proof["old_historical_digest"])
            + _b_text(proof["new_historical_digest"])
            + _b_long(proof["old_policy_generation"])
            + _b_long(proof["new_policy_generation"])
            + _b_long(proof["old_proof_sequence"])
            + _b_text(proof["old_proof_digest"]) + _b_text(proof["new_policy_digest"])
            + _b_text(proof["candidate_lease_digest"])
            + _b_text(proof["preserved_state_digest"])
            + _b_text(proof["consumed_mapping_digest"]))


def _dec_transition_proof(reader: _Reader) -> dict:
    return {"binding": _dec_binding(reader), "old_lineage_root": reader.text(),
            "new_lineage_root": reader.text(),
            "old_historical_digest": reader.text(),
            "new_historical_digest": reader.text(),
            "old_policy_generation": reader.long(),
            "new_policy_generation": reader.long(),
            "old_proof_sequence": reader.long(),
            "old_proof_digest": reader.text(), "new_policy_digest": reader.text(),
            "candidate_lease_digest": reader.text(),
            "preserved_state_digest": reader.text(),
            "consumed_mapping_digest": reader.text()}


def _validate_clock_row(row: dict):
    _require_fields(row, ("server_from", "server_until", "utc_from", "utc_until",
                          "offset_seconds", "provenance", "version"), "row")
    if (row["server_from"] >= row["server_until"] or row["utc_from"] >= row["utc_until"]
            or row["server_from"] - row["offset_seconds"] != row["utc_from"]
            or row["server_until"] - row["offset_seconds"] != row["utc_until"]
            or row["offset_seconds"] not in CANDIDATE_OFFSETS
            or not row["provenance"] or not row["version"]):
        raise ValueError("operating_row_invalid")


def _validate_quote_payload(payload: dict):
    if (not payload.get("symbol") or type(payload.get("server_msc")) is not int
            or payload["server_msc"] <= 0
            or type(payload.get("observed_uptime_msc")) is not int
            or payload["observed_uptime_msc"] < 0
            or type(payload.get("active_lease_record")) is not int
            or payload["active_lease_record"] < 0
            or not payload.get("bid", 0) > 0 or not payload.get("ask", 0) >= payload["bid"]):
        raise ValueError("operating_quote_proof")


def _http_header_value(headers: str, name: str):
    """Line-anchored, case-insensitive header lookup (native
    AZHttpHeaderValue mirror): a substring inside another field name or
    value is never treated as the named header."""
    wanted = name.lower()
    for line in headers.split("\n"):
        line = line.rstrip("\r")
        if ":" not in line:
            continue
        field, value = line.split(":", 1)
        if field.strip().lower() == wanted:
            return value.strip()
    return None


def _http_header_cached(headers: str) -> bool:
    age = _http_header_value(headers, "Age")
    if age is not None and age != "0":
        return True
    status = _http_header_value(headers, "CF-Cache-Status")
    return status == "HIT"


def _parse_http_date(headers: str) -> int:
    """Parse an RFC 1123 GMT Date header to a UTC epoch (native
    AZParseHttpDate mirror: format, month, digits, GMT zone and ranges
    are checked; the weekday name itself is not cross-checked)."""
    value = _http_header_value(headers, "Date")
    if value is None:
        raise ValueError("operating_http_proof")
    parts = value.split(" ")
    if len(parts) != 6:
        raise ValueError("operating_http_proof")
    months = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
              "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    time_parts = parts[4].split(":")
    if (len(parts[0]) != 4 or not parts[0].endswith(",")
            or parts[2] not in months or len(time_parts) != 3
            or parts[5] != "GMT"
            or not all(part.isdigit() for part in
                       (parts[1], parts[3], *time_parts))):
        raise ValueError("operating_http_proof")
    if int(time_parts[2]) > 60:
        raise ValueError("operating_http_proof")
    leap = int(time_parts[2]) == 60
    try:
        moment = datetime(int(parts[3]), months[parts[2]], int(parts[1]),
                          int(time_parts[0]), int(time_parts[1]),
                          59 if leap else int(time_parts[2]), tzinfo=UTC)
    except ValueError:
        raise ValueError("operating_http_proof") from None
    return int(moment.timestamp()) + (1 if leap else 0)


def replay_proof_head(head, store, *, lineages) -> dict:
    """Replay retained preimages only; a digest never substitutes for one.

    Returns the replayed coverage (step rows, with coalesced rows replacing
    their constituent step rows). Capability is granted only after the
    caller atomically checkpoints this coverage; replay alone proves
    structure-plus-continuity, not consumption.
    """
    if type(head) is bytes:
        head = decode_proof_head(head)
    _require_fields(head, ("binding", "first_sequence", "last_sequence",
                           "last_digest", "last_batch_name", "last_batch_sha256",
                           "retained_record_count", "retained_byte_count",
                           "manifest_digest"), "head")
    if hashlib.sha256(_enc_proof_head_fields(head)).hexdigest() != head["manifest_digest"]:
        raise ValueError("operating_head_digest")
    if head["retained_record_count"] > PROOF_MAX_RECORDS:
        raise ValueError("operating_proof_capacity")
    if head["retained_byte_count"] > PROOF_MAX_BYTES:
        raise ValueError("operating_proof_capacity")
    if head["first_sequence"] == 0 and head["last_sequence"] == 0:
        if head["last_batch_name"] or head["last_digest"]:
            raise ValueError("operating_head_empty")
        return dict(_empty_coverage(), binding=dict(head["binding"]))
    if head["first_sequence"] != 1 or head["last_sequence"] < 1:
        raise ValueError("operating_head_sequence")
    batches = []
    batch_bytes_total = 0
    name = head["last_batch_name"]
    expected_sha = head["last_batch_sha256"]
    while True:
        if name != proof_batch_name(expected_sha):
            raise ValueError("operating_batch_name")
        raw = store.read_batch(name)
        if hashlib.sha256(raw).hexdigest() != expected_sha:
            raise ValueError("operating_batch_sha")
        batch_bytes_total += len(raw)
        batch = decode_proof_batch(raw)
        batches.append(batch)
        if not batch["previous_batch_name"]:
            if batch["previous_batch_sha256"]:
                raise ValueError("operating_batch_link")
            break
        name = batch["previous_batch_name"]
        expected_sha = batch["previous_batch_sha256"]
    batches.reverse()
    if batches[0]["first_sequence"] != head["first_sequence"]:
        raise ValueError("operating_batch_sequence")
    if batches[-1]["last_sequence"] != head["last_sequence"]:
        raise ValueError("operating_batch_sequence")
    records = [rec for batch in batches for rec in batch["records"]]
    if len(records) != head["retained_record_count"]:
        raise ValueError("operating_head_count")
    if batch_bytes_total != head["retained_byte_count"]:
        raise ValueError("operating_head_count")
    previous_digest = ""
    by_sequence = {}
    rows = []  # list of (row, proof_record_sequence, proof_digest)
    lease_historical = None
    lease_generation = None
    http_dates = {}  # http record sequence -> reparsed Date UTC epoch
    for index, record in enumerate(records):
        if record["sequence"] != index + 1:
            raise ValueError("operating_record_sequence")
        if record["previous_digest"] != previous_digest:
            raise ValueError("operating_record_chain")
        previous_digest = record["digest"]
        by_sequence[record["sequence"]] = record
        kind, payload = record["kind"], record["payload"]
        if kind == "quote":
            _validate_quote_payload(payload)
        elif kind == "http":
            expected_status = 204 if payload["source"] == "google_generate_204" else 200
            if (payload["source"] not in ("cloudflare_trace", "google_generate_204")
                    or payload["status"] != expected_status
                    or payload["request_end_uptime_msc"] < payload["request_start_uptime_msc"]
                    or payload["request_end_uptime_msc"]
                    - payload["request_start_uptime_msc"] > 3000):
                raise ValueError("operating_http_proof")
            # Reparse the retained Date/cache headers (never trust the
            # proof's summary): a missing/malformed Date or a cached
            # response refuses, and the parsed Date is retained so the
            # lease branch can reconstruct the two-source pair tolerance.
            http_dates[record["sequence"]] = _parse_http_date(payload["response_headers"])
            if _http_header_cached(payload["response_headers"]):
                raise ValueError("operating_http_proof")
            body = store.read_artifact(payload["response_body_sha256"])
            if hashlib.sha256(body).hexdigest() != payload["response_body_sha256"]:
                raise ValueError("operating_artifact_sha")
            _validate_quote_payload(payload["before"])
            _validate_quote_payload(payload["after"])
            if payload["before"]["server_msc"] > payload["after"]["server_msc"]:
                raise ValueError("operating_http_proof")
        elif kind == "lease":
            lease = payload["lease"]
            _require_fields(lease, ("binding", "id", "policy_id", "historical_digest",
                                    "source_id", "source_version", "previous_digest",
                                    "service_instance", "consumer_instance",
                                    "challenge_nonce", "policy_generation",
                                    "sequence", "observed_server", "observed_utc",
                                    "expires_server", "expires_utc", "pair_uptime_msc",
                                    "offset_seconds", "cloudflare_sample_digest",
                                    "google_sample_digest", "quote_sample_digest"),
                            "lease")
            if (lease["source_version"] != CLOCK_LEASE_SOURCE_VERSION
                    or lease["expires_utc"] != lease["observed_utc"] + LEASE_MAX_SECONDS):
                raise ValueError("operating_lease_proof")
            for ref in (payload["cloudflare_http_record"], payload["google_http_record"]):
                ref_record = by_sequence.get(ref)
                if ref_record is None or ref_record["sequence"] >= record["sequence"] \
                        or ref_record["kind"] != "http":
                    raise ValueError("operating_lease_proof_ref")
            # Pair tolerance reconstructed from the reparsed Dates: the
            # two sources must agree within 2000 ms, as at acquisition.
            http_pair = [http_dates.get(ref) for ref in
                         (payload["cloudflare_http_record"], payload["google_http_record"])]
            if any(date is None for date in http_pair) \
                    or abs(http_pair[0] - http_pair[1]) > 2:
                raise ValueError("operating_http_proof")
            if lease_historical is None:
                lease_historical = lease["historical_digest"]
                lease_generation = lease["policy_generation"]
            elif (lease["historical_digest"] != lease_historical
                    or lease["policy_generation"] != lease_generation):
                raise ValueError("operating_lease_proof")
        elif kind == "step":
            from_rec = by_sequence.get(payload["from_quote_record"])
            to_rec = by_sequence.get(payload["to_quote_record"])
            lease_rec = by_sequence.get(payload["lease_record"])
            if (from_rec is None or to_rec is None or lease_rec is None
                    or from_rec["kind"] != "quote" or to_rec["kind"] != "quote"
                    or lease_rec["kind"] != "lease"
                    or from_rec["sequence"] >= record["sequence"]
                    or to_rec["sequence"] >= record["sequence"]
                    or lease_rec["sequence"] >= record["sequence"]):
                raise ValueError("operating_step_proof_ref")
            from_q, to_q = from_rec["payload"], to_rec["payload"]
            lease = lease_rec["payload"]["lease"]
            if (from_q["active_lease_record"] != payload["lease_record"]
                    or to_q["active_lease_record"] != payload["lease_record"]
                    or to_q["server_msc"] <= from_q["server_msc"]
                    or to_q["observed_uptime_msc"] - from_q["observed_uptime_msc"] > 3000
                    or to_q["observed_uptime_msc"] < from_q["observed_uptime_msc"]):
                raise ValueError("operating_step_proof")
            row = payload["row"]
            _validate_clock_row(row)
            if (row["server_from"] != from_q["server_msc"] // 1000
                    or row["server_until"] != to_q["server_msc"] // 1000
                    or row["offset_seconds"] != lease["offset_seconds"]
                    or row["utc_from"] != row["server_from"] - lease["offset_seconds"]
                    or row["utc_until"] != row["server_until"] - lease["offset_seconds"]):
                raise ValueError("operating_step_proof")
            # Lease-window expiry: the step's UTC span must lie inside
            # the referenced lease's half-open [observed, expires) window.
            # A step ending at or after expiry refuses, even when its
            # quotes agree with each other.
            if (row["utc_from"] < lease["observed_utc"]
                    or row["utc_from"] >= lease["expires_utc"]
                    or row["utc_until"] > lease["expires_utc"]):
                raise ValueError("operating_step_proof")
            rows.append((row, record["sequence"], record["digest"]))
        elif kind == "coalesce":
            steps = []
            for ref in payload["step_records"]:
                ref_record = by_sequence.get(ref)
                if ref_record is None or ref_record["kind"] != "step" \
                        or ref_record["sequence"] >= record["sequence"]:
                    raise ValueError("operating_coalesce_proof_ref")
                steps.append(ref_record)
            if not steps:
                raise ValueError("operating_coalesce_proof")
            covered = {seq: row for row, seq, _ in rows}
            step_rows = []
            for ref_record in steps:
                if ref_record["sequence"] not in covered:
                    raise ValueError("operating_coalesce_proof")
                step_rows.append(covered[ref_record["sequence"]])
            for first, second in zip(step_rows, step_rows[1:], strict=False):
                if (first["server_until"] != second["server_from"]
                        or first["utc_until"] != second["utc_from"]
                        or first["offset_seconds"] != second["offset_seconds"]):
                    raise ValueError("operating_coalesce_gap")
            row = payload["row"]
            _validate_clock_row(row)
            if (row["server_from"] != step_rows[0]["server_from"]
                    or row["server_until"] != step_rows[-1]["server_until"]
                    or row["utc_from"] != step_rows[0]["utc_from"]
                    or row["utc_until"] != step_rows[-1]["utc_until"]
                    or row["offset_seconds"] != step_rows[0]["offset_seconds"]):
                raise ValueError("operating_coalesce_proof")
            # prior_coverage_digest must be the digest of the coverage
            # exactly as it stood before this coalesce (same field order
            # and encoding as coverage_digest): coalescing changes only
            # the index/view, never the underlying rows.
            pre_coverage = {"binding": dict(head["binding"]),
                            "historical_digest": lease_historical or "",
                            "previous_digest": "", "digest": "",
                            "policy_generation": lease_generation or 0,
                            "sequence": len(rows),
                            "rows": [row for row, _, _ in rows],
                            "row_proof_records": [seq for _, seq, _ in rows],
                            "proof_chain_digests": [digest for _, _, digest in rows]}
            if coverage_digest(pre_coverage) != payload["prior_coverage_digest"]:
                raise ValueError("operating_coalesce_proof")
            used = {ref_record["sequence"] for ref_record in steps}
            rows = [item for item in rows if item[1] not in used]
            rows.append((row, record["sequence"], record["digest"]))
        elif kind == "transition":
            _require_fields(payload, ("binding", "old_lineage_root", "new_lineage_root",
                                      "old_historical_digest", "new_historical_digest",
                                      "old_policy_generation", "new_policy_generation",
                                      "old_proof_sequence", "old_proof_digest",
                                      "new_policy_digest", "candidate_lease_digest",
                                      "preserved_state_digest",
                                      "consumed_mapping_digest"), "transition")
            if payload["old_policy_generation"] >= payload["new_policy_generation"]:
                raise ValueError("operating_transition_proof")
        else:
            raise ValueError("operating_proof_kind")
    if previous_digest != head["last_digest"]:
        raise ValueError("operating_head_digest")
    if lineages:
        known = {lineage.get("historical_digest") for lineage in lineages}
        if lease_historical is not None and lease_historical not in known:
            raise ValueError("operating_replay_lineage")
    coverage = {"binding": dict(head["binding"]),
                "historical_digest": lease_historical or "",
                "previous_digest": "", "digest": "",
                "policy_generation": lease_generation or 0,
                "sequence": len(rows),
                "rows": [row for row, _, _ in rows],
                "row_proof_records": [seq for _, seq, _ in rows],
                "proof_chain_digests": [digest for _, _, digest in rows]}
    coverage["digest"] = coverage_digest(coverage)
    return coverage


def coverage_digest(coverage: dict) -> str:
    payload = (_enc_binding(coverage["binding"]) + _b_text(coverage["historical_digest"])
               + _b_text(coverage["previous_digest"])
               + _b_long(coverage["policy_generation"]) + _b_long(coverage["sequence"]))
    payload += _b_int(len(coverage["rows"])) + b"".join(
        _enc_clock_row(r) for r in coverage["rows"])
    payload += _b_int(len(coverage["row_proof_records"])) + b"".join(
        _b_long(v) for v in coverage["row_proof_records"])
    payload += _b_int(len(coverage["proof_chain_digests"])) + b"".join(
        _b_text(v) for v in coverage["proof_chain_digests"])
    return hashlib.sha256(payload).hexdigest()


def coverage_append(original: dict, proposed: dict, historical: dict) -> dict:
    """Structural append only: prefix preservation, digest chain, row
    validity, 512 bound, parallel-array agreement and historical-overlap
    agreement. Observed continuity is proven by replay, not by this."""
    for coverage in (original, proposed):
        _require_fields(coverage, ("binding", "historical_digest", "previous_digest",
                                   "digest", "policy_generation", "sequence", "rows",
                                   "row_proof_records", "proof_chain_digests"),
                        "coverage")
    if original["binding"] != proposed["binding"]:
        raise ValueError("operating_coverage_binding")
    if original["rows"]:
        if proposed["previous_digest"] != original["digest"]:
            raise ValueError("operating_coverage_chain")
        if original["digest"] != coverage_digest(original):
            raise ValueError("operating_coverage_digest")
    if proposed["digest"] != coverage_digest(proposed):
        raise ValueError("operating_coverage_digest")
    if len(proposed["rows"]) > COVERAGE_MAX_ROWS:
        raise ValueError("operating_coverage_capacity")
    if (len(proposed["row_proof_records"]) != len(proposed["rows"])
            or len(proposed["proof_chain_digests"]) != len(proposed["rows"])):
        raise ValueError("operating_coverage_arrays")
    if any(not _is_hex64(d) for d in proposed["proof_chain_digests"]):
        raise ValueError("operating_coverage_digest_format")
    if any(v <= 0 for v in proposed["row_proof_records"]):
        raise ValueError("operating_coverage_proof_ref")
    if proposed["row_proof_records"] != sorted(proposed["row_proof_records"]) \
            or len(set(proposed["row_proof_records"])) != len(proposed["row_proof_records"]):
        raise ValueError("operating_coverage_proof_ref")
    if original["rows"]:
        if proposed["rows"][:len(original["rows"])] != original["rows"]:
            raise ValueError("operating_coverage_prefix")
        if proposed["sequence"] <= original["sequence"]:
            raise ValueError("operating_coverage_sequence")
        if proposed["policy_generation"] != original["policy_generation"]:
            raise ValueError("operating_coverage_generation")
        if proposed["historical_digest"] != original["historical_digest"]:
            raise ValueError("operating_coverage_history")
    else:
        if proposed["historical_digest"] != clock_map_digest(historical):
            raise ValueError("operating_coverage_history")
    new_rows = proposed["rows"][len(original["rows"]):]
    previous_until = original["rows"][-1]["server_until"] if original["rows"] else None
    for row in new_rows:
        _validate_clock_row(row)
        if previous_until is not None and row["server_from"] < previous_until:
            raise ValueError("operating_coverage_overlap")
        previous_until = row["server_until"]
        for hist_row in historical.get("rows", []):
            overlap_from = max(row["server_from"], hist_row["server_from"])
            overlap_until = min(row["server_until"], hist_row["server_until"])
            if overlap_from < overlap_until and row["offset_seconds"] != hist_row["offset_seconds"]:
                raise ValueError("operating_coverage_history_conflict")
    return proposed


def clock_map_append(old: dict, new: dict) -> dict:
    """Historical append: old rows are an exact prefix; new rows advance
    forward only, without overlap or backtracking. Offset rewrites of an
    old row are refused here, not reinterpreted."""
    old_rows, new_rows = old.get("rows", []), new.get("rows", [])
    if new_rows[:len(old_rows)] != old_rows:
        raise ValueError("operating_map_prefix")
    if new.get("server_from") != old.get("server_from"):
        raise ValueError("operating_map_start")
    previous_server = old_rows[-1]["server_until"] if old_rows else old.get("server_from", 0)
    previous_utc = old_rows[-1]["utc_until"] if old_rows else None
    for row in new_rows[len(old_rows):]:
        if (row["server_from"] < previous_server
                or (previous_utc is not None and row["utc_from"] < previous_utc)):
            raise ValueError("operating_map_backtrack")
        if (row["server_from"] >= row["server_until"]
                or row["utc_from"] >= row["utc_until"]
                or row["server_from"] - row["offset_seconds"] != row["utc_from"]
                or row["server_until"] - row["offset_seconds"] != row["utc_until"]
                or not row["provenance"] or not row["version"]):
            raise ValueError("operating_map_row")
        previous_server, previous_utc = row["server_until"], row["utc_until"]
    return new


def operating_view(historical: dict, lineages) -> dict:
    """Effective view: historical rows plus lineage coverage rows, merged
    over identical offsets. Any overlapping interval with a different
    offset (including repeated wall time with two UTC images) refuses
    the whole view. Configuration identity stays historical."""
    intervals = []
    for row in historical.get("rows", []):
        intervals.append({"server_from": row["server_from"],
                          "server_until": row["server_until"],
                          "offset_seconds": row["offset_seconds"],
                          "provenance": row["provenance"], "version": row["version"],
                          "historical": True})
    for lineage in lineages or []:
        coverage = lineage.get("coverage", {})
        for row in coverage.get("rows", []):
            _validate_clock_row(row)
            intervals.append({"server_from": row["server_from"],
                              "server_until": row["server_until"],
                              "offset_seconds": row["offset_seconds"],
                              "provenance": row["provenance"],
                              "version": row["version"], "historical": False})
    intervals.sort(key=lambda item: (item["server_from"], item["server_until"]))
    merged = []
    for item in intervals:
        if merged:
            current = merged[-1]
            if item["server_from"] < current["server_until"]:
                if item["offset_seconds"] != current["offset_seconds"]:
                    raise ValueError("operating_view_conflict")
                current["server_until"] = max(current["server_until"],
                                              item["server_until"])
                if item["historical"]:
                    current["provenance"], current["version"] = (
                        item["provenance"], item["version"])
                continue
        merged.append(dict(item))
    rows = [{"server_from": item["server_from"], "server_until": item["server_until"],
             "utc_from": item["server_from"] - item["offset_seconds"],
             "utc_until": item["server_until"] - item["offset_seconds"],
             "offset_seconds": item["offset_seconds"],
             "provenance": item["provenance"], "version": item["version"]}
            for item in merged]
    effective = dict(historical)
    effective["rows"] = rows
    if rows:
        effective["server_from"] = rows[0]["server_from"]
        effective["server_until"] = rows[-1]["server_until"]
    return effective


def find_uncovered(effective: dict, from_server: int, until_server: int):
    gaps = []
    cursor = from_server
    for row in sorted(effective.get("rows", []), key=lambda r: r["server_from"]):
        if row["server_until"] <= cursor:
            continue
        if row["server_from"] > cursor:
            gaps.append((cursor, min(row["server_from"], until_server)))
            cursor = row["server_until"]
        else:
            cursor = max(cursor, row["server_until"])
        if cursor >= until_server:
            break
    if cursor < until_server:
        gaps.append((cursor, until_server))
    return gaps


def _span_covered(effective: dict, server_from: int, server_until: int) -> bool:
    return not find_uncovered(effective, server_from, server_until)


def bar_ready(effective: dict, timeframe: str, server_open, server_close,
              successor_open, *, developing: bool = False) -> bool:
    """A completed bar needs a unique mapping for open, nominal close and
    observed successor open, an exact 300/3600 s mapped close-open span,
    successor mapped at/after close, and continuous coverage of the whole
    span. Equal endpoint offsets never bridge an internal gap. A
    developing H1 needs only its actually observed open (future close
    exempt); it never creates a source-close decision retroactively."""
    durations = {"M5": 300, "H1": 3600}
    if timeframe not in durations:
        raise ValueError("operating_bar_timeframe")
    try:
        open_utc = _map_time(server_open, effective)
    except ValueError:
        return False
    if developing and server_close is None:
        return True
    if server_close is None or successor_open is None:
        return False
    try:
        close_utc = _map_time(server_close, effective)
        successor_utc = _map_time(successor_open, effective)
    except ValueError:
        return False
    if close_utc - open_utc != durations[timeframe]:
        return False
    if successor_utc < close_utc:
        return False
    return _span_covered(effective, server_open, server_close)


def _canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --- Preserved-state digest (F-C3): canonical text, shared with native ---
# The native AZOperatingPreservedStateText in OperatingClock.mqh builds
# BYTE-IDENTICAL text for the same logical state (same lines, same field
# order, same escaping, doubles with %.8f, lines terminated by "\n").
# The digest is SHA256 of that text. The old counts-only digest (config
# id/version + region/attempt counts + watermarks + sequence floor) is
# gone: two states differing only in a region/attempt content, a raw bar,
# or the collection identity now digest differently in both languages.
# Cross-mirror rule: a Windows reviewer can rebuild this text from the
# native structs and must obtain the same digest as this function for
# the same fixture values; the native cases assert the same sensitivity.
# Economics lines include the economics symbol; BE lines include the BE
# policy binding (both present in the native structs); bar envelopes are
# excluded in both languages (Python bar dicts carry no envelope).
def _preserved_escape(value) -> str:
    text = "" if value is None else str(value)
    return (text.replace("\\", "\\\\").replace("|", "\\|")
            .replace("\n", "\\n").replace("\r", "\\r"))


def _preserved_int(value, default=0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _preserved_num(value) -> str:
    try:
        return f"{float(value):.8f}"
    except (TypeError, ValueError):
        return "0.00000000"


def _preserved_binding(binding) -> list:
    binding = binding if type(binding) is dict else {}
    return [_preserved_escape(binding.get("server", "")),
            _preserved_escape(binding.get("login", "")),
            _preserved_escape(binding.get("symbol", "")),
            _preserved_escape(binding.get("magic", ""))]


def _preserved_bar(bar) -> str:
    bar = bar if type(bar) is dict else {}

    def optional_text(field):
        value = bar.get(field)
        if type(value) is dict:
            return ("1" if value.get("present") else "0",
                    _preserved_escape(value.get("value", "")))
        if value is None:
            return "0", ""
        return "1", _preserved_escape(value)

    def optional_num(field):
        value = bar.get(field)
        if type(value) is dict:
            return ("1" if value.get("present") else "0",
                    _preserved_num(value.get("value", 0)))
        if value is None:
            return "0", "0.00000000"
        return "1", _preserved_num(value)

    utc_open_present, utc_open = optional_text("utc_open")
    utc_close_present, utc_close = optional_text("utc_close")
    spread_present, spread = optional_num("spread")
    flags = bar.get("quality_flags") or []
    fields = [_preserved_escape(bar.get("id", "")),
              _preserved_escape(bar.get("timeframe", "")),
              str(_preserved_int(bar.get("server_open"))),
              str(_preserved_int(bar.get("server_close"))),
              utc_open_present, utc_open, utc_close_present, utc_close,
              _preserved_num(bar.get("open")), _preserved_num(bar.get("high")),
              _preserved_num(bar.get("low")), _preserved_num(bar.get("close")),
              _preserved_num(bar.get("volume")), spread_present, spread,
              ",".join(_preserved_escape(flag) for flag in flags)]
    return "bar|" + "|".join(fields)


def _preserved_economics(economics) -> list:
    lines = []
    for item in economics or []:
        if type(item) is not dict:
            item = {"id": item}
        spec = item.get("spec") if type(item.get("spec")) is dict else {}
        fields = [_preserved_escape(item.get("id", "")),
                  _preserved_escape(item.get("symbol", "")),
                  _preserved_escape(item.get("source_id", "")),
                  str(_preserved_int(item.get("valid_from"))),
                  str(_preserved_int(item.get("valid_until"))),
                  _preserved_num(spec.get("tick_size", item.get("tick_size"))),
                  _preserved_num(spec.get("tick_value", item.get("tick_value"))),
                  _preserved_num(spec.get("point", item.get("point"))),
                  _preserved_num(spec.get("contract_size", item.get("contract_size"))),
                  _preserved_num(spec.get("volume_min", item.get("volume_min"))),
                  _preserved_num(spec.get("volume_max", item.get("volume_max"))),
                  _preserved_num(spec.get("volume_step", item.get("volume_step"))),
                  str(_preserved_int(spec.get("digits", item.get("digits")))),
                  _preserved_escape(spec.get("currency", item.get("currency", ""))),
                  _preserved_num(item.get("volume_limit")),
                  _preserved_num(item.get("commission_per_lot")),
                  _preserved_num(item.get("future_swap_per_lot")),
                  _preserved_num(item.get("deviation_per_lot"))]
        lines.append("economics|" + "|".join(fields))
    return lines


def preserved_state_text(original: dict) -> str:
    """Canonical preserved-state text for a recovery original.

    Field order is fixed and shared with native
    AZOperatingPreservedStateText: config (non-clock), economics, anchor,
    BE policy, feed M5 bars, feed H1 bars, strategy bars, consumed
    regions (contents), attempts (contents), watermark, collection
    identity, service sequence floor. The clock map itself is deliberately
    excluded: it is committed separately as the old/new historical
    digests in the transition proof.
    """
    configuration = original.get("configuration", {}) if type(original) is dict else {}
    checkpoint = original.get("checkpoint", {}) if type(original) is dict else {}
    binding = configuration.get("binding", {})
    lines = ["az03-preserved-v1"]
    config_fields = _preserved_binding(binding) + [
        _preserved_escape(configuration.get("id", "")),
        _preserved_escape(configuration.get("version", "")),
        _preserved_escape(configuration.get("source_id", "")),
        _preserved_escape(configuration.get("build_hash", "")),
        _preserved_escape(configuration.get("reference_hash", "")),
        "1" if configuration.get("confirmed") else "0"]
    lines.append("config|" + "|".join(config_fields))
    economics = configuration.get("economics") or []
    lines.append(f"economics|{len(economics)}")
    lines.extend(_preserved_economics(economics))
    anchor = configuration.get("anchor") if type(configuration.get("anchor")) is dict else {}
    anchor_fields = [_preserved_escape(anchor.get("id", "")),
                     _preserved_escape(anchor.get("coverage_id", "")),
                     _preserved_escape(anchor.get("ledger_digest", "")),
                     str(_preserved_int(anchor.get("from_server"))),
                     str(_preserved_int(anchor.get("until_server"))),
                     "1" if anchor.get("synchronized") else "0",
                     "1" if anchor.get("complete") else "0",
                     "1" if anchor.get("flat_at_start") else "0",
                     _preserved_num(anchor.get("opening_balance"))]
    lines.append("anchor|" + "|".join(anchor_fields))
    be_policy = configuration.get("be_policy")
    be_policy = be_policy if type(be_policy) is dict else {}
    reserve = be_policy.get("reserve_per_lot")
    if type(reserve) is dict:
        reserve_present = "1" if reserve.get("present") else "0"
        reserve_value = _preserved_num(reserve.get("value"))
    elif reserve is None:
        reserve_present, reserve_value = "0", "0.00000000"
    else:
        reserve_present, reserve_value = "1", _preserved_num(reserve)
    lines.append("be|" + "|".join(
        _preserved_binding(be_policy.get("binding", {})) + [
            _preserved_escape(be_policy.get("id", "")),
            _preserved_escape(be_policy.get("source_id", "")),
            _preserved_escape(be_policy.get("version", "")),
            reserve_present, reserve_value]))
    for key, label in (("feed_bars", "feed-m5"), ("feed_h1_bars", "feed-h1"),
                       ("strategy_bars", "strategy")):
        bars = original.get(key) or []
        lines.append(f"{label}|{len(bars)}")
        lines.extend(_preserved_bar(bar) for bar in bars)
    regions = original.get("consumed_regions") or []
    lines.append(f"regions|{len(regions)}")
    for region in regions:
        if type(region) is not dict:
            region = {"region_id": region}
        fields = [_preserved_escape(region.get("region_id", region.get("id", ""))),
                  _preserved_escape(region.get("structure_id", "")),
                  _preserved_escape(region.get("utc", "")),
                  _preserved_escape(region.get("setup_id", "")),
                  _preserved_escape(region.get("evidence_id", "")),
                  _preserved_num(region.get("low")),
                  _preserved_num(region.get("high")),
                  str(_preserved_int(region.get("entered")))]
        lines.append("region|" + "|".join(fields))
    attempts = original.get("attempts") or []
    lines.append(f"attempts|{len(attempts)}")
    for attempt in attempts:
        if type(attempt) is not dict:
            attempt = {"id": attempt}
        lines.append("attempt|" + "|".join([
            _preserved_escape(attempt.get("id", "")),
            _preserved_escape(attempt.get("setup_id", "")),
            _preserved_escape(attempt.get("utc", "")),
            _preserved_escape(attempt.get("status", ""))]))
    last_strategy_close = original.get("last_strategy_close", original.get("watermark"))
    lines.append("watermark|" + "|".join([
        str(_preserved_int(checkpoint.get("last_server"))),
        str(_preserved_int(checkpoint.get("last_utc"))),
        str(_preserved_int(last_strategy_close))]))
    collection_id = original.get("collection_id", configuration.get("id", ""))
    lines.append("collection|" + _preserved_escape(collection_id))
    lines.append(f"floor|{_preserved_int(checkpoint.get('accepted_service_sequence'))}")
    return "\n".join(lines) + "\n"


def preserved_state_digest(original: dict) -> str:
    return hashlib.sha256(preserved_state_text(original).encode("utf-8")).hexdigest()


def recovery_stage(original: dict, proposal: dict, store, *, runtime=None) -> dict:
    """Pure I3 candidate construction (native AZClockRecoveryStage mirror).

    Stage freezes the proposed map/policy bytes and builds the transition
    proof, but grants NO capability: the candidate's operating_capability
    stays False until recovery_confirm rechecks fresh expiry and the
    full-flat guard. The native Confirm additionally rechecks the runtime
    challenge, the current quote and the account snapshot.
    """
    import copy
    configuration = original["configuration"]
    checkpoint = original["checkpoint"]
    old_hist = configuration["clock"]
    new_hist = proposal["historical"]
    new_policy = proposal["policy"]
    candidate_lease = proposal["candidate_lease"]
    proof_head = proposal["proof_head"]
    clock_map_append(old_hist, new_hist)
    validate_lease_policy(new_policy)
    old_policy = checkpoint["policy"]
    if new_policy["generation"] != old_policy["generation"] + 1:
        raise ValueError("operating_recovery_generation")
    if new_policy["historical_digest"] != clock_map_digest(new_hist):
        raise ValueError("operating_recovery_map_digest")
    if not binding_matches(new_policy["binding"], configuration["binding"]):
        raise ValueError("operating_recovery_binding")
    validate_lease_structural(candidate_lease, new_policy)
    if (proof_head.get("last_sequence", 0) > 0
            or proof_head.get("last_batch_name")):
        if proof_head.get("manifest_digest"):
            if hashlib.sha256(_enc_proof_head_fields(proof_head)).hexdigest() \
                    != proof_head["manifest_digest"]:
                raise ValueError("operating_head_digest")
    # ROUND14 Task 4: digest-qualified lineage ids, matching the
    # native AZClockLineageId contract, the cursor and certification.
    old_lineage = {"id": (f"lineage-{old_policy['generation']}-"
                          f"{policy_digest(old_policy)}"),
                   "historical_digest": clock_map_digest(old_hist),
                   "historical": copy.deepcopy(old_hist),
                   "policy": copy.deepcopy(old_policy),
                   "coverage": copy.deepcopy(checkpoint["coverage"]),
                   "proof_head": copy.deepcopy(checkpoint["proof_head"]),
                   "transition_digest": ""}
    prior_lineages = copy.deepcopy(checkpoint.get("lineages", []))
    # F-C7: match the native append_old rule exactly. A first recovery
    # from an empty checkpoint (generation 0, no coverage rows, no proof
    # head) appends no degenerate lineage-0; the new lineage is the
    # first lineage. Any checkpoint with operating content freezes its
    # old lineage, as before.
    has_operating_content = (old_policy.get("generation", 0) >= 1
                             or bool(checkpoint.get("coverage", {}).get("rows"))
                             or checkpoint.get("proof_head", {}).get("last_sequence", 0) > 0)
    if prior_lineages:
        last = prior_lineages[-1]
        # ROUND20 Item 3 mirror of the native already-rule: same policy
        # bytes (digest equality) mean the checkpoint policy's lineage
        # is already retained, even when Timer adoption advanced the
        # checkpoint head/coverage past the lineage's authorization-time
        # values. Without this, a policy Confirm that installs its
        # lineage (native ROUND20 Item 3) followed by adoption would
        # stage a duplicate old lineage on recovery.
        # ROUND20 Item 3 FIX (review I2): the triple leg matches the
        # native scalars exactly — policy generation, coverage
        # sequence, proof-head last sequence — NOT full-dict equality,
        # which is strictly narrower (same scalars with policy bytes
        # differing, e.g. only the confirmed flag, is already-true
        # natively but appended in the old mirror).
        last_policy = last.get("policy") if type(last) is dict else None
        last_coverage = last.get("coverage") if type(last) is dict else None
        last_head = last.get("proof_head") if type(last) is dict else None
        triple_match = (
            type(last_policy) is dict and type(last_coverage) is dict
            and type(last_head) is dict
            and last_policy.get("generation") == old_policy.get("generation")
            and last_coverage.get("sequence") == checkpoint["coverage"].get("sequence")
            and last_head.get("last_sequence") == checkpoint["proof_head"].get("last_sequence"))
        if (triple_match
                or policy_digest(last["policy"]) == policy_digest(old_policy)):
            lineages_before_new = prior_lineages
        else:
            lineages_before_new = prior_lineages + [old_lineage]
    elif has_operating_content:
        lineages_before_new = [old_lineage]
    else:
        lineages_before_new = []
    # The new history must not conflict with any already-consumed
    # operating interval, even where the final watermark agrees.
    operating_view(new_hist, lineages_before_new)
    preserved_digest = preserved_state_digest(original)
    consumed_spans = sorted(original.get("consumed_spans", []))
    consumed_digest = _sha_text(_canonical_json(consumed_spans))
    # Consumed spans must map exactly under the new history: no rewritten
    # UTC image, no gap over a consumed interval.
    effective = operating_view(new_hist, lineages_before_new)
    # F-C5 (Python side): a consumed region that carries an entered UTC
    # must lie inside the new effective view's UTC spans. Identity-only
    # regions (plain strings, no entered time) carry no time to check
    # and are covered by the preserved digest instead; the native side
    # checks every region because its struct always carries entered.
    for region in original.get("consumed_regions") or []:
        entered = region.get("entered") if type(region) is dict else None
        if entered is None:
            continue
        covered = any(row["utc_from"] <= entered < row["utc_until"]
                      for row in effective["rows"])
        if not covered and effective["rows"] \
                and entered == effective["rows"][-1]["utc_until"]:
            covered = True
        if not covered:
            raise ValueError("operating_recovery_consumed_region")
    for server_from, server_until, utc_from, utc_until in consumed_spans:
        if utc_until - utc_from != server_until - server_from:
            raise ValueError("operating_recovery_consumed_mapping")
        cursor = server_from
        while cursor < server_until:
            covering = None
            for row in effective["rows"]:
                if row["server_from"] <= cursor < row["server_until"]:
                    covering = row
                    break
            if covering is None:
                raise ValueError("operating_recovery_consumed_gap")
            segment_until = min(server_until, covering["server_until"])
            expected_utc = utc_from + (cursor - server_from)
            if cursor - covering["offset_seconds"] != expected_utc:
                raise ValueError("operating_recovery_consumed_mapping")
            cursor = segment_until
    new_map_digest = clock_map_digest(new_hist)
    new_policy_digest = policy_digest(new_policy)
    old_root = checkpoint["lineage_root"]
    new_root = _sha_text(old_root + new_map_digest + new_policy_digest + consumed_digest)
    transition = {"binding": dict(configuration["binding"]),
                  "old_lineage_root": old_root, "new_lineage_root": new_root,
                  "old_historical_digest": clock_map_digest(old_hist),
                  "new_historical_digest": new_map_digest,
                  "old_policy_generation": old_policy["generation"],
                  "new_policy_generation": new_policy["generation"],
                  "old_proof_sequence": checkpoint["proof_head"].get("last_sequence", 0),
                  "old_proof_digest": checkpoint["proof_head"].get("last_digest", ""),
                  "new_policy_digest": new_policy_digest,
                  "candidate_lease_digest": lease_digest(candidate_lease),
                  "preserved_state_digest": preserved_digest,
                  "consumed_mapping_digest": consumed_digest}
    transition_digest = hashlib.sha256(_enc_transition_proof(transition)).hexdigest()
    new_lineage = {"id": (f"lineage-{new_policy['generation']}-"
                          f"{policy_digest(new_policy)}"),
                   "historical_digest": new_map_digest,
                   "historical": copy.deepcopy(new_hist),
                   "policy": copy.deepcopy(new_policy),
                   "coverage": copy.deepcopy(checkpoint["coverage"]),
                   "proof_head": copy.deepcopy(proof_head),
                   "transition_digest": transition_digest}
    candidate = copy.deepcopy(original)
    candidate["configuration"] = copy.deepcopy(configuration)
    candidate["configuration"]["clock"] = copy.deepcopy(new_hist)
    candidate["checkpoint"] = copy.deepcopy(checkpoint)
    candidate["checkpoint"]["policy"] = copy.deepcopy(new_policy)
    candidate["checkpoint"]["lease"] = copy.deepcopy(candidate_lease)
    candidate["checkpoint"]["coverage"] = copy.deepcopy(checkpoint["coverage"])
    candidate["checkpoint"]["proof_head"] = copy.deepcopy(proof_head)
    candidate["checkpoint"]["lineages"] = lineages_before_new + [new_lineage]
    candidate["checkpoint"]["lineage_root"] = new_root
    candidate["transition_proof"] = transition
    candidate["operating_capability"] = False
    return candidate


def recovery_confirm(candidate: dict, *, flat: bool, pending_order: bool,
                     candidate_lease: dict, now_utc: int) -> dict:
    """Confirm-time pure gates: full-flat account, no pending order, the
    staged candidate lease unchanged, and the lease still inside its
    half-open 600 s window at actual Confirm. The native Confirm also
    re-runs runtime.Now against the current quote and challenge.

    ROUND20 Item 3 FIX (review C1): a successful Confirm flips the
    committed checkpoint policy AND the new lineage policy to
    confirmed, mirroring the native Apply flip of the local proposal
    copy before StageWithCheckpoint. Without this, the native
    post-commit AZPublishAuthorizedPolicy export would refuse with
    operating_policy_unconfirmed and poison the controller.

    ROUND20 Item 8: the flip ALSO recomputes every field derived
    from the policy bytes, because natively StageWithCheckpoint
    runs on the already-flipped bytes (Controller.mqh:661, before
    the StageWithCheckpoint call): the new policy digest, the new
    lineage id (lineage-<generation>-<policy_digest>), the lineage
    root (which binds the new policy digest), the transition
    proof's new_policy_digest / new_lineage_root, and the staged
    transition proof digest itself. Before this fix the mirror's
    staged transition proof still bound the PRE-CONFIRM policy
    digest (Item 3 re-review carried observation); no test
    asserted that binding. Prior lineages are never touched, and
    the staged candidate object itself is never mutated (the
    recompute runs on the committed deepcopy only). When no staged
    transition proof is present (a hand-built candidate), only the
    confirmed flags flip, as before.
    """
    import copy
    if not flat or pending_order:
        raise ValueError("operating_recovery_flat")
    staged = candidate["checkpoint"]["lease"]
    if staged != candidate_lease:
        raise ValueError("operating_recovery_lease_changed")
    if not (candidate_lease["observed_utc"] <= now_utc < candidate_lease["expires_utc"]):
        raise ValueError("operating_recovery_expired")
    committed = copy.deepcopy(candidate)
    committed["operating_capability"] = True
    committed["checkpoint"]["policy"]["confirmed"] = True
    lineages = committed["checkpoint"].get("lineages") or []
    if lineages:
        lineages[-1]["policy"]["confirmed"] = True
    # ROUND20 Item 8: recompute the flipped-derived fields so the
    # committed transition proof binds the CONFIRMED policy digest,
    # exactly as native StageWithCheckpoint does when it runs on
    # the already-flipped proposal bytes. The staged values needed
    # are all recoverable from the staged transition proof itself:
    # old_lineage_root (the pre-stage root), new_historical_digest
    # (the new map digest) and consumed_mapping_digest are
    # flip-independent, so only the policy-digest leg changes.
    transition = committed.get("transition_proof")
    # A staged candidate always carries a transition digest on its
    # new lineage; a hand-built candidate without one keeps the old
    # flags-only behaviour (its policy bytes were never staged, so
    # there is no staged digest to realign).
    if (type(transition) is dict and lineages
            and lineages[-1].get("transition_digest")
            and all(type(transition.get(field)) is str
                    and transition[field]
                    for field in ("old_lineage_root",
                                  "new_historical_digest",
                                  "consumed_mapping_digest"))):
        flipped_policy = committed["checkpoint"]["policy"]
        try:
            flipped_digest = policy_digest(flipped_policy)
        except (ValueError, KeyError, TypeError):
            return committed
        if flipped_digest == transition.get("new_policy_digest"):
            # Already-flipped stage (identity): every derived field
            # already binds the confirmed bytes; nothing to redo.
            return committed
        new_root = _sha_text(transition["old_lineage_root"]
                             + transition["new_historical_digest"]
                             + flipped_digest
                             + transition["consumed_mapping_digest"])
        new_transition = dict(transition)
        new_transition["new_policy_digest"] = flipped_digest
        new_transition["new_lineage_root"] = new_root
        new_digest = hashlib.sha256(
            _enc_transition_proof(new_transition)).hexdigest()
        committed["transition_proof"] = new_transition
        committed["checkpoint"]["lineage_root"] = new_root
        new_lineage = lineages[-1]
        new_lineage["id"] = (f"lineage-{flipped_policy['generation']}-"
                             f"{flipped_digest}")
        new_lineage["transition_digest"] = new_digest
    return committed


def _coverage_equal(a, b) -> bool:
    # Mirror of native AZClockCoverageEqual (OperatingClock.mqh): digest,
    # sequence, policy generation, historical digest, rows field-for-field,
    # proof references and chain digests. Missing fields mean "not equal"
    # (fail closed into the append path / refusal), never a match.
    if type(a) is not dict or type(b) is not dict:
        return False
    fields = ("digest", "sequence", "policy_generation", "historical_digest",
              "rows", "row_proof_records", "proof_chain_digests")
    if any(field not in a or field not in b for field in fields):
        return False
    return all(a[field] == b[field] for field in fields)


def service_clock_operating(service: dict, configuration: dict, checkpoint: dict,
                            runtime, quote: dict, marker: dict) -> int:
    """Runtime-taking AZServiceClock mirror (native OperatingClock.mqh).

    The old four-argument historical-only overload is unchanged and stays
    the only path for v1 snapshots. This overload requires a v2 snapshot
    with lease-v1 evidence, a service sequence at/above the accepted
    floor, and a live runtime anchor; it returns derived UTC milliseconds
    and never accepts a caller-supplied now.

    ROUND16 Section A (I-2 restoration): when the service coverage
    EQUALS the checkpoint coverage, the frame must also match the
    committed proof head (when the checkpoint head is set) AND the
    committed lease id exactly — the native equality path, restored.
    A genuine renewal does NOT pass here with a new lease id against
    the old checkpoint: it must first go through Timer adoption, which
    updates the checkpoint lease/head together, and only then satisfies
    this check against the new checkpoint. Non-equal coverage still
    follows the append path below (and refuses on append failure)."""
    if not configuration.get("confirmed"):
        raise ValueError("operating_service_configuration")
    if not binding_matches(service.get("binding", {}), configuration.get("binding", {})):
        raise ValueError("operating_service_binding")
    if (service.get("config_id") != configuration.get("id")
            or service.get("config_version") != configuration.get("version")):
        raise ValueError("operating_service_configuration")
    if (service.get("clock_status") != "ready"
            or service.get("clock_source_id") != CLOCK_SOURCE_ID
            or service.get("clock_source_version") != CLOCK_LEASE_SOURCE_VERSION):
        raise ValueError("operating_service_source")
    if service.get("sequence", 0) < checkpoint.get("accepted_service_sequence", 0):
        raise ValueError("operating_service_sequence_floor")
    lease = service.get("lease")
    if type(lease) is not dict:
        raise ValueError("operating_service_lease")
    if not binding_matches(lease.get("binding", {}), configuration.get("binding", {})):
        raise ValueError("operating_service_binding")
    validate_lease_structural(lease, checkpoint["policy"])
    coverage = service.get("coverage")
    if type(coverage) is not dict:
        raise ValueError("operating_service_coverage")
    checkpoint_coverage = checkpoint.get("coverage")
    if _coverage_equal(coverage, checkpoint_coverage):
        # Equality path (restored Section A): same coverage must carry
        # the same committed head and the same committed lease id.
        head = service.get("proof_head") or {}
        checkpoint_head = checkpoint.get("proof_head") or {}
        if checkpoint_head.get("last_sequence", 0) > 0 and (
                head.get("last_digest") != checkpoint_head.get("last_digest")
                or head.get("last_sequence") != checkpoint_head.get("last_sequence")):
            raise ValueError("operating_service_head")
        checkpoint_lease = checkpoint.get("lease")
        if (type(checkpoint_lease) is not dict
                or checkpoint_lease.get("id") != lease.get("id")):
            raise ValueError("operating_service_lease")
    elif coverage.get("rows"):
        coverage_append(checkpoint_coverage, coverage, configuration["clock"])
    elif coverage.get("row_proof_records") or coverage.get("proof_chain_digests"):
        raise ValueError("operating_service_coverage")
    # ROUND16 Section C (Section A M1): native AZServiceClock refuses
    # empty coverage carrying proof references AFTER the equality /
    # append branches (OperatingClock.mqh:2417-2419). The equality
    # path above could previously pass a coverage-equal empty
    # coverage with proof refs; this unconditional check closes it
    # in the mirror exactly as native does.
    if not coverage.get("rows") and (
            coverage.get("row_proof_records")
            or coverage.get("proof_chain_digests")):
        raise ValueError("operating_service_coverage")
    if runtime is None or not runtime.anchored:
        raise ValueError("operating_service_runtime")
    return runtime.now(lease, quote, marker)


def validate_operating_coverage_shape(coverage: dict, evidence: dict) -> tuple[bool, list[str]]:
    """ROUND14 Task 5 shape validation ONLY.

    Complete typed shape: mandatory hex64 chain digests, exact array
    lengths, strictly increasing proof references, well-formed rows,
    and a well-formed lease-v1 proof head. Shape validity is NOT
    qualified evidence and never certifies coverage on its own; only
    :func:`certify_operating_coverage` with a bound store and retained
    lineages does that. Returns ``(valid, reasons)``.
    """
    reasons = []
    if not isinstance(coverage, dict):
        return False, ["operating coverage must be an object"]
    binding = coverage.get("binding")
    if not isinstance(binding, dict) or not all(
            isinstance(binding.get(field), str) and binding[field]
            for field in ("server", "login", "symbol", "magic")):
        reasons.append("operating coverage binding must carry server/login/symbol/magic")
    if not _is_hex64(coverage.get("historical_digest", "")):
        reasons.append("operating coverage historical_digest must be 64 lowercase hex")
    previous = coverage.get("previous_digest")
    if previous not in ("", None) and not _is_hex64(previous):
        reasons.append("operating coverage previous_digest must be empty or 64 lowercase hex")
    if not _is_hex64(coverage.get("digest", "")):
        reasons.append("operating coverage digest must be 64 lowercase hex")
    if type(coverage.get("policy_generation")) is not int \
            or coverage["policy_generation"] < 1:
        reasons.append("operating coverage policy_generation must be a positive integer")
    if type(coverage.get("sequence")) is not int or coverage["sequence"] < 0:
        reasons.append("operating coverage sequence must be a nonnegative integer")
    rows = coverage.get("rows")
    refs = coverage.get("row_proof_records")
    digests = coverage.get("proof_chain_digests")
    if not isinstance(rows, list) or not rows:
        reasons.append("operating coverage requires at least one row")
    if not isinstance(refs, list) or not isinstance(digests, list) \
            or (isinstance(rows, list) and (len(refs) != len(rows)
                                            or len(digests) != len(rows))):
        # F-C4: "covering every row" is a length rule, not a
        # per-reference bound. A coverage with fewer references than
        # rows certifies nothing about its uncovered rows.
        reasons.append("operating coverage requires one proof record and one chain digest per row")
    if isinstance(rows, list):
        for row in rows:
            if not isinstance(row, dict) \
                    or any(type(row.get(field)) is not int
                           for field in ("server_from", "server_until",
                                         "utc_from", "utc_until",
                                         "offset_seconds")) \
                    or row.get("server_from", 0) >= row.get("server_until", 0) \
                    or row.get("utc_from", 0) >= row.get("utc_until", 0) \
                    or row.get("offset_seconds") not in (7200, 10800) \
                    or not row.get("provenance") or not row.get("version"):
                reasons.append("operating coverage row is malformed")
                break
            if row["server_until"] - row["offset_seconds"] != row["utc_until"] \
                    or row["server_from"] - row["offset_seconds"] != row["utc_from"]:
                reasons.append("operating coverage row offset disagrees with its UTC span")
                break
    if isinstance(refs, list):
        if any(type(ref) is not int or ref < 1 for ref in refs):
            reasons.append("operating coverage proof references must be positive integers")
        elif refs != sorted(refs) or len(set(refs)) != len(refs):
            reasons.append("operating coverage proof references must be strictly increasing")
    if isinstance(digests, list):
        if any(not _is_hex64(digest) for digest in digests):
            reasons.append("operating coverage chain digests must be 64 lowercase hex")
    if not isinstance(evidence, dict):
        reasons.append("operating coverage requires evidence")
        return False, reasons
    if evidence.get("source_version") != CLOCK_LEASE_SOURCE_VERSION:
        reasons.append("operating coverage requires az03-clock-lease-v1 evidence")
    head = evidence.get("proof_head")
    if not isinstance(head, dict):
        reasons.append("operating coverage requires a proof head")
    else:
        if type(head.get("last_sequence")) is not int or head["last_sequence"] < 1:
            reasons.append("proof head last_sequence must be a positive integer")
        if not _is_hex64(head.get("last_digest", "")):
            reasons.append("proof head last_digest must be 64 lowercase hex")
        if type(head.get("first_sequence")) is not int or head["first_sequence"] != 1:
            reasons.append("proof head first_sequence must be 1 for a nonempty stream")
        if not isinstance(head.get("last_batch_name"), str) \
                or not head["last_batch_name"]:
            reasons.append("proof head last_batch_name is required")
        if not _is_hex64(head.get("last_batch_sha256", "")):
            reasons.append("proof head last_batch_sha256 must be 64 lowercase hex")
        if type(head.get("retained_record_count")) is not int \
                or head["retained_record_count"] < head.get("last_sequence", 0):
            reasons.append("proof head retained_record_count is inconsistent")
        if type(head.get("retained_byte_count")) is not int \
                or head["retained_byte_count"] <= 0:
            reasons.append("proof head retained_byte_count must be positive")
        if not _is_hex64(head.get("manifest_digest", "")):
            reasons.append("proof head manifest_digest must be 64 lowercase hex")
        if isinstance(refs, list) and type(head.get("last_sequence")) is int \
                and any(ref > head["last_sequence"] for ref in refs):
            reasons.append("coverage proof reference exceeds proof head")
        if isinstance(binding, dict) and isinstance(head.get("binding"), dict) \
                and head["binding"] != binding:
            reasons.append("proof head binding must equal coverage binding")
    return (not reasons, reasons)


def certify_operating_coverage(
    coverage: dict, evidence: dict, *, store=None, lineages=None
) -> tuple[bool, list[str]]:
    """ROUND14 Task 5 truthful certification.

    Requires an actual bound proof store and the exact retained head
    from ``evidence``. Performs full replay over the retained stream
    (never a caller summary), then compares the COMPLETE reconstructed
    coverage -- rows, proof references, chain digests, digest, binding,
    historical digest, generation and sequence -- against the claimed
    coverage, and checks the authorized policy lineage. Missing
    store/lineages returns failure, NEVER a summary-based pass.
    Historical ``az03-clock-v1`` evidence never certifies operating
    coverage, and clock proof never renews economics/release authority:
    those gates stay independent. Returns ``(accepted, reasons)``.
    """
    if store is None or lineages is None:
        return False, [
            "operating coverage certification requires a bound proof store and retained lineages"
        ]
    shape_ok, reasons = validate_operating_coverage_shape(coverage, evidence)
    if not shape_ok:
        return False, reasons
    head = evidence["proof_head"]
    try:
        from az03_native.clock_producer import ReplayCursor, ReplayStatus
        cursor = ReplayCursor()
        status = cursor.reset_and_verify(head, store, lineages)
        while status == ReplayStatus.PENDING:
            status = cursor.advance(head, store, lineages)
        if status != ReplayStatus.READY:
            return False, [f"operating proof replay not ready: {cursor.error_code()}"]
        replayed = cursor.ready_coverage()
    except Exception as exc:  # fail closed on any replay/store failure
        return False, [f"operating proof replay failed: {exc}"]
    for field in ("rows", "row_proof_records", "proof_chain_digests",
                  "digest", "binding", "historical_digest",
                  "policy_generation", "sequence"):
        if replayed.get(field) != coverage.get(field):
            return False, [f"reconstructed coverage differs from claimed coverage in {field}"]
    if coverage["digest"] != coverage_digest(coverage):
        return False, ["claimed coverage digest does not match its contents"]
    # Authorized policy lineage: at least one retained lineage must
    # carry this coverage's history and generation, and when it carries
    # a policy, its id must be the digest-bound form for that policy.
    authorized = False
    for lineage in lineages:
        if not isinstance(lineage, dict):
            continue
        if lineage.get("historical_digest") != coverage["historical_digest"]:
            continue
        if lineage.get("generation") not in (None, coverage["policy_generation"]):
            continue
        policy = lineage.get("policy")
        if isinstance(policy, dict):
            expected_id = (f"lineage-{policy['generation']}-"
                           f"{policy_digest(policy)}")
            if lineage.get("id") != expected_id:
                continue
        authorized = True
        break
    if not authorized:
        return False, ["operating coverage has no authorized policy lineage"]
    return True, []
