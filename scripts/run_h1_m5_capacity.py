"""Freeze a bounded causal signal study before counting opportunities."""

import argparse
import gzip
import hashlib
import itertools
import json
import sqlite3
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from indicators.domain import Candle, SymbolSpec, canonical_json, json_safe, stable_id
from indicators.h1_m5_capacity import NY, summarize
from indicators.h1_m5_structure import SignalRule, scan

SOURCE_HASH = "f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484"
START = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
END = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)


def write(path, value):
    path.write_text(
        json.dumps(json_safe(value), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def load(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("immutable source hash mismatch")
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as conn:
        spec = SymbolSpec(
            **json.loads(
                conn.execute("SELECT payload FROM metadata WHERE symbol=?", ("NAS100",)).fetchone()[
                    0
                ]
            )
        )
        data = {
            tf: [
                Candle(**json.loads(row[0]))
                for row in conn.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? AND open_time<? "
                    "ORDER BY open_time",
                    ("NAS100", tf, END.isoformat()),
                )
            ]
            for tf in ("M5", "H1")
        }
    return data["M5"], data["H1"], spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source", type=Path, default=Path("data/processed/nas100-five-year.sqlite")
    )
    parser.add_argument(
        "--out", type=Path, default=Path("reports/nas100/h1-m5-daily-three-capacity")
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "declaration.json").exists():
        raise ValueError("declared study output cannot be overwritten")
    m5, h1, spec = load(args.source)
    coverage = {}
    for b in m5:
        if START <= b.open_time < END and b.open_time.astimezone(NY).weekday() < 5:
            day = b.open_time.astimezone(NY).date().isoformat()
            coverage.setdefault(day, []).append(b.open_time)
    dates = sorted(coverage)
    rules = [
        SignalRule(h, z, 12, s, e)
        for h, z, s, e in itertools.product(
            (4, 8, 24), (6, 12, 30), (False, True), ("inversion", "retest")
        )
    ]
    files = [
        Path(__file__),
        Path("src/indicators/h1_m5_structure.py"),
        Path("src/indicators/h1_m5_capacity.py"),
        Path("src/indicators/domain.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        source=str(args.source),
        source_sha256=SOURCE_HASH,
        start=START,
        end=END,
        months=60,
        configurations=[dict(id=stable_id("capacity-v1", r), rule=asdict(r)) for r in rules],
        count=len(rules),
        symbol_spec=spec,
        implementation_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        observed_dates=dates,
        endpoint_dates=[dates[0], dates[-1]],
        coverage={
            d: dict(bar_count=len(v), first=v[0], last=v[-1]) for d, v in sorted(coverage.items())
        },
        limitations=[
            "Observed NY weekday dates only; holidays unverified",
            "Endpoints partial; interior missing-bar days retained",
            "Same-time zones count once; no funded frequency claim",
            "Gaps reset detector; no future holiday calendar used",
        ],
    )
    write(args.out / "declaration.json", declaration)
    rows = []
    for n, rule in enumerate(rules, 1):
        ident = stable_id("capacity-v1", rule)
        result = scan(m5, h1, spec, rule)
        with gzip.open(args.out / f"{ident}.json.gz", "wt", encoding="utf-8") as f:
            f.write(canonical_json(result))
        summary = summarize(result, m5, START, END, dates)
        interior = {
            d: v for d, v in summary["daily_counts"].items() if d not in (dates[0], dates[-1])
        }
        row = dict(
            id=ident,
            rule=asdict(rule),
            **summary,
            interior_fraction_days_at_least_three=sum(v >= 3 for v in interior.values())
            / len(interior),
            interior_deficient_days={d: v for d, v in interior.items() if v < 3},
        )
        rows.append(row)
        write(args.out / "progress.json", dict(completed=n, count=len(rules), latest=row))
        print(
            f"{n}/{len(rules)} {ident}: {summary['average_opportunities_per_day']:.2f}/day, "
            f"{summary['fraction_days_at_least_three']:.1%} days >=3",
            flush=True,
        )
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_HASH:
        raise ValueError("source changed during read-only study")
    write(
        args.out / "goal_review.json",
        dict(
            completed_at=datetime.now(UTC),
            rows=rows,
            source_unchanged=True,
            funded_frequency_claim=False,
            best_daily_coverage=max(r["fraction_days_at_least_three"] for r in rows),
        ),
    )


if __name__ == "__main__":
    main()
