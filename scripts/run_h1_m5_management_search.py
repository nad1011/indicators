"""Declared management follow-up on weakest-loss stress risk architecture."""

import gzip
import hashlib
import itertools
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write

from indicators.daily_three_goals import evaluate
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_account import simulate
from indicators.research import Costs
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/h1-m5-daily-three-management")
SWAP = dict(long=3.575, short=3.438, triple_weekday=4)
COSTS = [
    Costs("the5ers_historical_spread", use_historical_spread=True),
    Costs("the5ers_stress", spread_points=2, slippage_points=1, use_historical_spread=True),
]


def restore(value):
    if isinstance(value, dict):
        return {k: restore(v) for k, v in value.items()}
    if isinstance(value, list):
        return [restore(v) for v in value]
    if isinstance(value, str) and len(value) >= 25 and value[4:5] == "-" and value[10:11] == "T":
        return datetime.fromisoformat(value)
    return value


def main():
    OUT.mkdir(exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared account study cannot be overwritten")
    base = Path("reports/nas100/h1-m5-daily-three-capacity")
    second = Path("reports/nas100/h1-m5-daily-three-capacity-v2")
    dates = json.loads((base / "declaration.json").read_text(encoding="utf-8"))["observed_dates"]
    sources = [(second, "e46be8e94644d9ecb4d803ab")]
    routes = [(2.5, "none", False), (3, "none", False)]
    routes += [
        (2.25, mode, trailing)
        for mode in ("breakout", "continuation_fvg")
        for trailing in (False, True)
    ]
    configs = [
        dict(
            source_id=ident,
            source_folder=str(folder),
            stop_mode="sweep",
            maximum_positions=n,
            target_r=tp,
            support_mode=mode,
            trailing=trailing,
        )
        for (folder, ident), n, (tp, mode, trailing) in itertools.product(sources, (2, 3), routes)
    ]
    files = [
        Path(__file__),
        Path("src/indicators/h1_m5_account.py"),
        Path("src/indicators/h1_m5_management.py"),
        Path("src/indicators/daily_three_goals.py"),
        Path("src/indicators/research_search.py"),
        Path("src/indicators/domain.py"),
        Path("src/indicators/research.py"),
        Path("scripts/run_h1_m5_capacity.py"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    source_files = {
        str(folder / f"{ident}.json.gz"): hashlib.sha256(
            (folder / f"{ident}.json.gz").read_bytes()
        ).hexdigest()
        for folder, ident in sources
    }
    write(
        OUT / "declaration.json",
        dict(
            declared_at=datetime.now(UTC),
            source_sha256=SOURCE_HASH,
            start=START,
            end=END,
            months=60,
            observed_dates=dates,
            costs=[asdict(c) for c in COSTS],
            swap_proxy=SWAP,
            margin_rate_proxy=0.04,
            research_initial_equity=10000,
            configurations=configs,
            count=len(configs),
            account_count=2 * len(configs),
            source_files_sha256=source_files,
            implementation_sha256=hashes,
            rationale="After54controls allstressnegative; v2 H1width1 age24 zone30 sweepSL positions2/3 "
            "has higheststressR/frequency; compareTP2.5/3 and TP2.25 supported4 extension "
            "bybreakout/continuationFVG, each with/without regionaltrailing; adaptive retrospective",
            limitations=[
                "Historical reused research, no unused holdout",
                "7-day entry financing reserve, no holding deadline; excess actual swap flagged",
                "Each new budget1%current equity; multiplepositions up to3% initial planned risk",
                "OHLC lower/upper equity bounds, mixed directions conservative",
                "Fixed initial90%floor; gaps may breach despite admission gate",
                "Full2.25/2.5/3grossTP; supported4R extension; OR defensive BE; no partialTP",
                "Numerical goals separate from confidence; near-miss tolerance not invented",
            ],
        ),
    )
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    cached = {}
    rows = []
    for n, config in enumerate(configs, 1):
        source_id = config["source_id"]
        if source_id not in cached:
            with gzip.open(
                Path(config["source_folder"]) / f"{source_id}.json.gz", "rt", encoding="utf-8"
            ) as f:
                saved = restore(json.load(f))
            cached[source_id] = [
                Setup(**s) for s in saved["setups"] if START <= s["inversion_time"] < END
            ]
        for cost in COSTS:
            ident = stable_id("h1-m5-account-v2", config, cost)
            result = simulate(
                cached[source_id],
                series,
                spec,
                cost,
                SWAP,
                target_r=config["target_r"],
                stop_mode=config["stop_mode"],
                maximum_positions=config["maximum_positions"],
                support_mode=config["support_mode"],
                trailing=config["trailing"],
                start=START,
                end=END,
            )
            assert list(result["daily_counts"]) == dates
            goal = evaluate(result, result["daily_counts"], 60, config["target_r"])
            with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8") as f:
                f.write(canonical_json(dict(config=config, cost=cost, result=result, goal=goal)))
            summary = {
                k: v
                for k, v in result.items()
                if k not in ("trades", "entry_decisions", "equity_book")
            }
            row = dict(
                id=ident,
                config=config,
                cost=cost.name,
                result=summary,
                goal=goal,
                rejection_counts={
                    reason: sum(d["reason"] == reason for d in result["entry_decisions"])
                    for reason in {d["reason"] for d in result["entry_decisions"] if d["reason"]}
                },
            )
            rows.append(row)
            write(
                OUT / "scoreboard.partial.json",
                dict(completed=len(rows), account_count=2 * len(configs), rows=rows),
            )
            print(
                f"{n}/{len(configs)} {cost.name} "
                f"{config['stop_mode']}/{config['maximum_positions']}: "
                f"{result['trade_count']} trades {result['total_r'] / 60:.3f}R/month "
                f"coverage {goal['frequency']['fraction_at_least_three']:.1%} "
                f"floorloss {result['max_loss_from_initial_pct']:.2f}%",
                flush=True,
            )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert all(
        hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in source_files.items()
    )
    assert (
        hashlib.sha256(Path("data/processed/nas100-five-year.sqlite").read_bytes()).hexdigest()
        == SOURCE_HASH
    )
    write(
        OUT / "scoreboard.json",
        dict(
            completed_at=datetime.now(UTC),
            rows=rows,
            implementation_unchanged=True,
            source_unchanged=True,
            numerical_passes=sum(r["goal"]["numerical_goals"]["passed"] for r in rows),
        ),
    )


if __name__ == "__main__":
    main()
