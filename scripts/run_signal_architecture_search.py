"""Declared core configurations replayed causally to test opportunity frequency."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_component_selection_search import universes
from run_regime_management_search import policies
from run_stop_architecture_search import load_context

from indicators.component_selection import ComponentGate, monthly_goal, snapshot
from indicators.domain import StrategyConfig, canonical_json, json_safe, stable_id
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
from indicators.storage import Store
from indicators.strategy_core import replay

OUT = Path("reports/nas100/signal-architecture")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    return {
        f"pivot{pivot}_{lifetime}": StrategyConfig(
            threshold=0,
            pivot_window=pivot,
            mss_expiry=6 if lifetime == "compact" else 12,
            sequence_expiry=15 if lifetime == "compact" else 30,
            zone_expiry=15 if lifetime == "compact" else 30,
        )
        for pivot, lifetime in itertools.product([1, 2, 3], ["default", "compact"])
    } | {
        "pivot2_wide": StrategyConfig(
            threshold=0, lookback=144, mss_expiry=24, sequence_expiry=60, zone_expiry=60
        ),
    }


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, original, series, spec = load_context()
    defs = definitions()
    gs = [
        ComponentGate(atoms)
        for atoms in [
            (),
            ("mss_full_body",),
            ("mss_full_body", "penetration"),
            ("mss_full_body", "mss_range"),
            ("local", "mss_full_body"),
        ]
    ]
    us = {
        k: v
        for k, v in universes().items()
        if k in ["cash_aligned", "cash_not_opposed", "extended_aligned", "extended_not_opposed"]
    }
    stops = [StopRule("structural"), StopRule("sweep", buffer_atr=0.2)]
    ps = {k: v for k, v in policies().items() if k in ["tp3_be", "tp5_bar7"]}
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    prefix = datetime(2022, 10, 6, 17, 20, tzinfo=UTC)
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_adaptive_exit_search.py"),
        Path("scripts/run_component_selection_search.py"),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
    ]
    implementation_hash = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        implementation_hash=implementation_hash,
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        definitions={k: asdict(v) for k, v in defs.items()},
        gates=[asdict(g) for g in gs],
        universes=us,
        stops=[asdict(s) for s in stops],
        policies=ps,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        prefix_cutoff=prefix,
        count=len(defs) * len(gs) * len(us) * len(stops) * len(ps),
        months=60,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        risk_fraction=0.01,
        max_floating_drawdown_pct=10,
        margin_rate=0.04,
        minimum_trades=160,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Viewed five-year history; architecture selected from prior results",
            "Original core retains price-plan geometry/RR restriction",
            "Current economics/margin/swap/barspread proxies",
            "Setup IDs scope to each definition; alternative accounts are never pooled",
        ],
    )
    write("search_space.json", declaration)
    with Store("data/processed/nas100-five-year.sqlite") as store:
        streams = [
            store.load_candles(symbol, timeframe)
            for symbol, timeframe in [
                ("NAS100", "M5"),
                ("NAS100", "H1"),
                ("SP500", "M5"),
                ("SP500", "H1"),
            ]
        ]
    families, audits = {}, []
    for name, config in defs.items():
        key = stable_id(
            source["source_hash"], implementation_hash, canonical_json(asdict(config)), prefix
        )
        path = OUT / f"replay_{name}.pkl"
        if path.exists():
            saved = pickle.loads(path.read_bytes())  # Internally generated local cache only.
            assert saved["key"] == key, "Replay cache hash mismatch"
            signals, events, audit = saved["signals"], saved["events"], saved["audit"]
        else:
            print("ARCHITECTURE_REPLAY_START", name, flush=True)
            signals, events = replay(*streams, config, spec, return_events=True)
            prefix_streams = [[b for b in bars if b.close_time <= prefix] for bars in streams]
            earlier = replay(*prefix_streams, config, spec)
            expected = [s for s in signals if s.inversion_time <= prefix]
            assert canonical_json(earlier) == canonical_json(expected), name
            audit = dict(
                definition=name,
                prefix_cutoff=prefix,
                prefix_setups=len(earlier),
                exact_prefix_parity=True,
                full_setups=len(signals),
                full_events=len(events),
            )
            path.write_bytes(
                pickle.dumps(dict(key=key, signals=signals, events=events, audit=audit))
            )
        selected = [s for s in signals if start <= s.inversion_time < end]
        assert len(selected) == len({s.setup_id for s in selected})
        if name == "pivot2_default":
            assert canonical_json(selected) == canonical_json(original), (
                "Default original full snapshot mismatch"
            )
            audit["original_cached_snapshot_parity"] = True
        families[name] = selected
        audits.append(audit)
        write(f"setups_{name}.json", selected)
        write(f"events_{name}.json", events)
        write("causality_audit.json", audits)
        print("ARCHITECTURE_SIGNALS", name, len(selected), audit["prefix_setups"], flush=True)
    prior = json.loads(Path("reports/nas100/component-selection/scoreboard.json").read_text())
    prior_by_config = {
        (
            tuple(r["config"]["gate"]["atoms"]),
            r["config"]["universe"],
            canonical_json(r["config"]["stop_rule"]),
            r["config"]["policy"],
        ): r
        for r in prior
    }
    board, detailed, frozen_populations = [], [], {}
    for name, signals in families.items():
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
        archives, execution = {}, []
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
            archives[(stop_ids[stop], policy, cost.name)] = archive
        write(f"execution_{name}.json", execution)
        for g, u, stop, policy in itertools.product(gs, us, stops, ps):
            config = dict(
                definition=name, gate=asdict(g), universe=u, stop_rule=asdict(stop), policy=policy
            )
            identity = stable_id("signal-architecture-v1", canonical_json(config))
            row = dict(candidate_id=identity, config=config)
            populations = {}
            for cost in costs:
                archive = archives[(stop_ids[stop], policy, cost.name)]
                eps = [
                    archive[s.setup_id]
                    for s in signals
                    if s.setup_id in members[(g.atoms, u)] and s.setup_id in archive
                ]
                populations[cost.name] = eps
                result = simulate_episodes(
                    eps, spec, start=start, end=end, margin_rate=0.04, keep_trades=False
                )
                row[cost.name] = result | dict(
                    acceptance=acceptance(result, 160, require_positive_r=True),
                    monthly_goal=monthly_goal(result["total_r"], 60),
                )
                if name == "pivot2_default":
                    reference = prior_by_config[(g.atoms, u, canonical_json(asdict(stop)), policy)]
                    assert (
                        result["execution_signature"] == reference[cost.name]["execution_signature"]
                    )
            row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
            row["requested_goal_historical_passed"] = row["historical_passed"] and all(
                row[c.name]["monthly_goal"]["passed"] for c in costs
            )
            board.append(row)
            if row["historical_passed"]:
                item = dict(candidate_id=identity, config=config)
                for cost in costs:
                    result = simulate_episodes(
                        populations[cost.name], spec, start=start, end=end, margin_rate=0.04
                    )
                    ts = result.pop("trades")
                    detail = measure(ts, start, end)
                    item[cost.name] = result | dict(
                        stability=detail,
                        stability_gate=stable_gate(result, detail),
                        monthly_goal=monthly_goal(result["total_r"], 60),
                    )
                item["provisional_stability_passed"] = all(
                    item[c.name]["stability_gate"]["passed"] for c in costs
                )
                detailed.append(item)
                frozen_populations[identity] = populations
        write("scoreboard_partial.json", board)
        print("ARCHITECTURE_BATCH", name, len(board), len(detailed), flush=True)
    assert len(board) == declaration["count"]
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("scoreboard.json", board)
    write("eligible_stability.json", detailed)
    shortlist, seen, trades = [], set(), []
    for row in detailed[:10] + [r for r in detailed if r["provisional_stability_passed"]]:
        signature = tuple(row[c.name]["execution_signature"] for c in costs)
        if signature in seen:
            continue
        seen.add(signature)
        shortlist.append(row)
        for cost in costs:
            result = simulate_episodes(
                frozen_populations[row["candidate_id"]][cost.name],
                spec,
                start=start,
                end=end,
                margin_rate=0.04,
            )
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    definition=row["config"]["definition"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                for t in result["trades"]
            )
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    ranked = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    review = dict(
        configs=len(board),
        historical_passers=len(detailed),
        stable_configs=sum(r["provisional_stability_passed"] for r in detailed),
        requested_goal_historical_passers=sum(r["requested_goal_historical_passed"] for r in board),
        maximum_reported_stress_r=ranked[0]["stress"]["total_r"],
        maximum_reported_r_per_month=ranked[0]["stress"]["total_r"] / 60,
        best_historical_pass_stress_r=detailed[0]["stress"]["total_r"] if detailed else None,
        best_historical_pass_candidate_id=detailed[0]["candidate_id"] if detailed else None,
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    print("ARCHITECTURE_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
