"""Local operational view. No order-send or position amendment API."""

import json
import os
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .feed import infer_offset, normalize_epoch
from .manual_be import enqueue, read_state
from .ownership import python_write_guard, require_python
from .state import ProcessLock, StateStore, atomic_json, encode
from .telegram import TelegramNotifications


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tail(path, size=131072):
    try:
        with Path(path).open("rb") as stream:
            stream.seek(0, 2)
            length = stream.tell()
            stream.seek(max(0, length - size))
            data = stream.read(size).decode("utf-8", errors="replace")
            if length > size:
                data = data.partition("\n")[2]
            return data
    except FileNotFoundError:
        return ""


def bot_running(home):
    try:
        with ProcessLock(home / "bot.lock"):
            return False
    except RuntimeError:
        return True


def native_time(epoch):
    if not epoch:
        return dict(utc=None, native_time=None)
    candidates = []
    for offset in (2, 3):
        try:
            value = normalize_epoch(epoch, offset).isoformat()
            candidates.append(value)
        except ValueError:
            pass
    return dict(
        utc=candidates[0] if len(candidates) == 1 else None,
        native_time=datetime.fromtimestamp(epoch, UTC).isoformat(),
    )


class TerminalCollector:
    def __init__(self, home, api=None, clock=None):
        self.home, self.api = Path(home), api
        self.clock = clock or (lambda: datetime.now(UTC))
        self.lock = threading.Lock()
        self.cache = None
        self.cache_key = None
        self.fetched = 0.0

    def __call__(self, days=7, limit=500):
        with self.lock:
            config = read_json(self.home / "config.json")
            key = (days, config["login"], config["server"], limit)
            if (
                self.cache is not None
                and key == self.cache_key
                and time.monotonic() - self.fetched < 2
            ):
                return self.cache
            api = self.api
            if api is None:
                import MetaTrader5 as api
            now = self.clock()
            empty = dict(
                available=False, checked_utc=now.isoformat(), positions=[], orders=[], deals=[]
            )
            connected = False
            try:
                connected = api.initialize(timeout=3000)
                if not connected:
                    raise ValueError("MT5 unavailable")
                a = api.account_info()
                if not a or a.login != config["login"] or a.server != config["server"]:
                    raise ValueError("MT5 account binding mismatch")
                positions, orders = api.positions_get(), api.orders_get()
                deals = api.history_deals_get(
                    now - timedelta(days=days + 1), now + timedelta(days=1)
                )
                quote = api.symbol_info_tick("NAS100")
                if positions is None or orders is None or deals is None:
                    raise ValueError("MT5 snapshot incomplete")
                quote_error = None
                quote_data = None
                try:
                    if quote is None:
                        raise ValueError("NAS100 quote unavailable")
                    offset = infer_offset(quote.time, self.clock())
                    quote_data = dict(
                        bid=quote.bid,
                        ask=quote.ask,
                        spread=quote.ask - quote.bid,
                        broker_offset=offset,
                    )
                except ValueError as exc:
                    quote_error = str(exc)

                def row(item, kind):
                    keys = {
                        "position": (
                            "ticket",
                            "identifier",
                            "symbol",
                            "type",
                            "volume",
                            "price_open",
                            "price_current",
                            "sl",
                            "tp",
                            "profit",
                            "swap",
                            "comment",
                            "magic",
                        ),
                        "order": (
                            "ticket",
                            "symbol",
                            "type",
                            "state",
                            "volume_initial",
                            "volume_current",
                            "price_open",
                            "sl",
                            "tp",
                            "comment",
                            "magic",
                        ),
                        "deal": (
                            "ticket",
                            "order",
                            "position_id",
                            "symbol",
                            "type",
                            "entry",
                            "volume",
                            "price",
                            "profit",
                            "commission",
                            "swap",
                            "fee",
                            "comment",
                            "magic",
                            "reason",
                        ),
                    }[kind]
                    out = {k: getattr(item, k, None) for k in keys}
                    out.update(native_time(getattr(item, "time", getattr(item, "time_setup", 0))))
                    out["owner"] = (
                        "bot"
                        if out.get("magic") == config["magic"] and out.get("symbol") == "NAS100"
                        else "manual/other"
                    )
                    if kind == "deal":
                        out["net"] = sum(
                            out.get(k) or 0 for k in ("profit", "commission", "swap", "fee")
                        )
                    return out

                history = [row(d, "deal") for d in deals]
                history = [
                    d
                    for d in history
                    if d["utc"] is None
                    or datetime.fromisoformat(d["utc"]) >= now - timedelta(days=days)
                ]
                history.sort(key=lambda d: d["native_time"] or "", reverse=True)
                a = api.account_info()
                if not a or a.login != config["login"] or a.server != config["server"]:
                    raise ValueError("MT5 account binding changed during snapshot")
                data = dict(
                    available=True,
                    positions_observed_utc=now.isoformat(),
                    notification_binding={k: config[k] for k in ("login", "server", "magic")},
                    checked_utc=self.clock().isoformat(),
                    account={
                        k: getattr(a, k, None)
                        for k in ("balance", "equity", "margin", "margin_free", "currency")
                    },
                    quote=quote_data,
                    quote_error=quote_error,
                    positions=[row(p, "position") for p in positions],
                    orders=[row(o, "order") for o in orders],
                    deals=history[:limit],
                    deal_count=len(history),
                    truncated=limit is not None and len(history) > limit,
                    lookback_days=days,
                    clock_note=(
                        "UTC theo đoạn NY7/EET đồng thuận; thời điểm không rõ chỉ hiện giờ broker"
                    ),
                )
            except Exception as exc:
                data = empty | dict(error=str(exc))
            finally:
                if connected:
                    api.shutdown()
            self.cache, self.cache_key, self.fetched = data, key, time.monotonic()
            return data


class DashboardService:
    actions = {"live", "observe", "stop", "verify", "preflight"}

    def __init__(self, home, collector=None, clock=None):
        self.home = Path(home).resolve()
        self.clock = clock or (lambda: datetime.now(UTC))
        self.collector = collector or TerminalCollector(self.home)
        self.control_lock = threading.Lock()
        try:
            previous = read_json(self.home / "web-command.json")
            self.command_state = (previous if isinstance(previous, dict) else {}) | dict(busy=False)
        except (OSError, ValueError):
            self.command_state = dict(busy=False)
        self.child = None
        self.workspace = Path(__file__).resolve().parents[2]
        self.telegram = TelegramNotifications(self.home, clock=self.clock)

    def snapshot(self, days=7):
        if days not in (7, 30, 90):
            raise ValueError("lookback must be7/30/90days")
        now = self.clock()
        config = read_json(self.home / "config.json")
        error = None
        try:
            status = read_json(self.home / "status.json")
            age = max(0, (now - datetime.fromisoformat(status["at"])).total_seconds())
        except (OSError, ValueError, KeyError, TypeError) as exc:
            status = {}
            age = None
            error = str(exc)
        state = StateStore(self.home / "state.json").data
        manual = read_state(self.home)
        events = []
        invalid = 0
        for filename, source in (("events.jsonl", "bot"), ("web-actions.jsonl", "dashboard")):
            recent = deque(maxlen=150)
            for line in tail(self.home / filename, 1048576).splitlines():
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("event must be an object")
                    recent.append(row | dict(source=source))
                except (ValueError, TypeError):
                    invalid += 1
            events.extend(recent)
        events.extend(row | dict(source="manual BE") for row in manual["events"])
        running = bot_running(self.home)
        with self.control_lock:
            control = dict(self.command_state)
            pending = self.child is not None and self.child.poll() is None and not running
        if self.child is not None and self.child.poll() is not None:
            control["last_process_exit"] = self.child.returncode
        selected = (
            "mode",
            "live_authorized",
            "program",
            "daily_baseline",
            "daily_loss_limit",
            "daily_floor",
            "daily_start",
            "daily_end",
            "total_floor",
            "buffer_usd",
            "readiness_expires",
            "readiness_checked",
            "clock_confirmed",
            "costs_confirmed",
            "rules_confirmed",
            "reserve_per_lot",
            "risk_basis",
        )
        return dict(
            at=now.isoformat(),
            bot=dict(
                running=running,
                starting=pending,
                stale=age is None or age > 30,
                age_seconds=age,
                read_error=error,
                status=status,
                halt=state["halt"],
            ),
            config={k: config.get(k) for k in selected},
            limits=dict(risk_cap=100, target_r=2.25),
            state=encode(
                {k: state.get(k) for k in ("position", "intent", "amendment", "last_close")}
            )
            | dict(consumed_regions=len(state["consumed"]), attempts=len(state["attempts"])),
            terminal=self.collector(days),
            manual_be={k: manual[k] for k in ("records", "commands", "events")},
            events=dict(
                rows=sorted(events, key=lambda row: str(row.get("at", "")))[-150:],
                invalid_lines=invalid,
                window="150 sự kiện bot/dashboard; đọc tối đa 1 MB mỗi log",
            ),
            errors=tail(self.home / "live.stderr.log", 8192),
            command=control,
            telegram=self.telegram.status(),
        )

    def telegram_command(self, payload):
        try:
            return self.telegram.command(payload)
        except (OSError, RuntimeError) as exc:
            raise ValueError(
                "Telegram request failed or delivery uncertain; check settings before retrying"
            ) from exc

    def start_notifications(self, stop):
        collector = self.collector
        if isinstance(collector, TerminalCollector):

            def collector(days):
                return self.collector(days, limit=None)

        thread = threading.Thread(target=self.telegram.run, args=(collector, stop), daemon=True)
        thread.start()
        return thread

    def manual_be(self, payload):
        # Consent only: no native trade writes in the web process.
        with self.control_lock:
            if self.command_state["busy"]:
                raise ValueError("another command is in progress")
            config = read_json(self.home / "config.json")
            require_python(self.home)
            try:
                with python_write_guard(self.home):
                    return enqueue(self.home, config, payload, now=self.clock())
            except RuntimeError as exc:
                raise ValueError("manual BE registry busy; retry after next refresh") from exc

    def command(self, action):
        if action not in self.actions:
            raise ValueError("unsupported action")
        with self.control_lock:
            if self.command_state["busy"]:
                raise ValueError("another command is in progress")
            if action in ("live", "observe"):
                if self.child is not None and self.child.poll() is None:
                    raise ValueError("previous launch still running/pending; stop first")
                if bot_running(self.home):
                    raise ValueError("bot already running; stop first")
                state = StateStore(self.home / "state.json").data
                if state["halt"] or state["intent"] or state.get("amendment"):
                    raise ValueError("unresolved halt/intent; reconcile before start")
                config = read_json(self.home / "config.json")
                if action == "live" and (
                    not config.get("live_authorized") or config.get("mode") != "live"
                ):
                    raise ValueError("live authorization is not enabled")
                require_python(self.home)
            self.command_state = dict(busy=True, action=action, at=self.clock().isoformat())
            thread = threading.Thread(target=self._run, args=(action,), daemon=True)
            thread.start()
            return dict(self.command_state)

    def _run(self, action):
        result = {}
        try:
            with ProcessLock(self.home / "web-control.lock"):
                if action not in ("stop", "status"):
                    with python_write_guard(self.home):
                        require_python(self.home)
                argv = [
                    sys.executable,
                    str(self.workspace / "scripts/az03_mt5_bot.py"),
                    action,
                    "--home",
                    str(self.home),
                ]
                env = os.environ.copy()
                env["PYTHONPATH"] = str(self.workspace / "src")
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                if action in ("live", "observe"):
                    if bot_running(self.home):
                        raise ValueError("bot already running")
                    with (
                        (self.home / f"{action}.stdout.log").open("a") as stdout,
                        (self.home / f"{action}.stderr.log").open("a") as stderr,
                    ):
                        self.child = subprocess.Popen(
                            argv,
                            cwd=self.workspace,
                            env=env,
                            stdout=stdout,
                            stderr=stderr,
                            creationflags=flags,
                        )
                    deadline = time.monotonic() + 20
                    while time.monotonic() < deadline:
                        if self.child.poll() is not None:
                            raise ValueError(f"bot exited:{self.child.returncode}; inspect errors")
                        if bot_running(self.home):
                            break
                        time.sleep(0.2)
                    else:
                        raise ValueError("start pending; inspect process before retry")
                    result = dict(ok=True, result="started", pid=self.child.pid)
                else:
                    if (
                        action == "stop"
                        and self.child is not None
                        and self.child.poll() is None
                        and not bot_running(self.home)
                    ):
                        # Own the execution lock before cancelling initialization.
                        # If startup won the race, use the normal cooperative stop.
                        pending_lock = ProcessLock(self.home / "bot.lock")
                        try:
                            pending_lock.__enter__()
                        except RuntimeError:
                            pass
                        else:
                            try:
                                self.child.terminate()
                                self.child.wait(timeout=10)
                            finally:
                                pending_lock.__exit__(None, None, None)
                    completed = subprocess.run(
                        argv,
                        cwd=self.workspace,
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=45,
                        creationflags=flags,
                    )
                    result = dict(
                        ok=completed.returncode == 0,
                        output=completed.stdout[-12000:],
                        error=completed.stderr[-4000:],
                        returncode=completed.returncode,
                    )
                    if action in ("verify", "preflight"):
                        try:
                            report = json.loads(completed.stdout)
                            if (
                                not isinstance(report, dict)
                                or not isinstance(report.get("blockers"), list)
                                or any(not isinstance(v, str) for v in report["blockers"])
                            ):
                                raise ValueError("invalid verification report")
                            result["report"] = report
                            result["blockers"] = report["blockers"]
                            result["ok"] = result["ok"] and not result["blockers"]
                        except (ValueError, TypeError, AttributeError):
                            result.update(
                                ok=False,
                                error=result["error"].strip()
                                or "invalid verification report; inspect output",
                            )
                    if action == "stop" and result["ok"]:
                        deadline = time.monotonic() + 10
                        while bot_running(self.home) and time.monotonic() < deadline:
                            time.sleep(0.2)
                        result["result"] = "stop_requested" if bot_running(self.home) else "stopped"
        except Exception as exc:
            result = dict(ok=False, error=str(exc))
        result.update(busy=False, action=action, at=self.clock().isoformat())
        try:
            atomic_json(self.home / "web-command.json", result)
            with (self.home / "web-actions.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(result, ensure_ascii=False) + "\n")
        except OSError as exc:
            result["error"] = (result.get("error", "") + f"; audit write failed: {exc}").strip("; ")
            result["audit_error"] = str(exc)
        finally:
            with self.control_lock:
                self.command_state = result
