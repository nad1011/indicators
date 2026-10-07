"""Frozen component-gate challengers under friction, delay and opportunity blocks."""

import hashlib
import json
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_component_selection_search import OUT, write
from run_regime_management_search import population as regime_population
from run_stop_architecture_search import load_context
from run_stop_architecture_validation import opportunity_paths

from indicators.component_selection import ComponentGate, monthly_goal, snapshot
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


def population(config, signals, series, spec, cost, source, search, delay=0):
    universe = search["universes"][config["universe"]]
    policy = search["policies"][config["policy"]]
    gate = ComponentGate(tuple(config["gate"]["atoms"])) if config["gate"] is not None else None
    candidate = Candidate(h1=universe["h1"], threshold=config["threshold"] or 0, smt="no_bonus")
    result = []
    for s in signals:
        if not matches(s, candidate) or not in_window(s.inversion_time, universe["window"]):
            continue
        if gate is not None and not gate.allows(snapshot(s)):
            continue
        shaped = retarget(
            transform(s, series, spec, StopRule(**config["stop_rule"])), policy["target_r"], spec
        )
        ep = build_episode(
            replace(shaped, inversion_time=shaped.inversion_time + timedelta(minutes=5 * delay)),
            series,
            spec,
            cost,
            ExitRule(**policy["exit_rule"]),
            source["swap"],
        )
        if ep:
            result.append(ep)
    return result


def main():
    source, start, end, signals, series, spec = load_context()
    search = json.loads((OUT / "search_space.json").read_text())
    for filename, expected in search["implementation_files_sha256"].items():
        assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected, filename
    rows = json.loads((OUT / "shortlist.json").read_text())
    ids = [
        "2928dca9795ef9af671eb6bf",
        "4078357531f4d632307864c6",
        "92560c1c3f04313287482f8f",
        "4c76290d0884525d9451e743",
        "d443fe84af990a16f427f35e",
    ]
    cases = [next(r for r in rows if r["candidate_id"] == i) for i in ids]
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
        Costs("double_stress", 4, 2, use_historical_spread=True),
    ]
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_component_selection_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
        Path("scripts/run_stop_architecture_validation.py"),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_adaptive_exit_search.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        search_implementation_hash=search["implementation_hash"],
        implementation_hash=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest(),
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        cases=[dict(candidate_id=r["candidate_id"], config=r["config"]) for r in cases],
        costs=[asdict(c) for c in costs],
        delays_bars=[0, 1],
        new_bootstrap_paths=6000,
        reused_control_paths=4000,
        trials_per_design=2000,
        block_length=10,
        seed=71026,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        months=60,
        risk_fraction=0.01,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Gate/window/H1/stop/target fixed at original signal under additional delay",
            "Selected on already viewed history, no multiple-comparison correction",
            "Frozen prices/exits and source NYclock/day-gap blocks, not future probabilities",
            "Controlpaths reused after full episode SHA256 equality and verified path file hashes",
            "Current financing/economics/margin and barspread proxies",
        ],
    )
    write("validation_space.json", declaration)
    old_folder = Path("reports/nas100/regime-management")
    old_search = json.loads((old_folder / "search_space.json").read_text())
    old_boot = json.loads((old_folder / "bootstrap_results.json").read_text())["results"]
    old_controls = json.loads((old_folder / "controls.json").read_text())
    old_features = json.loads((old_folder / "features.json").read_text())
    results, trades, boot = {}, [], {}
    for row in cases:
        identity = row["candidate_id"]
        scenarios, baseline = {}, None
        for cost in costs:
            for delay in [0, 1]:
                eps = population(row["config"], signals, series, spec, cost, source, search, delay)
                result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
                ts = result.pop("trades")
                detail = measure(ts, start, end)
                result |= dict(
                    stability=detail,
                    stability_gate=stable_gate(result, detail),
                    acceptance=acceptance(result, 160, require_positive_r=True),
                    monthly_goal=monthly_goal(result["total_r"], 60),
                )
                scenario = f"{cost.name}_delay{delay}"
                scenarios[scenario] = result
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
                if cost.name in ["historical_spread", "stress"] and delay == 0:
                    assert result["execution_signature"] == row[cost.name]["execution_signature"]
                if cost.name == "stress" and delay == 0:
                    baseline = [ep for ep in eps if ep["deadline"] < end]
                print(
                    "COMPONENT_STRESS",
                    identity,
                    scenario,
                    result["trade_count"],
                    result["total_r"],
                    result["max_equity_drawdown_pct_upper"],
                    flush=True,
                )
        results[identity] = scenarios
        assert baseline
        fingerprint = hashlib.sha256(canonical_json(baseline).encode()).hexdigest()
        if row["config"]["gate"] is None:
            previous = next(
                r
                for r in old_controls
                if r["config"]["filter"]["threshold"] == 65
                and r["config"]["true_policy"] == "tp5_bar7"
                and r["config"]["stop_rule"] == row["config"]["stop_rule"]
            )
            old_eps = regime_population(
                previous["config"],
                signals,
                series,
                spec,
                costs[1],
                source,
                old_search["policies"],
                old_features,
            )
            old_eps = [ep for ep in old_eps if ep["deadline"] < end]
            assert fingerprint == hashlib.sha256(canonical_json(old_eps).encode()).hexdigest()
            previous_boot = old_boot[previous["candidate_id"]]
            assert fingerprint == previous_boot["source_episode_fingerprint"]
            paths = Path(previous_boot["reused_paths_file"])
            assert (
                hashlib.sha256(paths.read_bytes()).hexdigest()
                == previous_boot["reused_paths_sha256"]
            )
            boot[identity] = previous_boot | dict(
                reused=True,
                source_episode_fingerprint=fingerprint,
                reused_comparator_id=previous["candidate_id"],
            )
        else:
            detail = opportunity_paths(baseline, spec)
            write(f"bootstrap_paths_{identity}.json", detail.pop("paths"))
            boot[identity] = detail | dict(reused=False, source_episode_fingerprint=fingerprint)
        print("COMPONENT_BOOT", identity, json.dumps(boot[identity]), flush=True)
    write("robustness.json", declaration | dict(results=results))
    write("robustness_trades.json", trades)
    write("bootstrap_results.json", declaration | dict(results=boot))
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("COMPONENT_VALIDATION_COMPLETE", len(cases), len(trades), flush=True)


if __name__ == "__main__":
    main()
