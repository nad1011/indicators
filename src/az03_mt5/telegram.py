"""Read-only trade notifications, separate from the execution process and state."""

import base64
import ctypes
import json
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .notify_events import read_confirmations
from .state import atomic_json


class DeliveryUncertain(RuntimeError):
    """A request may have arrived; never automatically repeat it."""


class TelegramRejected(RuntimeError):
    def __init__(self, code, retry_after=30):
        self.code = code
        self.retry_after = min(3600, max(1, int(retry_after)))
        super().__init__("Telegram rejected request")


def _crypt(value, decrypt=False):
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]

    source = ctypes.create_string_buffer(value)
    blob = Blob(len(value), ctypes.cast(source, ctypes.POINTER(ctypes.c_ubyte)))
    output = Blob()
    crypt = ctypes.windll.crypt32
    func = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    func.argtypes = [
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(Blob),
    ]
    func.restype = wintypes.BOOL
    if not func(ctypes.byref(blob), None, None, None, None, 1, ctypes.byref(output)):
        raise ValueError("Windows credential encryption unavailable")
    try:
        return ctypes.string_at(output.data, output.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes, free.restype = [ctypes.c_void_p], ctypes.c_void_p
        free(output.data)


def protect(value):
    return base64.b64encode(_crypt(value.encode())).decode()


def unprotect(value):
    return _crypt(base64.b64decode(value), decrypt=True).decode()


def telegram_request(token, method, payload):
    if method not in ("getMe", "getUpdates", "getChat", "sendMessage"):
        raise ValueError("unsupported Telegram operation")
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            result = json.load(response)
    except HTTPError as exc:
        try:
            result = json.load(exc)
        except (OSError, ValueError):
            raise DeliveryUncertain("Telegram delivery uncertain") from None
    except (OSError, URLError, ValueError):
        raise DeliveryUncertain("Telegram delivery uncertain") from None
    if not isinstance(result, dict):
        raise DeliveryUncertain("Telegram response invalid")
    if result.get("ok") is not True:
        raise TelegramRejected(
            result.get("error_code", 0), (result.get("parameters") or {}).get("retry_after", 30)
        )
    return result.get("result")


def _read(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _binding(config):
    return {k: config[k] for k in ("login", "server", "magic")}


class TelegramNotifications:
    def __init__(self, home, clock=None, request=None):
        self.home = home
        self.clock = clock or (lambda: datetime.now(UTC))
        self.request = request or telegram_request
        self.lock = threading.RLock()
        self.error = None
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS events(
                id TEXT PRIMARY KEY, text TEXT NOT NULL, status TEXT NOT NULL,
                at TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, retry_at TEXT)""")
            db.execute("UPDATE events SET status='uncertain' WHERE status='sending'")

    @contextmanager
    def _db(self):
        db = sqlite3.connect(self.home / "telegram.sqlite", timeout=2)
        try:
            with db:
                yield db
        finally:
            db.close()

    @property
    def path(self):
        return self.home / "telegram-config.json"

    def settings(self):
        return _read(self.path, {})

    def status(self):
        with self.lock:
            cfg = self.settings()
            with self._db() as db:
                counts = dict(db.execute("SELECT status,count(*) FROM events GROUP BY status"))
                recent = [
                    dict(id=i, text=t, status=s, at=a)
                    for i, t, s, a in db.execute(
                        "SELECT id,text,status,at FROM events ORDER BY rowid DESC LIMIT 10"
                    )
                ]
                row = db.execute("SELECT value FROM meta WHERE key='checked'").fetchone()
                warning = db.execute("SELECT value FROM meta WHERE key='warning'").fetchone()
            return dict(
                configured=bool(cfg.get("secret")),
                enabled=cfg.get("enabled", False),
                username=cfg.get("username"),
                chat_id=cfg.get("chat_id"),
                chats=cfg.get("chats", []),
                error=self.error,
                counts=counts,
                recent=recent,
                checked_at=row[0] if row else None,
                warning=warning[0] if warning else None,
            )

    def command(self, payload):
        with self.lock:
            action = payload.get("action")
            cfg = self.settings()
            if action == "token":
                token = payload.get("token", "")
                if not isinstance(token, str) or not re.fullmatch(r"\d{5,20}:[\w-]{20,100}", token):
                    raise ValueError("Enter a valid BotFather token")
                me = self.request(token, "getMe", {})
                if not isinstance(me, dict) or me.get("is_bot") is not True:
                    raise ValueError("Telegram bot identity unavailable")
                cfg = dict(secret=protect(token), username=me["username"], enabled=False)
                atomic_json(self.path, cfg)
                self._reset()
            elif action == "disable":
                cfg["enabled"] = False
                atomic_json(self.path, cfg)
                self._reset()
            else:
                if not cfg.get("secret"):
                    raise ValueError("Save your BotFather token first")
                token = unprotect(cfg["secret"])
                if action == "discover":
                    rows = self.request(
                        token,
                        "getUpdates",
                        dict(timeout=0, limit=100, offset=cfg.get("update_offset", 0)),
                    )
                    chats = {c["id"]: c for c in cfg.get("chats", [])}
                    for update in rows:
                        message = update.get("message", {})
                        chat = message.get("chat", {})
                        if chat.get("type") == "private" and message.get("text", "").split()[
                            0:1
                        ] == ["/start"]:
                            chats[chat["id"]] = dict(
                                id=chat["id"], name=chat.get("first_name", "Private chat")
                            )
                    offsets = [r["update_id"] for r in rows if isinstance(r.get("update_id"), int)]
                    if offsets:
                        cfg["update_offset"] = max(offsets) + 1
                    cfg["chats"] = list(chats.values())[-100:]
                    # Save destinations and acknowledgement together before next getUpdates.
                    atomic_json(self.path, cfg)
                    return dict(chats=cfg["chats"])
                if action == "enable":
                    chat_id = str(payload.get("chat_id", ""))
                    if not re.fullmatch(r"[1-9]\d{0,19}", chat_id):
                        raise ValueError("Choose your private Telegram chat")
                    chat = self.request(token, "getChat", dict(chat_id=chat_id))
                    if chat.get("type") != "private" or str(chat.get("id")) != chat_id:
                        raise ValueError("Private destination could not be verified")
                    cfg.update(
                        enabled=True,
                        chat_id=chat_id,
                        binding=_binding(_read(self.home / "config.json")),
                        generation=uuid.uuid4().hex,
                    )
                    atomic_json(self.path, cfg)
                    self._reset(cfg["generation"])
                elif action == "test":
                    if not cfg.get("enabled"):
                        raise ValueError("Enable a destination first")
                    self.request(
                        token,
                        "sendMessage",
                        dict(
                            chat_id=cfg["chat_id"],
                            text="AZ03 Telegram connected. Trade notifications are enabled.",
                        ),
                    )
                else:
                    raise ValueError("unsupported Telegram command")
            self.error = None
            return self.status()

    def _reset(self, generation=None):
        with self._db() as db:
            db.execute("DELETE FROM meta")
            db.execute(
                "INSERT INTO meta VALUES ('generation',?)", (generation or uuid.uuid4().hex,)
            )
            db.execute("UPDATE events SET status='cancelled' WHERE status IN ('pending','retry')")

    def poll(self, terminal, manual):
        with self.lock:
            cfg = self.settings()
            if not cfg.get("enabled"):
                return
            config = _read(self.home / "config.json")
            if cfg.get("binding") != _binding(config):
                self.error = "Telegram account binding changed; configure destination again"
                return
            if terminal.get("available") and terminal.get("notification_binding") != cfg["binding"]:
                self.error = "MT5 snapshot binding changed; waiting for matching account snapshot"
                return
            try:
                with self._db() as db:
                    row = db.execute("SELECT value FROM meta WHERE key='generation'").fetchone()
                if not row or row[0] != cfg.get("generation"):
                    self._reset(cfg["generation"])
                self._observe(terminal, manual, config)
                self._deliver(cfg)
                self.error = (
                    None
                    if terminal.get("available")
                    else "MT5 unavailable; retaining notification baseline"
                )
            except (OSError, ValueError, RuntimeError, sqlite3.Error):
                # No transport/credential exception contents reach the dashboard or logs.
                self.error = "Telegram monitor unavailable; check settings and delivery status"

    def _observe(self, terminal, manual, config):
        now = self.clock().isoformat()
        with self._db() as db:
            row = db.execute("SELECT value FROM meta WHERE key='baseline'").fetchone()
            old = json.loads(row[0]) if row else None
            baseline = old or dict(seen=[], positions={}, owned=[], halt=None, be_seen=[])
            ready = terminal.get("available") and not terminal.get("truncated")
            if terminal.get("truncated"):
                raise ValueError("deal history truncated; retain baseline")
            if ready:
                positions = {
                    str(p.get("identifier") or p["ticket"]): p
                    for p in terminal.get("positions", [])
                    if p.get("symbol") == "NAS100"
                }
                selected = (
                    {
                        str(r["expected"]["identifier"])
                        for r in manual.get("records", {}).values()
                        if r.get("status") != "released"
                    }
                    if manual.get("binding") == _binding(config)
                    else set()
                )
                owned = set(baseline["owned"])
                owned.update(k for k, p in positions.items() if p.get("magic") == config["magic"])
                deals = [d for d in terminal.get("deals", []) if d.get("symbol") == "NAS100"]
                seen = set(baseline["seen"])
                # Entry evidence identifies short-lived own positions too.
                owned.update(
                    str(d["position_id"])
                    for d in deals
                    if d.get("magic") == config["magic"] and d.get("entry") in (0, 2)
                )
                tracked = owned | selected
                confirmations = read_confirmations(self.home)
                be_seen = set(baseline.get("be_seen", []))
                for event in confirmations:
                    p = event["position"]
                    k = str(p.get("identifier") or p["ticket"])
                    eligible = event.get("binding") == _binding(config) and k in tracked
                    captured = terminal.get("positions_observed_utc") or terminal.get("checked_utc")
                    if eligible and captured and event["at"] >= captured and k in positions:
                        positions[k] = p
                    if eligible and old and event["id"] not in be_seen:
                        previous = baseline["positions"].get(k)
                        if not previous or previous["sl"] != p["sl"]:
                            self._queue(
                                db,
                                "be:" + event["id"],
                                f"AZ03 · BE CONFIRMED · NAS100 #{p['ticket']}\n"
                                f"SL: {p['sl']} · TP: {p['tp']} · Lot: {p['volume']}\n"
                                f"Source: {event['source']} · Confirmed UTC: {event['at']}",
                                now,
                            )
                        baseline["positions"][k] = p
                baseline["be_seen"] = sorted(be_seen | {e["id"] for e in confirmations})
                if old:
                    for d in sorted(deals, key=lambda d: d["ticket"]):
                        if (
                            d["ticket"] in seen
                            or str(d.get("position_id")) not in tracked
                            or d.get("type") not in (0, 1)
                        ):
                            continue
                        if d.get("entry") in (0, 1, 2, 3):
                            self._deal(db, d, positions, baseline["positions"], deals, now)
                    for k, p in positions.items():
                        previous = baseline["positions"].get(k)
                        if k in tracked and previous and p["sl"] != previous["sl"]:
                            sign = 1 if p["type"] == 0 else -1
                            be = (
                                p["sl"] > 0
                                and sign * (p["sl"] - p["price_open"]) >= 0
                                and sign * (p["sl"] - previous["sl"]) > 0
                            )
                            label = "BE" if be else "SL UPDATE"
                            self._queue(
                                db,
                                f"sl:{k}:{previous['sl']}:{p['sl']}:{now}",
                                f"AZ03 · {label} · NAS100 #{p['ticket']}\n"
                                f"Broker SL: {previous['sl']} → {p['sl']}\n"
                                f"TP: {p['tp']} · Lot: {p['volume']}",
                                now,
                            )
                        if k in tracked and previous and p["tp"] != previous["tp"]:
                            self._queue(
                                db,
                                f"tp:{k}:{p['tp']}:{now}",
                                f"AZ03 · TP UPDATE · NAS100 #{p['ticket']}\n"
                                f"Broker TP: {previous['tp']} → {p['tp']}\nSL: {p['sl']}",
                                now,
                            )
                observed = baseline.get("observed_at")
                if observed and self.clock() - datetime.fromisoformat(observed) > timedelta(days=7):
                    db.execute(
                        "INSERT OR REPLACE INTO meta VALUES ('warning',?)",
                        ("Monitoring gap exceeds 7-day history; some trade alerts may be missing",),
                    )
                baseline.update(
                    seen=sorted(seen | {d["ticket"] for d in deals}),
                    positions={
                        k: p for k, p in (baseline["positions"] | positions).items() if k in tracked
                    },
                    owned=sorted(owned),
                    observed_at=now,
                )
            report = _read(self.home / "status.json", {})
            halt = report.get("halt") or (
                report.get("reason") if report.get("action") == "blocked" else None
            )
            if old and halt and halt != baseline.get("halt"):
                self._queue(db, f"halt:{now}", f"AZ03 · BOT BLOCKED\n{str(halt)[:500]}", now)
            baseline["halt"] = halt
            if ready or old:
                db.execute(
                    "INSERT OR REPLACE INTO meta VALUES ('baseline',?)", (json.dumps(baseline),)
                )
            db.execute("INSERT OR REPLACE INTO meta VALUES ('checked',?)", (now,))

    def _deal(self, db, d, positions, previous, deals, now):
        k = str(d["position_id"])
        p = positions.get(k) or previous.get(k) or {}
        entering = d["entry"] == 0
        label = "ENTRY" if entering else {4: "SL", 5: "TP"}.get(d.get("reason"), "CLOSE")
        if d["entry"] == 2:
            label = "REVERSAL"
        if label == "SL" and p.get("sl", 0) > 0 and p.get("price_open") is not None:
            sign = 1 if p.get("type") == 0 else -1
            if sign * (p["sl"] - p["price_open"]) >= 0:
                label = "SL / BE"
        direction = ("BUY" if d["type"] == 0 else "SELL") if entering else "EXIT"
        text = (
            f"AZ03 · {label} · NAS100 #{d['position_id']} · deal {d['ticket']}\n"
            f"{direction} · Price: {d['price']} · Lot: {d['volume']}\n"
            f"SL: {p.get('sl', 'unavailable')} · TP: {p.get('tp', 'unavailable')}\n"
        )
        if not entering:
            net = sum(
                sum(x.get(f) or 0 for f in ("profit", "commission", "swap", "fee"))
                for x in deals
                if str(x.get("position_id")) == k
            )
            text += f"Observed position net: {net:.2f} USD (available history)\n"
        text += f"Broker time: {d.get('native_time', 'unavailable')}"
        self._queue(db, f"deal:{d['ticket']}", text, now)

    @staticmethod
    def _queue(db, key, text, now):
        generation = db.execute("SELECT value FROM meta WHERE key='generation'").fetchone()
        key = (generation[0] if generation else "initial") + ":" + key
        db.execute(
            "INSERT OR IGNORE INTO events(id,text,status,at) VALUES (?,?,'pending',?)",
            (key, text[:3500], now),
        )

    def _deliver(self, cfg):
        token = unprotect(cfg["secret"])
        now = self.clock()
        with self._db() as db:
            rows = db.execute(
                "SELECT id,text,at,attempts,retry_at FROM events "
                "WHERE status IN ('pending','retry') ORDER BY rowid LIMIT 1"
            ).fetchall()
        for key, text, at, attempts, retry_at in rows:
            if retry_at and now < datetime.fromisoformat(retry_at):
                continue
            if now - datetime.fromisoformat(at) > timedelta(hours=24):
                with self._db() as db:
                    db.execute("UPDATE events SET status='expired' WHERE id=?", (key,))
                continue
            with self._db() as db:
                db.execute(
                    "UPDATE events SET status='sending',attempts=attempts+1 WHERE id=?", (key,)
                )
            status, retry = "sent", None
            try:
                self.request(token, "sendMessage", dict(chat_id=cfg["chat_id"], text=text))
            except TelegramRejected as exc:
                status = "retry" if exc.code == 429 and attempts < 4 else "failed"
                retry = (now + timedelta(seconds=exc.retry_after)).isoformat()
            except Exception:
                status = "uncertain"
            with self._db() as db:
                db.execute("UPDATE events SET status=?,retry_at=? WHERE id=?", (status, retry, key))

    def run(self, collector, stop):
        while not stop.is_set():
            try:
                if self.settings().get("enabled"):
                    from .manual_be import read_state

                    self.poll(collector(7), read_state(self.home))
            except Exception:
                self.error = "Telegram monitor unavailable; retrying"
            stop.wait(3)
