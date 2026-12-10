"""Read-only proof of closed bot orders; never resend an uncertain request."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from .feed import infer_offset
from .state import ProcessLock, StateStore, atomic_json, encode

CLOSED_INTENT_HALT = "intent_without_verifiable_open_position; inspect orders/deals"


def _number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("nonfinite closed-trade evidence")
    return result


def _row(item):
    return dict(item._asdict()) if hasattr(item, "_asdict") else vars(item).copy()


def closed_trade_proof(api, config, state, now):
    """Require a known full entry and complete exit, with native order bindings."""
    intent = state.get("intent")
    if not intent or state.get("amendment"):
        raise ValueError("unambiguous saved intent without amendment required")
    setup, plan = intent["setup"], intent["plan"]
    result = intent.get("result", {})
    pid = result.get("order")
    binding = dict(
        login=config["login"], server=config["server"], symbol="NAS100", magic=config["magic"]
    )
    if (
        state.get("binding") != binding
        or setup.symbol != "NAS100"
        or not isinstance(pid, int)
        or pid <= 0
        or result.get("retcode") != 10009
        or intent["comment"] != "az03:" + setup.setup_id
        or setup.setup_id not in state["attempts"]
        or not any(c["setup_id"] == setup.setup_id for c in state["consumed"])
    ):
        raise ValueError("saved fill identity and regional locks required")
    stored = state.get("position")
    if stored and (stored["ticket"] != pid or stored["setup"].setup_id != setup.setup_id):
        raise ValueError("tracked position does not match intent")
    offset = config.get("verified_live_offset")
    if offset not in (2, 3) or offset != state.get("offset"):
        raise ValueError("verified offset mismatch")
    deals = api.history_deals_get(intent["at"] - timedelta(days=1), now + timedelta(days=1))
    orders = api.history_orders_get(position=pid)
    if deals is None or orders is None:
        raise ValueError("complete native deal/order history required")
    associated = [d for d in deals if d.position_id == pid]
    since = (intent["at"].timestamp() + offset * 3600 - 2) * 1000
    if any(
        d.magic == config["magic"]
        and d.symbol == "NAS100"
        and d.time_msc >= since
        and d.position_id != pid
        for d in deals
    ):
        raise ValueError("other bot deals require reconciliation")
    if not associated or len({d.ticket for d in associated}) != len(associated):
        raise ValueError("missing or duplicate closed-trade deals")
    if any(d.symbol != "NAS100" or d.magic != config["magic"] for d in associated):
        raise ValueError("deal ownership mismatch")
    associated.sort(key=lambda d: (d.time_msc, d.ticket))
    opened = [d for d in associated if d.entry == 0]
    exited = [d for d in associated if d.entry == 1]
    if len(opened) != 1 or not exited or len(opened) + len(exited) != len(associated):
        raise ValueError("single full entry and explicit exits required")
    entry = opened[0]
    volume = _number(plan["volume"])
    side = 0 if setup.direction == "long" else 1
    if (
        volume <= 0
        or plan["type"] != side
        or entry.order != pid
        or entry.type != side
        or entry.comment != intent["comment"]
        or _number(entry.volume) != volume
        or _number(result.get("volume")) != volume
        or entry.time_msc < since
        or entry.time_msc != associated[0].time_msc
    ):
        raise ValueError("entry identity, side, volume or time mismatch")
    if stored and (
        stored["volume"] != entry.volume
        or stored["type"] != side
        or stored["entry"] != entry.price
        or stored["initial_sl"] != plan["sl"]
    ):
        raise ValueError("tracked fill mismatch")
    if any(
        d.type != 1 - side
        or _number(d.volume) <= 0
        or d.time_msc < entry.time_msc
        or d.time_msc > (now.timestamp() + offset * 3600) * 1000
        for d in exited
    ):
        raise ValueError("exit identity, side, volume or time mismatch")
    if sum((_number(d.volume) for d in exited), Decimal(0)) != volume:
        raise ValueError("position not fully exited")
    if any(_number(d.price) <= 0 for d in associated):
        raise ValueError("invalid deal price")
    by_ticket = {o.ticket: o for o in orders}
    if len(by_ticket) != len(orders) or set(by_ticket) != {d.order for d in associated}:
        raise ValueError("native order coverage mismatch")
    for d in associated:
        o = by_ticket[d.order]
        if (
            o.state != 4
            or o.position_id != pid
            or o.symbol != "NAS100"
            or o.magic != config["magic"]
            or o.type != d.type
            or _number(o.volume_current) != 0
            or _number(o.volume_initial) != _number(d.volume)
        ):
            raise ValueError("native order/fill mismatch")
    o = by_ticket[pid]
    if o.comment != intent["comment"] or o.sl != plan["sl"] or o.tp != plan["tp"]:
        raise ValueError("original order protection mismatch")
    return dict(
        position_id=pid,
        setup_id=setup.setup_id,
        deals=[_row(d) for d in associated],
        orders=[_row(by_ticket[k]) for k in sorted(by_ticket)],
        net=float(
            sum(
                (
                    _number(getattr(d, k))
                    for d in associated
                    for k in ("profit", "commission", "swap", "fee")
                ),
                Decimal(0),
            )
        ),
    )


def recover_closed_trade_halt(api, config, home, now, clock=None):
    """Explicit Verify recovery: flat bound account, two identical proofs, audit first."""
    from .guards import stamp
    from .readiness import readiness_guard

    clock = clock or (lambda: datetime.now(UTC))
    store = StateStore(home / "state.json")
    if store.data["halt"] != CLOSED_INTENT_HALT:
        return dict(recovered=False, reason="no matching recoverable halt")
    try:
        with ProcessLock(home / "bot.lock"):
            store = StateStore(home / "state.json")
            before = encode(store.data)
            if store.data["halt"] != CLOSED_INTENT_HALT:
                raise ValueError("halt changed during recovery")
            if (
                readiness_guard(config, now)
                or not config.get("readiness_required")
                or not all(
                    config.get(k) is True
                    for k in ("clock_confirmed", "rules_confirmed", "costs_confirmed")
                )
                or not timedelta(0)
                <= now - stamp(config["readiness_checked"])
                <= timedelta(minutes=1)
            ):
                raise ValueError("fresh successful verification required")

            def flat():
                a, t = api.account_info(), api.terminal_info()
                positions, orders = api.positions_get(), api.orders_get()
                if (
                    a is None
                    or a.login != config["login"]
                    or a.server != config["server"]
                    or a.currency != "USD"
                    or a.margin_mode != 2
                    or not t
                    or not t.connected
                    or positions is None
                    or positions
                    or orders is None
                    or orders
                ):
                    raise ValueError("bound flat account without pending orders required")
                q = api.symbol_info_tick("NAS100")
                observed = clock()
                if q is None or infer_offset(
                    q.time, observed, config.get("verified_live_offset")
                ) != store.data.get("offset"):
                    raise ValueError("fresh same-offset clock required")
                if readiness_guard(config, observed):
                    raise ValueError("verification expired during recovery")
                return dict(login=a.login, server=a.server, balance=a.balance, equity=a.equity)

            account = flat()
            proof = closed_trade_proof(api, config, store.data, clock())
            if proof != closed_trade_proof(api, config, store.data, clock()) or flat() != account:
                raise ValueError("account/history changed during reconciliation")
            if encode(StateStore(store.path).data) != before:
                raise ValueError("execution state changed during reconciliation")
            atomic_json(
                home / "closed-trade-recovery.json",
                dict(at=clock().isoformat(), previous_state=before, account=account, proof=proof),
            )
            store.data.update(halt=None, intent=None, position=None)
            store.save()
            return dict(recovered=True, position_id=proof["position_id"], net=proof["net"])
    except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        return dict(recovered=False, reason=str(exc))
