"""Local runner and read-only installation/preflight commands."""

import argparse
import json
import math
import os
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from indicators.domain import Candle, SymbolSpec

from .closed_trade import recover_closed_trade_halt
from .execution import AccountUnavailable, Executor
from .feed import (
    Archive,
    BarRevisionError,
    BarSettler,
    FeedPending,
    StaleBrokerQuote,
    infer_offset,
    normalize_epoch,
)
from .guards import entry_guard, news_guard, stamp
from .management import be_stop
from .manual_be import ManualBE
from .ownership import require_python
from .readiness import (
    recover_binding_halt,
    recover_clock_halt,
    recover_feed_halt,
    recover_volume_halt,
    verify,
)
from .risk import size_order
from .state import ProcessLock, StateStore, atomic_json
from .strategy import scan

CALENDAR_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
DEFAULT_HOME = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AZ03-MT5"


def archive_path(config, home):
    name = config.get("archive_file", "feed.sqlite")
    if (
        not isinstance(name, str)
        or not name
        or name in (".", "..")
        or any(c in name for c in "/\\:")
    ):
        raise ValueError("archive file must be a filename inside bot home")
    return home / name


def parse_calendar(rows, now):
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty calendar export")
    times = [stamp(row["date"]) for row in rows]
    local = now.astimezone(ZoneInfo("America/New_York"))
    monday = local.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        days=local.weekday()
    )
    end = monday + timedelta(days=7)
    # ForexFactory exports can include Sunday evening; demand current-week evidence.
    if not any(monday <= t.astimezone(monday.tzinfo) < end for t in times):
        raise ValueError("wrong calendar week")
    events = [
        dict(
            currency=row["country"],
            impact=row["impact"],
            title=row["title"],
            time=clock.isoformat(),
        )
        for row, clock in zip(rows, times, strict=True)
    ]
    return dict(
        verified=True,
        source=CALENDAR_URL,
        fetched_at=now.isoformat(),
        start=monday.astimezone(UTC).isoformat(),
        end=end.astimezone(UTC).isoformat(),
        events=events,
    )


def refresh_calendar(home, now):
    path = home / "calendar.json"
    if path.exists():
        cached = json.loads(path.read_text(encoding="utf-8"))
        if cached.get("fetched_at") and now - stamp(cached["fetched_at"]) < timedelta(hours=1):
            return cached
    request = urllib.request.Request(CALENDAR_URL, headers={"User-Agent": "Mozilla/5.0"})
    parsed = parse_calendar(json.load(urllib.request.urlopen(request, timeout=15)), now)
    atomic_json(path, parsed)
    return parsed


def symbol_spec(api):
    s = api.symbol_info("NAS100")
    if not s:
        raise AccountUnavailable("NAS100 symbol unavailable; waiting for reconnect")
    return SymbolSpec(
        symbol="NAS100",
        tick_size=s.trade_tick_size,
        point=s.point,
        digits=s.digits,
        volume_min=s.volume_min,
        volume_max=s.volume_max,
        volume_step=s.volume_step,
        tick_value_loss=s.trade_tick_value_loss,
        tick_value_profit=s.trade_tick_value_profit,
        profit_currency=s.currency_profit,
        account_currency="USD",
        economics_verified=True,
    )


class Runner:
    def __init__(self, api, config, store, scanner=scan, clock=None):
        self.api, self.config, self.store, self.scanner = api, config, store, scanner
        self.clock = clock or (lambda: datetime.now(UTC))
        self.executor = Executor(api, config, store, self.clock)

    def process(self, bars, h1, spec, now):
        if not bars or bars[-1].close_time > now:
            return dict(action="waiting_for_closed_data", signals=[])
        if self.executor.enabled():
            self.executor.reconcile(now)
            ManualBE(self.executor).process(bars, spec.tick_size)
        closed = bars[-1].close_time
        previous = self.store.data["last_close"]
        if previous is None:
            self.store.data["last_close"] = closed
            self.store.save()
            return dict(action="startup_history_skipped", signals=[])
        if closed < previous:
            self.executor.halt("archive_clock_regressed")
            return dict(action="archive_clock_regressed", signals=[])
        if closed == previous:
            return dict(action="waiting_for_close", signals=[])
        # Persist before processing: crash skips this signal rather than replaying it.
        self.store.data["last_close"] = closed
        self.store.save()
        self.manage(bars, spec, now)
        setups = self.scanner(bars, h1, spec)
        results = []
        tick = self.api.symbol_info_tick("NAS100")
        for s in setups:
            if s.inversion_time != closed:
                continue
            current = self.clock()
            if current - closed > timedelta(seconds=15):
                results.append(dict(id=s.setup_id, outcome="late_signal_skipped"))
                continue
            tick = self.executor.fresh_tick("NAS100", current)
            entry = tick.ask if s.direction == "long" else tick.bid
            plan = size_order(
                self.api,
                "NAS100",
                s.direction,
                entry,
                s.stop_loss,
                self.config.get("reserve_per_lot", 0),
                risk_basis=self.config.get("risk_basis", "total_including_costs"),
            )
            outcome = self.executor.enter(s, plan, current)
            results.append(
                dict(id=s.setup_id, source=s.details["source_family"], outcome=outcome, **plan)
            )
        return dict(action="new_closed_bar", signals=results, closed=closed.isoformat())

    def manage(self, bars, spec, now):
        state = self.store.data["position"]
        if not state or not self.executor.enabled() or self.store.data["halt"]:
            return
        positions = self.api.positions_get(ticket=state["ticket"])
        if not positions or len(positions) != 1:
            self.executor.halt("management_position_unavailable")
            return
        p = positions[0]
        info = self.api.symbol_info("NAS100")
        money_point = info.trade_tick_value_loss / info.trade_tick_size
        fee_points = max(0, -p.swap) / (p.volume * money_point)
        fee_points += self.config["reserve_per_lot"] / money_point
        # Short liquidation uses ask. Earned >1R uses the current spread.
        quote = self.executor.fresh_tick("NAS100", self.clock())
        spread = quote.ask - quote.bid
        previous = state.get("managed_close") or state["at"]
        proposed = None
        for index, bar in enumerate(bars):
            if bar.close_time <= previous:
                continue
            # Reconstruct earned state, but never execute an old rejection retrospectively.
            old_spread = spread
            if state["setup"].direction == "short" and bar.close_time != bars[-1].close_time:
                if bar.spread is None:
                    self.executor.halt("historical_short_close_spread_unavailable")
                    return
                old_spread = bar.spread
            proposal, state["earned"] = be_stop(
                bars[max(0, index - 6) : index + 1],
                state["entry"],
                state["initial_sl"],
                p.sl,
                state["setup"].details["atr_inversion"],
                state["earned"],
                state["setup"].direction,
                spec.tick_size,
                fee_points,
                closing_spread=old_spread,
            )
            if bar.close_time == bars[-1].close_time:
                proposed = proposal
            state["managed_close"] = bar.close_time
        if proposed is not None and self.clock() - bars[-1].close_time <= timedelta(seconds=15):
            state["pending_sl"] = proposed
        self.store.save()
        if state["pending_sl"] is not None:
            outcome = self.executor.amend(p.ticket, state["pending_sl"], state["tp"], now)
            if outcome == "amended":
                state["pending_sl"] = None
                self.store.save()


def load_feed(api, archive, store, now, clock=None):
    clock = clock or (lambda: datetime.now(UTC))
    tick = api.symbol_info_tick("NAS100")
    if tick is None:
        raise AccountUnavailable("NAS100 tick unavailable; waiting for reconnect")
    symbol = api.symbol_info("NAS100")
    if symbol is None:
        raise AccountUnavailable("NAS100 symbol unavailable; waiting for reconnect")
    if not math.isfinite(symbol.point) or symbol.point <= 0:
        raise ValueError("invalid NAS100 symbol point")
    observed = clock()
    offset = infer_offset(tick.time, observed, expected_offset=store.data.get("offset"))
    if store.data.get("offset") not in (None, offset):
        raise ValueError("broker offset changed; clock revalidation required")
    store.data["offset"] = offset
    bootstrap = store.data.get("bootstrap")
    if bootstrap is None:
        bootstrap = observed - timedelta(days=21)
        store.data["bootstrap"] = bootstrap
    if not hasattr(archive, "settler"):
        archive.settler = BarSettler()
    pending = []
    staged = []
    for frame, native, count in (("M5", api.TIMEFRAME_M5, 7000), ("H1", api.TIMEFRAME_H1, 600)):
        existing = archive.bars(frame)
        rates = api.copy_rates_from_pos("NAS100", native, 0, count if not existing else 512)
        observed = clock()
        if rates is None or len(rates) == 0:
            raise ValueError("MT5 completed history unavailable")
        incoming = []
        native_latest = int(rates[-1]["time"])
        duration = timedelta(minutes=5 if frame == "M5" else 60)
        for r in rates:
            epoch = int(r["time"])
            if epoch - offset * 3600 < bootstrap.timestamp():
                continue
            opened = normalize_epoch(epoch, offset)
            if opened + duration > observed:
                continue
            if epoch == native_latest:
                pending.append(frame + " waiting for native successor")
                continue
            incoming.append(
                Candle(
                    "NAS100",
                    frame,
                    opened,
                    float(r["open"]),
                    float(r["high"]),
                    float(r["low"]),
                    float(r["close"]),
                    float(r["tick_volume"]),
                    float(r["spread"]) * symbol.point,
                )
            )
        if existing and incoming and incoming[0].open_time > existing[-1].close_time:
            raise ValueError("archive history gap exceeds fetched overlap")
        if incoming and (not existing or incoming[-1].open_time > existing[-1].open_time):
            if not archive.settler.ready(incoming[-1], observed):
                pending.append(frame + " waiting for stable closed bar")
        staged.extend(incoming)
    if pending:
        raise FeedPending("; ".join(pending))
    # Both timeframes seal together, so an H1 boundary cannot use the prior H1.
    archive.append(staged)
    store.save()
    bars, h1 = archive.bars("M5"), archive.bars("H1")
    if len(bars) < 200 or len(h1) < 100:
        raise ValueError("insufficient AZ03 warmup")
    return bars, h1


def event_key(report):
    if report.get("action") == "waiting_for_close" and not report.get("feed_warnings"):
        return None
    if report.get("action") == "waiting_for_quote":
        return json.dumps(
            dict(
                action="waiting_for_quote",
                mode=report.get("mode"),
                halt=report.get("halt"),
                offset=report.get("clock", {}).get("offset"),
            ),
            sort_keys=True,
        )
    return json.dumps({k: v for k, v in report.items() if k not in ("at", "pid")}, sort_keys=True)


def install(api, home, now):
    home.mkdir(parents=True, exist_ok=True)
    path = home / "config.json"
    if path.exists():
        return "existing_configuration_retained"
    a = api.account_info()
    if not a or a.currency != "USD":
        raise ValueError("USD MT5 account required")
    config = dict(
        mode="observe",
        live_authorized=False,
        login=a.login,
        server=a.server,
        magic=420225,
        initial_balance=100000,
        program="High Stakes Summer evaluation",
        total_floor=90000,
        daily_loss_fraction=0.03,
        daily_loss_limit=None,
        daily_baseline=None,
        daily_start=None,
        daily_end=None,
        buffer_usd=200,
        rules_confirmed=False,
        costs_confirmed=False,
        clock_confirmed=False,
        reserve_per_lot=10.0,
        deviation=10,
        created_at=now.isoformat(),
        limits_source="https://the5ers.com/summer-plan/",
        note="3% Summer daily baseline must be verified; 10 USD/lot cost reserve is provisional",
    )
    atomic_json(path, config)
    return "installed_observe"


def preflight(api, config, home, now):
    account = api.account_info()
    positions, orders = api.positions_get(), api.orders_get()
    if not account or positions is None or orders is None:
        raise AccountUnavailable("account snapshot unavailable; waiting for reconnect")
    if account.login != config["login"] or account.server != config["server"]:
        raise ValueError("account binding changed")
    terminal = api.terminal_info()
    if not terminal or not terminal.connected:
        raise AccountUnavailable("MT5 disconnected; waiting for reconnect")
    calendar = config.get("calendar", {})
    s = symbol_spec(api)
    tick = api.symbol_info_tick("NAS100")
    if tick is None:
        raise AccountUnavailable("NAS100 tick unavailable; waiting for reconnect")
    offset = infer_offset(
        tick.time, datetime.now(UTC), expected_offset=config.get("verified_live_offset")
    )
    example = size_order(api, "NAS100", "long", tick.ask, tick.ask - 50, config["reserve_per_lot"],
                         risk_basis=config.get("risk_basis", "total_including_costs"))
    margin = api.order_calc_margin(example["type"], "NAS100", example["volume"], tick.ask)
    blockers = entry_guard(config, account, positions, orders, now, 0, margin,
                           trade_risk=example["account_risk_budget"])
    blockers += news_guard(calendar, now)
    if config.get("clock_confirmed") is not True:
        blockers.append("clock_unverified")
    return dict(
        at=now.isoformat(),
        mode=config["mode"],
        program=config["program"],
        currency=account.currency,
        balance=account.balance,
        equity=account.equity,
        open_positions=len(positions),
        pending_orders=len(orders),
        blockers=blockers,
        detected_live_offset=offset,
        tick_size=s.tick_size,
        example_50_point_stop=example,
        example_margin=margin,
        planned_risk_cap=100,
        risk_basis=config.get("risk_basis", "total_including_costs"),
        target_r=2.25,
        home=str(home),
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="AZ03 NAS100 MT5 bot; observe by default")
    parser.add_argument(
        "command", choices=("install", "verify", "preflight", "observe", "live", "status", "stop")
    )
    parser.add_argument("--home", type=Path, default=DEFAULT_HOME)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--the5ers-remaining", help="Official dashboard remaining daily loss, USD")
    parser.add_argument("--the5ers-equity", help="Account equity when reading official remaining")
    parser.add_argument("--the5ers-day", help="Official report server date, YYYY-MM-DD")
    args = parser.parse_args(argv)
    reported = (args.the5ers_remaining, args.the5ers_equity, args.the5ers_day)
    official = None
    if any(v is not None for v in reported):
        if args.command != "verify" or any(v is None for v in reported):
            parser.error("all three --the5ers-* arguments are required, for verify only")
        official = dict(remaining=reported[0], equity=reported[1], native_day=reported[2])
    home = args.home.resolve()
    home.mkdir(parents=True, exist_ok=True)
    if args.command == "stop":
        (home / "stop.flag").touch()
        print("Stop requested; server SL/TP remain. No positions will be closed.")
        return 0
    if args.command == "status":
        print(
            (home / "status.json").read_text(encoding="utf-8")
            if (home / "status.json").exists()
            else "No observer status yet"
        )
        return 0
    with ProcessLock(home / "bot.lock"):
        require_python(home)
        return _run_owned(args, home, official)


def _run_owned(args, home, official):
    """Caller holds bot.lock before ownership reread, MT5 or source mutation."""
    import MetaTrader5 as api

    if not api.initialize(timeout=10000):
        raise RuntimeError("MT5 initialization failed")
    try:
        now = datetime.now(UTC)
        if args.command == "install":
            print(install(api, home, now))
            return 0
        config = json.loads((home / "config.json").read_text(encoding="utf-8"))
        if args.command == "verify":
            with ProcessLock(home / "verification.lock"):
                try:
                    options = {"official": official} if official is not None else {}
                    values, evidence = verify(
                        api, config, Archive(archive_path(config, home)), **options
                    )
                except ValueError as exc:
                    report = dict(
                        checked_utc=datetime.now(UTC).isoformat(),
                        verification="failed",
                        blockers=[str(exc)],
                    )
                    atomic_json(home / "preflight.json", report)
                    print(json.dumps(report, indent=2))
                    return 1
                atomic_json(home / "readiness.json", evidence)
                config.update(values)
                # Verification does not grant authorization to place financial orders.
                atomic_json(home / "config.json", config)
        try:
            config["calendar"] = refresh_calendar(home, now)
        except Exception:
            config["calendar"] = {}
        if args.command in ("verify", "preflight"):
            report = preflight(api, config, home, datetime.now(UTC))
            if args.command == "verify" and not report["blockers"]:
                with ProcessLock(home / "verification.lock"):
                    report["clock_halt_recovery"] = recover_clock_halt(
                        api, config, home, datetime.now(UTC)
                    )
                    report["binding_halt_recovery"] = recover_binding_halt(
                        api, config, home, datetime.now(UTC)
                    )
                    report["feed_halt_recovery"] = recover_feed_halt(
                        api, config, home, datetime.now(UTC)
                    )
                    report["volume_halt_recovery"] = recover_volume_halt(
                        api, config, home, datetime.now(UTC), Archive(archive_path(config, home))
                    )
                    report["closed_trade_halt_recovery"] = recover_closed_trade_halt(
                        api, config, home, datetime.now(UTC)
                    )
                    evidence["clock_halt_recovery"] = report["clock_halt_recovery"]
                    evidence["binding_halt_recovery"] = report["binding_halt_recovery"]
                    evidence["feed_halt_recovery"] = report["feed_halt_recovery"]
                    evidence["volume_halt_recovery"] = report["volume_halt_recovery"]
                    evidence["closed_trade_halt_recovery"] = report["closed_trade_halt_recovery"]
                    atomic_json(home / "readiness.json", evidence)
            if args.command == "verify":
                halt = StateStore(home / "state.json").data.get("halt")
                if halt:
                    report["blockers"].append("durable_halt: " + halt)
            atomic_json(home / "preflight.json", report)
            print(json.dumps(report, indent=2))
            return 0
        if args.command == "live" and (
            config.get("live_authorized") is not True or config.get("mode") != "live"
        ):
            raise ValueError("live activation not authorized; observer installation only")
        if args.command == "live":
            blockers = preflight(api, config, home, datetime.now(UTC))["blockers"]
            if blockers:
                raise ValueError("live preflight blocked: " + ", ".join(blockers))
        config["mode"] = "live" if args.command == "live" else "observe"
        (home / "stop.flag").unlink(missing_ok=True)
        store = StateStore(home / "state.json")
        # AZ03 entry, IDs, structure and BE are independent of tick volume.
        archive = Archive(archive_path(config, home), allow_volume_revisions=True)
        runner = Runner(api, config, store)
        last_event = None
        while not (home / "stop.flag").exists():
            now = datetime.now(UTC)
            try:
                require_python(home)
                updated = json.loads((home / "config.json").read_text(encoding="utf-8"))
                if (
                    updated["login"] != config["login"]
                    or updated["server"] != config["server"]
                    or updated["magic"] != config["magic"]
                ):
                    raise ValueError("configuration binding changed")
                # A running observer cannot become live through a file edit.
                updated["mode"] = "live" if args.command == "live" else "observe"
                config.clear()
                config.update(updated)
                account = api.account_info()
                if account is None:
                    raise AccountUnavailable(
                        "MT5 account snapshot unavailable; waiting for reconnect"
                    )
                if account.login != config["login"] or account.server != config["server"]:
                    raise ValueError("account binding changed")
                terminal = api.terminal_info()
                if not terminal or not terminal.connected:
                    raise AccountUnavailable("MT5 disconnected; waiting for reconnect")
                config["calendar"] = refresh_calendar(home, now)
                bars, h1 = load_feed(api, archive, store, now)
                outcome = runner.process(bars, h1, symbol_spec(api), now)
                report = preflight(api, config, home, datetime.now(UTC)) | outcome
                report.update(
                    pid=os.getpid(), m5_bars=len(bars), h1_bars=len(h1), halt=store.data["halt"]
                )
                if archive.volume_warnings:
                    report["feed_warnings"] = archive.volume_warnings
                    report["feed_notice"] = (
                        "tick volume revised; original retained; AZ03 decisions unaffected"
                    )
            except AccountUnavailable as exc:
                uncertain = (
                    store.data["intent"] is not None or store.data.get("amendment") is not None
                )
                if uncertain and config["mode"] == "live" and not store.data["halt"]:
                    runner.executor.halt(
                        "account unavailable with unresolved execution; "
                        "reconcile before restart"
                    )
                report = dict(
                    at=datetime.now(UTC).isoformat(),
                    pid=os.getpid(),
                    mode=config["mode"],
                    action="blocked"
                    if store.data["halt"] or uncertain
                    else "waiting_for_account",
                    reason=str(exc),
                    halt=store.data["halt"],
                )
            except StaleBrokerQuote as exc:
                uncertain = (
                    store.data["intent"] is not None or store.data.get("amendment") is not None
                )
                offset_changed = any(
                    value not in (None, exc.offset)
                    for value in (store.data.get("offset"), config.get("verified_live_offset"))
                )
                if offset_changed and config["mode"] == "live" and not store.data["halt"]:
                    runner.executor.halt("broker offset changed; clock revalidation required")
                if uncertain and config["mode"] == "live" and not store.data["halt"]:
                    runner.executor.halt(
                        "quote stale with unresolved execution; reconcile before restart"
                    )
                report = dict(
                    at=datetime.now(UTC).isoformat(),
                    pid=os.getpid(),
                    mode=config["mode"],
                    action="blocked"
                    if store.data["halt"] or uncertain or offset_changed
                    else "waiting_for_quote",
                    reason=str(exc),
                    halt=store.data["halt"],
                    clock=dict(age_seconds=exc.age_seconds, offset=exc.offset),
                )
            except FeedPending as exc:
                report = dict(
                    at=datetime.now(UTC).isoformat(),
                    pid=os.getpid(),
                    mode=config["mode"],
                    action="waiting_for_stable_bar",
                    reason=str(exc),
                    halt=store.data["halt"],
                )
            except Exception as exc:
                report = dict(
                    at=now.isoformat(),
                    pid=os.getpid(),
                    mode=config["mode"],
                    action="blocked",
                    reason=str(exc),
                )
                if isinstance(exc, BarRevisionError):
                    report["revision"] = exc.details
                if config["mode"] == "live":
                    runner.executor.halt(str(exc))
            atomic_json(home / "status.json", report)
            current_event = event_key(report)
            if current_event is not None and current_event != last_event:
                with (home / "events.jsonl").open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(report, ensure_ascii=False, allow_nan=False) + "\n")
            last_event = current_event
            if args.once:
                break
            time.sleep(1)
        atomic_json(
            home / "status.json",
            dict(at=datetime.now(UTC).isoformat(), mode=config["mode"], action="stopped"),
        ) if (not args.once) else None
        return 0
    finally:
        api.shutdown()
