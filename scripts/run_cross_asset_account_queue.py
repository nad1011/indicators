"""Disjoint pending-book workers. Completed financial paths await independent audit."""

import argparse
import gzip
import hashlib
import json
import time
from pathlib import Path

from cross_asset_accounts import run_profile
from cross_asset_profile_stream import validate_adaptations
from cross_asset_strategy_catalog import ROOT, digest
from run_cross_asset_all_strategies import START, book_partition, load_case, load_minutes
from run_h1_m5_daily_three_search import restore

from indicators.domain import Setup
from indicators.research_search import CandleSeries


def pending_books(root, registry, index, count):
    return {
        book
        for book, row in registry.items()
        if row["origins"]
        and book_partition(book, index, count)
        and not (Path(root) / "books" / book / "account/summary.json").exists()
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", required=True, choices=("xauusd", "btcusd"))
    parser.add_argument("--mode", required=True)
    parser.add_argument("--partition-index", type=int, default=0)
    parser.add_argument("--partition-count", type=int, default=2)
    parser.add_argument("--follow", action="store_true")
    args = parser.parse_args()
    root = ROOT / args.asset / args.mode
    streams, spec, quality, end, binding = load_case(args.asset, args.mode)
    series, minutes = CandleSeries(streams["M5"]), None
    integrity = root / "history-integrity.json"
    assert json.loads(integrity.read_text())["database_sha256"] == binding["database_sha256"]
    while True:
        registry_path = root / "book-registry.json"
        registry_bytes = registry_path.read_bytes()
        registry_hash = hashlib.sha256(registry_bytes).hexdigest()
        registry = json.loads(registry_bytes)
        pending = pending_books(root, registry, args.partition_index, args.partition_count)
        if not pending:
            marker = root / "preparation-complete.json"
            if not args.follow or (
                marker.exists()
                and json.loads(marker.read_text())["registry_sha256"] == registry_hash
                and digest(registry_path) == registry_hash
            ):
                print(
                    f"QUEUE COMPLETE {args.asset}/{args.mode} partition {args.partition_index}",
                    flush=True,
                )
                return
            time.sleep(10)
            continue
        # Reload after each finite batch so newly published books can enter this partition.
        for book in sorted(pending)[:25]:
            row = registry[book]
            source = Path(row["source"])
            assert digest(source) == row["prepared_source_sha256"]
            validate_adaptations(row["primary_provenance"])
            with gzip.open(source, "rt", encoding="utf-8") as stream:
                setups = [Setup(**item) for item in restore(json.load(stream))]
            if row["minute_mode"] and minutes is None:
                minutes = load_minutes(args.asset, args.mode, spec)
            run_profile(
                args.asset,
                book,
                setups,
                series,
                spec,
                quality,
                START,
                end,
                root / "books" / book / "account",
                config=row["config"],
                minute_mode=row["minute_mode"],
                minutes=minutes if row["minute_mode"] else None,
                input_binding=binding
                | dict(
                    source_provenance=row["primary_provenance"],
                    integrity_sha256=digest(integrity),
                    prepared_source_sha256=digest(source),
                ),
            )


if __name__ == "__main__":
    main()
