"""Create a separate faithful recent cache; retain missing-minute quality evidence."""

import gzip
import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

from indicators.domain import SymbolSpec
from indicators.market_data import normalize_bars
from indicators.storage import Store

OUT = Path("reports/nas100/recent-minute-validation")
TARGET = Path("data/processed/nas100-recent-minute-checked.sqlite")
ORIGINAL = Path("data/processed/nas100-five-year.sqlite")


def main():
    if TARGET.exists():
        raise RuntimeError("Minute-checked cache must not be overwritten")
    summary = json.loads((OUT / "validation-summary.json").read_text())
    review = json.loads((OUT / "independent-minute-validation-review.json").read_text())
    assert review["review_execution_status"] == "PASS"
    assert summary["mismatches"] == 0 and not summary["native_failures"]
    assert summary["counts"]["H1_cache_absent"] == 1
    assert summary["counts"]["H1_outside_completed_observation_window"] == 1
    for tf in ("M5", "H1"):
        assert summary["counts"].get(tf + "_cache_revised", 0) == 0
        assert summary["counts"].get(tf + "_cache_missing_from_native", 0) == 0
    assert summary["counts"]["M5_cache_absent"] == 0
    assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == summary["database_sha256"]
    manifest = json.loads((OUT / "raw-manifest.json").read_text())["records"]
    end = datetime.fromisoformat(summary["end"])
    with sqlite3.connect(ORIGINAL.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as old:
        metadata = json.loads(
            old.execute("SELECT payload FROM metadata WHERE symbol=?", ("NAS100",)).fetchone()[0]
        )
    counts = {"M5": 0, "H1": 0}
    with Store(TARGET) as store:
        store.save_metadata(SymbolSpec(**metadata))
        for record in manifest:
            if record["timeframe"] == "M1":
                continue
            path = Path(record["file"])
            assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                raw = json.load(stream)
            bars = normalize_bars(pd.DataFrame(raw["rows"]), "NAS100", record["timeframe"], end)
            store.upsert_candles(bars)
            counts[record["timeframe"]] += len(bars)
        store.connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    assert counts == {"M5": 129092, "H1": 10887}
    uncertainty = OUT / "recent-bar-quality.jsonl.gz"
    issues = 0
    forming = []
    with (
        gzip.open(OUT / "all-bar-reconciliation.jsonl.gz", "rt", encoding="utf-8") as source,
        gzip.open(uncertainty, "wt", encoding="utf-8") as destination,
    ):
        for line in source:
            row = json.loads(line)
            status = row["reconciliation"]["status"]
            if status == "outside_completed_observation_window":
                forming.append(row)
                continue
            if status != "matched":
                destination.write(
                    json.dumps(
                        dict(
                            timeframe=row["timeframe"],
                            time=row["time"],
                            status=status,
                            reconciliation=row["reconciliation"],
                            future_research_policy=(
                                "retain bar and disclose incomplete minute evidence; "
                                "no interpolated intrabar fills"
                            ),
                        )
                    )
                    + "\n"
                )
                issues += 1
    assert len(forming) == 1 and forming[0]["timeframe"] == "H1" and not forming[0]["cache_present"]
    assert issues == 998
    original_hash = hashlib.sha256(ORIGINAL.read_bytes()).hexdigest()
    assert original_hash == summary["database_sha256"]
    result = dict(
        status="RECENT_MINUTE_CHECKED_WITH_QUALITY_FLAGS",
        database=TARGET.as_posix(),
        database_sha256=hashlib.sha256(TARGET.read_bytes()).hexdigest(),
        counts=counts,
        observation_end=summary["end"],
        warmup_start=summary["start"],
        research_start="2025-01-01T00:00:00+00:00",
        original_database_sha256=original_hash,
        quality_records=issues,
        excluded_forming_h1=forming,
        quality_file=uncertainty.as_posix(),
        quality_sha256=hashlib.sha256(uncertainty.read_bytes()).hexdigest(),
        raw_manifest_sha256=summary["raw_manifest_sha256"],
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limitations=[
            "Same-provider M1 consistency; not independent exchange certification",
            "40M5/958H1 incomplete minute intervals retained and tagged",
            "Contract economics are archived metadata; financing/fill assumptions remain proxies",
            "2025/2026 exploratory history reused; no untouched holdout",
            "No old2022 data repaired or used to rank this window",
        ],
    )
    (OUT / "recent-cache-manifest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k not in ("excluded_forming_h1", "limitations")}
        )
    )


if __name__ == "__main__":
    main()
