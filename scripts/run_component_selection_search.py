"""Declared component conjunctions, retaining full cost-budgeted account risk."""

import hashlib
import itertools
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_regime_management_search import policies
from run_stop_architecture_search import load_context

from indicators.component_selection import ATOMS, ComponentGate, monthly_goal, snapshot
from indicators.domain import canonical_json, json_safe, stable_id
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

OUT = Path("reports/nas100/component-selection")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    gates = [ComponentGate(())] + [ComponentGate((a,)) for a in ATOMS]
    gates += [
        ComponentGate(pair)
        for pair in itertools.combinations(ATOMS, 2)
        if set(pair) != {"anchor", "local"}
    ]
    return gates


def universes():
    return {
        f"{window}_{h1}": dict(window=times, h1=h1)
        for window, times, biases in [
            ("cash", (570, 960), ["any", "aligned", "not_opposed"]),
            ("extended", (360, 960), ["aligned", "not_opposed"]),
            ("london", (120, 570), ["aligned", "not_opposed"]),
        ]
        for h1 in biases
    }


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, signals, series, spec = load_context()
    assert end.year - start.year == 5 and (start.month, start.day) == (end.month, end.day)
    months = 60
    gs, us = definitions(), universes()
    stops = [StopRule("structural"), StopRule("sweep", buffer_atr=0.2)]
    ps = {k: v for k, v in policies().items() if k in ["tp3_be", "tp4_bar5", "tp5_bar7"]}
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_stop_architecture_search.py"),
        Path("scripts/run_adaptive_exit_search.py"),
        Path("scripts/run_regime_management_search.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        months=months,
        source_hash=source["source_hash"],
        implementation_hash=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest(),
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        atoms=ATOMS,
        gates=[asdict(g) for g in gs],
        universes=us,
        stops=[asdict(s) for s in stops],
        policies=ps,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        count=len(gs) * len(us) * len(stops) * len(ps),
        control_count=4 * len(us) * len(stops) * len(ps),
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        margin_rate=0.04,
        minimum_trades=160,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Already viewed five-year history, multiple prior searches",
            "Original signal geometry/RR still restricts opportunity universe",
            "Original score components, not continuous signal geometry or win probabilities",
            "Current economics/margin/swap and barspread execution proxies",
            "Average monthly target does not require every calendar month to reach it",
        ],
    )
    write("search_space.json", declaration)
    features = {s.setup_id: snapshot(s) for s in signals}
    write("features.json", features)
    gm = {g.atoms: {s.setup_id for s in signals if g.allows(features[s.setup_id])} for g in gs}
    um = {
        name: {
            s.setup_id
            for s in signals
            if matches(s, Candidate(h1=u["h1"])) and in_window(s.inversion_time, u["window"])
        }
        for name, u in us.items()
    }
    write(
        "component_membership.json",
        [dict(atoms=g.atoms, setup_ids=sorted(gm[g.atoms])) for g in gs],
    )
    write(
        "signal_decisions.json",
        [
            dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                total_no_smt=(s.total or 0) - (20 if s.smt_status == "divergent" else 0),
                universes=[name for name in us if s.setup_id in um[name]],
            )
            for s in signals
        ],
    )
    union = set().union(*um.values())
    eps, execution = {}, []
    stop_ids = {s: stable_id("stop-geometry-v1", canonical_json(asdict(s))) for s in stops}
    for stop, policy, cost in itertools.product(stops, ps, costs):
        archive = {}
        for s in signals:
            if s.setup_id not in union:
                continue
            shaped = retarget(transform(s, series, spec, stop), ps[policy]["target_r"], spec)
            ep = build_episode(
                shaped, series, spec, cost, ExitRule(**ps[policy]["exit_rule"]), source["swap"]
            )
            execution.append(
                dict(
                    stop_id=stop_ids[stop],
                    policy=policy,
                    cost_scenario=cost.name,
                    setup_id=s.setup_id,
                    executable=ep is not None,
                    reason=None if ep else "entry_RR_or_deadline_not_executable",
                )
            )
            if ep:
                archive[s.setup_id] = ep
        eps[(stop_ids[stop], policy, cost.name)] = archive
    write("execution_decisions.json", execution)
    jobs = [(asdict(g), None, u, s, p) for g, u, s, p in itertools.product(gs, us, stops, ps)]
    jobs += [
        (None, score, u, s, p)
        for score, u, s, p in itertools.product([0, 55, 60, 65], us, stops, ps)
    ]
    order = [s.setup_id for s in signals]
    scores = {
        s.setup_id: (s.total or 0) - (20 if s.smt_status == "divergent" else 0) for s in signals
    }

    def population(config, cost):
        members = um[config["universe"]]
        if config["gate"] is not None:
            members = members & gm[tuple(config["gate"]["atoms"])]
        else:
            members = {k for k in members if scores[k] >= config["threshold"]}
        archive = eps[(config["stop_id"], config["policy"], cost.name)]
        return [archive[k] for k in order if k in members and k in archive]

    board, detailed = [], []
    for n, (gate, score, universe, stop, policy) in enumerate(jobs, 1):
        config = dict(
            gate=gate,
            threshold=score,
            universe=universe,
            stop_rule=asdict(stop),
            stop_id=stop_ids[stop],
            policy=policy,
        )
        row = dict(
            candidate_id=stable_id("component-selection-v1", canonical_json(config)), config=config
        )
        for cost in costs:
            result = simulate_episodes(
                population(config, cost),
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
                keep_trades=False,
            )
            row[cost.name] = result | dict(
                acceptance=acceptance(result, 160, require_positive_r=True),
                monthly_goal=monthly_goal(result["total_r"], months),
            )
        row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
        row["requested_goal_historical_passed"] = row["historical_passed"] and all(
            row[c.name]["monthly_goal"]["passed"] for c in costs
        )
        board.append(row)
        if row["historical_passed"]:
            item = dict(candidate_id=row["candidate_id"], config=config)
            for cost in costs:
                result = simulate_episodes(
                    population(config, cost), spec, start=start, end=end, margin_rate=0.04
                )
                ts = result.pop("trades")
                assert result["execution_signature"] == row[cost.name]["execution_signature"]
                detail = measure(ts, start, end)
                item[cost.name] = result | dict(
                    stability=detail,
                    stability_gate=stable_gate(result, detail),
                    monthly_goal=row[cost.name]["monthly_goal"],
                )
            item["provisional_stability_passed"] = all(
                item[c.name]["stability_gate"]["passed"] for c in costs
            )
            detailed.append(item)
        if n % 300 == 0:
            print("COMPONENT_BATCH", n, len(jobs), len(detailed), flush=True)
    write("scoreboard.json", [r for r in board if r["config"]["gate"] is not None])
    controls = [r for r in board if r["config"]["gate"] is None]
    write("controls.json", controls)
    # Verify exact score65/cash/aligned/TP5 controls against earlier independently audited accounts.
    prior = json.loads(Path("reports/nas100/regime-management/controls.json").read_text())
    for row in controls:
        c = row["config"]
        if c["threshold"] != 65 or c["universe"] != "cash_aligned" or c["policy"] != "tp5_bar7":
            continue
        reference = next(
            r
            for r in prior
            if r["config"]["filter"]["threshold"] == 65
            and r["config"]["true_policy"] == "tp5_bar7"
            and r["config"]["stop_rule"] == c["stop_rule"]
        )
        for cost in costs:
            assert (
                row[cost.name]["execution_signature"] == reference[cost.name]["execution_signature"]
            )
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("eligible_stability.json", detailed)
    ranked = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    contenders = (
        detailed[:10]
        + [r for r in detailed if r["provisional_stability_passed"]]
        + ranked[:3]
        + [
            r
            for r in controls
            if r["config"]["threshold"] == 65
            and r["config"]["universe"] == "cash_aligned"
            and r["config"]["policy"] == "tp5_bar7"
        ]
    )
    seen, shortlist, trades = set(), [], []
    for row in contenders:
        identity = row["candidate_id"]
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen:
            continue
        seen.add(signature)
        item = dict(candidate_id=identity, config=row["config"])
        for cost in costs:
            result = simulate_episodes(
                population(row["config"], cost), spec, start=start, end=end, margin_rate=0.04
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail,
                stability_gate=stable_gate(result, detail),
                acceptance=acceptance(result, 160, require_positive_r=True),
                monthly_goal=monthly_goal(result["total_r"], months),
            )
            trades.extend(
                t
                | dict(
                    candidate_id=identity, trade_id=stable_id(identity, cost.name, t["setup_id"])
                )
                for t in ts
            )
        shortlist.append(item)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    review = dict(
        total_configs=len(board),
        conditional_configs=declaration["count"],
        controls=len(controls),
        historical_passers=len(detailed),
        stable_configs=sum(r["provisional_stability_passed"] for r in detailed),
        requested_goal_historical_passers=sum(r["requested_goal_historical_passed"] for r in board),
        maximum_stress_total_r=ranked[0]["stress"]["total_r"],
        maximum_stress_candidate_id=ranked[0]["candidate_id"],
        maximum_stress_r_per_month=ranked[0]["stress"]["total_r"] / months,
        best_historical_pass_stress_r=detailed[0]["stress"]["total_r"] if detailed else None,
        shortlist_unique_paths=len(shortlist),
        shortlist_trade_records=len(trades),
    )
    write("goal_review.json", review)
    assert len(board) == declaration["count"] + declaration["control_count"]
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("COMPONENT_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
