"""Explicit per-ticket manual BE consent. The sole trading operation is SLTP."""

import json
import math
import uuid
from datetime import UTC, datetime, timedelta

from .guards import news_guard, stamp
from .management import be_stop
from .notify_events import record_be
from .ownership import python_write_guard
from .readiness import readiness_guard
from .state import ProcessLock, atomic_json

FIELDS = ("ticket", "identifier", "symbol", "magic", "type", "volume", "price_open", "sl", "tp")


def binding(config):
    return {k: config[k] for k in ("login", "server", "magic")}


def read_state(home):
    path = home / "manual-be.json"
    if not path.exists():
        return dict(version=1, binding=None, records={}, commands=[], events=[])
    state = json.loads(path.read_text(encoding="utf-8"))
    if (
        state.get("version") != 1
        or not isinstance(state.get("records"), dict)
        or not isinstance(state.get("commands"), list)
        or not isinstance(state.get("events"), list)
    ):
        raise ValueError("invalid manual BE registry; retain file for reconciliation")
    return state


def selection(p):
    return {k: getattr(p, k) for k in FIELDS}


def validate(payload):
    if not isinstance(payload, dict):
        raise ValueError("manual BE object required")
    if payload.get("action") == "release":
        if not isinstance(payload.get("key"), str) or len(payload["key"]) > 80:
            raise ValueError("manual BE key required")
        return
    if payload.get("action") != "adopt" or payload.get("confirmed") is not True:
        raise ValueError("explicit manual BE confirmation required")
    p = payload.get("expected", {})
    if not isinstance(p, dict) or set(p) != set(FIELDS):
        raise ValueError("complete position snapshot required")
    if p["symbol"] != "NAS100" or p["type"] not in (0, 1):
        raise ValueError("only selected NAS100 positions are eligible")
    if type(p["magic"]) is not int or not 0 <= p["magic"] < 2**53:
        raise ValueError("invalid position magic")
    for k in ("ticket", "identifier"):
        if type(p[k]) is not int or not 0 < p[k] < 2**53:
            raise ValueError("invalid position identity")
    values = [p[k] for k in ("volume", "price_open", "sl", "tp")] + [payload.get("initial_sl")]
    if not all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values):
        raise ValueError("finite position prices required")
    sign = 1 if p["type"] == 0 else -1
    if min(p["volume"], p["price_open"], p["sl"], payload["initial_sl"]) <= 0:
        raise ValueError("existing protective SL required")
    if sign * (p["price_open"] - payload["initial_sl"]) <= 0:
        raise ValueError("original SL must define positive initial risk")


def enqueue(home, config, payload, now=None):
    """Web writes consent commands only; runner owns native validation and amendments."""
    validate(payload)
    if payload["action"] == "adopt" and payload["expected"]["magic"] == config["magic"]:
        raise ValueError("AZ03 manages its own positions separately")
    if payload["action"] == "adopt" and (
        config.get("mode") != "live" or config.get("live_authorized") is not True
    ):
        raise ValueError("manual BE requires authorized live mode")
    with ProcessLock(home / "manual-be.lock"):
        data = read_state(home)
        if data["binding"] not in (None, binding(config)):
            raise ValueError("manual BE account binding mismatch")
        if len(data["commands"]) >= 50:
            raise ValueError("manual BE queue full")
        data["binding"] = binding(config)
        command = dict(
            payload, id=uuid.uuid4().hex, requested_at=(now or datetime.now(UTC)).isoformat()
        )
        data["commands"].append(command)
        atomic_json(home / "manual-be.json", data)
        return dict(queued=True, id=command["id"])


class ManualBE:
    def __init__(self, executor):
        self.executor = executor
        self.home = executor.store.path.parent

    def snapshot(self):
        return read_state(self.home)

    def save(self, data):
        atomic_json(self.home / "manual-be.json", data)

    def event(self, data, action, key, **extra):
        event = dict(at=self.executor.clock().isoformat(), action=action, key=key, **extra)
        data["events"] = (data["events"] + [event])[-200:]
        self.save(data)

    def gates(self):
        e = self.executor
        if (
            not e.enabled()
            or e.store.data["halt"]
            or e.store.data.get("intent")
            or e.store.data.get("amendment")
        ):
            return ["bot not ready for manual BE"]
        missing = [
            k
            for k in ("clock_confirmed", "costs_confirmed", "rules_confirmed")
            if e.config.get(k) is not True
        ]
        return (
            missing
            + readiness_guard(e.config, e.clock())
            + news_guard(e.config.get("calendar", {}), e.clock())
        )

    def process(self, bars, tick):
        if not (self.home / "manual-be.json").exists():
            return
        # A web consent write may briefly own this lock. Skip this poll, never race state.
        lock = ProcessLock(self.home / "manual-be.lock")
        try:
            lock.__enter__()
        except RuntimeError:
            return
        try:
            data = self.snapshot()
            if data["binding"] != binding(self.executor.config):
                raise ValueError("manual BE account binding mismatch")
            if not self.executor.enabled():
                return
            _, positions, _ = self.executor.snapshot()
            for command in data["commands"][:]:
                key = command.get("key", "request:" + command["id"])
                try:
                    if command["action"] == "release":
                        r = data["records"][key]
                        if r.get("amendment"):
                            raise ValueError(
                                "unresolved manual amendment; reconcile before release"
                            )
                        r["status"], r["reason"] = "released", "Ngừng quản lý theo yêu cầu"
                    else:
                        key = self.adopt(data, command, positions, bars, tick)
                    self.event(data, "manual_be_" + command["action"], key)
                except (ValueError, KeyError) as exc:
                    self.event(data, "manual_be_request_rejected", key, reason=str(exc))
                data["commands"].remove(command)
                self.save(data)
            for key, r in data["records"].items():
                if r["status"] not in ("watching", "be_set"):
                    continue
                if r.get("amendment"):
                    r["status"], r["reason"] = (
                        "blocked",
                        "Unresolved SLTP; inspect server; no retry",
                    )
                    self.event(data, "manual_be_blocked", key, reason=r["reason"])
                    continue
                matched = [p for p in positions if p.ticket == r["expected"]["ticket"]]
                if len(matched) != 1 or selection(matched[0]) != r["expected"]:
                    r["status"], r["reason"] = "blocked", "Position absent or changed; no amendment"
                    self.event(data, "manual_be_blocked", key, reason=r["reason"])
                    continue
                if self.gates():
                    r["reason"] = ", ".join(self.gates())
                    self.save(data)
                    continue
                if r["status"] == "watching":
                    r["reason"] = "Chờ close >1R rồi sweep/rejection"
                    self.manage(data, key, r, matched[0], bars, tick)
            self.save(data)
        finally:
            lock.__exit__(None, None, None)

    def adopt(self, data, command, positions, bars, tick):
        validate(command | dict(id=None, requested_at=None))
        now = self.executor.clock()
        if not timedelta(0) <= now - stamp(command["requested_at"]) <= timedelta(seconds=60):
            raise ValueError("manual BE selection expired")
        if self.gates():
            raise ValueError(", ".join(self.gates()))
        expected = command["expected"]
        if expected["magic"] == self.executor.config["magic"]:
            raise ValueError("AZ03 position cannot be adopted as manual BE")
        matched = [p for p in positions if p.ticket == expected["ticket"]]
        if len(matched) != 1 or selection(matched[0]) != expected:
            raise ValueError("position changed since selection; refresh dashboard")
        key = f"{expected['ticket']}:{expected['identifier']}"
        previous = data["records"].get(key)
        if previous and (previous["status"] != "released" or previous.get("amendment")):
            raise ValueError("position already registered; original consent retained")
        prior = [b for b in bars if b.close_time <= now]
        if len(prior) < 15 or now - prior[-1].close_time > timedelta(minutes=5, seconds=15):
            raise ValueError("fresh M5 ATR history required")
        prior = prior[-15:]
        if any(a.close_time != b.open_time for a, b in zip(prior, prior[1:], strict=False)):
            raise ValueError("continuous M5 ATR history required")
        atr = (
            sum(
                max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close))
                for a, b in zip(prior, prior[1:], strict=False)
            )
            / 14
        )
        if atr <= 0 or tick <= 0:
            raise ValueError("invalid manual BE ATR/tick")
        data["records"][key] = dict(
            expected=expected,
            entry=expected["price_open"],
            initial_sl=command["initial_sl"],
            atr=atr,
            adopted_at=now.isoformat(),
            managed_close=now.isoformat(),
            earned=False,
            status="watching",
            reason="Chờ close >1R rồi sweep/rejection",
            amendment=None,
            history=(
                previous.get("history", [])
                + [{k: v for k, v in previous.items() if k != "history"}]
            )
            if previous
            else [],
        )
        return key

    def manage(self, data, key, r, position, bars, tick):
        e = self.executor
        quote = e.fresh_tick("NAS100", e.clock())
        info = e.api.symbol_info("NAS100")
        money_point = info.trade_tick_value_loss / info.trade_tick_size
        fee = (max(0, -position.swap) / position.volume + e.config["reserve_per_lot"]) / money_point
        proposed = None
        sign = 1 if r["expected"]["type"] == 0 else -1
        for index, bar in enumerate(bars):
            if bar.close_time <= stamp(r["managed_close"]) or bar.open_time < stamp(
                r["adopted_at"]
            ):
                continue
            if bar.close_time > e.clock():
                continue
            spread = quote.ask - quote.bid if bar is bars[-1] else bar.spread
            if sign == -1 and spread is None:
                r["status"], r["reason"] = "blocked", "historical short spread unavailable"
                self.event(data, "manual_be_blocked", key, reason=r["reason"])
                return
            proposal, r["earned"] = be_stop(
                bars[max(0, index - 6) : index + 1],
                r["entry"],
                r["initial_sl"],
                position.sl,
                r["atr"],
                r["earned"],
                "long" if sign == 1 else "short",
                tick,
                fee,
                closing_spread=spread or 0,
            )
            r["managed_close"] = bar.close_time.isoformat()
            if index == len(bars) - 1:
                proposed = proposal
        self.save(data)
        if proposed is None or not timedelta(0) <= e.clock() - bars[-1].close_time <= timedelta(
            seconds=15
        ):
            return
        self.amend(data, key, r, proposed, bars[-1].close_time)

    def amend(self, data, key, r, sl, close):
        e = self.executor

        # Last reads occur before intent persistence, then repeat at the send boundary.
        def boundary():
            if self.gates() or not timedelta(0) <= e.clock() - close <= timedelta(seconds=15):
                raise ValueError("manual BE send gate or signal deadline")
            account, positions, _ = e.snapshot()
            if not account.trade_allowed or not account.trade_expert:
                raise ValueError("account trading disabled")
            matched = [p for p in positions if p.ticket == r["expected"]["ticket"]]
            if len(matched) != 1 or selection(matched[0]) != r["expected"]:
                raise ValueError("manual position changed at send boundary")
            p = matched[0]
            q = e.fresh_tick("NAS100", e.clock())
            spec = e.api.symbol_info("NAS100")
            sign = 1 if p.type == 0 else -1
            price = q.bid if sign == 1 else q.ask
            minimum = max(
                spec.trade_stops_level * spec.point,
                getattr(spec, "trade_freeze_level", 0) * spec.point,
                spec.trade_tick_size,
            )
            if (
                not math.isfinite(sl)
                or sign * (sl - p.sl) <= 0
                or sign * (sl - r["entry"]) < 0
                or sign * (price - sl) < minimum
            ):
                raise ValueError("manual BE stop distance or improvement invalid")
            if self.gates() or not timedelta(0) <= e.clock() - close <= timedelta(seconds=15):
                raise ValueError("manual BE final clock/news gate")

        try:
            boundary()
        except ValueError as exc:
            r["reason"] = str(exc)
            self.event(data, "manual_be_skipped", key, reason=str(exc))
            return
        r["amendment"] = dict(
            sl=sl, tp=r["expected"]["tp"], close=close.isoformat(), phase="prepared"
        )
        self.save(data)
        try:
            boundary()
        except ValueError as exc:
            r["amendment"] = None
            self.event(data, "manual_be_skipped", key, reason=str(exc))
            return
        r["amendment"]["phase"] = "sending"
        self.save(data)
        try:
            boundary()
        except ValueError as exc:
            r["amendment"] = None
            self.event(data, "manual_be_skipped", key, reason=str(exc))
            return
        with python_write_guard(self.home):
            result = e.api.order_send(
                dict(
                    action=e.api.TRADE_ACTION_SLTP,
                    position=r["expected"]["ticket"],
                    symbol="NAS100",
                    sl=sl,
                    tp=r["expected"]["tp"],
                    magic=r["expected"]["magic"],
                )
            )
        observed = e.api.positions_get()
        wanted = r["expected"] | dict(sl=sl)
        if (
            result is None
            or result.retcode != e.api.TRADE_RETCODE_DONE
            or observed is None
            or not any(selection(p) == wanted for p in observed if p.ticket == wanted["ticket"])
        ):
            r["status"], r["reason"] = "blocked", "Unverified SLTP result; inspect server; no retry"
            self.event(data, "manual_be_blocked", key, reason=r["reason"])
            return
        old = r["expected"]["sl"]
        r["expected"], r["status"], r["amendment"] = wanted, "be_set", None
        r["reason"] = "BE: prior close >1R then 6-bar sweep/rejection; TP retained"
        self.event(
            data, "manual_be_amended", key, old_sl=old, sl=sl, tp=wanted["tp"], reason=r["reason"]
        )
        record_be(self.home, e.config, wanted, e.clock(), "manual BE")
