"""Declare 24 pullback-trigger shadow paths before computing outcomes."""

import gzip
import hashlib
import itertools
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore

from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_limit_diagnostic import select, summarize
from indicators.h1_m5_limit_entry import ContextTimeline, LimitRule, episode
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/h1-m5-pullback-entry")
SOURCE = Path("reports/nas100/h1-m5-daily-three-capacity-v2/e46be8e94644d9ecb4d803ab.json.gz")


def main():
    OUT.mkdir(exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared diagnostic cannot be overwritten")
    dates = json.loads(
        Path("reports/nas100/h1-m5-daily-three-capacity/declaration.json").read_text(
            encoding="utf-8"
        )
    )["observed_dates"]
    rules = [LimitRule(a, n) for a, n in itertools.product(("near", "midpoint"), (6, 12))]
    files = [Path(__file__)] + [
        Path(p)
        for p in (
            "src/indicators/h1_m5_limit_entry.py",
            "src/indicators/h1_m5_limit_diagnostic.py",
            "src/indicators/h1_m5_management.py",
            "src/indicators/research_search.py",
            "src/indicators/domain.py",
            "src/indicators/research.py",
            "src/indicators/h1_m5_capacity.py",
            "scripts/run_h1_m5_capacity.py",
            "scripts/run_h1_m5_daily_three_search.py",
        )
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    write(
        OUT / "declaration.json",
        dict(
            declared_at=datetime.now(UTC),
            source_sqlite_sha256=SOURCE_HASH,
            annotation_source=str(SOURCE),
            annotation_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            start=START,
            end=END,
            months=60,
            observed_dates=dates,
            policies=[asdict(r) for r in rules],
            stops=["ifvg", "sweep", "origin"],
            costs=[asdict(c) for c in COSTS],
            count=24,
            target_r=2.25,
            support_mode="none",
            trailing=False,
            swap_proxy=SWAP,
            implementation_sha256=hashes,
            entry_order_type="market_on_touch",
            selection=(
                "One pending order per signal clock, stable ID before outcomes. "
                "Touched fill interval union: open fills first, then earlier placement/ID; "
                "unknown intrabar trigger order is a proxy, not broker scheduling."
            ),
            limitations=[
                "Independent overlapping shadow episodes; no funded account/return/frequency claim",
                "Reused history; exploratory, no untouched holdout",
                "Intrabar fill time is an interval; cannot feed to open-only funded book",
                "TP touched before/after entry unknown unless close proves crossing; "
                "retain ambiguous episodes without certain first-bar TP",
                "Financing uses interval start conservatively; "
                "no time exits; open positions retained",
            ],
        ),
    )
    with gzip.open(SOURCE, "rt", encoding="utf-8") as f:
        saved = restore(json.load(f))
    timeline = ContextTimeline(saved["context_events"])
    signals, used = [], set()
    source_duplicates = []
    for s in sorted(saved["setups"], key=lambda s: (s["inversion_time"], s["setup_id"])):
        if not START <= s["inversion_time"] < END:
            continue
        if s["inversion_time"].astimezone(NY).date().isoformat() not in dates:
            continue
        if s["inversion_time"] in used:
            source_duplicates.append(s["setup_id"])
            continue
        used.add(s["inversion_time"])
        signals.append(Setup(**s))
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    rows = []
    for stop, cost, rule in itertools.product(("ifvg", "sweep", "origin"), COSTS, rules):
        ident = stable_id("pullback-shadow-v1", stop, cost, rule)
        episodes = [
            episode(s, series, timeline, spec, cost, SWAP, rule, stop_mode=stop) for s in signals
        ]
        # A delayed fill after a partial final date is retained but excluded from window counts.
        in_window = [
            e
            for e in episodes
            if e["status"] == "filled"
            and START <= e["entry_time"] < END
            and e["entry_time"].astimezone(NY).date().isoformat() in dates
        ]
        selected, suppressed = select(in_window)
        row = dict(
            id=ident,
            stop_mode=stop,
            cost=cost.name,
            anchor=rule.anchor,
            expiry_bars=rule.expiry_bars,
            **summarize(selected, dates),
            pending_orders=len(signals),
            source_duplicates=len(source_duplicates),
            touched_orders=len(in_window),
            suppressed_fill_intervals=len(suppressed),
            outside_window_fills=sum(e["status"] == "filled" for e in episodes) - len(in_window),
            status_counts=dict(Counter(e["status"] for e in episodes)),
        )
        with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8") as f:
            f.write(
                canonical_json(
                    dict(
                        summary=row,
                        source_duplicate_ids=source_duplicates,
                        suppressed_fill_ids=sorted(suppressed),
                        selected_ids=[e["setup_id"] for e in selected],
                        episodes=episodes,
                    )
                )
            )
        rows.append(row)
        write(OUT / "progress.json", dict(completed=len(rows), count=24, rows=rows))
        print(
            f"{len(rows)}/24 {stop}/{cost.name}/{rule.anchor}/{rule.expiry_bars}: "
            f"mean {row['mean_net_r']:.5f}R, "
            f"{row['average_executable_opportunities']:.2f}/day, "
            f"{row['fraction_days_at_least_three']:.1%} days>=3, "
            f"{row['entry_target_ambiguous_episodes']} ambiguous",
            flush=True,
        )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert (
        hashlib.sha256(Path("data/processed/nas100-five-year.sqlite").read_bytes()).hexdigest()
        == SOURCE_HASH
    )
    write(
        OUT / "scoreboard.json",
        dict(
            rows=rows,
            completed_at=datetime.now(UTC),
            source_unchanged=True,
            implementation_unchanged=True,
            funded_result_claim=False,
        ),
    )


if __name__ == "__main__":
    main()
