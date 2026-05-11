from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv

from indicators.fvg import build_fvg_trade_setups
from indicators.strategies import is_friday_flat_time, is_ny_session


@dataclass(frozen=True)
class BotConfig:
    symbol: str
    interval: str
    lookback_bars: int
    poll_seconds: int
    risk_per_trade: float
    max_trades_per_day: int
    deviation: int
    magic: int
    dry_run: bool
    once: bool
    session_start: str
    session_end: str
    close_on_friday: bool
    friday_flat_time: str
    state_file: Path
    risk_reward: float
    atr_window: int
    stop_buffer_atr: float
    max_wait_bars: int
    structure_lookback_bars: int
    swing_window: int
    min_structure_rr: float
    use_bias: bool


def parse_args() -> argparse.Namespace:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Run the direct MT5 IFVG demo bot.")
    parser.add_argument("--symbol", default=os.getenv("MT5_SYMBOL", "NAS100"))
    parser.add_argument(
        "--interval",
        default="5m",
        choices=["1m", "2m", "3m", "5m", "15m", "30m", "1h"],
    )
    parser.add_argument("--lookback-bars", type=int, default=300)
    parser.add_argument("--poll-seconds", type=int, default=10)
    parser.add_argument(
        "--risk-per-trade",
        type=float,
        default=float(os.getenv("MT5_RISK_PER_TRADE", "0.01")),
    )
    parser.add_argument("--max-trades-per-day", type=int, default=2)
    parser.add_argument("--deviation", type=int, default=int(os.getenv("MT5_DEVIATION", "20")))
    parser.add_argument("--magic", type=int, default=int(os.getenv("MT5_MAGIC", "260511")))
    parser.add_argument(
        "--dry-run",
        action=argparse.BooleanOptionalAction,
        default=_env_bool("MT5_DRY_RUN", True),
    )
    parser.add_argument("--once", action="store_true", help="Run one scan cycle and exit.")
    parser.add_argument("--session-start", default="09:30")
    parser.add_argument("--session-end", default="16:00")
    parser.add_argument("--close-on-friday", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--friday-flat-time", default="15:55")
    parser.add_argument("--state-file", type=Path, default=Path(".tmp/mt5_ifvg_bot_state.json"))
    parser.add_argument("--risk-reward", type=float, default=2.0)
    parser.add_argument("--atr-window", type=int, default=14)
    parser.add_argument("--stop-buffer-atr", type=float, default=0.1)
    parser.add_argument("--max-wait-bars", type=int, default=30)
    parser.add_argument("--structure-lookback-bars", type=int, default=72)
    parser.add_argument("--swing-window", type=int, default=2)
    parser.add_argument("--min-structure-rr", type=float, default=1.2)
    parser.add_argument("--use-bias", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def config_from_args(args: argparse.Namespace) -> BotConfig:
    return BotConfig(
        symbol=args.symbol,
        interval=args.interval,
        lookback_bars=args.lookback_bars,
        poll_seconds=args.poll_seconds,
        risk_per_trade=args.risk_per_trade,
        max_trades_per_day=args.max_trades_per_day,
        deviation=args.deviation,
        magic=args.magic,
        dry_run=args.dry_run,
        once=args.once,
        session_start=args.session_start,
        session_end=args.session_end,
        close_on_friday=args.close_on_friday,
        friday_flat_time=args.friday_flat_time,
        state_file=args.state_file,
        risk_reward=args.risk_reward,
        atr_window=args.atr_window,
        stop_buffer_atr=args.stop_buffer_atr,
        max_wait_bars=args.max_wait_bars,
        structure_lookback_bars=args.structure_lookback_bars,
        swing_window=args.swing_window,
        min_structure_rr=args.min_structure_rr,
        use_bias=args.use_bias,
    )


def main() -> None:
    config = config_from_args(parse_args())
    mt5 = import_mt5()
    initialize_mt5(mt5)
    ensure_symbol(mt5, config.symbol)
    state = load_state(config.state_file)

    print(
        f"MT5 IFVG bot started symbol={config.symbol} interval={config.interval} "
        f"dry_run={config.dry_run}"
    )
    while True:
        try:
            state = run_cycle(mt5, config, state)
            save_state(config.state_file, state)
        except Exception as exc:  # noqa: BLE001
            print(f"[ERROR] {type(exc).__name__}: {exc}")

        if config.once:
            break
        time.sleep(config.poll_seconds)

    mt5.shutdown()


def import_mt5():
    try:
        import MetaTrader5 as mt5  # type: ignore[import-not-found]
    except ImportError as exc:
        raise SystemExit(
            "MetaTrader5 package is not installed. Run: "
            '.\\.venv\\Scripts\\python.exe -m pip install -e ".[bot]"'
        ) from exc
    return mt5


def initialize_mt5(mt5) -> None:
    path = os.getenv("MT5_PATH") or None
    initialized = mt5.initialize(path=path) if path else mt5.initialize()
    if not initialized:
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")

    login = os.getenv("MT5_LOGIN")
    password = os.getenv("MT5_PASSWORD")
    server = os.getenv("MT5_SERVER")
    if login and password and server:
        if not mt5.login(int(login), password=password, server=server):
            raise RuntimeError(f"MT5 login failed: {mt5.last_error()}")

    account = mt5.account_info()
    if account is None:
        raise RuntimeError(f"MT5 account_info failed: {mt5.last_error()}")
    print(f"Connected account={account.login} server={account.server} balance={account.balance}")


def ensure_symbol(mt5, symbol: str) -> None:
    info = mt5.symbol_info(symbol)
    if info is None:
        raise RuntimeError(f"Symbol not found in MT5 Market Watch: {symbol}")
    if not info.visible and not mt5.symbol_select(symbol, True):
        raise RuntimeError(f"Could not select symbol {symbol}: {mt5.last_error()}")


def run_cycle(mt5, config: BotConfig, state: dict[str, Any]) -> dict[str, Any]:
    rates = fetch_closed_rates(mt5, config.symbol, config.interval, config.lookback_bars)
    if rates.empty:
        print("No closed rates returned yet.")
        return state

    last_bar_time = rates.index[-1]
    state = reset_daily_state_if_needed(state, last_bar_time)

    if config.close_on_friday and is_friday_flat_time(
        last_bar_time,
        flat_time=config.friday_flat_time,
    ):
        close_open_positions(mt5, config, reason="friday_flat")
        state["last_flat_time"] = last_bar_time.isoformat()
        return state

    setups = build_fvg_trade_setups(
        rates,
        risk_reward=config.risk_reward,
        atr_window=config.atr_window,
        stop_buffer_atr=config.stop_buffer_atr,
        max_wait_bars=config.max_wait_bars,
        structure_lookback_bars=config.structure_lookback_bars,
        swing_window=config.swing_window,
        min_structure_rr=config.min_structure_rr,
        use_bias=config.use_bias,
    )
    if setups.empty:
        print(f"{last_bar_time}: no setup")
        return state

    setup = setups.iloc[-1]
    signal_time = pd.Timestamp(setup["signal_at"])
    if signal_time != last_bar_time:
        print(f"{last_bar_time}: latest setup is old ({signal_time})")
        return state

    signal_key = signal_time.isoformat()
    if state.get("last_signal_time") == signal_key:
        print(f"{last_bar_time}: signal already handled")
        return state

    if int(state.get("signals_today", 0)) >= config.max_trades_per_day:
        print(f"{last_bar_time}: daily trade cap reached")
        return state

    if not is_ny_session(last_bar_time, start=config.session_start, end=config.session_end):
        print(f"{last_bar_time}: outside configured NY session")
        state["last_signal_time"] = signal_key
        return state

    if has_open_bot_position(mt5, config):
        print(f"{last_bar_time}: existing bot position is still open")
        return state

    send_setup_order(mt5, config, setup)
    state["last_signal_time"] = signal_key
    state["signals_today"] = int(state.get("signals_today", 0)) + 1
    return state


def fetch_closed_rates(mt5, symbol: str, interval: str, count: int) -> pd.DataFrame:
    timeframe = timeframe_to_mt5(mt5, interval)
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count + 1)
    if rates is None or len(rates) == 0:
        raise RuntimeError(f"copy_rates_from_pos failed: {mt5.last_error()}")

    data = pd.DataFrame(rates)
    data["time"] = pd.to_datetime(data["time"], unit="s", utc=True)
    data = data.sort_values("time").set_index("time")
    data = data.rename(
        columns={
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "tick_volume": "Volume",
        }
    )
    data = data[["Open", "High", "Low", "Close", "Volume"]]
    return data.iloc[:-1]


def timeframe_to_mt5(mt5, interval: str) -> int:
    mapping = {
        "1m": mt5.TIMEFRAME_M1,
        "2m": mt5.TIMEFRAME_M2,
        "3m": mt5.TIMEFRAME_M3,
        "5m": mt5.TIMEFRAME_M5,
        "15m": mt5.TIMEFRAME_M15,
        "30m": mt5.TIMEFRAME_M30,
        "1h": mt5.TIMEFRAME_H1,
    }
    return mapping[interval]


def send_setup_order(mt5, config: BotConfig, setup: pd.Series) -> None:
    side = str(setup["side"])
    tick = mt5.symbol_info_tick(config.symbol)
    if tick is None:
        raise RuntimeError(f"symbol_info_tick failed: {mt5.last_error()}")

    order_type = mt5.ORDER_TYPE_BUY if side == "long" else mt5.ORDER_TYPE_SELL
    price = float(tick.ask if side == "long" else tick.bid)
    stop_loss = float(setup["stop_loss"])
    take_profit = float(setup["take_profit"])
    validate_order_prices(side=side, price=price, stop_loss=stop_loss, take_profit=take_profit)

    volume = calculate_mt5_volume(
        mt5,
        symbol=config.symbol,
        order_type=order_type,
        entry=price,
        stop_loss=stop_loss,
        risk_fraction=config.risk_per_trade,
    )
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": config.symbol,
        "volume": volume,
        "type": order_type,
        "price": price,
        "sl": stop_loss,
        "tp": take_profit,
        "deviation": config.deviation,
        "magic": config.magic,
        "comment": "ifvg_bot",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    print(
        f"signal {side} price={price} sl={stop_loss} tp={take_profit} "
        f"volume={volume} dry_run={config.dry_run}"
    )
    if config.dry_run:
        return

    result = mt5.order_send(request)
    if result is None:
        raise RuntimeError(f"order_send returned None: {mt5.last_error()}")
    if result.retcode not in {mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_DONE_PARTIAL}:
        raise RuntimeError(f"order_send failed retcode={result.retcode} comment={result.comment}")
    print(f"order sent ticket={result.order} deal={result.deal}")


def validate_order_prices(*, side: str, price: float, stop_loss: float, take_profit: float) -> None:
    if side == "long" and not (stop_loss < price < take_profit):
        raise RuntimeError(
            f"Invalid long prices for current tick: sl={stop_loss} price={price} tp={take_profit}"
        )
    if side == "short" and not (take_profit < price < stop_loss):
        raise RuntimeError(
            f"Invalid short prices for current tick: tp={take_profit} price={price} sl={stop_loss}"
        )


def calculate_mt5_volume(
    mt5,
    *,
    symbol: str,
    order_type: int,
    entry: float,
    stop_loss: float,
    risk_fraction: float,
) -> float:
    account = mt5.account_info()
    info = mt5.symbol_info(symbol)
    if account is None or info is None:
        raise RuntimeError(f"Missing account or symbol info: {mt5.last_error()}")

    loss_per_lot = abs(mt5.order_calc_profit(order_type, symbol, 1.0, entry, stop_loss))
    if loss_per_lot <= 0:
        raise RuntimeError("Could not calculate positive stop-loss risk per lot.")

    risk_budget = float(account.equity) * risk_fraction
    raw_volume = risk_budget / loss_per_lot
    volume = normalize_volume(raw_volume, info.volume_min, info.volume_max, info.volume_step)
    if volume < info.volume_min:
        raise RuntimeError(
            f"Calculated volume {volume} is below broker minimum {info.volume_min}."
        )
    return volume


def normalize_volume(raw_volume: float, minimum: float, maximum: float, step: float) -> float:
    volume = min(maximum, max(minimum, raw_volume))
    steps = math.floor((volume - minimum) / step)
    normalized = minimum + steps * step
    decimals = max(0, int(round(-math.log10(step)))) if step < 1 else 0
    return round(normalized, decimals)


def has_open_bot_position(mt5, config: BotConfig) -> bool:
    positions = mt5.positions_get(symbol=config.symbol)
    if positions is None:
        return False
    return any(int(position.magic) == config.magic for position in positions)


def close_open_positions(mt5, config: BotConfig, *, reason: str) -> None:
    positions = mt5.positions_get(symbol=config.symbol)
    if not positions:
        return

    for position in positions:
        if int(position.magic) != config.magic:
            continue
        tick = mt5.symbol_info_tick(config.symbol)
        if tick is None:
            raise RuntimeError(f"symbol_info_tick failed while closing: {mt5.last_error()}")
        is_buy = position.type == mt5.POSITION_TYPE_BUY
        order_type = mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY
        price = float(tick.bid if is_buy else tick.ask)
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": config.symbol,
            "volume": position.volume,
            "type": order_type,
            "position": position.ticket,
            "price": price,
            "deviation": config.deviation,
            "magic": config.magic,
            "comment": f"ifvg_bot_{reason}",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        print(f"closing ticket={position.ticket} reason={reason} dry_run={config.dry_run}")
        if config.dry_run:
            continue
        result = mt5.order_send(request)
        if result is None:
            raise RuntimeError(f"close order_send returned None: {mt5.last_error()}")
        if result.retcode not in {mt5.TRADE_RETCODE_DONE, mt5.TRADE_RETCODE_DONE_PARTIAL}:
            raise RuntimeError(f"close failed retcode={result.retcode} comment={result.comment}")


def reset_daily_state_if_needed(state: dict[str, Any], timestamp: pd.Timestamp) -> dict[str, Any]:
    ny_time = timestamp.tz_convert(ZoneInfo("America/New_York"))
    today = ny_time.date().isoformat()
    if state.get("signals_today_date") != today:
        state["signals_today_date"] = today
        state["signals_today"] = 0
    return state


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
