"""Frozen economics gates under costs/delay, parameter neighbors and DD stress."""

import hashlib
import json
import pickle
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from indicators.domain import SymbolSpec, json_safe, stable_id
from indicators.entry_economics import EconomicsGate
from indicators.intraday_gate import in_window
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
    out = Path("reports/nas100/entry-economics")
    space = json.loads((out / "search_space.json").read_text())
    start, end = map(datetime.fromisoformat, [space["start"], space["end"]])
    shortlist = json.loads((out / "shortlist.json").read_text())
    cases = [
        next(r for r in shortlist if r["candidate_id"] == identity)
        for identity in [
            "391683c5222574cb0babc995",
            "7ed5219f3db3c8ef7b9cdac7",
            "91302669f66f4e162f61817f",
        ]
    ]
    cases.append(
        next(
            r
            for r in shortlist
            if r["config"]["gate"] is None
            and r["config"]["policy"] == "tp5_bar7"
            and r["config"]["filter"]["threshold"] == 65
        )
    )
    features = json.loads((out / "features.json").read_text())
    feature_hash = hashlib.sha256((out / "features.json").read_bytes()).hexdigest()
    cache = Path("data/processed/nas100-five-year.sqlite")
    assert hashlib.sha256(cache.read_bytes()).hexdigest() == space["source_hash"]
    saved = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", f).read_bytes()
            for f in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    assert saved["key"] == space["source_hash"] + signal_hash
    signals = [s for s in saved["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    neighbors = [None, 0.65, 0.7, 0.75, 0.8, 0.85, 1, 1.25]
    trials, block, seed = 2000, 10, 71026

    def write(name, value):
        (out / name).write_text(
            json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )

    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=space["source_hash"],
        features_hash=feature_hash,
        search_implementation_hash=space["implementation_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        cases=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        risk_fraction=0.01,
        volatility_neighbors=neighbors,
        bootstrap_trials=trials,
        block_length=block,
        seed=seed,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "All selection and neighbors use previously viewed source history",
            "Gate feature snapshots/eligibility fixed at original opening decision "
            "under cost/delay",
            "Observed opening-bar spread execution proxy, current historical economics proxies",
            "Block paths fix episode prices/forecasts/exits; NYclocks/source day gaps "
            "preserved within block",
            "Calendar phase/opportunity arrivals hypothetical, unpaired different universes, "
            "not forecast probabilities",
        ],
    )
    write("validation_space.json", declaration)
    scenarios, trade_rows, bootstrap = {}, [], {}
    ny = ZoneInfo("America/New_York")
    for row in cases:
        identity, config = row["candidate_id"], row["config"]
        filt = Candidate(**config["filter"])
        gate = EconomicsGate(**config["gate"]) if config["gate"] else None
        selected = [
            s
            for s in signals
            if matches(s, filt)
            and in_window(s.inversion_time, space["windows"][config["window"]])
            and (
                gate is None
                or s.setup_id in features
                and gate.allow(features[s.setup_id])["allowed"]
            )
        ]
        rule = ExitRule(**config["exit_rule"])
        results, baseline = {}, None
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
                results[f"{cost.name}_delay{delay}"] = result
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
                    "ECONOMICS_STRESS",
                    identity,
                    cost.name,
                    delay,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        scenarios[identity] = results
        assert baseline
        n = len(baseline)
        rng = np.random.default_rng(seed)
        begins = rng.integers(0, n, size=(trials, (n + block - 1) // block))
        indices = ((begins[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
        times = [ep["entry_time"].astimezone(ny) for ep in baseline]
        gaps = [(times[k].date() - times[k - 1].date()).days for k in range(1, n)]
        gaps = [int(np.median([g for g in gaps if g > 0])), *gaps]
        dd, returns, counts = [], [], []
        for sample in indices:
            path, previous = [], None
            for k in sample:
                k = int(k)
                ep, clock = baseline[k], times[k]
                day = (
                    times[0].date()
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
            dd.append(result["max_equity_drawdown_pct_upper"])
            returns.append(result["return_pct"])
            counts.append(result["trade_count"])
        bootstrap[identity] = dict(
            opportunities=n,
            drawdown_quantiles_pct={
                str(q): float(np.quantile(dd, q)) for q in [0.5, 0.9, 0.95, 0.99]
            },
            return_quantiles_pct={
                str(q): float(np.quantile(returns, q)) for q in [0.05, 0.5, 0.95]
            },
            fraction_paths_above10pct=float(np.mean(np.asarray(dd) > 10)),
            median_trades=float(np.median(counts)),
            source_uncertain=sum(ep["uncertain"] for ep in baseline),
            source_financing=sum(ep["financing_points"] > 0 for ep in baseline),
        )
        print("ECONOMICS_BOOT", identity, json.dumps(bootstrap[identity]), flush=True)
    # Frozen top TP5policy; neighbors are descriptive sensitivity, not new validation.
    config = cases[0]["config"]
    filt = Candidate(**config["filter"])
    rule = ExitRule(**config["exit_rule"])
    population = [
        s
        for s in signals
        if matches(s, filt) and in_window(s.inversion_time, space["windows"][config["window"]])
    ]
    all_eps = {
        c.name: [
            ep
            for s in population
            if (
                ep := build_episode(
                    retarget(s, config["target_r"], spec), series, spec, c, rule, space["swap"]
                )
            )
        ]
        for c in costs
    }
    neighbor_rows = []
    for threshold in neighbors:
        # The None baseline omits the feature gate entirely; all other thresholds
        # use the same frozen snapshot and no other economics constraint.
        selected_ids = {
            s.setup_id
            for s in population
            if threshold is None
            or s.setup_id in features
            and features[s.setup_id]["volatility_ratio"] >= threshold
        }
        row = dict(minimum_volatility_ratio=threshold)
        for cost in costs:
            result = simulate_episodes(
                [ep for ep in all_eps[cost.name] if ep["setup"].setup_id in selected_ids],
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            ts = result.pop("trades")
            result["stability"] = measure(ts, start, end)
            result["acceptance"] = acceptance(result, 160, require_positive_r=True)
            row[cost.name] = result
        neighbor_rows.append(row)
    write("robustness.json", declaration | dict(results=scenarios))
    write("robustness_trades.json", trade_rows)
    write("bootstrap_results.json", declaration | dict(results=bootstrap))
    write("volatility_neighbors.json", declaration | dict(results=neighbor_rows))
    print("ECONOMICS_VALIDATION_COMPLETE", len(cases), len(trade_rows), flush=True)


if __name__ == "__main__":
    main()
