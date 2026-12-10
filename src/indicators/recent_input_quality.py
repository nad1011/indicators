"""Recent-only input bindings and explicit conservative quality exposure."""

import gzip
import hashlib
import json
import sqlite3
from bisect import bisect_left, bisect_right
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

from indicators.domain import Candle, Setup, SymbolSpec, stable_id

DATABASE = Path("data/processed/nas100-recent-minute-checked.sqlite")
DATABASE_HASH = "5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9"
SOURCE = Path("reports/nas100/recent-h1-context/recent-continuity-signals.json.gz")
SOURCE_HASH = "ff302083c76663a682f267587933f075f86ada6ef790982c1fb92001dbc47493"
QUALITY = Path("reports/nas100/recent-minute-validation/recent-bar-quality.jsonl.gz")
QUALITY_HASH = "0979de29d54b2d3374f9b21db4219311ee207c28fe9cadd21741bc7b57da7452"


def physical_priority(setup, family):
    return stable_id(
        "recent-physical-priority-v1",
        family,
        setup.direction,
        setup.fvg_time,
        setup.sweep_time,
        setup.inversion_time,
    )


def _clocks(value):
    if isinstance(value, datetime):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _clocks(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _clocks(v)


class QualityIndex:
    def __init__(self, rows, warmup_start):
        self.warmup_start = warmup_start
        self.times = {
            tf: sorted(r["time"] for r in rows if r["timeframe"] == tf) for tf in ("M5", "H1")
        }

    def _ids(self, tf, start, end, completed=False):
        duration = 300 if tf == "M5" else 3600
        times = self.times[tf]
        left = bisect_left(times, int(start.timestamp()))
        right = (
            bisect_right(times, int(end.timestamp()) - duration)
            if completed
            else bisect_left(times, int(end.timestamp()))
        )
        return [f"{tf}:{stamp}" for stamp in times[left:right]]

    def exposure(self, setup, entry, holding_end):
        # Eight hours precede the earliest recorded setup evidence, covering
        # M5 pivot ages/ATR/FVG formation. H1 recursive lineage is separate:
        # all completed earlier flagged H1 bars may have influenced its state.
        earliest = min(_clocks(asdict(setup)), default=entry)
        start = max(self.warmup_start, earliest - timedelta(hours=8))
        setup_m5 = self._ids("M5", start, entry, completed=True)
        setup_h1 = self._ids("H1", start, entry, completed=True)
        lineage = self._ids("H1", self.warmup_start, entry, completed=True)
        holding = self._ids("M5", entry, holding_end)
        return dict(
            setup_reference_start=start,
            setup_reference_end=entry,
            holding_start=entry,
            holding_end=holding_end,
            setup_m5_flags=len(setup_m5),
            setup_h1_flags=len(setup_h1),
            h1_lineage_flags=len(lineage),
            holding_m5_flags=len(holding),
            setup_flag_ids=setup_m5 + setup_h1,
            holding_flag_ids=holding,
            reference_policy="conservative earliest evidence minus8h; prior H1 lineage",
            lineage_policy="possible influence, not proven direct dependency",
        )


def load_recent():
    for path, expected in (
        (DATABASE, DATABASE_HASH),
        (SOURCE, SOURCE_HASH),
        (QUALITY, QUALITY_HASH),
    ):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"recent binding mismatch: {path}")
    with sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        spec = SymbolSpec(
            **json.loads(
                db.execute("SELECT payload FROM metadata WHERE symbol=?", ("NAS100",)).fetchone()[0]
            )
        )
        data = {
            tf: [
                Candle(**json.loads(p))
                for (p,) in db.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
                    ("NAS100", tf),
                )
            ]
            for tf in ("M5", "H1")
        }
    from run_h1_m5_daily_three_search import restore

    with gzip.open(SOURCE, "rt", encoding="utf-8") as f:
        source = restore(json.load(f))
    source["setups"] = [Setup(**s) for s in source["setups"]]
    with gzip.open(QUALITY, "rt", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    if len(rows) != 998 or len(data["M5"]) != 129092 or len(data["H1"]) != 10887:
        raise ValueError("recent input counts changed")
    return (
        data["M5"],
        data["H1"],
        spec,
        source,
        QualityIndex(rows, datetime(2024, 12, 1, tzinfo=UTC)),
    )
