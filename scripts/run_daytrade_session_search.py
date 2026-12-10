"""Broad intraday sessions with combined frequency, monthly R and account gates."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_daytrade_frequency import frequency, market_days
from run_regime_management_search import policies
from run_signal_architecture_search import definitions
from run_stop_architecture_search import load_context

from indicators.component_selection import ComponentGate, monthly_goal, snapshot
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

OUT = Path("reports/nas100/daytrade-sessions")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    prior = Path("reports/nas100/signal-architecture")
    old = json.loads((prior / "search_space.json").read_text())
    assert old["source_hash"] == source["source_hash"]
    for filename, expected in old["implementation_files_sha256"].items():
        assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected, filename
    days = market_days(series.bars, start, end)
    gs = [ComponentGate(atoms) for atoms in [(), ("mss_body",), ("mss_body", "penetration")]]
    us = {
        f"{label}_{h1}": dict(window=window, h1=h1)
        for label, window in [("london_to_close", (120, 960)), ("midnight_to_close", (0, 960))]
        for h1 in ["any", "not_opposed"]
    }
    stops = [StopRule("structural"), StopRule("sweep", buffer_atr=0.2)]
    ps = {k: v for k, v in policies().items() if k in ["tp2_be", "tp3_be", "tp5_bar7"]}
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_daytrade_frequency.py"),
        Path("scripts/run_signal_architecture_search.py"),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_adaptive_exit_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        signal_implementation_hash=old["implementation_hash"],
        implementation_hash=hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest(),
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        definitions=old["definitions"],
        gates=[asdict(g) for g in gs],
        universes=us,
        stops=[asdict(s) for s in stops],
        policies=ps,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        count=len(old["definitions"]) * len(gs) * len(us) * len(stops) * len(ps),
        months=60,
        observed_market_days=days,
        minimum_average_trades_per_market_day=1,
        maximum_average_trades_per_market_day=2,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        margin_rate=0.04,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "All history already viewed; broader universe not fresh validation",
            "NYcash observed session dates including zeros; holidays inferred from bars only",
            "Source predicates from original config score; no future opening/outcome inputs",
            "Current economics/margin/swap/OHLCspread proxies, source uncertainty retained",
        ],
    )
    write("search_space.json", declaration)
    board, detailed, saved_populations = [], [], {}
    provenance = []
    for name, config in definitions().items():
        path = prior / f"replay_{name}.pkl"
        saved = pickle.loads(path.read_bytes())  # Internally generated local cache only.
        expected_key = stable_id(
            source["source_hash"],
            old["implementation_hash"],
            canonical_json(asdict(config)),
            datetime.fromisoformat(old["prefix_cutoff"]),
        )
        assert saved["key"] == expected_key
        signals = [s for s in saved["signals"] if start <= s.inversion_time < end]
        snapshots = (prior / f"setups_{name}.json").read_text(encoding="utf-8")
        assert canonical_json(json.loads(snapshots)) == canonical_json(signals)
        provenance.append(
            dict(
                definition=name,
                signals=len(signals),
                cache_key=expected_key,
                cache_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                snapshots_sha256=hashlib.sha256(snapshots.encode()).hexdigest(),
            )
        )
        features = {s.setup_id: snapshot(s) for s in signals}
        members = {
            (g.atoms, u): {
                s.setup_id
                for s in signals
                if g.allows(features[s.setup_id])
                and matches(s, Candidate(h1=us[u]["h1"]))
                and in_window(s.inversion_time, us[u]["window"])
            }
            for g, u in itertools.product(gs, us)
        }
        write(f"features_{name}.json", features)
        write(
            f"membership_{name}.json",
            [dict(atoms=a, universe=u, setup_ids=sorted(ids)) for (a, u), ids in members.items()],
        )
        union = set().union(*members.values())
        stop_ids = {s: stable_id("stop-geometry-v1", canonical_json(asdict(s))) for s in stops}
        episodes, execution = {}, []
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
                        setup_id=s.setup_id,
                        stop_id=stop_ids[stop],
                        policy=policy,
                        cost_scenario=cost.name,
                        executable=ep is not None,
                        reason=None if ep else "entry_RR_or_deadline_not_executable",
                    )
                )
                if ep:
                    archive[s.setup_id] = ep
            episodes[(stop_ids[stop], policy, cost.name)] = archive
        write(f"execution_{name}.json", execution)
        for g, u, stop, policy in itertools.product(gs, us, stops, ps):
            cfg = dict(
                definition=name, gate=asdict(g), universe=u, stop_rule=asdict(stop), policy=policy
            )
            identity = stable_id("daytrade-session-v1", canonical_json(cfg))
            row = dict(candidate_id=identity, config=cfg)
            populations = {}
            for cost in costs:
                archive = episodes[(stop_ids[stop], policy, cost.name)]
                eps = [
                    archive[s.setup_id]
                    for s in signals
                    if s.setup_id in members[(g.atoms, u)] and s.setup_id in archive
                ]
                populations[cost.name] = eps
                result = simulate_episodes(
                    eps, spec, start=start, end=end, margin_rate=0.04, keep_trades=False
                )
                average = result["trade_count"] / len(days)
                result |= dict(
                    acceptance=acceptance(result, 160, require_positive_r=True),
                    monthly_goal=monthly_goal(result["total_r"], 60),
                    frequency_gate=dict(
                        average_trades_per_market_day=average,
                        passed=1 <= average <= 2,
                        observed_market_days=len(days),
                    ),
                )
                result["combined_historical_gate"] = dict(
                    passed=result["acceptance"]["passed"]
                    and result["monthly_goal"]["passed"]
                    and result["frequency_gate"]["passed"]
                )
                row[cost.name] = result
            row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
            row["combined_historical_passed"] = all(
                row[c.name]["combined_historical_gate"]["passed"] for c in costs
            )
            row["both_cost_frequency_passed"] = all(
                row[c.name]["frequency_gate"]["passed"] for c in costs
            )
            board.append(row)
            saved_populations[identity] = populations
            if row["historical_passed"]:
                item = dict(candidate_id=identity, config=cfg)
                for cost in costs:
                    result = simulate_episodes(
                        populations[cost.name], spec, start=start, end=end, margin_rate=0.04
                    )
                    ts = result.pop("trades")
                    detail = measure(ts, start, end)
                    item[cost.name] = result | dict(
                        stability=detail, stability_gate=stable_gate(result, detail)
                    )
                item["provisional_stability_passed"] = all(
                    item[c.name]["stability_gate"]["passed"] for c in costs
                )
                detailed.append(item)
        write("scoreboard_partial.json", board)
        print("DAYTRADE_SESSION_BATCH", name, len(board), len(detailed), flush=True)
    write("source_provenance.json", provenance)
    write("scoreboard.json", board)
    write("eligible_stability.json", detailed)
    highest_frequency = sorted(board, key=lambda r: r["stress"]["trade_count"], reverse=True)
    highest_r = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    old_pass = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    frequency_pass = sorted(
        [r for r in board if r["both_cost_frequency_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    contenders = highest_frequency[:2] + highest_r[:3] + old_pass[:3] + frequency_pass[:5]
    contenders += [r for r in board if r["combined_historical_passed"]]
    shortlist, trades, seen = [], [], set()
    for row in contenders:
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen:
            continue
        seen.add(signature)
        item = dict(candidate_id=row["candidate_id"], config=row["config"])
        for cost in costs:
            result = simulate_episodes(
                saved_populations[row["candidate_id"]][cost.name],
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail,
                stability_gate=stable_gate(result, detail),
                monthly_goal=row[cost.name]["monthly_goal"],
                acceptance=row[cost.name]["acceptance"],
                frequency=frequency(ts, days),
                combined_historical_gate=row[cost.name]["combined_historical_gate"],
            )
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    definition=row["config"]["definition"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                for t in ts
            )
        shortlist.append(item)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    review = dict(
        configs=len(board),
        observed_market_days=len(days),
        old_historical_passers=len(detailed),
        stable_configs=sum(r["provisional_stability_passed"] for r in detailed),
        both_cost_frequency_passers=len(frequency_pass),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        maximum_stress_trades=highest_frequency[0]["stress"]["trade_count"],
        maximum_stress_trades_per_day=highest_frequency[0]["stress"]["frequency_gate"][
            "average_trades_per_market_day"
        ],
        maximum_reported_stress_r=highest_r[0]["stress"]["total_r"],
        best_frequency_pass_stress_r=frequency_pass[0]["stress"]["total_r"]
        if frequency_pass
        else None,
        best_old_pass_stress_r=old_pass[0]["stress"]["total_r"] if old_pass else None,
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    assert len(board) == declaration["count"]
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("DAYTRADE_SESSION_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
