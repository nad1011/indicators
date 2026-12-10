"""Declared independent-episode diagnostics; never aggregate funded results."""

import gzip
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore

from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_capacity import NY
from indicators.h1_m5_entry_quality import EntryQuality, decision
from indicators.h1_m5_management import episode
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/h1-m5-entry-quality")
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
    rules = [
        EntryQuality(mode)
        for mode in ("none", "cost0.1", "cost0.2", "body0.25", "body0.5", "sweep_close")
    ]
    files = [
        Path(__file__),
        Path("src/indicators/h1_m5_entry_quality.py"),
        Path("src/indicators/h1_m5_management.py"),
        Path("src/indicators/research_search.py"),
        Path("src/indicators/domain.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_daily_three_search.py"),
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
            count=36,
            target_r=2.25,
            support_mode="none",
            trailing=False,
            swap_proxy=SWAP,
            implementation_sha256=hashes,
            selection="one valid policy-eligible Setup per clock; stable ID priority; fees known at entry",
            limitations=[
                "Independent overlapping shadow episodes; no funded account/frequency/return claim",
                "Reused history; exploratory description, no unused holdout",
                "Known entry spread estimates future short exit spread; actual financing separately charged",
                "Open end positions and data uncertainty preserved; no deadline exits",
            ],
        ),
    )
    with gzip.open(SOURCE, "rt", encoding="utf-8") as f:
        saved = restore(json.load(f))
    signals = sorted(
        (
            Setup(**s)
            for s in saved["setups"]
            if START <= s["inversion_time"] < END
            and s["inversion_time"].astimezone(NY).date().isoformat() in dates
        ),
        key=lambda s: (s.inversion_time, s.setup_id),
    )
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    rows = []
    for stop in ("ifvg", "sweep", "origin"):
        for cost in COSTS:
            cache = {}
            for rule in rules:
                ident = stable_id("quality-shadow-v1", stop, cost, rule)
                decisions, selected, used = [], [], set()
                daily = dict.fromkeys(dates, 0)
                for setup in signals:
                    d = decision(setup, series, spec, cost, stop, rule)
                    if d["allowed"] and setup.inversion_time in used:
                        d = d | dict(allowed=False, reason="same_time_opportunity")
                    decisions.append(d)
                    if not d["allowed"]:
                        continue
                    used.add(setup.inversion_time)
                    if setup.setup_id not in cache:
                        cache[setup.setup_id] = episode(
                            setup, series, spec, cost, SWAP, stop_mode=stop
                        )
                    ep = cache[setup.setup_id]
                    if ep is None:
                        raise AssertionError("eligible executable quote has no episode")
                    daily[setup.inversion_time.astimezone(NY).date().isoformat()] += 1
                    selected.append(
                        dict(
                            setup_id=setup.setup_id,
                            entry_time=ep["entry_time"],
                            exit_time=ep["exit_time"],
                            exit_reason=ep["exit_reason"],
                            entry_price=ep["entry_price"],
                            exit_price=ep.get("exit_price"),
                            gross_risk_points=ep["gross_risk_points"],
                            budget_points=ep["budget_points"],
                            pnl_points=ep.get("pnl_points"),
                            net_r=ep["pnl_points"] / ep["budget_points"]
                            if ep["exit_time"]
                            else None,
                            gross_exit_r=ep.get("gross_exit_r"),
                            financing_points=ep["financing_points"],
                            financing_reserve_points=ep["financing_reserve_points"],
                            uncertain=ep["uncertain"],
                            features=d["features"],
                        )
                    )
                closed = [t for t in selected if t["exit_time"]]
                total = sum(t["net_r"] for t in closed)
                positive = sum(t["net_r"] for t in closed if t["net_r"] > 0)
                negative = -sum(t["net_r"] for t in closed if t["net_r"] < 0)
                row = dict(
                    id=ident,
                    stop_mode=stop,
                    cost=cost.name,
                    policy=rule.mode,
                    shadow_entries=len(selected),
                    closed_episodes=len(closed),
                    unresolved_open_episodes=len(selected) - len(closed),
                    total_shadow_r=total,
                    mean_net_r=total / len(closed) if closed else None,
                    shadow_profit_factor=positive / negative if negative else None,
                    positive_r_fraction=sum(t["net_r"] > 0 for t in closed) / len(closed)
                    if closed
                    else None,
                    uncertain_episodes=sum(t["uncertain"] for t in selected),
                    reserve_breach_episodes=sum(
                        t["financing_points"] > t["financing_reserve_points"] + 1e-8
                        for t in selected
                    ),
                    daily_opportunity_counts=daily,
                    average_executable_opportunities=len(selected) / len(dates),
                    fraction_days_at_least_three=sum(v >= 3 for v in daily.values()) / len(dates),
                    deficient_days={k: v for k, v in daily.items() if v < 3},
                    rejection_counts=dict(
                        Counter(d["reason"] for d in decisions if not d["allowed"])
                    ),
                    funded_result_claim=False,
                )
                with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8") as f:
                    f.write(
                        canonical_json(
                            dict(summary=row, decisions=decisions, shadow_trades=selected)
                        )
                    )
                rows.append(row)
                write(OUT / "progress.json", dict(completed=len(rows), count=36, rows=rows))
                print(
                    f"{len(rows)}/36 {stop}/{cost.name}/{rule.mode}: "
                    f"mean {row['mean_net_r']:.4f}R, {row['average_executable_opportunities']:.2f}/day "
                    f"{row['fraction_days_at_least_three']:.1%} days>=3",
                    flush=True,
                )
            with gzip.open(
                OUT / f"episodes-{stop}-{cost.name}.json.gz", "wt", encoding="utf-8"
            ) as f:
                f.write(canonical_json(cache))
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
