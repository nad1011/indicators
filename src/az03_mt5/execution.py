"""Explicitly authorized, fail-closed MT5 writes with a durable intent."""

import math
from datetime import UTC, datetime, timedelta

from indicators.h1_m5_management import target
from indicators.structure_campaign import StructureCampaignLedger

from .closed_trade import closed_trade_proof
from .feed import infer_offset
from .guards import entry_guard, news_guard
from .notify_events import record_be
from .ownership import python_write_guard, read_owner
from .readiness import readiness_guard
from .risk import size_order
from .state import atomic_json, encode


class AccountUnavailable(ValueError):
    """Terminal reconnect or incomplete snapshot; no executable account evidence."""


class Executor:
    def __init__(self, api, config, store, clock=None):
        self.api, self.config, self.store = api, config, store
        self.clock = clock or (lambda: datetime.now(UTC))
        binding = dict(
            login=config["login"], server=config["server"], symbol="NAS100", magic=config["magic"]
        )
        old = store.data.get("binding")
        if old is not None and old != binding:
            raise ValueError("durable account binding mismatch")
        store.data["binding"] = binding

    def halt(self, reason):
        self.store.data["halt"] = reason
        self.store.save()

    def enabled(self):
        try:
            owner = read_owner(self.store.path.parent)
        except ValueError:
            return False
        return (
            owner == "python"
            and self.config.get("mode") == "live"
            and self.config.get("live_authorized") is True
        )

    def snapshot(self):
        a, t = self.api.account_info(), self.api.terminal_info()
        positions, orders = self.api.positions_get(), self.api.orders_get()
        if not a or not t or positions is None or orders is None:
            raise AccountUnavailable("MT5 account snapshot unavailable; waiting for reconnect")
        if a.login != self.config["login"] or a.server != self.config["server"]:
            raise ValueError("account binding changed")
        if a.currency != "USD" or getattr(a, "margin_mode", None) != 2:
            raise ValueError("USD hedge account required")
        if not t.connected:
            raise AccountUnavailable("MT5 disconnected; waiting for reconnect")
        if not t.trade_allowed or t.tradeapi_disabled:
            raise ValueError("terminal trade unavailable")
        return a, positions, orders

    def fresh_tick(self, symbol, now):
        tick = self.api.symbol_info_tick(symbol)
        if tick is None or not all(math.isfinite(v) and v > 0 for v in (tick.bid, tick.ask)):
            raise ValueError("invalid executable quote")
        offset = infer_offset(
            tick.time,
            self.clock(),
            expected_offset=(
                self.store.data.get("offset") or self.config.get("verified_live_offset")
            ),
        )
        if tick.ask < tick.bid or self.store.data.get("offset") not in (None, offset):
            raise ValueError("quote or broker clock changed")
        if symbol == "NAS100" and self.config.get("economics_fingerprint"):
            s = self.api.symbol_info(symbol)
            snapshot = [
                s.swap_mode,
                s.swap_long,
                s.swap_short,
                s.swap_rollover3days,
                s.point,
                s.trade_tick_size,
                s.trade_tick_value_loss,
                s.trade_tick_value_profit,
            ]
            if snapshot != self.config["economics_fingerprint"]:
                raise ValueError("broker economics changed; reverify required")
        return tick

    def exposure(self, positions, now):
        exposure = 0.0
        for p in positions:
            if not math.isfinite(p.sl) or p.sl <= 0:
                raise ValueError("unprotected account position")
            q = self.fresh_tick(p.symbol, now)
            quote = q.bid if p.type == self.api.ORDER_TYPE_BUY else q.ask
            loss = self.api.order_calc_profit(p.type, p.symbol, p.volume, quote, p.sl)
            if loss is None or not math.isfinite(loss):
                raise ValueError("account stop exposure unverified")
            exposure += max(0, -loss)
        return exposure

    def enter(self, setup, plan, now):
        if not self.enabled():
            return "observe_only"
        if self.store.data["halt"] or self.store.data["intent"]:
            return "execution_halted"
        if setup.setup_id in self.store.data["attempts"]:
            return "already_attempted"
        now = self.clock()
        if setup.symbol != "NAS100" or not timedelta(0) <= now - setup.inversion_time <= (
            timedelta(seconds=15)
        ):
            return "stale_or_wrong_symbol"
        if self.config.get("clock_confirmed") is not True:
            return "clock_unverified"
        invalid = readiness_guard(self.config, now)
        if invalid:
            return invalid[0]
        a, positions, orders = self.snapshot()
        calendar_reasons = news_guard(self.config.get("calendar", {}), now)
        if calendar_reasons:
            return calendar_reasons[0]
        tick = self.fresh_tick("NAS100", now)
        price = tick.ask if setup.direction == "long" else tick.bid
        info = self.api.symbol_info("NAS100")
        deviation = self.config["deviation"]
        if type(deviation) is not int or not 0 <= deviation <= 100:
            raise ValueError("invalid permitted deviation")
        sign = 1 if setup.direction == "long" else -1
        adverse = price + sign * deviation * info.point
        adverse_cost = self.api.order_calc_profit(plan["type"], "NAS100", 1.0, price, adverse)
        if adverse_cost is None or not math.isfinite(adverse_cost):
            raise ValueError("adverse fill conversion unavailable")
        reserve = self.config["reserve_per_lot"] + abs(adverse_cost)
        plan = size_order(
            self.api,
            "NAS100",
            setup.direction,
            price,
            setup.stop_loss,
            reserve,
            risk_basis=self.config.get("risk_basis", "total_including_costs"),
        )
        plan["cost_reserve_per_lot"] = self.config["reserve_per_lot"]
        plan["deviation_reserve_per_lot"] = abs(adverse_cost)
        margin = self.api.order_calc_margin(plan["type"], "NAS100", plan["volume"], price)
        exposure = self.exposure(positions, now)
        reasons = entry_guard(self.config, a, positions, orders, now, exposure, margin,
                              trade_risk=plan["account_risk_budget"])
        if reasons:
            return reasons[0]
        ledger = StructureCampaignLedger()
        ledger.consumed = self.store.data["consumed"]
        live = (
            [{"setup": self.store.data["position"]["setup"]}] if self.store.data["position"] else []
        )
        regional = ledger.check_live(setup, live) or ledger.check(setup)
        if regional:
            return regional
        if not info.filling_mode & 1:
            return "broker_fok_unavailable"
        liquidation = tick.bid if sign == 1 else tick.ask
        if sign * (liquidation - plan["sl"]) < max(
            info.trade_stops_level * info.point, info.trade_tick_size
        ):
            return "broker_stop_distance"
        comment = "az03:" + setup.setup_id
        request = dict(
            action=self.api.TRADE_ACTION_DEAL,
            symbol="NAS100",
            type=plan["type"],
            volume=plan["volume"],
            price=price,
            sl=plan["sl"],
            tp=plan["tp"],
            deviation=self.config["deviation"],
            magic=self.config["magic"],
            comment=comment,
            type_time=self.api.ORDER_TIME_GTC,
            type_filling=self.api.ORDER_FILLING_FOK,
        )
        checked = self.api.order_check(request)
        if checked is None or checked.retcode != 0:
            return "order_check_rejected"
        current = self.clock()
        if not timedelta(0) <= current - setup.inversion_time <= timedelta(seconds=15):
            return "signal_expired_before_send"
        a, positions, orders = self.snapshot()
        refreshed = self.fresh_tick("NAS100", current)
        new_price = refreshed.ask if sign == 1 else refreshed.bid
        if abs(new_price - price) > deviation * info.point + 1e-8:
            return "quote_moved_before_send"
        reasons = news_guard(self.config.get("calendar", {}), current)
        reasons += entry_guard(
            self.config, a, positions, orders, current, self.exposure(positions, current), margin,
            trade_risk=plan["account_risk_budget"],
        )
        if reasons:
            return reasons[0]
        self.store.data["attempts"].append(setup.setup_id)
        self.store.data["intent"] = dict(
            phase="sending", setup=setup, plan=plan, at=current, comment=comment
        )
        self.store.save()
        try:
            current = self.clock()
            # Saving the durable intent can outlive the previous broker snapshot.
            a, positions, orders = self.snapshot()
            margin = self.api.order_calc_margin(
                plan["type"], "NAS100", plan["volume"], price
            )
            reasons = news_guard(self.config.get("calendar", {}), current)
            reasons += entry_guard(
                self.config,
                a,
                positions,
                orders,
                current,
                self.exposure(positions, current),
                margin,
                trade_risk=plan["account_risk_budget"],
            )
            if current - setup.inversion_time > timedelta(seconds=15) or reasons:
                self.store.data["intent"] = None
                self.store.save()
                return "send_boundary_expired"
            self.fresh_tick("NAS100", current)
            current = self.clock()
            if (
                not timedelta(0) <= current - setup.inversion_time <= timedelta(seconds=15)
                or readiness_guard(self.config, current)
                or news_guard(self.config.get("calendar", {}), current)
            ):
                self.store.data["intent"] = None
                self.store.save()
                return "send_boundary_expired"
            with python_write_guard(self.store.path.parent):
                result = self.api.order_send(request)
        except Exception:
            self.halt("unknown_order_send; reconcile before any further action")
            raise
        if result is None:
            self.halt("unknown_order_send; reconcile before any further action")
            return "unknown_order_send"
        intent = self.store.data["intent"]
        intent["result"] = {
            k: getattr(result, k, None) for k in ("retcode", "order", "deal", "volume", "price")
        }
        self.store.save()
        if result.retcode != self.api.TRADE_RETCODE_DONE or result.volume != plan["volume"]:
            self.halt("nonfull_order_result; reconcile manually; no retry")
        self.reconcile(now)
        return "order_processed"

    def reconcile(self, now):
        if not self.enabled():
            return
        _, positions, orders = self.snapshot()
        own = [p for p in positions if p.magic == self.config["magic"] and p.symbol == "NAS100"]
        amendment = self.store.data.get("amendment")
        if amendment:
            matched = [p for p in own if p.ticket == amendment["ticket"]]
            if (
                len(matched) == 1
                and matched[0].sl == amendment["sl"]
                and (matched[0].tp == amendment["tp"])
            ):
                self.store.data["amendment"] = None
                stored = self.store.data["position"]
                if not stored or stored["ticket"] != amendment["ticket"]:
                    self.halt("amendment_position_binding_mismatch")
                    return
                stored["active_sl"] = amendment["sl"]
                stored["pending_sl"] = None
                self.store.save()
            else:
                self.halt("unresolved_amendment; no automatic resend")
                return
        intent = self.store.data["intent"]
        if intent:
            matches = [p for p in own if p.comment == intent["comment"]]
            deals = self.api.history_deals_get(
                intent["at"] - timedelta(days=1), now + timedelta(days=1)
            )
            if deals is None:
                self.halt("deal_history_unavailable")
                return
            fills = [
                d
                for d in deals
                if d.magic == self.config["magic"]
                and d.symbol == "NAS100"
                and d.comment == intent["comment"]
            ]
            if not matches:
                # A prior failure must be recovered explicitly through Verify.
                if self.store.data["halt"]:
                    return
                if not own and not orders:
                    try:
                        proof = closed_trade_proof(
                            self.api, self.config, self.store.data, self.clock()
                        )
                        second = closed_trade_proof(
                            self.api, self.config, self.store.data, self.clock()
                        )
                        _, final_positions, final_orders = self.snapshot()
                        if proof != second or final_orders or any(
                            p.magic == self.config["magic"] and p.symbol == "NAS100"
                            for p in final_positions
                        ):
                            raise ValueError("closed trade changed during reconciliation")
                    except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
                        pass
                    else:
                        atomic_json(
                            self.store.path.parent / f"closed-trade-{proof['position_id']}.json",
                            dict(at=self.clock().isoformat(),
                                 previous_state=encode(self.store.data), proof=proof),
                        )
                        self.store.data.update(intent=None, position=None)
                        self.store.save()
                        return
                if fills:
                    self._consume(intent["setup"], intent["at"])
                self.halt("intent_without_verifiable_open_position; inspect orders/deals")
                return
            if len(matches) != 1 or orders:
                self.halt("ambiguous_or_pending_fill")
                return
            p = matches[0]
            fill_at = datetime.fromtimestamp(p.time, UTC) - timedelta(
                hours=infer_offset(
                    self.api.symbol_info_tick("NAS100").time,
                    self.clock(),
                    expected_offset=(
                        self.store.data.get("offset") or self.config.get("verified_live_offset")
                    ),
                )
            )
            fill_at = max(fill_at, intent["setup"].inversion_time)
            self._consume(intent["setup"], fill_at)
            expected_tp = target(
                p.price_open,
                intent["plan"]["sl"],
                2.25,
                self.api.symbol_info("NAS100").trade_tick_size,
                1 if p.type == 0 else -1,
            )
            risk = self.api.order_calc_profit(
                p.type, p.symbol, p.volume, p.price_open, intent["plan"]["sl"]
            )
            saved = intent["plan"]
            risk_basis = saved.get("risk_basis", "total_including_costs")
            reference_loss = self.api.order_calc_profit(
                p.type, p.symbol, p.volume, saved["price"], saved["sl"]
            )
            reserve = p.volume * saved.get("cost_reserve_per_lot", saved["reserve_per_lot"])
            valid_price_risk = (risk is not None and math.isfinite(risk) and risk < 0)
            valid_reference = (reference_loss is not None and math.isfinite(reference_loss)
                               and reference_loss < 0)
            self.store.data["position"] = dict(
                ticket=p.ticket,
                setup=intent["setup"],
                entry=p.price_open,
                initial_sl=intent["plan"]["sl"],
                active_sl=p.sl,
                volume=p.volume,
                type=p.type,
                tp=expected_tp,
                earned=False,
                managed_close=None,
                at=fill_at,
                pending_sl=None,
                risk_basis=risk_basis,
                price_stop_risk=-risk if valid_price_risk else None,
                cost_reserve=reserve,
                estimated_total_risk=-risk+reserve if valid_price_risk else None,
                fill_slippage_loss=max(0, reference_loss-risk)
                if valid_reference and valid_price_risk else None,
            )
            if (
                not valid_price_risk
                or risk_basis not in ("price_to_stop", "total_including_costs")
                or (risk_basis == "total_including_costs" and -risk+reserve > 100+1e-8)
                or (risk_basis == "price_to_stop" and
                    (not valid_reference or -reference_loss > 100+1e-8))
                or p.sl != intent["plan"]["sl"]
                or p.tp <= 0
                or p.volume != intent["plan"]["volume"]
                or p.type != intent["plan"]["type"]
            ):
                self.halt("filled_risk_or_protection_mismatch; inspect position")
                return
            if p.tp != expected_tp:
                result = self.amend(p.ticket, p.sl, expected_tp, now, fixing_target=True)
                if result != "amended":
                    self.halt("actual_fill_target_unverified; intent retained")
                    return
            self.store.data["intent"] = None
            self.store.save()
        position = self.store.data["position"]
        if position:
            refreshed = self.api.positions_get()
            if refreshed is None:
                self.halt("position_snapshot_unavailable")
                return
            own = [p for p in refreshed if p.magic == self.config["magic"] and p.symbol == "NAS100"]
            matched = [p for p in own if p.ticket == position["ticket"]]
            if matched:
                p = matched[0]
                sign = 1 if position["setup"].direction == "long" else -1
                if (
                    p.comment != "az03:" + position["setup"].setup_id
                    or p.tp != position["tp"]
                    or p.sl <= 0
                    or sign * (p.sl - position["initial_sl"]) < 0
                    or p.volume != position.get("volume", p.volume)
                    or p.type != position.get("type", 0 if sign == 1 else 1)
                    or p.price_open != position["entry"]
                    or p.sl != position.get("active_sl", p.sl)
                ):
                    self.halt("tracked_position_protection_changed")
                    return
            if not matched:
                history = self.api.history_deals_get(
                    position["at"] - timedelta(days=1), now + timedelta(days=1)
                )
                if history is None or not any(
                    getattr(d, "position_id", None) == position["ticket"]
                    and getattr(d, "entry", None) in (1, 2)
                    for d in history
                ):
                    self.halt("missing_position_without_verified_exit")
                else:
                    self.store.data["position"] = None
                    self.store.save()
        elif own:
            self.halt("untracked_bot_position; do not reset state")

    def _consume(self, setup, at):
        if not any(c["setup_id"] == setup.setup_id for c in self.store.data["consumed"]):
            ledger = StructureCampaignLedger()
            ledger.consumed = self.store.data["consumed"]
            ledger.consume(setup, entered_at=at)
            self.store.save()

    def amend(self, ticket, sl, tp, now, fixing_target=False):
        if not self.enabled():
            return "observe_only"
        if self.store.data.get("amendment"):
            self.halt("unresolved_amendment; no automatic resend")
            return "amendment_unverified"
        now = self.clock()
        invalid = readiness_guard(self.config, now)
        if invalid:
            self.halt(invalid[0])
            return invalid[0]
        _, positions, _ = self.snapshot()
        matched = [
            p
            for p in positions
            if p.ticket == ticket and p.magic == self.config["magic"] and p.symbol == "NAS100"
        ]
        if len(matched) != 1:
            raise ValueError("position ownership cannot be verified")
        p = matched[0]
        stored = self.store.data["position"]
        if not stored or stored["ticket"] != ticket or tp != stored["tp"]:
            raise ValueError("target must remain fixed 2.25R")
        sign = 1 if p.type == self.api.ORDER_TYPE_BUY else -1
        if sign * (sl - p.sl) < 0 or (not fixing_target and sl == p.sl):
            return "stop_not_improved"
        if news_guard(self.config.get("calendar", {}), now):
            self.halt("amendment_blocked_by_calendar")
            return "calendar_blocked"
        quote = self.fresh_tick("NAS100", now)
        info = self.api.symbol_info("NAS100")
        price = quote.bid if sign == 1 else quote.ask
        if sign * (price - sl) < max(info.trade_stops_level * info.point, info.trade_tick_size):
            return "broker_stop_distance"
        self.store.data["amendment"] = dict(ticket=ticket, sl=sl, tp=tp, at=now)
        self.store.save()
        current = self.clock()
        invalid = readiness_guard(self.config, current)
        if invalid:
            self.store.data["amendment"] = None
            self.halt(invalid[0])
            return invalid[0]
        if news_guard(self.config.get("calendar", {}), current):
            self.halt("amendment_send_boundary_calendar")
            return "calendar_blocked"
        self.fresh_tick("NAS100", current)
        current = self.clock()
        invalid = readiness_guard(self.config, current)
        if invalid:
            self.store.data["amendment"] = None
            self.halt(invalid[0])
            return invalid[0]
        if news_guard(self.config.get("calendar", {}), current):
            self.store.data["amendment"] = None
            self.halt("amendment_send_boundary_calendar")
            return "calendar_blocked"
        with python_write_guard(self.store.path.parent):
            result = self.api.order_send(
                dict(
                    action=self.api.TRADE_ACTION_SLTP,
                    position=ticket,
                    symbol="NAS100",
                    sl=sl,
                    tp=tp,
                    magic=self.config["magic"],
                )
            )
        if result is None or result.retcode != self.api.TRADE_RETCODE_DONE:
            self.halt("amendment_unverified; inspect server SL/TP")
            return "amendment_unverified"
        observed = self.api.positions_get()
        if observed is None or not any(
            p.ticket == ticket and p.sl == sl and p.tp == tp for p in observed
        ):
            self.halt("amendment_not_confirmed_on_server")
            return "amendment_unverified"
        self.store.data["amendment"] = None
        stored["active_sl"] = sl
        self.store.save()
        if not fixing_target:
            native = next(p for p in observed if p.ticket == ticket)
            record_be(
                self.store.path.parent,
                self.config,
                {
                    k: getattr(native, k, None)
                    for k in (
                        "ticket",
                        "identifier",
                        "symbol",
                        "magic",
                        "type",
                        "volume",
                        "price_open",
                        "sl",
                        "tp",
                    )
                },
                self.clock(),
                "AZ03",
            )
        return "amended"
