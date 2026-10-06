"""Closed-candle research signal monitor. Terminal access is read-only."""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from indicators.domain import StrategyConfig, canonical_json, json_safe
from indicators.market_data import MT5Reader, research_window
from indicators.notifications import Outbox, TelegramSender
from indicators.strategy_core import replay


def scan_once(reader, outbox, observed_at, nas_symbol="NAS100", sp_symbol="SP500", config=None):
    start, end, warmup = research_window(observed_at)
    streams = [
        reader.history(symbol, tf, warmup, end)
        for symbol, tf in (
            (nas_symbol, "M5"),
            (nas_symbol, "H1"),
            (sp_symbol, "M5"),
            (sp_symbol, "H1"),
        )
    ]
    setups = replay(*streams, config or StrategyConfig(), reader.metadata(nas_symbol))
    queued = sum(
        outbox.enqueue(json_safe(setup), observed_at)
        for setup in setups
        if setup.inversion_time >= start
    )
    return dict(
        queued=queued,
        latest_setup=json_safe(setups[-1]) if setups else None,
        observed_at=observed_at.isoformat(),
        mode="notification_only",
    )


def main(argv=None):
    load_dotenv()
    parser = argparse.ArgumentParser(description="Read-only NAS100 signal monitor; no MT5 trading")
    parser.add_argument("--mt5-path", default=os.getenv("MT5_PATH") or None)
    parser.add_argument("--nas-symbol", default=os.getenv("MT5_SYMBOL", "NAS100"))
    parser.add_argument("--sp-symbol", default=os.getenv("MT5_COMPARISON_SYMBOL", "SP500"))
    parser.add_argument("--outbox", type=Path, default=Path("data/processed/notifications.sqlite"))
    parser.add_argument("--poll-seconds", type=int, default=60)
    parser.add_argument("--once", action="store_true")
    parser.add_argument(
        "--send", action="store_true", help="Explicitly enable configured Telegram destination"
    )
    args = parser.parse_args(argv)
    if args.poll_seconds < 5:
        parser.error("poll interval must be at least five seconds")
    try:
        sender = (
            TelegramSender(os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID"))
            if (args.send)
            else None
        )
        with MT5Reader(path=args.mt5_path) as reader, Outbox(args.outbox) as outbox:
            while True:
                observed = datetime.now(UTC)
                status = scan_once(reader, outbox, observed, args.nas_symbol, args.sp_symbol)
                if sender:
                    status["delivery"] = outbox.deliver(sender, observed)
                else:
                    status["delivery"] = "disabled; no real Telegram sends"
                print(canonical_json(status), flush=True)
                if args.once:
                    break
                time.sleep(args.poll_seconds)
        return 0
    except (RuntimeError, ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
