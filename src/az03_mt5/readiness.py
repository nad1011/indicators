"""Read-only broker evidence; no readiness flag without reconciliation."""

import hashlib
import json
import math
import re
import time
import urllib.request
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, Decimal, DecimalException
from email.utils import parsedate_to_datetime

from .feed import BarRevisionError, audit_volume_archive, infer_offset, normalize_epoch
from .guards import stamp
from .state import ProcessLock, StateStore, atomic_json, encode


def recover_clock_halt(api, config, home, now, clock=None):
    """Repair a false clock latch only after same-offset verification and reconciliation."""
    halt = StateStore(home / "state.json").data["halt"]
    if halt not in (
        "stale or ambiguous broker clock",
        "broker offset changed; clock revalidation required",
    ):
        return dict(recovered=False, reason="no matching recoverable halt")
    return _recover_verified_flat_halt(
        api, config, home, now, halt, "clock-halt-recovery.json", clock
    )


def recover_binding_halt(api, config, home, now, clock=None):
    """Restore original account only after explicit fresh verification and reconciliation."""
    return _recover_verified_flat_halt(
        api, config, home, now, "account binding changed", "account-binding-recovery.json", clock
    )


def recover_feed_halt(api, config, home, now, clock=None):
    """Recover the legacy missing-symbol latch after fresh flat-account verification."""
    return _recover_verified_flat_halt(
        api, config, home, now, "'NoneType' object has no attribute 'point'",
        "feed-halt-recovery.json", clock, check_symbol=True,
    )


def recover_volume_halt(api, config, home, now, archive, clock=None):
    """Recover only a recorded volume-only latch; preserve all manual exposure."""
    halt = StateStore(home / "state.json").data["halt"]
    if not isinstance(halt, str) or not halt.startswith(
        "completed bar revision; archive retained:"
    ):
        return dict(recovered=False, reason="no matching recoverable halt")

    def audit(offset):
        records = archive.revisions()
        if not records or any(set(r["changes"]) != {"volume"} for r in records) or not any(
            str(BarRevisionError(r)) == halt for r in records
        ):
            raise ValueError("recorded volume-only halt evidence required")
        return audit_volume_archive(api, archive, offset)

    try:
        return _recover_verified_flat_halt(
            api, config, home, now, halt, "volume-halt-recovery.json", clock,
            check_symbol=True, allow_manual=True, evidence_check=audit,
        )
    except ValueError as exc:
        return dict(recovered=False, reason=str(exc))


def _manual_positions(positions):
    fields = ("ticket", "identifier", "symbol", "magic", "type", "volume", "price_open", "sl", "tp")
    return sorted([dict(zip(fields, (getattr(p, k) for k in fields), strict=True))
                   for p in positions], key=lambda p: p["ticket"])


def _recover_verified_flat_halt(
    api, config, home, now, expected_halt, audit_file, clock, check_symbol=False,
    allow_manual=False, evidence_check=None,
):
    clock = clock or (lambda: datetime.now(UTC))
    store = StateStore(home / "state.json")
    if store.data["halt"] != expected_halt:
        return dict(recovered=False, reason="no matching recoverable halt")
    with ProcessLock(home / "bot.lock"):
        store = StateStore(home / "state.json")
        if store.data["halt"] != expected_halt:
            return dict(recovered=False, reason="halt changed")
        if any(store.data.get(k) is not None for k in ("intent", "amendment", "position")):
            return dict(recovered=False, reason="execution reconciliation required")
        if (
            readiness_guard(config, now)
            or not config.get("readiness_required")
            or not all(
                config.get(k) is True
                for k in ("clock_confirmed", "costs_confirmed", "rules_confirmed")
            )
            or not timedelta(0) <= now - stamp(config["readiness_checked"]) <= timedelta(minutes=1)
        ):
            return dict(recovered=False, reason="fresh successful verification required")
        binding = dict(
            login=config["login"], server=config["server"], symbol="NAS100", magic=config["magic"]
        )
        if store.data.get("binding") != binding:
            return dict(recovered=False, reason="durable binding mismatch")
        account = api.account_info()
        terminal = api.terminal_info()
        positions, orders = api.positions_get(), api.orders_get()
        if (
            not account
            or account.login != config["login"]
            or account.server != config["server"]
            or account.currency != "USD"
            or account.margin_mode != 2
            or not terminal
            or not terminal.connected
            or positions is None
            or orders is None
            or (positions and not allow_manual)
            or (allow_manual and any(
                p.magic == config["magic"] and p.symbol == "NAS100" for p in positions
            ))
            or orders
        ):
            return dict(
                recovered=False, reason="bound flat account without pending orders required"
            )
        manual_before = _manual_positions(positions) if allow_manual else []
        tick = api.symbol_info_tick("NAS100")
        observed = clock()
        if check_symbol and not _symbol_available(api):
            return dict(recovered=False, reason="valid symbol metadata required")
        if tick is None:
            return dict(recovered=False, reason="fresh tick required")
        offset = infer_offset(
            tick.time, observed, expected_offset=config.get("verified_live_offset")
        )
        if offset != config.get("verified_live_offset") or offset != store.data.get("offset"):
            return dict(recovered=False, reason="broker offset mismatch")
        last_close = store.data.get("last_close")
        if last_close is None:
            return dict(recovered=False, reason="last processed close required")
        deals = api.history_deals_get(last_close - timedelta(days=1), observed + timedelta(days=1))
        if deals is None or any(
            d.magic == config["magic"]
            and d.symbol == "NAS100"
            and getattr(d, "time", float("inf")) >= last_close.timestamp() + offset * 3600
            for d in deals
        ):
            return dict(recovered=False, reason="bot deals since last close require reconciliation")
        checked_archive = None
        if evidence_check is not None:
            checked_archive = evidence_check(offset)
            if checked_archive != evidence_check(offset):
                return dict(recovered=False, reason="native archive changed between audit reads")
        account = api.account_info()
        terminal = api.terminal_info()
        positions, orders = api.positions_get(), api.orders_get()
        if (
            not account
            or account.login != config["login"]
            or account.server != config["server"]
            or not terminal
            or not terminal.connected
            or positions is None
            or orders is None
            or (positions and not allow_manual)
            or (allow_manual and _manual_positions(positions) != manual_before)
            or orders
        ):
            return dict(recovered=False, reason="account changed during reconciliation")
        if evidence_check is not None:
            final_deals = api.history_deals_get(
                last_close - timedelta(days=1), clock() + timedelta(days=1)
            )
            if final_deals is None or any(
                d.magic == config["magic"] and d.symbol == "NAS100"
                and getattr(d, "time", float("inf")) >= last_close.timestamp() + offset * 3600
                for d in final_deals
            ):
                return dict(recovered=False, reason="new bot deals during archive reconciliation")
        tick = api.symbol_info_tick("NAS100")
        observed = clock()
        if check_symbol and not _symbol_available(api):
            return dict(recovered=False, reason="symbol unavailable after reconciliation")
        if (
            tick is None
            or infer_offset(tick.time, observed, expected_offset=offset) != offset
            or readiness_guard(config, observed)
        ):
            return dict(
                recovered=False, reason="fresh verified clock required after reconciliation"
            )
        # Write the entire previous state before altering only halt; audit failure refuses repair.
        atomic_json(
            home / audit_file,
            dict(
                at=observed.isoformat(),
                reason="explicit verify, same offset, reconciled bound account, no new bot deals",
                previous_state=encode(store.data),
                manual_positions=manual_before,
                archive_check=checked_archive,
            ),
        )
        store.data["halt"] = None
        store.save()
        return dict(recovered=True, previous_halt=expected_halt, offset=offset)


def _symbol_available(api):
    symbol = api.symbol_info("NAS100")
    return symbol is not None and math.isfinite(symbol.point) and symbol.point > 0


def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("nonfinite evidence")
    return result


def _evidence_binding(config):
    return {k: config[k] for k in ("login", "server", "program")}


def _ledger_hash(rows):
    fields = (
        "ticket", "time_msc", "type", "entry", "position_id", "volume",
        "profit", "commission", "swap", "fee", "symbol", "magic", "price",
    )
    payload = [[str(getattr(d, k, "")) for k in fields] for d in rows]
    return hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def make_daily_evidence(
    config, deals, balance, equity, now, offset, remaining, reported_equity, native_day
):
    """Capture a user-reported official remaining limit against a flat broker snapshot."""
    if (
        number(balance) != number(equity)
        or number(reported_equity) != number(equity)
        or native_day != (now + timedelta(hours=offset)).date().isoformat()
    ):
        raise ValueError("official report day/equity does not match flat broker snapshot")
    amount = number(remaining)
    if amount < 0 or amount != amount.quantize(Decimal(".01")):
        raise ValueError("official remaining must be a nonnegative amount in cents")
    rows = sorted(deals, key=lambda d: (d.time_msc, d.ticket))
    return dict(
        version=1,
        source="The5ers dashboard; user reported",
        binding=_evidence_binding(config),
        native_day=native_day,
        offset=offset,
        recorded_utc=now.isoformat(),
        balance=str(number(balance)),
        equity=str(number(equity)),
        remaining=str(amount),
        deal_count=len(rows),
        ledger_sha256=_ledger_hash(rows),
    )


def _official_baseline(proof, binding, rows, now, offset, prior_cash):
    try:
        recorded = stamp(proof["recorded_utc"])
        count = proof["deal_count"]
        native = now + timedelta(hours=offset)
        if (
            proof["version"] != 1
            or proof["source"] != "The5ers dashboard; user reported"
            or proof["binding"] != _evidence_binding(binding)
            or proof["offset"] != offset
            or proof["native_day"] != native.date().isoformat()
            or (recorded + timedelta(hours=offset)).date() != native.date()
            or recorded > now
            or type(count) is not int
            or not 0 < count <= len(rows)
            or _ledger_hash(rows[:count]) != proof["ledger_sha256"]
        ):
            raise ValueError("official evidence binding/date/history mismatch")
        capture_epoch = (recorded + timedelta(hours=offset)).timestamp() * 1000
        if rows[count-1].time_msc > capture_epoch + 3000 or (
            count < len(rows) and rows[count].time_msc <= capture_epoch
        ):
            raise ValueError("official evidence ledger is not the captured history")
        capture_cash = Decimal(0)
        capture_volume = defaultdict(Decimal)
        for d in rows[:count]:
            capture_cash += sum(
                (number(getattr(d, k)) for k in ("profit", "commission", "swap", "fee")),
                Decimal(0),
            )
            if d.type in (0, 1):
                capture_volume[d.position_id] += number(d.volume) * (1 if d.type == 0 else -1)
        equity, remaining = number(proof["equity"]), number(proof["remaining"])
        if (
            any(capture_volume.values())
            or capture_cash != number(proof["balance"])
            or capture_cash != equity
            or remaining < 0
            or remaining != remaining.quantize(Decimal(".01"))
            or equity - remaining + Decimal(".005") < prior_cash * Decimal(".97")
        ):
            raise ValueError("official evidence does not reconcile captured cash/rule")
        # The displayed cents may round either way. Use the upper floor bound,
        # then round its inferred baseline upward. This reserves extra cents.
        upper_floor = equity - remaining + Decimal(".005")
        baseline = (upper_floor / Decimal(".97")).quantize(Decimal(".01"), ROUND_CEILING)
        if baseline <= 0:
            raise ValueError("invalid official baseline")
        return baseline
    except (KeyError, TypeError, DecimalException) as exc:
        raise ValueError("invalid official daily evidence") from exc


def daily_baseline(
    deals, balance, positions, now, offset, initial, official=None, binding=None
):
    rows = sorted(deals, key=lambda d: (d.time_msc, d.ticket))
    if not rows or len({d.ticket for d in rows}) != len(rows):
        raise ValueError("missing or duplicate history")
    first = rows[0]
    if first.type != 2 or number(first.profit) != number(initial):
        raise ValueError("initial deposit missing from full broker history")
    native = now + timedelta(hours=offset)
    midnight = native.replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff = midnight.timestamp()
    cash = prior_cash = Decimal(0)
    open_volume = defaultdict(Decimal)
    prior_volume = defaultdict(Decimal)
    for d in rows:
        if d.type not in (0, 1, 2) or d.time > native.timestamp() + 3:
            raise ValueError("unsupported/future history event")
        change = sum(
            (number(getattr(d, k)) for k in ("profit", "commission", "swap", "fee")), Decimal(0)
        )
        cash += change
        if d.time < cutoff:
            prior_cash += change
        if d.type in (0, 1):
            if d.entry not in (0, 1, 3) or not d.position_id or number(d.volume) <= 0:
                raise ValueError("unsupported hedge deal")
            delta = number(d.volume) * (1 if d.type == 0 else -1)
            old = open_volume[d.position_id]
            if (
                d.entry == 0
                and old * delta < 0
                or d.entry in (1, 3)
                and (old * delta >= 0 or abs(delta) > abs(old))
            ):
                raise ValueError("incomplete position history")
            open_volume[d.position_id] += delta
            if d.time < cutoff:
                prior_volume[d.position_id] += delta
    if abs(cash - number(balance)) > Decimal("0.005"):
        raise ValueError("history cash does not reconcile current broker balance")
    current = {
        getattr(p, "identifier", p.ticket): number(p.volume) * (1 if p.type == 0 else -1)
        for p in positions
    }
    retained = {k: v for k, v in open_volume.items() if v}
    if retained != current:
        raise ValueError("history does not reconcile live positions")
    if prior_cash <= 0:
        raise ValueError("positive midnight cash required")
    source = "full broker ledger, flat at native midnight, reconciled cash/positions"
    baseline = prior_cash
    if official is not None:
        baseline = _official_baseline(official, binding, rows, now, offset, prior_cash)
        source = (
            "user-reported The5ers remaining; inferred baseline upper bound, not measured equity"
        )
    elif any(prior_volume.values()):
        raise ValueError("midnight open exposure; dashboard equity baseline required")
    start = midnight - timedelta(hours=offset)
    limit = baseline * Decimal("0.03")
    result = dict(
        daily_baseline=float(baseline),
        daily_loss_limit=float(limit),
        daily_floor=float(baseline - limit),
        daily_start=start.isoformat(),
        daily_end=(start + timedelta(days=1)).isoformat(),
        baseline_source=source,
        evidence_deals=len(rows),
        initial_deposit=float(number(first.profit)),
    )
    if official is not None:
        result["official_remaining_reported"] = float(number(official["remaining"]))
    return result


def cost_snapshot(api, spec, deals, price):
    trades = [d for d in deals if d.symbol == "NAS100" and d.type in (0, 1)]
    if not trades or any(number(d.commission) or number(d.fee) for d in trades):
        raise ValueError("zero NAS100 commission not supported by account history")
    if spec.swap_mode != 1 or spec.swap_rollover3days != 5:
        raise ValueError("unsupported NAS100 swap mode/schedule")
    per_point = api.order_calc_profit(api.ORDER_TYPE_BUY, "NAS100", 1.0, price, price + 1.0)
    reverse = api.order_calc_profit(api.ORDER_TYPE_SELL, "NAS100", 1.0, price, price - 1.0)
    if not all(v is not None and math.isfinite(v) and v > 0 for v in (per_point, reverse)):
        raise ValueError("native money conversion unavailable")
    if not math.isclose(per_point, reverse, rel_tol=1e-6):
        raise ValueError("asymmetric money conversion")
    rate = max(Decimal(0), -number(spec.swap_long), -number(spec.swap_short))
    daily = rate * number(spec.point) * number(per_point)
    # Seven-day horizon: five weekday charges, Friday triple, no inferred weekend exit.
    finance = daily * 7
    slippage = Decimal(0)
    for d in trades:
        match = re.search(r"\[sl ([\d.]+)\]", d.comment)
        if d.entry in (1, 3) and match:
            difference = (number(match[1]) - number(d.price)) * (1 if d.type == 1 else -1)
            slippage = max(slippage, difference)
    slip_reserve = max(Decimal(1), slippage) * number(per_point)
    total = (finance + slip_reserve).to_integral_value(rounding=ROUND_CEILING)
    return dict(
        commission_round_trip_per_lot=0,
        swap_mode=spec.swap_mode,
        swap_long_price_per_day=float(-number(spec.swap_long) * number(spec.point)),
        swap_short_price_per_day=float(-number(spec.swap_short) * number(spec.point)),
        triple_swap_day="Friday",
        financing_horizon_days=7,
        seven_day_financing_reserve_per_lot=float(finance),
        observed_stop_slippage_points=float(slippage),
        stop_slippage_reserve_per_lot=float(slip_reserve),
        reserve_per_lot=float(total),
        money_per_point_per_lot=per_point,
        economics_fingerprint=[
            spec.swap_mode,
            spec.swap_long,
            spec.swap_short,
            spec.swap_rollover3days,
            spec.point,
            spec.trade_tick_size,
            spec.trade_tick_value_loss,
            spec.trade_tick_value_profit,
        ],
        limitations=(
            "current swap snapshot; observed slippage is not a future maximum; "
            ">7 days may exceed reserve"
        ),
    )


def validate_clock_samples(samples, now):
    if len({s["source"] for s in samples}) < 2:
        raise ValueError("two independent UTC references required")
    for s in samples:
        start, end, remote = stamp(s["start"]), stamp(s["end"]), stamp(s["remote"])
        if s.get("age") not in (None, "0") or not 0 <= (end - start).total_seconds() <= 3:
            raise ValueError("cached or slow UTC reference")
        if abs((remote - (start + (end - start) / 2)).total_seconds()) > 2:
            raise ValueError("local UTC disagrees with external reference")
        if not timedelta(0) <= now - end <= timedelta(minutes=1):
            raise ValueError("expired UTC clock sample")
    return dict(verified=True, checked_utc=now.isoformat(), samples=samples)


def clock_evidence():
    samples = []
    for source, url in (
        ("cloudflare", "https://www.cloudflare.com/cdn-cgi/trace"),
        ("google", "https://www.google.com/generate_204"),
    ):
        start = datetime.now(UTC)
        request = urllib.request.Request(
            url + "?az03=" + str(time.time_ns()),
            headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"},
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            end = datetime.now(UTC)
            remote = parsedate_to_datetime(response.headers["Date"])
            samples.append(
                dict(
                    source=source,
                    start=start.isoformat(),
                    end=end.isoformat(),
                    remote=remote.isoformat(),
                    age=response.headers.get("Age"),
                )
            )
    return validate_clock_samples(samples, datetime.now(UTC))


def readiness_guard(config, now):
    if config.get("readiness_required") is not True:
        return []
    try:
        if not now < stamp(config["readiness_expires"]):
            return ["readiness_expired"]
    except (KeyError, TypeError, ValueError):
        return ["readiness_unverified"]
    return []


def verify(api, config, archive, official=None):
    external = clock_evidence()
    now = datetime.now(UTC)
    account = api.account_info()
    positions = api.positions_get()
    if (
        not account
        or positions is None
        or account.login != config["login"]
        or (
            account.server != config["server"]
            or account.currency != "USD"
            or account.margin_mode != 2
        )
    ):
        raise ValueError("wrong or unavailable account")
    tick = api.symbol_info_tick("NAS100")
    if tick is None:
        raise ValueError("NAS100 tick unavailable for verification")
    now = datetime.now(UTC)
    offset = infer_offset(tick.time, now)
    # Verify every archived timestamp lies inside the current agreeing recent regime.
    bars = archive.bars("M5") + archive.bars("H1")
    if not bars:
        raise ValueError("observer archive required")
    for b in bars:
        if normalize_epoch(b.open_time.timestamp() + offset * 3600, offset) != b.open_time:
            raise ValueError("archive clock mismatch")
    deals = api.history_deals_get(datetime(2020, 1, 1, tzinfo=UTC), now + timedelta(days=1))
    if deals is None:
        raise ValueError("full deal history unavailable")
    proof = config.get("the5ers_daily_evidence")
    native_day = (now + timedelta(hours=offset)).date().isoformat()
    if proof is not None and not isinstance(proof, dict):
        raise ValueError("invalid saved official daily evidence")
    if proof is not None and proof.get("native_day") != native_day:
        proof = None
    if official is not None:
        orders = api.orders_get()
        if positions or orders is None or orders:
            raise ValueError(
                "official evidence import requires flat account without pending orders"
            )
        proof = make_daily_evidence(
            config, deals, account.balance, account.equity, now, offset,
            official["remaining"], official["equity"], official["native_day"],
        )
    baseline = daily_baseline(
        deals, account.balance, positions, now, offset, config["initial_balance"],
        official=proof, binding=config,
    )
    costs = cost_snapshot(api, api.symbol_info("NAS100"), deals, tick.ask)
    if proof is not None:
        final = api.account_info()
        final_positions = api.positions_get()
        final_orders = api.orders_get()
        final_now = datetime.now(UTC)
        final_deals = api.history_deals_get(
            datetime(2020, 1, 1, tzinfo=UTC), final_now + timedelta(days=1)
        )
        fields = ("login", "server", "currency", "margin_mode", "balance")
        if official is not None:
            fields += ("equity",)
        if (
            final is None
            or any(getattr(final, k) != getattr(account, k) for k in fields)
            or final_positions is None
            or sorted((p.ticket, p.type, p.volume) for p in final_positions)
            != sorted((p.ticket, p.type, p.volume) for p in positions)
            or final_orders is None
            or (official is not None and final_orders)
            or final_deals is None
            or _ledger_hash(sorted(final_deals, key=lambda d: (d.time_msc, d.ticket)))
            != _ledger_hash(sorted(deals, key=lambda d: (d.time_msc, d.ticket)))
            or (final_now + timedelta(hours=offset)).date().isoformat() != native_day
        ):
            raise ValueError("account/history changed during official evidence verification")
    expires = min(stamp(baseline["daily_end"]), now + timedelta(hours=12))
    values = baseline | dict(
        costs_confirmed=True,
        clock_confirmed=True,
        reserve_per_lot=costs["reserve_per_lot"],
        readiness_required=True,
        readiness_expires=expires.isoformat(),
        economics_fingerprint=costs["economics_fingerprint"],
        readiness_checked=now.isoformat(),
        verified_live_offset=offset,
        the5ers_daily_evidence=proof,
    )
    report = dict(
        checked_utc=now.isoformat(),
        daily=baseline,
        daily_evidence=proof,
        costs=costs,
        external_utc=external,
        broker_offset=offset,
        risk_basis=config.get("risk_basis", "total_including_costs"),
        archive_bars=len(bars),
        expires=expires.isoformat(),
        history_clock_scope=(
            "current deposit-to-date regime; older historical/DST parity not certified"
        ),
    )
    return values, report
