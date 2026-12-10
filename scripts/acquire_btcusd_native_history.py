"""Read-only BTCUSD native archive and M1 reconciliation. Never repair raw clocks."""

import gzip
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from indicators.domain import SymbolSpec
from indicators.market_data import normalize_bars, quality_report
from indicators.minute_history_validation import compare_minutes, prices
from indicators.storage import Store

OUT = Path("reports/btcusd/az03-validation-20261013")
RAW = Path("data/raw/btcusd-native-20261013")
DATABASE = Path("data/processed/btcusd-native-unverified-20261013.sqlite")
START = datetime(2024, 12, 1, tzinfo=UTC)
TERMINAL = "C:/Program Files/Five Percent Online MetaTrader 5/terminal64.exe"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")


def ensure_new(path):
    if Path(path).exists():
        raise FileExistsError(f"Cannot overwrite archived acquisition: {path}")


def closed_rows(rows, seconds, end):
    clocks = [r["time"] for r in rows]
    if clocks != sorted(set(clocks)) or any(t % seconds for t in clocks):
        raise ValueError("Duplicate, unordered or misaligned native clock")
    for r in rows:
        prices(r)
        if r.get("spread", 0) < 0 or r.get("tick_volume", 0) < 0:
            raise ValueError("Negative native spread/volume")
    return [r for r in rows if r["time"] + seconds <= end.timestamp()]


def contract_costs(info, account_currency="USD"):
    if account_currency != "USD" or info["currency_profit"] != "USD":
        raise ValueError("BTC deposit costs need verified USD economics")
    if info["swap_mode"] != 4 or info["swap_long"] > 0 or info["swap_short"] > 0:
        raise ValueError("Only verified deposit-currency swap charges supported")
    if info["trade_tick_value_loss"] != info["trade_tick_value_profit"]:
        raise ValueError("Asymmetric tick economics require explicit conversion")
    money = info["trade_tick_value_loss"] / info["trade_tick_size"]
    rollover = info["swap_rollover3days"]
    return dict(
        long_points_per_day=-info["swap_long"] / money,
        short_points_per_day=-info["swap_short"] / money,
        triple_weekday=(rollover - 1) % 7 if 0 <= rollover <= 6 else None,
        rollover_schedule_verified=False,
        raw_rollover3days=rollover,
        money_per_price_unit_lot=money,
        historical_spread="native broker spread integer * symbol point; no NAS100 floor",
        swap_policy="current deposit-USD snapshot; weekday multipliers/history unverified",
    )


def reconcile(indexed_minutes, bar, duration):
    minutes = [
        indexed_minutes[t]
        for t in range(bar["time"], bar["time"] + duration * 60, 60)
        if t in indexed_minutes
    ]
    return compare_minutes(minutes, bar, duration)


def acquire():
    import MetaTrader5 as mt5

    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    ensure_new(OUT / "acquisition-declaration.json")
    ensure_new(DATABASE)
    if not mt5.initialize(path=TERMINAL, timeout=10000):
        raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")
    try:
        if not mt5.symbol_select("BTCUSD", True):
            raise RuntimeError("BTCUSD unavailable")
        info = mt5.symbol_info("BTCUSD")
        account = mt5.account_info()
        machine_before = datetime.now(UTC)
        quote = mt5.symbol_info_tick("BTCUSD")
        machine_after = datetime.now(UTC)
        if (
            info is None
            or account is None
            or quote is None
            or quote.time <= 0
            or quote.bid <= 0
            or quote.ask < quote.bid
        ):
            raise RuntimeError("Missing MT5 contract/account/tick metadata")
        fields = [
            "name",
            "digits",
            "point",
            "trade_tick_size",
            "trade_tick_value",
            "trade_tick_value_loss",
            "trade_tick_value_profit",
            "trade_contract_size",
            "volume_min",
            "volume_max",
            "volume_step",
            "currency_profit",
            "swap_mode",
            "swap_long",
            "swap_short",
            "swap_rollover3days",
            "margin_initial",
            "margin_maintenance",
        ]
        metadata = {k: getattr(info, k) for k in fields}
        calibration = contract_costs(metadata, account.currency)
        spec = SymbolSpec(
            symbol="BTCUSD",
            tick_size=info.trade_tick_size,
            tick_value=info.trade_tick_value,
            point=info.point,
            digits=info.digits,
            volume_min=info.volume_min,
            volume_max=info.volume_max,
            volume_step=info.volume_step,
            profit_currency=info.currency_profit,
            account_currency=account.currency,
            server=account.server,
            economics_verified=True,
            tick_value_loss=info.trade_tick_value_loss,
            tick_value_profit=info.trade_tick_value_profit,
        )
        assert spec.money_per_point == calibration["money_per_price_unit_lot"]
        # Native closure is measured on the native clock, NOT certified UTC.
        end = datetime.fromtimestamp(quote.time // 300 * 300, UTC)
        write(
            OUT / "contract-snapshot.json",
            dict(
                symbol=metadata,
                spec=asdict(spec),
                calibration=calibration,
                account_currency=account.currency,
                server=account.server,
                version=mt5.version(),
                leverage=account.leverage,
                margin_buy_one_lot=mt5.order_calc_margin(
                    mt5.ORDER_TYPE_BUY, "BTCUSD", 1, quote.ask
                ),
                margin_sell_one_lot=mt5.order_calc_margin(
                    mt5.ORDER_TYPE_SELL, "BTCUSD", 1, quote.bid
                ),
                reference_bid=quote.bid,
                reference_ask=quote.ask,
                machine_before=machine_before.isoformat(),
                machine_after=machine_after.isoformat(),
                native_tick_epoch=quote.time,
                native_tick_literal=datetime.fromtimestamp(quote.time, UTC).isoformat(),
                native_minus_machine_seconds=quote.time - machine_after.timestamp(),
                clock_policy="raw epoch preserved; UTC/calendar interpretation NOT validated",
            ),
        )
        write(
            OUT / "acquisition-declaration.json",
            dict(
                symbol="BTCUSD",
                warmup_start_literal=START.isoformat(),
                native_closed_end_literal=end.isoformat(),
                intended_full_months="2025-01 through 2026-09; Oct2026 partial separately",
                strategy="exact AZ03; no new parameters, no financial run before clock/data checks",
                fixed_target_r=2.25,
                risk_fraction=0.01,
                monthly_capital=10000,
                admission_floor=9000,
                timeframes=["M1", "M5", "H1"],
                raw_clock_correction=False,
                implementation_sha256={
                    str(p): digest(p)
                    for p in [Path(__file__), Path("src/indicators/minute_history_validation.py")]
                },
                declared_at=machine_after.isoformat(),
                terminal_path=TERMINAL,
                limitations=[
                    "Same provider, separate resolutions; no independent venue certification",
                    "No interpolation, missing-minute removal or OHLC repair",
                    "Live native clock ahead of machine; calendar backtest gated on investigation",
                ],
            ),
        )
        for file in [Path(__file__), Path("src/indicators/minute_history_validation.py")]:
            snapshot = (
                OUT
                / "acquisition-implementation"
                / file.resolve().relative_to(Path.cwd().resolve())
            )
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            snapshot.write_bytes(file.read_bytes())
        manifest = []
        cursor = START
        while cursor < end:
            following = datetime(
                cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1, tzinfo=UTC
            )
            chunk_end = min(following, end)
            for label, tf in [
                ("M1", mt5.TIMEFRAME_M1),
                ("M5", mt5.TIMEFRAME_M5),
                ("H1", mt5.TIMEFRAME_H1),
            ]:
                rates = mt5.copy_rates_range("BTCUSD", tf, cursor, chunk_end)
                error = mt5.last_error()
                if rates is None or error[0] != 1:
                    raise RuntimeError(f"Native {label} call failed: {error}")
                rows = [
                    {k: r[k].item() for k in rates.dtype.names}
                    for r in rates
                    if cursor.timestamp() <= r["time"] < chunk_end.timestamp()
                ]
                closed_rows(rows, {"M1": 60, "M5": 300, "H1": 3600}[label], end)
                path = RAW / f"{cursor:%Y-%m}-{label}.json.gz"
                ensure_new(path)
                with gzip.open(path, "wt", encoding="utf-8") as stream:
                    json.dump(
                        dict(
                            symbol="BTCUSD",
                            timeframe=label,
                            start_literal=cursor.isoformat(),
                            end_literal=chunk_end.isoformat(),
                            observed_at=datetime.now(UTC).isoformat(),
                            error=error,
                            rows=rows,
                        ),
                        stream,
                        separators=(",", ":"),
                    )
                manifest.append(
                    dict(
                        file=path.as_posix(),
                        sha256=digest(path),
                        timeframe=label,
                        count=len(rows),
                        first=rows[0]["time"] if rows else None,
                        last=rows[-1]["time"] if rows else None,
                        error=error,
                    )
                )
                write(OUT / "raw-manifest.json", dict(records=manifest))
                print(f"{cursor:%Y-%m} {label}: {len(rows)} bars", flush=True)
            cursor = chunk_end
        write(
            OUT / "acquisition-completion.json",
            dict(
                status="DONE",
                chunks=len(manifest),
                raw_manifest_sha256=digest(OUT / "raw-manifest.json"),
            ),
        )
    finally:
        mt5.shutdown()


def validate():
    ensure_new(OUT / "validation-summary.json")
    ensure_new(DATABASE)
    declaration = json.loads((OUT / "acquisition-declaration.json").read_text())
    end = datetime.fromisoformat(declaration["native_closed_end_literal"])
    metadata = json.loads((OUT / "contract-snapshot.json").read_text())
    spec = SymbolSpec(**metadata["spec"])
    streams = {tf: [] for tf in ("M1", "M5", "H1")}
    excluded = []
    manifest = json.loads((OUT / "raw-manifest.json").read_text())["records"]
    for item in manifest:
        path = Path(item["file"])
        assert digest(path) == item["sha256"]
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            payload = json.load(stream)
        duration = {"M1": 60, "M5": 300, "H1": 3600}[item["timeframe"]]
        rows = closed_rows(payload["rows"], duration, end)
        streams[item["timeframe"]].extend(rows)
        excluded.extend(
            dict(timeframe=item["timeframe"], bar=r, reason="forming_on_native_clock")
            for r in payload["rows"]
            if r["time"] + duration > end.timestamp()
        )
    for tf, rows in streams.items():
        closed_rows(rows, {"M1": 60, "M5": 300, "H1": 3600}[tf], end)
        if not rows:
            raise ValueError(f"Missing native stream {tf}")
    minute_index = {r["time"]: r for r in streams["M1"]}
    statuses = Counter()
    quality = OUT / "bar-quality.jsonl.gz"
    reconciliation = OUT / "all-bar-reconciliation.jsonl.gz"
    with (
        gzip.open(quality, "wt", encoding="utf-8") as flags,
        gzip.open(reconciliation, "wt", encoding="utf-8") as evidence,
    ):
        for tf, duration in [("M5", 5), ("H1", 60)]:
            for bar in streams[tf]:
                check = reconcile(minute_index, bar, duration)
                record = dict(
                    timeframe=tf, time=bar["time"], status=check["status"], reconciliation=check
                )
                statuses[f"{tf}_{check['status']}"] += 1
                evidence.write(json.dumps(record) + "\n")
                if check["status"] != "matched":
                    flags.write(json.dumps(record) + "\n")
            print(f"{tf} minute reconciliation done: {dict(statuses)}", flush=True)
    bars = {tf: normalize_bars(pd.DataFrame(streams[tf]), "BTCUSD", tf, end) for tf in ("M5", "H1")}
    # Diagnostic cache faithfully retains raw native clock. Not a validated UTC research input.
    with Store(DATABASE) as store:
        store.save_metadata(spec)
        for rows in bars.values():
            store.upsert_candles(rows)
        store.connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    for tf, rows in bars.items():
        write(OUT / f"{tf}-coverage.json", quality_report(rows, START, end))
    m1gaps = [
        dict(
            start=a["time"] + 60, end=b["time"], missing_minutes=(b["time"] - a["time"] - 60) // 60
        )
        for a, b in zip(streams["M1"], streams["M1"][1:], strict=False)
        if b["time"] - a["time"] > 60
    ]
    write(OUT / "M1-gaps.json", m1gaps)
    write(
        OUT / "validation-summary.json",
        dict(
            status="NATIVE_RESOLUTION_CHECKED_CLOCK_UNVERIFIED",
            counts={tf: len(v) for tf, v in streams.items()},
            reconciliation=dict(statuses),
            mismatches=sum(v for k, v in statuses.items() if "mismatch" in k or "invalid" in k),
            excluded_forming=excluded,
            raw_clock_preserved=True,
            database=DATABASE.as_posix(),
            database_sha256=digest(DATABASE),
            raw_manifest_sha256=digest(OUT / "raw-manifest.json"),
            quality_file=quality.as_posix(),
            quality_sha256=digest(quality),
            native_closed_end_literal=end.isoformat(),
            warmup_start_literal=START.isoformat(),
            calendar_backtest_eligible=False,
            limitations=[
                "Live native epoch ahead of machine; historical UTC alignment unconfirmed",
                "M1 resolution reconciliation is not independent market price validation",
                "Missing-minute flags retained; no exclusions or inferred prices",
            ],
        ),
    )
    print("DONE native validation, clock investigation still required", flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["acquire", "validate"])
    args = parser.parse_args()
    {"acquire": acquire, "validate": validate}[args.stage]()
