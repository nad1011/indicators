"""Stress frozen retrospective context candidates without reselecting forecasts."""

import hashlib
import json
import pickle
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from indicators.domain import SymbolSpec, json_safe, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store


def main():
    out = Path("reports/nas100/context-tiers")
    space = json.loads((out / "search_space.json").read_text())
    start = datetime.fromisoformat(space["evaluation_start"])
    end = datetime.fromisoformat(space["end"])
    shortlist = json.loads((out / "shortlist.json").read_text())
    candidates = [
        next(r for r in shortlist if r["candidate_id"] == identity)
        for identity in ["5ba3e4dfada6ee5a87db6772", "81578416d3ce444d8be0a903"]
    ]
    candidates.append(
        next(
            r
            for r in shortlist
            if "schema" not in r["config"]
            and r["config"]["policy"] == "tp5_bar7"
            and r["config"]["filter"]["threshold"] == 65
        )
    )
    forecasts = json.loads((out / "forecasts.json").read_text())
    cache = Path("data/processed/nas100-five-year.sqlite")
    assert hashlib.sha256(cache.read_bytes()).hexdigest() == space["source_hash"]
    source = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", name).read_bytes()
            for name in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    assert source["key"] == space["source_hash"] + signal_hash
    signals = source["families"]["sweep_mss_ifvg"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    trials, block, seed = 2000, 10, 71026

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    declaration = dict(
        declared_at=datetime.now(UTC),
        source_hash=space["source_hash"],
        search_implementation_hash=space["implementation_hash"],
        validation_implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        candidate_ids=[r["candidate_id"] for r in candidates],
        configs=[r["config"] for r in candidates],
        start=start,
        end=end,
        costs=[asdict(c) for c in costs],
        execution_delay_bars=[0, 1],
        risk_fraction=0.01,
        bootstrap_trials=trials,
        block_length=block,
        seed=seed,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Candidates selected after viewing this same history",
            "Original forecasts fixed under extra cost/delay; no outcome-based reselection",
            "Opportunity-block paths preserve within-block NY day gaps and entry clocks",
            "Different selection universes are not paired trial-by-trial",
            "Forecasts/prices/exits retained; adaptive models not refitted on synthetic paths",
            "Synthetic weekdays/arrivals are hypothetical; not forecast probabilities",
        ],
    )
    write("validation_space.json", declaration)
    results, trade_rows, boot_results = {}, [], {}
    ny = ZoneInfo("America/New_York")
    for row in candidates:
        identity, config = row["candidate_id"], row["config"]
        candidate = Candidate(**config["filter"])
        rule = ExitRule(**config["exit_rule"])
        predicted = {}
        if "schema" in config:
            predicted = {
                f["setup_id"]: f
                for f in forecasts
                if all(
                    f[k] == config[k] for k in ["schema", "policy", "training_months", "penalty"]
                )
            }

        def qualifies(setup, config=config, candidate=candidate, predicted=predicted):
            if not start <= setup.inversion_time < end or not matches(setup, candidate):
                return False
            if "schema" not in config:
                return True
            f = predicted.get(setup.setup_id)
            if f is None:
                return False
            choice = config["selection_rule"]
            return (
                f["calibrated_tier"] in ["A", "S"]
                if choice == "A_plus"
                else f["predicted_r"] >= {"r0": 0, "r01": 0.1, "r02": 0.2}[choice]
            )

        selected = [s for s in signals if qualifies(s)]
        baseline = None
        scenarios = {}
        for cost in costs:
            for delay in [0, 1]:
                eps = [
                    ep
                    for s in selected
                    if (
                        ep := build_episode(
                            replace(
                                retarget(s, config["target_r"], spec),
                                inversion_time=s.inversion_time + timedelta(minutes=5 * delay),
                            ),
                            series,
                            spec,
                            cost,
                            rule,
                            space["swap"],
                        )
                    )
                ]
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                result["stability"] = measure(ts, start, end)
                result["acceptance"] = acceptance(result, 160, require_positive_r=True)
                scenarios[f"{cost.name}_delay{delay}"] = result
                trade_rows.extend(
                    t
                    | dict(
                        candidate_id=identity,
                        execution_delay_bars=delay,
                        scenario=f"{cost.name}_delay{delay}",
                        trade_id=stable_id(identity, cost.name, delay, t["setup_id"]),
                    )
                    for t in ts
                )
                if delay == 0 and cost.name in ["historical_spread", "stress"]:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if delay == 0 and cost.name == "stress":
                    baseline = [ep for ep in eps if ep["deadline"] < end]
                print(
                    "CONTEXT_STRESS",
                    identity,
                    cost.name,
                    delay,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        results[identity] = dict(config=config, scenarios=scenarios)
        assert baseline
        n = len(baseline)
        rng = np.random.default_rng(seed)
        begins = rng.integers(0, n, size=(trials, (n + block - 1) // block))
        indices = ((begins[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
        source_times = [ep["entry_time"].astimezone(ny) for ep in baseline]
        gaps = [(source_times[k].date() - source_times[k - 1].date()).days for k in range(1, n)]
        first_gap = int(np.median([g for g in gaps if g > 0]))
        gaps = [first_gap, *gaps]
        stats = dict(dd=[], returns=[], trades=[])
        for sample in indices:
            path, previous = [], None
            for k in sample:
                k = int(k)
                ep, clock = baseline[k], source_times[k]
                day = (
                    source_times[0].date()
                    if previous is None
                    else previous.date() + timedelta(days=gaps[k])
                )
                entry = datetime.combine(day, clock.time().replace(tzinfo=None), ny)
                if previous is not None and entry < previous:
                    entry += timedelta(days=1)
                previous = entry
                entry = entry.astimezone(UTC)
                path.append(
                    ep
                    | dict(
                        entry_time=entry,
                        exit_time=entry + (ep["exit_time"] - ep["entry_time"]),
                        deadline=entry + (ep["deadline"] - ep["entry_time"]),
                    )
                )
            result = simulate_episodes(path, spec, margin_rate=0.04, keep_trades=False)
            stats["dd"].append(result["max_equity_drawdown_pct_upper"])
            stats["returns"].append(result["return_pct"])
            stats["trades"].append(result["trade_count"])
        boot_results[identity] = dict(
            opportunities=n,
            drawdown_quantiles_pct={
                str(q): float(np.quantile(stats["dd"], q)) for q in [0.5, 0.9, 0.95, 0.99]
            },
            return_quantiles_pct={
                str(q): float(np.quantile(stats["returns"], q)) for q in [0.05, 0.5, 0.95]
            },
            fraction_paths_above10pct=float(np.mean(np.asarray(stats["dd"]) > 10)),
            median_trades=float(np.median(stats["trades"])),
        )
        print("CONTEXT_BOOTSTRAP", identity, json.dumps(boot_results[identity]), flush=True)
    write("robustness.json", declaration | dict(results=results))
    write("robustness_trades.json", trade_rows)
    write("bootstrap_results.json", declaration | dict(results=boot_results))


if __name__ == "__main__":
    main()
