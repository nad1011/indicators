"""Declared stop/exit alternatives on the independently audited direct IFVG stream."""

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
from run_stop_architecture_search import load_context

from indicators.component_selection import monthly_goal
from indicators.direct_ifvg_context import features, permits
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

BASE = Path("reports/nas100/direct-ifvg-daytrade")
OUT = Path("reports/nas100/direct-ifvg-risk-architecture")
COSTS = [
    Costs("historical_spread", use_historical_spread=True),
    Costs("stress", 2, 1, use_historical_spread=True),
]


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def definitions():
    exits = {}
    for target, be in itertools.product([2, 3], [None, 0.5, 1]):
        name = f"tp{target}_be{be}"
        exits[name] = dict(
            target_r=target,
            exit_rule=asdict(ExitRule(hours=24, flat_hour=16, breakeven_r=be)),
        )
    exits |= {k: v for k, v in policies().items() if k in ("tp5_bar3", "tp5_bar7")}
    for hours in [1, 2]:
        exits[f"tp3_be0.5_hours{hours}"] = dict(
            target_r=3,
            exit_rule=asdict(ExitRule(hours=hours, flat_hour=16, breakeven_r=0.5)),
        )
    stops = [StopRule("structural", m) for m in [1, 1.5, 2]]
    stops += [StopRule("atr", m) for m in [0.75, 1, 1.5, 2]]
    assert len(exits) == 10 and len(stops) == 7
    return stops, exits


def population(signals, series, spec, source, config, cost):
    episodes = []
    stop = StopRule(**config["stop_rule"])
    for s in signals:
        try:
            shaped = retarget(transform(s, series, spec, stop), config["target_r"], spec)
            ep = build_episode(
                shaped, series, spec, cost, ExitRule(**config["exit_rule"]), source["swap"]
            )
        except ValueError:
            ep = None
        if ep is not None:
            episodes.append(ep)
    return episodes


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    old = json.loads((BASE / "search_space.json").read_text(encoding="utf-8"))
    assert source["source_hash"] == old["source_hash"]
    for name, expected in old["implementation_files_sha256"].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    cached = pickle.loads((BASE / "annotated_setups.pkl").read_bytes())
    assert cached["key"] == stable_id(
        old["source_hash"],
        old["implementation_hash"],
        old["source_setups_sha256"],
        datetime.fromisoformat(old["prefix_cutoff"]),
    )
    signals = cached["signals"]
    exported = json.loads((BASE / "annotated_setups.json").read_text(encoding="utf-8"))
    assert canonical_json(signals) == canonical_json(exported)
    feature_map = {s.setup_id: features(s, series) for s in signals}
    assert feature_map == json.loads((BASE / "features.json").read_text(encoding="utf-8"))
    rules = ["none", "body0.5", "body1"]
    windows = dict(cash=(570, 960), extended=(360, 960))
    stops, exits = definitions()
    days = market_days(series.bars, start, end)
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_direct_ifvg_daytrade_search.py"),
        Path("scripts/run_adaptive_exit_search.py"),
        Path("scripts/run_daytrade_frequency.py"),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
    ]
    file_hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    declaration = dict(
        declared_at=datetime.now(UTC),
        source_hash=source["source_hash"],
        start=start,
        end=end,
        source_family="ifvg_observation",
        source_setups=len(signals),
        source_annotation_sha256=hashlib.sha256(canonical_json(signals).encode()).hexdigest(),
        annotation_reference=str(BASE),
        annotation_reference_implementation_hash=old["implementation_hash"],
        annotation_source_cache_key=cached["key"],
        annotation_audit=cached["audit"],
        implementation_files_sha256=file_hashes,
        implementation_hash=hashlib.sha256(canonical_json(file_hashes).encode()).hexdigest(),
        rules=rules,
        windows=windows,
        h1="any",
        stops=[asdict(s) for s in stops],
        policies=exits,
        costs=[asdict(c) for c in COSTS],
        swap=source["swap"],
        margin_rate=0.04,
        months=60,
        observed_market_days=days,
        count=420,
        control_count=2,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_average_trades_per_day=1,
        maximum_average_trades_per_day=2,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        retrospective=True,
        independently_validated=False,
        limitations=old["limitations"],
    )
    write("search_space.json", declaration)
    members = {
        (rule, window): {
            s.setup_id
            for s in signals
            if permits(rule, feature_map[s.setup_id])
            and matches(s, Candidate(h1="any"))
            and in_window(s.inversion_time, hours)
        }
        for rule, (window, hours) in itertools.product(rules, windows.items())
    }
    write(
        "signal_decisions.json",
        [dict(rule=r, window=w, setup_ids=sorted(ids)) for (r, w), ids in members.items()],
    )
    union = set().union(*members.values())
    selected = [s for s in signals if s.setup_id in union]
    board, eligible = [], []
    with (OUT / "execution_decisions.jsonl").open("w", encoding="utf-8") as ledger:
        for stop, (policy, management) in itertools.product(stops, exits.items()):
            rows = {}
            for rule, window in members:
                cfg = dict(
                    rule=rule,
                    window=window,
                    h1="any",
                    stop_rule=asdict(stop),
                    policy=policy,
                    **management,
                )
                rows[(rule, window)] = dict(
                    candidate_id=stable_id("direct-ifvg-risk-v1", canonical_json(cfg)),
                    config=cfg,
                )
            for cost in COSTS:
                archive = {}
                for s in selected:
                    reason = None
                    try:
                        shaped = retarget(
                            transform(s, series, spec, stop), management["target_r"], spec
                        )
                        ep = build_episode(
                            shaped,
                            series,
                            spec,
                            cost,
                            ExitRule(**management["exit_rule"]),
                            source["swap"],
                        )
                        if ep is None:
                            reason = "entry_RR_or_deadline_not_executable"
                    except ValueError as error:
                        ep, reason = None, str(error)
                    event = dict(
                        setup_id=s.setup_id,
                        stop_rule=asdict(stop),
                        policy=policy,
                        cost_scenario=cost.name,
                        executable=ep is not None,
                        reason=reason,
                    )
                    ledger.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
                    if ep is not None:
                        archive[s.setup_id] = ep
                for key, row in rows.items():
                    eps = [
                        archive[s.setup_id]
                        for s in selected
                        if s.setup_id in members[key] and s.setup_id in archive
                    ]
                    result = simulate_episodes(
                        eps, spec, start=start, end=end, margin_rate=0.04, keep_trades=False
                    )
                    average = result["trade_count"] / len(days)
                    result |= dict(
                        acceptance=acceptance(result, 160, require_positive_r=True),
                        monthly_goal=monthly_goal(result["total_r"], 60),
                        frequency_gate=dict(
                            average_trades_per_market_day=average, passed=1 <= average <= 2
                        ),
                    )
                    result["combined_historical_gate"] = dict(
                        passed=all(
                            result[k]["passed"]
                            for k in ["acceptance", "monthly_goal", "frequency_gate"]
                        )
                    )
                    row[cost.name] = result
            for row in rows.values():
                row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in COSTS)
                row["both_cost_frequency_passed"] = all(
                    row[c.name]["frequency_gate"]["passed"] for c in COSTS
                )
                row["combined_historical_passed"] = all(
                    row[c.name]["combined_historical_gate"]["passed"] for c in COSTS
                )
                board.append(row)
            print("DIRECT_RISK_BATCH", len(board), 420, flush=True)
    assert len(board) == 420
    controls = []
    previous = json.loads((BASE / "scoreboard.json").read_text(encoding="utf-8"))
    for window in windows:
        row = next(
            r
            for r in board
            if r["config"]["rule"] == "body1"
            and r["config"]["window"] == window
            and r["config"]["policy"] == "tp5_bar7"
            and r["config"]["stop_rule"] == asdict(StopRule("structural"))
        )
        reference = next(
            r
            for r in previous
            if r["config"]
            == dict(
                rule="body1",
                window=window,
                h1="any",
                stop_rule=asdict(StopRule("structural")),
                policy="tp5_bar7",
                control=False,
            )
        )
        for cost in COSTS:
            assert (
                row[cost.name]["execution_signature"] == reference[cost.name]["execution_signature"]
            )
        controls.append(
            row
            | dict(reference_candidate_id=reference["candidate_id"], exact_prior_fingerprints=True)
        )
    write("controls.json", controls)
    write("scoreboard.json", board)
    by_r = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    by_frequency = [r for r in by_r if r["both_cost_frequency_passed"]]
    by_count = sorted(board, key=lambda r: r["stress"]["trade_count"], reverse=True)
    old_passers = [r for r in by_r if r["historical_passed"]]
    proposed = by_r[:3] + by_frequency[:5] + by_count[:2] + old_passers + controls
    contenders = list({r["candidate_id"]: r for r in proposed}.values())
    shortlist, trades, seen = [], [], set()
    for row in contenders:
        cfg = row["config"]
        item = dict(candidate_id=row["candidate_id"], config=cfg)
        pair = tuple(row[c.name]["execution_signature"] for c in COSTS)
        save_path = pair not in seen
        seen.add(pair)
        ss = [s for s in signals if s.setup_id in members[(cfg["rule"], cfg["window"])]]
        for cost in COSTS:
            eps = population(ss, series, spec, source, cfg, cost)
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail,
                stability_gate=stable_gate(result, detail),
                acceptance=row[cost.name]["acceptance"],
                monthly_goal=row[cost.name]["monthly_goal"],
                frequency=frequency(ts, days),
                combined_historical_gate=row[cost.name]["combined_historical_gate"],
            )
            if save_path:
                trades.extend(
                    t
                    | dict(
                        candidate_id=row["candidate_id"],
                        trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                    )
                    for t in ts
                )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in COSTS
        )
        if row["historical_passed"]:
            eligible.append(item)
        if save_path:
            shortlist.append(item)
    assert len(trades) == len({t["trade_id"] for t in trades})
    write("eligible_stability.json", eligible)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    review = dict(
        configs=len(board),
        controls=len(controls),
        source_setups=len(signals),
        historical_passers=len(old_passers),
        stable_configs=sum(r["provisional_stability_passed"] for r in eligible),
        both_cost_frequency_passers=len(by_frequency),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        maximum_reported_stress_r=by_r[0]["stress"]["total_r"],
        maximum_reported_r_per_month=by_r[0]["stress"]["total_r"] / 60,
        best_frequency_pass_stress_r=by_frequency[0]["stress"]["total_r"] if by_frequency else None,
        maximum_stress_trade_count=by_count[0]["stress"]["trade_count"],
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    print("DIRECT_RISK_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
