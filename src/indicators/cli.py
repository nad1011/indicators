"""Read-only data acquisition and reproducible research command-line interfaces."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from indicators.domain import Candle, StrategyConfig, SymbolSpec, canonical_json, utc
from indicators.market_data import MT5Reader, normalize_bars, quality_report, research_window
from indicators.research import Costs, run_research
from indicators.research_reporting import write_report
from indicators.storage import Store

STREAMS = ("NAS100_M5", "NAS100_H1", "SP500_M5", "SP500_H1")


def fixture_streams():
    """Explicitly synthetic smoke fixture; never selected as a data fallback."""
    start = datetime(2024, 1, 1, tzinfo=UTC)
    warm = [
        Candle("NAS100", "M5", start + timedelta(minutes=5 * i), 102, 106, 98, 102, 1)
        for i in range(288)
    ]
    values = [
        (101, 103, 100, 102),
        (102, 104, 99, 103),
        (103, 105, 98, 104),
        (104, 106, 99, 105),
        (105, 105.5, 100, 104),
        (104, 104.5, 99, 102),
        (102, 103, 97, 99),
        (98, 98.5, 97, 98),
        (98, 108, 98, 107),
        (107, 140, 106, 130),
    ]
    nas = warm + [
        Candle("NAS100", "M5", start + timedelta(days=1, minutes=5 * i), *v, 1)
        for i, v in enumerate(values)
    ]
    sp = [Candle("SP500", "M5", b.open_time, 50, 52, 48, 50, 1) for b in nas]
    hstart = start - timedelta(hours=100)
    nh = [
        Candle("NAS100", "H1", hstart + timedelta(hours=i), 100, 108, 99, 107, 1)
        for i in range(124)
    ]
    sh = [Candle("SP500", "H1", b.open_time, 50, 52, 48, 51, 1) for b in nh]
    return dict(zip(STREAMS, (nas, nh, sp, sh), strict=True))


def _parser(download=False):
    parser = argparse.ArgumentParser(
        description="Read-only MT5 history" if download else "Reproducible NAS100 strategy research"
    )
    parser.add_argument("--cache", type=Path, default=Path("data/processed/nas100.sqlite"))
    parser.add_argument("--nas-symbol", default=os.getenv("MT5_SYMBOL", "NAS100"))
    parser.add_argument("--sp-symbol", default=os.getenv("MT5_COMPARISON_SYMBOL", "SP500"))
    parser.add_argument("--mt5-path", default=os.getenv("MT5_PATH") or None)
    parser.add_argument("--observed-at", help="UTC observation time; defaults to now")
    if not download:
        parser.add_argument("--source", choices=["cache", "csv", "mt5", "fixture"], default="cache")
        for stream in STREAMS:
            parser.add_argument("--" + stream.lower().replace("_", "-"), type=Path)
        parser.add_argument("--metadata", type=Path, help="JSON contract spec with provenance")
        parser.add_argument("--cost-config", type=Path, help="JSON scenarios and cost provenance")
        parser.add_argument("--start", help="Explicit UTC research start")
        parser.add_argument("--end", help="Explicit UTC research end")
        parser.add_argument("--threshold", type=int, default=70)
        parser.add_argument(
            "--stress-spread", type=float, help="Price points; no implicit broker claim"
        )
        parser.add_argument("--stress-slippage", type=float, help="Price points per fill")
        parser.add_argument(
            "--stress-commission", type=float, help="Account currency per lot round trip"
        )
        parser.add_argument("--historical-spread", action="store_true")
        parser.add_argument("--output", type=Path, default=Path("reports/nas100/latest"))
    return parser


def download_history(args):
    observed = utc(args.observed_at) if args.observed_at else datetime.now(UTC)
    start, end, warmup = research_window(observed)
    streams = {}
    with MT5Reader(path=args.mt5_path) as reader, Store(args.cache) as store:
        specs = {symbol: reader.metadata(symbol) for symbol in (args.nas_symbol, args.sp_symbol)}
        for spec in specs.values():
            store.save_metadata(spec)
        for key in STREAMS:
            symbol = args.nas_symbol if key.startswith("NAS100") else args.sp_symbol
            tf = key.split("_")[1]
            # Always refresh history; cache reads never stand in for latest acquisition.
            bars = reader.history(symbol, tf, warmup, end)
            store.upsert_candles(bars)
            streams[key] = bars
    acquisition = dict(
        source="mt5",
        downloaded_at=observed.isoformat(),
        start=start.isoformat(),
        end=end.isoformat(),
        warmup_start=warmup.isoformat(),
        symbols=[args.nas_symbol, args.sp_symbol],
        coverage={k: quality_report(v, start, end) for k, v in streams.items()},
        warmup_h1={
            k: sum(b.close_time <= start for b in streams[k]) for k in ("NAS100_H1", "SP500_H1")
        },
    )
    args.cache.with_suffix(".acquisition.json").write_text(
        canonical_json(acquisition), encoding="utf-8"
    )
    return streams, specs[args.nas_symbol], acquisition


def download_main(argv=None):
    load_dotenv()
    args = _parser(True).parse_args(argv)
    try:
        _, _, acquisition = download_history(args)
        print(canonical_json(acquisition))
        return 0 if all(q["coverage_complete"] for q in acquisition["coverage"].values()) else 3
    except (RuntimeError, ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2


def research_main(argv=None):
    load_dotenv()
    args = _parser().parse_args(argv)
    try:
        provenance = {}
        spec = SymbolSpec(symbol=args.nas_symbol)
        if args.source == "fixture":
            streams = fixture_streams()
            spec = SymbolSpec()
        elif args.source == "mt5":
            streams, spec, provenance = download_history(args)
        elif args.source == "csv":
            observed = utc(args.observed_at) if args.observed_at else datetime.now(UTC)
            streams = {}
            for key in STREAMS:
                path = getattr(args, key.lower())
                streams[key] = (
                    normalize_bars(
                        pd.read_csv(path),
                        args.nas_symbol if key.startswith("NAS100") else args.sp_symbol,
                        key.split("_")[1],
                        observed,
                    )
                    if path
                    else []
                )
            provenance["csv_files"] = {k: str(getattr(args, k.lower())) for k in STREAMS}
        else:
            with Store(args.cache) as store:
                streams = {
                    key: store.load_candles(
                        args.nas_symbol if key.startswith("NAS100") else args.sp_symbol,
                        key.split("_")[1],
                    )
                    for key in STREAMS
                }
                stored = store.metadata(args.nas_symbol)
                if stored:
                    spec = SymbolSpec(**stored)
            acquisition = args.cache.with_suffix(".acquisition.json")
            provenance = (
                json.loads(acquisition.read_text(encoding="utf-8"))
                if acquisition.exists()
                else {"status": "cache provenance missing; historical snapshot only"}
            )
        if args.metadata:
            spec = SymbolSpec(**json.loads(args.metadata.read_text(encoding="utf-8")))
            provenance["metadata_file"] = str(args.metadata)
        if not streams["NAS100_M5"]:
            raise ValueError(
                "no NAS100 M5 data: run download_mt5.py with a logged-in terminal "
                "or supply --source csv --nas100-m5 <export.csv>"
            )
        start = (
            utc(args.start)
            if args.start
            else streams["NAS100_M5"][0].open_time
            if (args.source == "fixture")
            else None
        )
        if not args.start and args.source in ("cache", "mt5") and provenance.get("start"):
            start = utc(provenance["start"])
        end = (
            utc(args.end)
            if args.end
            else utc(provenance["end"])
            if (args.source in ("cache", "mt5") and provenance.get("end"))
            else None
        )
        costs = [Costs()]
        if args.cost_config:
            profile = json.loads(args.cost_config.read_text(encoding="utf-8"))
            costs = [Costs(**item) for item in profile["costs"]]
            provenance["cost_profile"] = profile
        stress = [args.stress_spread, args.stress_slippage, args.stress_commission]
        if any(v is not None for v in stress):
            if not all(v is not None for v in stress):
                raise ValueError(
                    "provide all three stress cost arguments explicitly (zero is valid)"
                )
            costs.append(Costs("stress", *stress, use_historical_spread=args.historical_spread))
        config = StrategyConfig(threshold=args.threshold)
        result = run_research(
            *(streams[key] for key in STREAMS),
            config=config,
            spec=spec,
            costs=costs,
            start=start,
            end=end,
        )
        manifest = write_report(result, args.output, streams, args.source, provenance)
        with Store(args.cache) as store:
            for variant, values in result.setups.items():
                for setup in values:
                    store.save_setup(setup, run_id=manifest["run_id"], variant=variant)
            store.save_run(manifest)
        print(
            canonical_json(
                dict(
                    report=str(args.output / "report.html"),
                    status=manifest["performance_status"],
                    coverage=manifest["analysis_coverage"],
                )
            )
        )
        return 0
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(str(error), file=sys.stderr)
        return 2
