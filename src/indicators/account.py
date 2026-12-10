"""Read-only MT5 deal reconciliation, including manual and partial-close trades."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime

from indicators.domain import stable_id


def reconcile_deals(deals, currency, setup_links=None):
    setup_links = setup_links or {}
    grouped = defaultdict(list)
    cash, seen, duplicates = [], set(), 0
    for deal in sorted(
        deals, key=lambda d: (d.get("time_msc", d.get("time", 0) * 1000), d["ticket"])
    ):
        if deal["ticket"] in seen:
            duplicates += 1
            continue
        seen.add(deal["ticket"])
        if deal.get("type") not in (0, 1) or not deal.get("position_id"):
            cash.append(deal)
        else:
            grouped[deal["position_id"]].append(deal)
    trades = []
    for position_id, rows in grouped.items():
        episode = None
        number = 0

        def fresh(direction, position_id=position_id, rows=rows):
            nonlocal number
            number += 1
            return dict(
                trade_id=stable_id("account", position_id, number),
                position_id=position_id,
                symbol=rows[0]["symbol"],
                direction=direction,
                currency=currency,
                entry_time=None,
                exit_time=None,
                entry_price=None,
                exit_price=None,
                entry_volume=0.0,
                closed_volume=0.0,
                remaining_volume=0.0,
                profit=0.0,
                commission=0.0,
                swap=0.0,
                fee=0.0,
                net_pnl=0.0,
                deal_ids=[],
                magics=set(),
                status="open",
                setup_id=setup_links.get(str(position_id)),
                link_basis="explicit_position_id"
                if str(position_id) in setup_links
                else "unlinked",
                warnings=[],
                entry_value=0.0,
                exit_value=0.0,
            )

        def stamp(row):
            return datetime.fromtimestamp(
                row.get("time_msc", row.get("time", 0) * 1000) / 1000, UTC
            ).isoformat()

        def apply_costs(ep, row, fraction, closing):
            ep["deal_ids"].append(row["ticket"])
            ep["magics"].add(row.get("magic", 0))
            ep["commission"] += row.get("commission", 0) * fraction
            ep["fee"] += row.get("fee", 0) * fraction
            if closing:
                ep["profit"] += row.get("profit", 0)
                ep["swap"] += row.get("swap", 0)

        def finish(ep):
            ep["entry_price"] = (
                ep["entry_value"] / ep["entry_volume"] if ep["entry_volume"] else None
            )
            ep["exit_price"] = (
                ep["exit_value"] / ep["closed_volume"] if ep["closed_volume"] else None
            )
            ep["net_pnl"] = ep["profit"] + ep["commission"] + ep["swap"] + ep["fee"]
            ep["magics"] = sorted(ep["magics"])
            ep["deal_ids"] = sorted(set(ep["deal_ids"]))
            ep.pop("entry_value")
            ep.pop("exit_value")
            trades.append(ep)

        for row in rows:
            direction = "long" if row["type"] == 0 else "short"
            volume = float(row.get("volume", 0))
            if volume <= 0:
                cash.append(row)
                continue
            entry = row.get("entry", 0)
            if entry == 0:
                if episode is None:
                    episode = fresh(direction)
                if episode["direction"] != direction:
                    episode["warnings"].append("opposite_entry_without_reversal")
                episode["entry_time"] = episode["entry_time"] or stamp(row)
                episode["entry_volume"] += volume
                episode["entry_value"] += volume * row["price"]
                episode["remaining_volume"] += volume
                apply_costs(episode, row, 1, False)
            elif entry in (1, 2, 3):
                if episode is None:
                    episode = fresh("short" if direction == "long" else "long")
                    episode["warnings"].append("entry_missing_from_requested_history")
                    episode["status"] = "incomplete_history"
                available = episode["remaining_volume"]
                if episode["direction"] == direction:
                    episode["status"] = "incomplete_history"
                    episode["warnings"].append("exit_direction_matches_entry")
                if entry != 2 and volume > available + 1e-9:
                    episode["status"] = "incomplete_history"
                    episode["warnings"].append("exit_volume_exceeds_known_entry_volume")
                close_volume = min(volume, available) if entry == 2 and available > 0 else volume
                fraction = close_volume / volume if entry == 2 else 1
                episode["closed_volume"] += close_volume
                episode["exit_value"] += close_volume * row["price"]
                episode["remaining_volume"] = max(0, available - close_volume)
                episode["exit_time"] = stamp(row)
                apply_costs(episode, row, fraction, True)
                if episode["status"] != "incomplete_history":
                    episode["status"] = (
                        "closed" if episode["remaining_volume"] <= 1e-9 else "partially_closed"
                    )
                if episode["remaining_volume"] <= 1e-9:
                    finish(episode)
                    episode = None
                if entry == 2 and volume > close_volume:
                    if episode is not None:
                        raise ValueError("reversal has unresolved prior position")
                    episode = fresh(direction)
                    residual = volume - close_volume
                    episode["entry_time"] = stamp(row)
                    episode["entry_volume"] = episode["remaining_volume"] = residual
                    episode["entry_value"] = residual * row["price"]
                    apply_costs(episode, row, 1 - fraction, False)
                    episode["warnings"].append("reversal_cost_allocated_by_volume")
            else:
                episode = episode or fresh(direction)
                episode["warnings"].append("unknown_deal_entry")
        if episode:
            finish(episode)
    trades.sort(key=lambda t: (t["exit_time"] or t["entry_time"] or "", t["trade_id"]))
    closed = [t for t in trades if t["status"] == "closed"]
    wins = sum(t["net_pnl"] > 0 for t in closed)
    return dict(
        trades=trades,
        cash_operations=cash,
        duplicate_deals=duplicates,
        currency=currency,
        statistics=dict(
            closed_trades=len(closed),
            win_rate=wins / len(closed) if closed else None,
            net_pnl=sum(t["net_pnl"] for t in closed),
            incomplete_trades=sum(t["status"] == "incomplete_history" for t in trades),
        ),
    )
