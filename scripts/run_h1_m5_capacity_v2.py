"""Declared four-cell relaxation: H1 pivots confirmed by one right bar."""

import gzip
import hashlib
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write

from indicators.domain import canonical_json, stable_id
from indicators.h1_m5_capacity import summarize
from indicators.h1_m5_structure_v2 import SignalRule, scan

OUT = Path("reports/nas100/h1-m5-daily-three-capacity-v2")


def main():
    OUT.mkdir(exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared output cannot be overwritten")
    m5, h1, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    import json

    dates = json.loads(
        Path("reports/nas100/h1-m5-daily-three-capacity/declaration.json").read_text(
            encoding="utf-8"
        )
    )["observed_dates"]
    rules = [
        SignalRule(h1_pivot_width=1, h1_hours=h, zone_bars=z) for h in (8, 24) for z in (12, 30)
    ]
    files = [
        Path(__file__),
        Path("src/indicators/h1_m5_structure_v2.py"),
        Path("src/indicators/h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("src/indicators/domain.py"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    write(
        OUT / "declaration.json",
        dict(
            declared_at=datetime.now(UTC),
            source_sha256=SOURCE_HASH,
            start=START,
            end=END,
            months=60,
            observed_dates=dates,
            configurations=[dict(id=stable_id("capacity-v2", r), rule=asdict(r)) for r in rules],
            count=len(rules),
            implementation_sha256=hashes,
            rationale="v1 maximum daily coverage71.8%; relax confirmed H1 pivot width2 to1; "
            "keep actual closed H1/M5, BOS, regions, gaps and risk unchanged",
        ),
    )
    rows = []
    for n, rule in enumerate(rules, 1):
        result = scan(m5, h1, spec, rule)
        ident = stable_id("capacity-v2", rule)
        with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8") as f:
            f.write(canonical_json(result))
        row = dict(id=ident, rule=asdict(rule), **summarize(result, m5, START, END, dates))
        rows.append(row)
        print(
            f"{n}/4 {ident}: {row['average_opportunities_per_day']:.2f}/day "
            f"{row['fraction_days_at_least_three']:.1%} >=3",
            flush=True,
        )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert (
        hashlib.sha256(Path("data/processed/nas100-five-year.sqlite").read_bytes()).hexdigest()
        == SOURCE_HASH
    )
    write(
        OUT / "goal_review.json",
        dict(
            rows=rows,
            source_unchanged=True,
            implementation_unchanged=True,
            funded_frequency_claim=False,
        ),
    )


if __name__ == "__main__":
    main()
