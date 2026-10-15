"""Exploratory independent episodes: costs, session and causal entry geometry.

No funded-account or daily-fill claim can be derived by adding these episodes.
All entry annotations are frozen; outcome buckets are diagnostic, not fitted tiers.
"""

import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_regional_stop_study import SOURCES

from indicators.domain import Setup, canonical_json
from indicators.h1_m5_capacity import NY
from indicators.regional_episode import episode
from indicators.regional_stop import RegionalRule, transform
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.sessions import session_labels

OUT = Path("reports/nas100/regional-entry-diagnostic-v2")
SOURCE = SOURCES["fast24"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared diagnostic cannot be overwritten")
    files = [
        Path(__file__),
        Path("src/indicators/h1_m5_management.py"),
        Path("src/indicators/regional_stop.py"),
        Path("src/indicators/regional_episode.py"),
        Path("src/indicators/regional_account.py"),
        Path("src/indicators/research_search.py"),
        Path("src/indicators/sessions.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_daily_three_search.py"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    profiles = [
        (Costs("zero_geometry_control"), 0),
        (COSTS[0], 0),
        (COSTS[1], 0),
        (replace(COSTS[0], name="spread_floor_1.52"), 1.52),
        (replace(COSTS[1], name="spread_floor_1.52_stress"), 1.52),
    ]
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            source=SOURCE.as_posix(),
            source_sha256=source_hash,
            code_sha256=hashes,
            profiles=[dict(cost=cost, spread_floor=floor) for cost, floor in profiles],
            region=RegionalRule("swing", 6, 0.05),
            target_r=2.25,
            swap=SWAP,
            diagnostic_buckets=[
                "year",
                "exclusive_session",
                "direction",
                "H1 age <=4h/4–8h/>8h",
                "sweep present",
                "inversion body positive/negative",
                "close location >=.75",
                "distance from M5 regional edge in ATR",
            ],
            selection="earliest parent setup ID at same completed signal close",
            risk_normalization="net points / (gross entry-to-SL + exit slippage + commission)",
            limitations=[
                "Overlapping independent episodes; never sum as account R or claim accepted fills",
                "Spread floor1.52 is a declared sensitivity assumption, not verified past spread",
                "Year/session buckets exploratory; no fitted tier or unused holdout",
                "Full-source endpoint; no artificial deadline exits; end-open marks separate",
            ],
        ),
    )
    bars, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    original = CandleSeries(bars)
    with gzip.open(SOURCE, "rt", encoding="utf-8") as stream:
        saved = restore(json.load(stream))
    parents = sorted(
        [Setup(**s) for s in saved["setups"] if START <= s["inversion_time"] < END],
        key=lambda s: (s.inversion_time, s.setup_id),
    )
    used, selected = set(), []
    for parent in parents:
        if parent.inversion_time not in used:
            selected.append(transform(parent, bars, spec, RegionalRule("swing", 6, 0.05)))
            used.add(parent.inversion_time)
    rows = []
    for costs, floor in profiles:
        if floor:
            # Only the ask adjustment changes. Bid OHLC, schedules and missing
            # observations stay fixed; no future information selects the floor.
            series = CandleSeries([])
            series.bars = [
                replace(b, spread=max(b.spread, math.ceil(floor / spec.point))) for b in bars
            ]
            series.by_close = original.by_close
            series.unresolved = original.unresolved
            series.schedules = original.schedules
        else:
            series = original
        groups = defaultdict(list)
        skips, counts = Counter(), Counter()
        raw_path = OUT / f"{costs.name}-episodes.jsonl.gz"
        with gzip.open(raw_path, "wt", encoding="utf-8") as stream:
            for setup in selected:
                try:
                    result = episode(setup, series, spec, costs, SWAP, stop_mode="regional")
                except ValueError as exc:
                    skips[str(exc)] += 1
                    continue
                if result is None:
                    skips["no contiguous next open"] += 1
                    continue
                i = series.by_close[setup.inversion_time]
                candle = series.bars[i]
                sign, atr = result["sign"], setup.details["atr_inversion"]
                body = sign * (candle.close - candle.open) / atr
                height = candle.high - candle.low
                location = (
                    (candle.close - candle.low if sign == 1 else candle.high - candle.close)
                    / height
                    if height
                    else 0.5
                )
                age = (
                    setup.inversion_time - setup.details["h1_structure"]["structure_known_at"]
                ).total_seconds() / 3600
                labels = session_labels(result["entry_time"])
                session = (
                    "London+NY"
                    if "London" in labels and "New York" in labels
                    else (
                        "NY"
                        if "New York" in labels
                        else "London"
                        if "London" in labels
                        else "Asia"
                        if "Asia" in labels
                        else "Other"
                    )
                )
                tags = {
                    "year": str(result["entry_time"].astimezone(NY).year),
                    "session": session,
                    "direction": setup.direction,
                    "h1_age": "0–4h" if age <= 4 else "4–8h" if age <= 8 else "8–24h",
                    "sweep": "present" if setup.sweep_time is not None else "absent",
                    "body": "positive" if body > 0 else "nonpositive",
                    "close_location": "strong" if location >= 0.75 else "weak",
                    "stop_atr": "<=2" if result["gross_risk_points"] / atr <= 2 else ">2",
                }
                denominator = (
                    result["gross_risk_points"]
                    + costs.slippage_points
                    + result["commission_points"]
                )
                closed = result["exit_time"] is not None
                net_r = result["pnl_points"] / denominator if closed else None
                row = dict(
                    setup_id=setup.setup_id,
                    parent_setup_id=setup.details["parent_setup_id"],
                    entry_time=result["entry_time"],
                    exit_time=result["exit_time"],
                    entry=result["entry_price"],
                    sl=result["initial_stop"],
                    tp=result["initial_target"],
                    exit=result.get("exit_price"),
                    reason=result["exit_reason"],
                    net_r=net_r,
                    uncertain=result["uncertain"],
                    denominator=denominator,
                    financing=result["financing_points"],
                    tags=tags,
                    body_atr=body,
                    h1_age_hours=age,
                    close_location=location,
                    management=result["management_updates"],
                    path=result["path"],
                )
                stream.write(canonical_json(row) + "\n")
                counts["episodes"] += 1
                counts["open"] += not closed
                counts["uncertain"] += result["uncertain"]
                if closed:
                    groups[("all", "all")].append(net_r)
                    for kind, label in tags.items():
                        groups[(kind, label)].append(net_r)
                    groups[("year_session", tags["year"] + "/" + session)].append(net_r)
        for (kind, bucket), values in sorted(groups.items()):
            positive = sum(max(0, v) for v in values)
            negative = -sum(min(0, v) for v in values)
            rows.append(
                dict(
                    cost=costs.name,
                    kind=kind,
                    bucket=bucket,
                    closed_episodes=len(values),
                    mean_net_r=sum(values) / len(values),
                    positive_fraction=sum(v > 0 for v in values) / len(values),
                    profit_factor=positive / negative if negative else None,
                )
            )
        write(OUT / "progress.json", dict(profile=costs.name, counts=counts, skips=skips))
        write(
            OUT / f"{costs.name}-summary.json",
            dict(
                counts=counts,
                skips=skips,
                rows=[r for r in rows if r["cost"] == costs.name],
                raw_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
            ),
        )
        overall_mean = next(
            r["mean_net_r"] for r in rows if r["cost"] == costs.name and r["kind"] == "all"
        )
        print(
            f"{costs.name}: {counts['episodes']} episodes; {counts['open']} open; "
            f"mean {overall_mean:+.4f}R overall",
            flush=True,
        )
    write(OUT / "scoreboard.json", dict(rows=rows))
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    print("DONE independent entry diagnostic", flush=True)


if __name__ == "__main__":
    main()
