"""Closed, entry-known economics gates on the direct IFVG daytrade source."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate
from run_daytrade_frequency import frequency, market_days
from run_direct_ifvg_risk_search import COSTS, definitions, population
from run_stop_architecture_search import load_context

from indicators.component_selection import monthly_goal
from indicators.direct_ifvg_context import features, permits
from indicators.direct_ifvg_economics import decision, snapshot_known
from indicators.domain import canonical_json, json_safe, stable_id
from indicators.entry_economics import EconomicsGate
from indicators.intraday_gate import in_window
from indicators.r_stability import measure
from indicators.research_search import (
    Candidate,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.stop_architecture import transform

BASE = Path("reports/nas100/direct-ifvg-daytrade")
PRIOR = Path("reports/nas100/direct-ifvg-risk-architecture")
OUT = Path("reports/nas100/direct-ifvg-economics")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    old = json.loads((BASE / "search_space.json").read_text(encoding="utf-8"))
    risk_space = json.loads((PRIOR / "search_space.json").read_text(encoding="utf-8"))
    assert source["source_hash"] == old["source_hash"] == risk_space["source_hash"]
    for space in [old, risk_space]:
        for name, expected in space["implementation_files_sha256"].items():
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
    assert (
        hashlib.sha256(canonical_json(signals).encode()).hexdigest()
        == risk_space["source_annotation_sha256"]
    )
    body_features = {s.setup_id: features(s, series) for s in signals}
    assert body_features == json.loads((BASE / "features.json").read_text(encoding="utf-8"))
    rules, windows = ["none", "body0.5", "body1"], dict(cash=(570, 960), extended=(360, 960))
    stops, exits = definitions()
    stops = [s for s in stops if s.mode == "structural"]
    exits = {k: v for k, v in exits.items() if k in ("tp3_be0.5", "tp5_bar7")}
    gates = [
        EconomicsGate(maximum_friction_r=f, minimum_volatility_ratio=v)
        for f, v in itertools.product([None, 0.1, 0.15, 0.2, 0.3, 0.4], [None, 0.75, 1, 1.25])
    ]
    gate_ids = {g: stable_id("entry-economics-v1", canonical_json(asdict(g))) for g in gates}
    stop_ids = {s: stable_id("stop-geometry-v1", canonical_json(asdict(s))) for s in stops}
    days = market_days(series.bars, start, end)
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_direct_ifvg_risk_search.py"),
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
        source_annotation_sha256=risk_space["source_annotation_sha256"],
        annotation_reference=str(BASE),
        annotation_reference_implementation_hash=old["implementation_hash"],
        prior_account_reference=str(PRIOR),
        prior_account_implementation_hash=risk_space["implementation_hash"],
        implementation_files_sha256=file_hashes,
        implementation_hash=hashlib.sha256(canonical_json(file_hashes).encode()).hexdigest(),
        rules=rules,
        windows=windows,
        h1="any",
        stops=[asdict(s) for s in stops],
        economics_gates=[dict(gate_id=gate_ids[g], **asdict(g)) for g in gates],
        policies=exits,
        costs=[asdict(c) for c in COSTS],
        swap=source["swap"],
        margin_rate=0.04,
        months=60,
        observed_market_days=days,
        count=864,
        reference_control_count=36,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_average_trades_per_day=1,
        maximum_average_trades_per_day=2,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        retrospective=True,
        independently_validated=False,
        feature_contract="Transformed signed stop, next opening bid, prior completed spread; "
        "TR12/TR72 closed context, no unresolved gaps in72requiredranges; "
        "noneconomics preserves raw base permission even when features unavailable",
        limitations=old["limitations"],
    )
    assert len(gates) * len(rules) * len(windows) * len(stops) * len(exits) == 864
    write("search_space.json", declaration)
    base_members = {
        (r, w): {
            s.setup_id
            for s in signals
            if permits(r, body_features[s.setup_id])
            and matches(s, Candidate(h1="any"))
            and in_window(s.inversion_time, hours)
        }
        for r, (w, hours) in itertools.product(rules, windows.items())
    }
    union = set().union(*base_members.values())
    selected = [s for s in signals if s.setup_id in union]
    members, decisions, feature_ledger = {}, [], []
    for stop in stops:
        values_by_id = {}
        for s in signals:
            try:
                shaped = transform(s, series, spec, stop)
                values, reason = snapshot_known(shaped, series, spec)
            except ValueError as error:
                values, reason = None, str(error)
            values_by_id[s.setup_id] = (values, reason)
            feature_ledger.append(
                dict(
                    setup_id=s.setup_id,
                    stop_id=stop_ids[stop],
                    values=values,
                    available=values is not None,
                    unavailable_reason=reason,
                )
            )
        for gate in gates:
            permitted = set()
            for s in selected:
                values, cause = values_by_id[s.setup_id]
                check = decision(gate, values, cause)
                decisions.append(
                    dict(
                        setup_id=s.setup_id, stop_id=stop_ids[stop], gate_id=gate_ids[gate], **check
                    )
                )
                if check["allowed"]:
                    permitted.add(s.setup_id)
            for r, w in base_members:
                members[(stop_ids[stop], gate_ids[gate], r, w)] = base_members[(r, w)] & permitted
    write("economics_features.json", feature_ledger)
    write("economics_decisions.json", decisions)
    write(
        "signal_decisions.json",
        [
            dict(stop_id=s, gate_id=g, rule=r, window=w, setup_ids=sorted(ids))
            for (s, g, r, w), ids in members.items()
        ],
    )
    board = []
    with (OUT / "execution_decisions.jsonl").open("w", encoding="utf-8") as ledger:
        for stop, (policy, management) in itertools.product(stops, exits.items()):
            rows = {}
            for gate, rule, window in itertools.product(gates, rules, windows):
                key = (stop_ids[stop], gate_ids[gate], rule, window)
                cfg = dict(
                    rule=rule,
                    window=window,
                    h1="any",
                    stop_rule=asdict(stop),
                    economics_gate=asdict(gate),
                    policy=policy,
                    **management,
                )
                rows[key] = dict(
                    candidate_id=stable_id("direct-ifvg-economics-v1", canonical_json(cfg)),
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
                    ledger.write(
                        json.dumps(
                            dict(
                                setup_id=s.setup_id,
                                stop_id=stop_ids[stop],
                                policy=policy,
                                cost_scenario=cost.name,
                                executable=ep is not None,
                                reason=reason,
                            ),
                            ensure_ascii=False,
                            allow_nan=False,
                        )
                        + "\n"
                    )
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
            print("DIRECT_ECONOMICS_BATCH", len(board), 864, flush=True)
    assert len(board) == 864
    controls = []
    old_board = json.loads((PRIOR / "scoreboard.json").read_text(encoding="utf-8"))
    for row in board:
        if any(v is not None for v in row["config"]["economics_gate"].values()):
            continue
        cfg = {k: v for k, v in row["config"].items() if k != "economics_gate"}
        reference = next(r for r in old_board if r["config"] == cfg)
        for cost in COSTS:
            assert (
                row[cost.name]["execution_signature"] == reference[cost.name]["execution_signature"]
            )
        controls.append(
            row
            | dict(reference_candidate_id=reference["candidate_id"], exact_prior_fingerprints=True)
        )
    assert len(controls) == 36
    write("controls.json", controls)
    write("scoreboard.json", board)
    by_r = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    by_frequency = [r for r in by_r if r["both_cost_frequency_passed"]]
    old_passers = [r for r in by_r if r["historical_passed"]]
    by_dd = sorted(board, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])
    proposed = by_r[:3] + by_frequency[:5] + by_dd[:2] + old_passers
    proposed += sorted(
        [r for r in board if r["both_cost_frequency_passed"]],
        key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"],
    )[:2]
    contenders = list({r["candidate_id"]: r for r in proposed}.values())
    shortlist, eligible, trades, seen = [], [], [], set()
    for row in contenders:
        cfg = row["config"]
        item = dict(candidate_id=row["candidate_id"], config=cfg)
        pair = tuple(row[c.name]["execution_signature"] for c in COSTS)
        save_path = pair not in seen
        seen.add(pair)
        key = (
            stable_id("stop-geometry-v1", canonical_json(cfg["stop_rule"])),
            stable_id("entry-economics-v1", canonical_json(cfg["economics_gate"])),
            cfg["rule"],
            cfg["window"],
        )
        ss = [s for s in signals if s.setup_id in members[key]]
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
        reference_controls=len(controls),
        source_setups=len(signals),
        historical_passers=len(old_passers),
        stable_configs=sum(r["provisional_stability_passed"] for r in eligible),
        both_cost_frequency_passers=len(by_frequency),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        maximum_reported_stress_r=by_r[0]["stress"]["total_r"],
        maximum_reported_r_per_month=by_r[0]["stress"]["total_r"] / 60,
        best_frequency_pass_stress_r=by_frequency[0]["stress"]["total_r"] if by_frequency else None,
        minimum_stress_drawdown_pct=by_dd[0]["stress"]["max_equity_drawdown_pct_upper"],
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    print("DIRECT_ECONOMICS_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
