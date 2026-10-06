"""Frozen stop-geometry designs under friction, latency and opportunity sequencing."""

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from run_stop_architecture_search import OUT, episode_population, load_context, write

from indicators.domain import stable_id
from indicators.intraday_gate import in_window
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.stop_architecture import StopRule, transform


def opportunity_paths(episodes, spec, trials=2000, block=10, seed=71026):
    """Replay frozen episodes in source-gap/NY-clock circular opportunity blocks."""
    n = len(episodes)
    ny = ZoneInfo("America/New_York")
    rng = np.random.default_rng(seed)
    begins = rng.integers(0, n, size=(trials, (n + block - 1) // block))
    indices = ((begins[..., None] + np.arange(block)) % n).reshape(trials, -1)[:, :n]
    times = [ep["entry_time"].astimezone(ny) for ep in episodes]
    gaps = [(times[k].date() - times[k - 1].date()).days for k in range(1, n)]
    gaps = [int(np.median([g for g in gaps if g > 0])), *gaps]
    dd, returns, counts = [], [], []
    for sample in indices:
        path, previous = [], None
        for index in sample:
            k = int(index)
            ep, clock = episodes[k], times[k]
            day = times[0].date() if previous is None else previous.date() + timedelta(days=gaps[k])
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
    return dict(
        opportunities=n,
        drawdown_quantiles_pct={str(q): float(np.quantile(dd, q)) for q in [0.5, 0.9, 0.95, 0.99]},
        return_quantiles_pct={str(q): float(np.quantile(returns, q)) for q in [0.05, 0.5, 0.95]},
        fraction_paths_above10pct=float(np.mean(np.asarray(dd) > 10)),
        median_trades=float(np.median(counts)),
        source_uncertain=sum(ep["uncertain"] for ep in episodes),
        source_financing=sum(ep["financing_points"] > 0 for ep in episodes),
        paths=[
            dict(trial=i, drawdown_pct=d, return_pct=r, trades=c)
            for i, (d, r, c) in enumerate(zip(dd, returns, counts, strict=True))
        ],
    )


def main():
    source, start, end, signals, series, spec = load_context()
    search = json.loads((OUT / "search_space.json").read_text())
    shortlist = json.loads((OUT / "shortlist.json").read_text())
    identities = [
        "1c02534e7b35a9dd30944baa",
        "1af883dec4a67275b327265d",
        "48497227bced4815e0047d45",
        "b9bf889f57446863490c40e5",
    ]
    assert len(shortlist) == len({r["candidate_id"] for r in shortlist})
    cases = [next(r for r in shortlist if r["candidate_id"] == i) for i in identities]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    buffers = [0, 0.05, 0.075, 0.1, 0.15, 0.2, 0.25, 0.3, 0.5]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        search_implementation_hash=search["implementation_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_stop_architecture_search.py").read_bytes()
        ).hexdigest(),
        cases=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        sweep_buffer_neighbors=buffers,
        bootstrap_trials=2000,
        block_length=10,
        seed=71026,
        risk_fraction=0.01,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "All source history already viewed",
            "Original stop/TP/window/score fixed under latency; "
            "no recalculation using delayed OHLC",
            "Current economics/margin/swap and opening-bar spread proxies",
            "Fixed prices/exits in source-gap/NYclock synthetic opportunity paths; "
            "not forecast breach probability",
            "No paired inference between differing opportunity universes",
        ],
    )
    write("validation_space.json", declaration)
    scenarios, trades, bootstrap = {}, [], {}
    for row in cases:
        config, identity = row["config"], row["candidate_id"]
        filt, stop = Candidate(**config["filter"]), StopRule(**config["stop_rule"])
        selected = []
        for s in signals:
            if not matches(s, filt) or not in_window(
                s.inversion_time, source["windows"][config["window"]]
            ):
                continue
            try:
                selected.append(
                    retarget(transform(s, series, spec, stop), config["target_r"], spec)
                )
            except ValueError:
                continue
        results, baseline = {}, None
        for cost in costs:
            for delay in [0, 1]:
                eps = [
                    ep
                    for s in selected
                    if (
                        ep := build_episode(
                            replace(
                                s, inversion_time=s.inversion_time + timedelta(minutes=5 * delay)
                            ),
                            series,
                            spec,
                            cost,
                            ExitRule(**config["exit_rule"]),
                            source["swap"],
                        )
                    )
                ]
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                result["stability"] = measure(ts, start, end)
                result["acceptance"] = acceptance(result, 160, require_positive_r=True)
                scenario = f"{cost.name}_delay{delay}"
                results[scenario] = result
                trades.extend(
                    t
                    | dict(
                        candidate_id=identity,
                        scenario=scenario,
                        execution_delay_bars=delay,
                        trade_id=stable_id(identity, scenario, t["setup_id"]),
                    )
                    for t in ts
                )
                if delay == 0 and cost.name in ["historical_spread", "stress"]:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if delay == 0 and cost.name == "stress":
                    baseline = [ep for ep in eps if ep["deadline"] < end]
                print(
                    "STOP_STRESS",
                    identity,
                    scenario,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        scenarios[identity] = results
        assert baseline
        boot = opportunity_paths(baseline, spec)
        write(f"bootstrap_paths_{identity}.json", boot.pop("paths"))
        bootstrap[identity] = boot
        if identity == identities[0]:
            reference = json.loads(
                Path("reports/nas100/entry-economics/bootstrap_results.json").read_text()
            )["results"]["4082b845d005dae00cb2a17e"]
            for key in [
                "opportunities",
                "drawdown_quantiles_pct",
                "return_quantiles_pct",
                "fraction_paths_above10pct",
                "median_trades",
                "source_uncertain",
                "source_financing",
            ]:
                assert boot[key] == reference[key], (key, boot[key], reference[key])
        print("STOP_BOOT", identity, json.dumps(boot), flush=True)
    neighbors = []
    for buffer in buffers:
        config = cases[1]["config"] | dict(stop_rule=asdict(StopRule("sweep", buffer_atr=buffer)))
        row = dict(buffer_atr=buffer)
        for cost in costs:
            result = simulate_episodes(
                episode_population(config, signals, series, spec, cost, source),
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            ts = result.pop("trades")
            row[cost.name] = result | dict(
                stability=measure(ts, start, end),
                acceptance=acceptance(result, 160, require_positive_r=True),
            )
        neighbors.append(row)
    write("robustness.json", declaration | dict(results=scenarios))
    write("robustness_trades.json", trades)
    write("bootstrap_results.json", declaration | dict(results=bootstrap))
    write("sweep_neighbors.json", declaration | dict(results=neighbors))
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("STOP_VALIDATION_COMPLETE", len(cases), len(trades), flush=True)


if __name__ == "__main__":
    main()
