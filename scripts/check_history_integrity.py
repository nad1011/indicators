"""Read-only diagnostic; exit 2 on a repeated aggregate signature."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

from indicators.domain import Candle
from indicators.history_integrity import inspect_hour_starts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database", type=Path, default=Path("data/processed/nas100-five-year.sqlite")
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/nas100/data-integrity-research/history-check.json"),
    )
    args = parser.parse_args()
    results = {}
    with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        symbols = [r[0] for r in db.execute("SELECT DISTINCT symbol FROM candles")]
        for symbol in symbols:
            streams = {}
            for tf in ("M5", "H1"):
                streams[tf] = [
                    Candle(**json.loads(r[0]))
                    for r in db.execute(
                        "SELECT payload FROM candles WHERE symbol=? AND timeframe=? "
                        "ORDER BY open_time",
                        (symbol, tf),
                    )
                ]
            results[symbol] = inspect_hour_starts(streams["M5"], streams["H1"])
    suspect = any(r["repeated_months"] for r in results.values())
    payload = dict(
        status="suspected_aggregate_contamination" if suspect else "no_repeated_signature",
        database=args.database.as_posix(),
        database_sha256=hashlib.sha256(args.database.read_bytes()).hexdigest(),
        symbols=results,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in payload.items() if k != "symbols"}
            | dict(repeated_months={s: r["repeated_months"] for s, r in results.items()})
        )
    )
    return 2 if suspect else 0


if __name__ == "__main__":
    raise SystemExit(main())
