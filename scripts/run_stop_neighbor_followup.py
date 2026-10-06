"""Post-neighborhood sweep0.20 diagnostic; explicitly selected on viewed outcomes."""

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from run_stop_architecture_search import OUT, load_context, write
from run_stop_architecture_validation import opportunity_paths

from indicators.domain import canonical_json, stable_id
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


def main():
    source, start, end, signals, series, spec = load_context()
    validation = json.loads((OUT / "validation_space.json").read_text())
    config = validation["cases"][1]["config"] | dict(
        stop_rule=asdict(StopRule("sweep", buffer_atr=0.2))
    )
    config["stop_id"] = stable_id("stop-geometry-v1", canonical_json(config["stop_rule"]))
    identity = stable_id("stop-neighbor-followup-v1", config)
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        candidate_id=identity,
        config=config,
        start=start,
        end=end,
        source_hash=source["source_hash"],
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
            + Path("scripts/run_stop_architecture_search.py").read_bytes()
            + Path("scripts/run_stop_architecture_validation.py").read_bytes()
        ).hexdigest(),
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        bootstrap_trials=2000,
        block_length=10,
        seed=71026,
        post_selection_diagnostic=True,
        independently_validated=False,
        selection_reason="Sweep0.20 highest neighboring stressR; above primary stop baselineR "
        "but higher historicalDD. Freeze only this design for further falsification, "
        "never independent validation.",
        limitations=validation["limitations"],
    )
    write("neighbor_followup_space.json", declaration)
    filt = Candidate(**config["filter"])
    selected = []
    for s in signals:
        if not matches(s, filt) or not in_window(
            s.inversion_time, source["windows"][config["window"]]
        ):
            continue
        selected.append(
            retarget(
                transform(s, series, spec, StopRule(**config["stop_rule"])),
                config["target_r"],
                spec,
            )
        )
    results, trades = {}, []
    baseline = None
    for cost in costs:
        for delay in [0, 1]:
            eps = [
                ep
                for s in selected
                if (
                    ep := build_episode(
                        replace(s, inversion_time=s.inversion_time + timedelta(minutes=5 * delay)),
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
                    trade_id=stable_id(identity, scenario, t["setup_id"]),
                )
                for t in ts
            )
            if delay == 0 and cost.name == "stress":
                reference = next(
                    r
                    for r in json.loads((OUT / "sweep_neighbors.json").read_text())["results"]
                    if r["buffer_atr"] == 0.2
                )
                assert result["execution_signature"] == reference["stress"]["execution_signature"]
                baseline = [ep for ep in eps if ep["deadline"] < end]
            print(
                "STOP_NEIGHBOR_STRESS",
                scenario,
                result["trade_count"],
                result["total_r"],
                result["max_equity_drawdown_pct_upper"],
                flush=True,
            )
    assert baseline
    boot = opportunity_paths(baseline, spec)
    write("neighbor_followup_paths.json", boot.pop("paths"))
    write("neighbor_followup_trades.json", trades)
    write("neighbor_followup.json", declaration | dict(results=results, bootstrap=boot))
    print("STOP_NEIGHBOR_COMPLETE", len(trades), json.dumps(boot), flush=True)


if __name__ == "__main__":
    main()
