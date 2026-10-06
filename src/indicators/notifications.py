"""Notification-only durable delivery; real sends require supplied destination."""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from indicators.domain import canonical_json, utc


def format_signal(setup):
    return (
        f"{setup['symbol']} {setup['direction'].upper()} · Tier {setup['tier']} "
        f"{setup['total']}/100\nID: {setup['setup_id']}\n"
        f"UTC: {setup['inversion_time']}\nReference entry: {setup['entry']}\n"
        f"SL: {setup['stop_loss']} · TP: {setup['take_profit']} · RR: {setup['actual_rr']:.3f}\n"
        f"Reasons: {canonical_json(setup.get('score', {}))}\n"
        "Research signal only; close is a reference price. Manual execution."
    )


class Outbox:
    def __init__(self, path, max_age_seconds=600, max_attempts=3):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.max_age = max_age_seconds
        self.max_attempts = max_attempts
        self.connection.execute("""CREATE TABLE IF NOT EXISTS notification_outbox(
            setup_id TEXT PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0, retry_at TEXT)""")
        # Crash during transport is ambiguous: do not silently resend on restart.
        with self.connection:
            self.connection.execute(
                "UPDATE notification_outbox SET status='delivery_uncertain' WHERE status='sending'"
            )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.connection.close()

    def enqueue(self, setup, now):
        time = utc(setup["inversion_time"])
        age = (utc(now) - time).total_seconds()
        if (
            not setup.get("eligible")
            or setup.get("quality") != "valid"
            or not 0 <= age <= self.max_age
        ):
            return False
        # Only the allowlisted research fields enter the outbox, never account credentials.
        fields = (
            "setup_id",
            "symbol",
            "direction",
            "tier",
            "total",
            "inversion_time",
            "entry",
            "stop_loss",
            "take_profit",
            "actual_rr",
            "score",
        )
        payload = {key: setup.get(key) for key in fields}
        with self.connection:
            cursor = self.connection.execute(
                "INSERT OR IGNORE INTO notification_outbox "
                "(setup_id,payload,status) VALUES (?,?,?)",
                (setup["setup_id"], canonical_json(payload), "pending"),
            )
        return cursor.rowcount == 1

    def deliver(self, sender, now):
        now = utc(now)
        result = dict(sent=0, retry=0, failed=0, stale=0)
        rows = self.connection.execute(
            "SELECT setup_id,payload,attempts,retry_at FROM "
            "notification_outbox WHERE status IN ('pending','retry')"
        ).fetchall()
        for setup_id, payload, attempts, retry_at in rows:
            setup = json.loads(payload)
            if (now - utc(setup["inversion_time"])).total_seconds() > self.max_age:
                with self.connection:
                    self.connection.execute(
                        "UPDATE notification_outbox SET status='stale' WHERE setup_id=?",
                        (setup_id,),
                    )
                result["stale"] += 1
                continue
            if retry_at and now < utc(retry_at):
                continue
            with self.connection:
                claimed = self.connection.execute(
                    "UPDATE notification_outbox SET status='sending', "
                    "attempts=attempts+1 WHERE setup_id=? AND status IN ('pending','retry')",
                    (setup_id,),
                ).rowcount
            if not claimed:
                continue
            try:
                sender(format_signal(setup))
                status = "sent"
                result["sent"] += 1
            except (RuntimeError, OSError):
                status = "failed" if attempts + 1 >= self.max_attempts else "retry"
                result[status] += 1
            with self.connection:
                self.connection.execute(
                    "UPDATE notification_outbox SET status=?,retry_at=? WHERE setup_id=?",
                    (status, (now + timedelta(seconds=10 * (2**attempts))).isoformat(), setup_id),
                )
        return result


class TelegramSender:
    def __init__(self, token, chat_id):
        if not token or not chat_id:
            raise ValueError("Telegram token and explicit destination chat ID required")
        self.token, self.chat_id = token, str(chat_id)

    def __call__(self, text):
        request = Request(
            "https://api.telegram.org/bot" + self.token + "/sendMessage",
            data=json.dumps(dict(chat_id=self.chat_id, text=text)).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=15) as response:
                data = json.load(response)
            if not data.get("ok"):
                raise RuntimeError("Telegram delivery rejected")
        except (URLError, ValueError):
            # Exceptions containing a token-bearing URL are not persisted or logged.
            raise RuntimeError("Telegram transport failed") from None
