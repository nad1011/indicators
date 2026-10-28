"""Offline wire/reference helpers, never native runtime evidence.

The legacy in-memory Outbox example does not implement the native disk consumer,
restart, atomic claim or receipt proof. Only the guarded MQL services suite proves
native behavior. Calendar/clock references remain S3 placeholders.
"""

import json
import re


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
    """Legacy in-memory example; no persistence or native restart evidence."""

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
    """Build a Telegram message. A rejected intent never renders entry-filled."""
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


def parse_calendar(body: str, status: int) -> dict:
    if status != 200:
        raise ValueError("service_calendar_http")
    if '"timezone"' not in body:
        raise ValueError("service_calendar_timezone")
    if '"currency":"USD"' not in body and "USD" not in body:
        raise ValueError("service_calendar_currency")
    if '"impact":"High"' not in body:
        raise ValueError("service_calendar_impact")
    if '"week"' not in body:
        raise ValueError("service_calendar_coverage")
    return {"verified": True, "week_id": "thisweek"}


def validate_clock(samples: list) -> dict:
    if not samples:
        raise ValueError("service_clock_empty")
    midpoints = []
    for sample in samples:
        if sample.get("cached"):
            raise ValueError("service_clock_cached")
        if sample.get("duration_msc", 0) > 3000:
            raise ValueError("service_clock_slow")
        midpoints.append((sample["local_msc"] + sample["reference_msc"]) / 2)
    if max(midpoints) - min(midpoints) > 2000:
        raise ValueError("service_clock_skew")
    return {
        "verified": True,
        "source": samples[0].get("source", ""),
        "expires_msc": samples[0]["reference_msc"] + 600000,
    }
