"""Entry-known context selects one exit architecture, retaining full trade risk."""

import hashlib
import itertools
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_stop_architecture_search import load_context

from indicators.domain import canonical_json, json_safe, stable_id
from indicators.r_stability import measure
from indicators.regime_management import RegimeRule, snapshot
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

OUT = Path("reports/nas100/regime-management")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    return [
        RegimeRule(feature, t)
        for feature, thresholds in [
            ("momentum12_atr", [-0.5, 0, 0.5, 1, 2]),
            ("directional_efficiency12", [0, 0.2, 0.4, 0.6]),
            ("volatility_ratio", [0.75, 1, 1.25]),
            ("inversion_body_atr", [0.25, 0.5, 1]),
        ]
        for t in thresholds
    ]


def policies():
    return dict(
        tp2_be=dict(
            target_r=2, exit_rule=asdict(ExitRule(hours=24, flat_hour=16, breakeven_r=0.5))
        ),
        tp3_be=dict(
            target_r=3, exit_rule=asdict(ExitRule(hours=24, flat_hour=16, breakeven_r=0.5))
        ),
        tp4_bar5=dict(
            target_r=4,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=5,
                    trail_distance=0.1,
                )
            ),
        ),
        tp5_bar7=dict(
            target_r=5,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=7,
                    trail_distance=0.05,
                )
            ),
        ),
        tp5_bar3=dict(
            target_r=5,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=3,
                    trail_distance=0.1,
                )
            ),
        ),
        tp5_bar7_stagnation12=dict(
            target_r=5,
            exit_rule=asdict(
                ExitRule(
                    hours=24,
                    flat_hour=16,
                    breakeven_r=0.5,
                    trail_mode="bars",
                    trail_activation_r=1,
                    trail_lookback=7,
                    trail_distance=0.05,
                    stagnation_bars=12,
                    stagnation_min_r=0.5,
                )
            ),
        ),
    )


def selected_policy(config, features):
    if config["condition"] is None:
        return config["true_policy"]
    route = RegimeRule(**config["condition"]).select(features)
    return config[f"{route}_policy"]


def population(config, signals, series, spec, cost, source, policy_definitions, features, delay=0):
    from dataclasses import replace
    from datetime import timedelta

    candidate = Candidate(**config["filter"])
    result = []
    for s in signals:
        if not matches(s, candidate):
            continue
        if config["condition"] is not None and s.setup_id not in features:
            continue
        p = policy_definitions[selected_policy(config, features.get(s.setup_id))]
        shaped = retarget(
            transform(s, series, spec, StopRule(**config["stop_rule"])), p["target_r"], spec
        )
        ep = build_episode(
            replace(shaped, inversion_time=shaped.inversion_time + timedelta(minutes=5 * delay)),
            series,
            spec,
            cost,
            ExitRule(**p["exit_rule"]),
            source["swap"],
        )
        if ep:
            result.append(ep)
    return result


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, signals, series, spec = load_context()
    conditions = definitions()
    stops = [StopRule("structural"), StopRule("sweep", buffer_atr=0.2)]
    scores = [60, 65]
    ps = policies()
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_stop_architecture_search.py"),
        Path("scripts/run_adaptive_exit_search.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        implementation_hash=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest(),
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        conditions=[asdict(c) for c in conditions],
        stops=[asdict(s) for s in stops],
        scores=scores,
        policies=ps,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        count=len(conditions) * len(ps) * (len(ps) - 1) * len(stops) * len(scores),
        control_count=len(ps) * len(stops) * len(scores),
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=160,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Already viewed fiveyearhistory and previouslyselectedsweep.20stop",
            "No opening fields in context; recent13closes must be contiguous; "
            "72range window may include verified breaks",
            "Unconditionalcontrols omitfeatureavailabilitygate",
            "Routingonceat originalsignal determinesmanagement; nooutcomepolicychanges",
            "Current economics/margin/swap/OHLCspread proxies; "
            "originalcore geometry/RR signaluniverse",
        ],
    )
    write("search_space.json", declaration)
    features, rejections = {}, []
    for s in signals:
        try:
            features[s.setup_id] = snapshot(s, series)
        except ValueError as error:
            rejections.append(
                dict(setup_id=s.setup_id, signal_time=s.inversion_time, reason=str(error))
            )
    write("features.json", features)
    write("feature_rejections.json", rejections)
    write(
        "signal_decisions.json",
        [
            dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                h1=s.h1_status,
                quality=s.quality,
                no_smt_score=(s.total or 0) - (20 if s.smt_status == "divergent" else 0),
                allowed_scores=[
                    score
                    for score in scores
                    if matches(
                        s,
                        Candidate(threshold=score, session="NY_cash", h1="aligned", smt="no_bonus"),
                    )
                ],
            )
            for s in signals
        ],
    )
    routes = {}
    routing_rows = []
    for condition in conditions:
        identity = stable_id("regime-condition-v1", canonical_json(asdict(condition)))
        routes[identity] = {setup_id: condition.select(f) for setup_id, f in features.items()}
        routing_rows.extend(
            dict(
                condition_id=identity,
                setup_id=s.setup_id,
                branch=routes[identity].get(s.setup_id),
                reason=None if s.setup_id in features else "feature_unavailable",
            )
            for s in signals
        )
    write("routing_decisions.json", routing_rows)
    members = {
        score: {
            s.setup_id
            for s in signals
            if matches(
                s, Candidate(threshold=score, session="NY_cash", h1="aligned", smt="no_bonus")
            )
        }
        for score in scores
    }
    union = set().union(*members.values())
    episodes, exec_rows = {}, []
    for stop, policy, cost in itertools.product(stops, ps, costs):
        stop_id = stable_id("stop-geometry-v1", canonical_json(asdict(stop)))
        eps = {}
        for s in signals:
            if s.setup_id not in union:
                continue
            shaped = retarget(transform(s, series, spec, stop), ps[policy]["target_r"], spec)
            ep = build_episode(
                shaped, series, spec, cost, ExitRule(**ps[policy]["exit_rule"]), source["swap"]
            )
            exec_rows.append(
                dict(
                    stop_id=stop_id,
                    policy=policy,
                    cost_scenario=cost.name,
                    setup_id=s.setup_id,
                    executable=ep is not None,
                    deadline=ep["deadline"] if ep else None,
                    reason=None if ep else "entry_RR_or_deadline_not_executable",
                )
            )
            if ep:
                eps[s.setup_id] = ep
        episodes[(stop_id, policy, cost.name)] = eps
    write("execution_decisions.json", exec_rows)
    board, detailed, controls = [], [], []
    archives = {}
    order = [s.setup_id for s in signals]
    jobs = list(itertools.product(stops, scores, conditions, itertools.permutations(ps, 2)))
    jobs += [(stop, score, None, (p, p)) for stop, score, p in itertools.product(stops, scores, ps)]
    for n, (stop, score, condition, (true, false)) in enumerate(jobs, 1):
        stop_id = stable_id("stop-geometry-v1", canonical_json(asdict(stop)))
        condition_id = (
            stable_id("regime-condition-v1", canonical_json(asdict(condition)))
            if condition
            else None
        )
        config = dict(
            stop_rule=asdict(stop),
            condition=asdict(condition) if condition else None,
            condition_id=condition_id,
            true_policy=true,
            false_policy=false,
            filter=asdict(
                Candidate(threshold=score, session="NY_cash", h1="aligned", smt="no_bonus")
            ),
        )
        identity = stable_id("regime-management-v1", canonical_json(config))
        row = dict(candidate_id=identity, config=config)
        selected = {}
        for cost in costs:
            eps = []
            for setup_id in order:
                if setup_id not in members[score] or condition and setup_id not in features:
                    continue
                p = true if not condition or routes[condition_id][setup_id] == "true" else false
                ep = episodes[(stop_id, p, cost.name)].get(setup_id)
                if ep:
                    eps.append(ep)
            selected[cost.name] = eps
            result = simulate_episodes(
                eps, spec, start=start, end=end, margin_rate=0.04, keep_trades=False
            )
            row[cost.name] = result | dict(
                acceptance=acceptance(result, 160, require_positive_r=True)
            )
        row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
        if condition:
            board.append(row)
        else:
            controls.append(row)
        archives[identity] = selected
        if row["historical_passed"]:
            item = dict(candidate_id=identity, config=config, historical_passed=True)
            for cost in costs:
                result = simulate_episodes(
                    selected[cost.name], spec, start=start, end=end, margin_rate=0.04
                )
                ts = result.pop("trades")
                detail = measure(ts, start, end)
                assert result["execution_signature"] == row[cost.name]["execution_signature"]
                item[cost.name] = result | dict(
                    stability=detail, stability_gate=stable_gate(result, detail)
                )
            item["provisional_stability_passed"] = all(
                item[c.name]["stability_gate"]["passed"] for c in costs
            )
            detailed.append(item)
        if n % 300 == 0:
            print("REGIME_BATCH", n, len(jobs), len(detailed), flush=True)
    write("scoreboard.json", board)
    write("controls.json", controls)
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("eligible_stability.json", detailed)
    prior = json.loads(Path("reports/nas100/stop-architecture/control.json").read_text())
    prior_sweep = json.loads(
        Path("reports/nas100/stop-architecture/neighbor_followup.json").read_text()
    )
    baseline_controls = [
        r
        for r in controls
        if r["config"]["filter"]["threshold"] == 65 and r["config"]["true_policy"] == "tp5_bar7"
    ]
    for row in baseline_controls:
        for cost in costs:
            reference = (
                prior[cost.name]
                if row["config"]["stop_rule"]["mode"] == "structural"
                else prior_sweep["results"][f"{cost.name}_delay0"]
            )
            assert row[cost.name]["execution_signature"] == reference["execution_signature"]
    chosen = (
        detailed[:8]
        + [r for r in detailed if r["provisional_stability_passed"]]
        + baseline_controls
    )
    shortlist, trades, seen, seen_ids = [], [], set(), set()
    for row in chosen:
        identity = row["candidate_id"]
        if identity in seen_ids:
            continue
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen and row not in baseline_controls:
            continue
        seen.add(signature)
        seen_ids.add(identity)
        item = dict(
            candidate_id=identity, config=row["config"], historical_passed=row["historical_passed"]
        )
        for cost in costs:
            result = simulate_episodes(
                archives[identity][cost.name], spec, start=start, end=end, margin_rate=0.04
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail, stability_gate=stable_gate(result, detail)
            )
            trades.extend(
                t
                | dict(
                    candidate_id=identity,
                    trade_id=stable_id(identity, cost.name, t["setup_id"]),
                    entry_context=features.get(t["setup_id"]),
                    chosen_policy=selected_policy(row["config"], features.get(t["setup_id"])),
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        shortlist.append(item)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    assert len(board) == declaration["count"] and len(controls) == declaration["control_count"]
    assert len(trades) == len({t["trade_id"] for t in trades})
    print(
        "REGIME_COMPLETE",
        len(board),
        len(controls),
        len(detailed),
        sum(r["provisional_stability_passed"] for r in detailed),
        len(shortlist),
        len(trades),
        flush=True,
    )


if __name__ == "__main__":
    main()
