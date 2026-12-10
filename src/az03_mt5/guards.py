"""Account-wide headroom and explicit-clock news guards."""

import math
from datetime import UTC, datetime, timedelta


def stamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("explicit timezone required")
    return parsed.astimezone(UTC)


def news_guard(calendar, now):
    if calendar.get("verified") is not True:
        return ["calendar_unverified"]
    try:
        fetched = stamp(calendar["fetched_at"])
        if not timedelta(0) <= now - fetched <= timedelta(hours=12):
            return ["calendar_stale"]
        if not stamp(calendar["start"]) <= now < stamp(calendar["end"]):
            return ["calendar_coverage"]
        for event in calendar["events"]:
            time = stamp(event["time"])
            if event["currency"] == "USD" and event["impact"] == "High":
                if abs(now - time) <= timedelta(minutes=2):
                    return ["high_impact_usd_news"]
    except (KeyError, TypeError, ValueError):
        return ["calendar_invalid"]
    return []


def entry_guard(config, account, positions, orders, now, stop_exposure, margin, *, trade_risk=100):
    from .readiness import readiness_guard

    reasons = []
    reasons.extend(readiness_guard(config, now))
    if (
        not account
        or account.login != config.get("login")
        or account.server != config.get("server")
        or account.currency != "USD"
    ):
        return ["account_binding"]
    if not account.trade_allowed or not account.trade_expert:
        reasons.append("account_trade_disabled")
    for key in ("rules_confirmed", "costs_confirmed", "clock_confirmed"):
        # clock confirmation is explicitly enforced by runtime as well.
        if key != "clock_confirmed" and config.get(key) is not True:
            reasons.append(key.replace("confirmed", "unverified"))
    if any(not getattr(p, "sl", 0) for p in positions):
        reasons.append("unprotected_account_position")
    if any(getattr(p, "magic", None) == config.get("magic") for p in positions):
        reasons.append("bot_position_limit")
    if orders:
        reasons.append("pending_account_orders")
    try:
        values = [
            account.equity,
            account.balance,
            account.margin_free,
            stop_exposure,
            margin,
            trade_risk,
            config["total_floor"],
            config["daily_baseline"],
            config["daily_loss_limit"],
            config["buffer_usd"],
        ]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
            raise ValueError("nonfinite account inputs")
        if stop_exposure < 0 or margin < 0 or config["buffer_usd"] < 0 or trade_risk < 100:
            raise ValueError("negative account inputs")
        available = (
            min(account.balance, account.equity) - stop_exposure - trade_risk - config["buffer_usd"]
        )
        if available <= config["total_floor"]:
            reasons.append("total_headroom")
        if available <= config["daily_baseline"] - config["daily_loss_limit"]:
            reasons.append("daily_headroom")
        if not stamp(config["daily_start"]) <= now < stamp(config["daily_end"]):
            reasons.append("daily_baseline_expired")
        if margin > account.margin_free - config["buffer_usd"]:
            reasons.append("margin_headroom")
    except (KeyError, TypeError, ValueError):
        reasons.append("account_limits_unverified")
    return reasons
