"""Declared default-TP2 conditional hold/defensive-BE accounts with fixed funded floor."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from run_adaptive_exit_search import stable_gate as prior_stable_gate
from run_daytrade_frequency import NY, frequency, market_days
from run_direct_ifvg_risk_search import COSTS
from run_stop_architecture_search import load_context

from indicators.direct_ifvg_context import features, permits
from indicators.domain import canonical_json, json_safe, stable_id
from indicators.funded_account_floor import acceptance, account_goals
from indicators.intraday_gate import in_window
from indicators.r_stability import measure
from indicators.research_search import Candidate, matches, simulate_episodes
from indicators.stop_architecture import StopRule, transform
from indicators.supported_tp2 import ManagementRule, build_episode

BASE = Path("reports/nas100/direct-ifvg-daytrade")
PRIOR = Path("reports/nas100/direct-ifvg-temporal-quality")
OUT = Path("reports/nas100/supported-tp2-fixed-floor")
WINDOWS = dict(cash=(570, 960), extended=(360, 960))
BODY = ["none", "body0.5", "body1"]


def definitions():
    routes = [ManagementRule(), ManagementRule(defensive_be=True)]
    routes += [
        ManagementRule(
            mode=mode,
            lookback=n,
            extended_target_r=target,
            lease_bars=lease,
            trail_lookback=trail,
            defensive_be=True,
        )
        for mode, n, target, lease, trail in itertools.product(
            ["breakout", "continuation_fvg", "either"], [6, 12], [3, 4, 5], [6, 12], [3, 7]
        )
    ]
    assert len(routes) == 74
    return routes


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def line(handle, value):
    handle.write(json.dumps(json_safe(value), ensure_ascii=False, allow_nan=False) + "\n")


def stability_gate(result, detail):
    # Preserve the reviewed non-risk stability rules; replace BOTH prior risk gates.
    prior = prior_stable_gate(
        result | dict(max_equity_drawdown_pct_upper=0, max_loss_from_initial_pct=0), detail
    )
    risk = acceptance(result)
    return dict(
        passed=prior["passed"] and risk["passed"],
        reasons=sorted(set(prior["reasons"] + risk["reasons"])),
        risk_measure="fixed_initial_equity_floor",
    )


def flags(row):
    row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in COSTS)
    row["both_cost_frequency_passed"] = all(row[c.name]["frequency_gate"]["passed"] for c in COSTS)
    row["combined_historical_passed"] = all(
        row[c.name]["combined_historical_gate"]["passed"] for c in COSTS
    )


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    base = json.loads((BASE / "search_space.json").read_text(encoding="utf-8"))
    prior = json.loads((PRIOR / "search_space.json").read_text(encoding="utf-8"))
    assert source["source_hash"] == base["source_hash"] == prior["source_hash"]
    for old in [base, prior]:
        for name, expected in old["implementation_files_sha256"].items():
            assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    cached = pickle.loads((BASE / "annotated_setups.pkl").read_bytes())
    assert cached["key"] == stable_id(
        base["source_hash"],
        base["implementation_hash"],
        base["source_setups_sha256"],
        datetime.fromisoformat(base["prefix_cutoff"]),
    )
    signals = cached["signals"]
    assert canonical_json(signals) == canonical_json(
        json.loads((BASE / "annotated_setups.json").read_text(encoding="utf-8"))
    )
    annotations_hash = hashlib.sha256(canonical_json(signals).encode()).hexdigest()
    assert annotations_hash == prior["source_annotation_sha256"]
    originals = {s.setup_id: features(s, series) for s in signals}
    assert originals == json.loads((BASE / "features.json").read_text(encoding="utf-8"))
    routes = definitions()
    stops = [StopRule("structural", multiple) for multiple in [1, 1.5, 2]]
    route_ids = {r: stable_id("supported-tp2-route-v1", canonical_json(asdict(r))) for r in routes}
    days = market_days(series.bars, start, end)
    assert len(days) == 1293
    files = (
        sorted(Path("src/indicators").glob("*.py"))
        + [Path(__file__)]
        + [
            Path("scripts", name)
            for name in [
                "run_adaptive_exit_search.py",
                "run_daytrade_frequency.py",
                "run_direct_ifvg_risk_search.py",
                "run_regime_management_search.py",
                "run_stop_architecture_search.py",
            ]
        ]
    )
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    write(
        "search_space.json",
        dict(
            declared_at=datetime.now(UTC),
            source_hash=source["source_hash"],
            start=start,
            end=end,
            months=60,
            observed_market_days=days,
            source_family="ifvg_observation",
            source_setups=len(signals),
            source_annotation_sha256=annotations_hash,
            annotation_reference=str(BASE),
            prior_reference=str(PRIOR),
            implementation_files_sha256=hashes,
            implementation_hash=hashlib.sha256(canonical_json(hashes).encode()).hexdigest(),
            routes=[dict(route_id=route_ids[r], **asdict(r)) for r in routes],
            stops=[asdict(s) for s in stops],
            body_rules=BODY,
            windows=WINDOWS,
            count=1332,
            fixed_tp2_control_count=36,
            costs=[asdict(c) for c in COSTS],
            swap=source["swap"],
            initial_equity=10000,
            risk_fraction=0.01,
            margin_rate=0.04,
            floor_fraction_initial_equity=0.9,
            peak_drawdown_diagnostic_only=True,
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=2,
            minimum_average_net_r_per_month=3,
            desired_average_net_r_per_month=5,
            target_contract="gross2R from actual entry/stop; extension only afterclosedsupport",
            support_preference="user requests breakout and continuationFVG comparison",
            retrospective=True,
            independently_validated=False,
            limitations=base["limitations"]
            + [
                "Fixed initial-equity floor supersedes previous peak-DD rejection",
                "10k research capital;100k example requires explicit cap/lot/margin replay",
                "Intrabar liquidation extrema are conservative bounds,notknownquotepaths",
                "Currentmargin/swap andOHLCspread proxies;holidayCFDhoursunverified",
                "Unsupported/ATRunavailable opportunities fall back to fixedTP2,noautomaticBE",
                "Entire history already viewed;causalreplay is not independentvalidation",
            ],
        ),
    )
    members = {
        (r, w): {
            s.setup_id
            for s in signals
            if permits(r, originals[s.setup_id])
            and matches(s, Candidate(h1="any"))
            and in_window(s.inversion_time, hours)
        }
        for r, (w, hours) in itertools.product(BODY, WINDOWS.items())
    }
    write(
        "signal_decisions.json",
        [dict(body_rule=r, window=w, setup_ids=sorted(ids)) for (r, w), ids in members.items()],
    )
    selected_ids = set().union(*members.values())
    selected = [s for s in signals if s.setup_id in selected_ids]
    board = []
    with (
        (OUT / "execution_decisions.jsonl").open("w", encoding="utf-8") as execution,
        (OUT / "management_decisions.jsonl").open("w", encoding="utf-8") as management,
    ):
        for stop in stops:
            shaped, missing = {}, {}
            for s in selected:
                try:
                    shaped[s.setup_id] = transform(s, series, spec, stop)
                except ValueError as error:
                    missing[s.setup_id] = str(error)
            for route in routes:
                rows = {}
                for body, window in members:
                    config = dict(
                        stop_rule=asdict(stop),
                        management_rule=asdict(route),
                        route_id=route_ids[route],
                        body_rule=body,
                        window=window,
                        h1="any",
                        entry_rule="immediate",
                    )
                    rows[(body, window)] = dict(
                        candidate_id=stable_id(
                            "supported-tp2-candidate-v1", canonical_json(config)
                        ),
                        config=config,
                    )
                for cost in COSTS:
                    episodes = []
                    for s in selected:
                        if s.setup_id in missing:
                            ep, reason = None, missing[s.setup_id]
                        else:
                            ep = build_episode(
                                shaped[s.setup_id], series, spec, cost, route, source["swap"]
                            )
                            reason = None if ep is not None else "entry_or_deadline_not_executable"
                        line(
                            execution,
                            dict(
                                setup_id=s.setup_id,
                                stop_rule=asdict(stop),
                                route_id=route_ids[route],
                                cost_scenario=cost.name,
                                executable=ep is not None,
                                reason=reason,
                            ),
                        )
                        if ep is not None:
                            episodes.append(ep)
                            line(
                                management,
                                dict(
                                    setup_id=s.setup_id,
                                    stop_rule=asdict(stop),
                                    route_id=route_ids[route],
                                    cost_scenario=cost.name,
                                    entry_time=ep["entry_time"],
                                    exit_time=ep["exit_time"],
                                    initial_target=ep["initial_target"],
                                    final_target=ep["final_target"],
                                    management_updates=ep["management_updates"],
                                    stop_updates=ep["stop_updates"],
                                ),
                            )
                    for key, row in rows.items():
                        allowed = [ep for ep in episodes if ep["setup"].setup_id in members[key]]
                        result = simulate_episodes(
                            allowed, spec, start=start, end=end, margin_rate=0.04, keep_trades=False
                        )
                        row[cost.name] = result | account_goals(result, len(days), 60)
                for row in rows.values():
                    flags(row)
                    board.append(row)
                print("SUPPORTED_TP2_BATCH", len(board), 1332, flush=True)
            write("scoreboard_partial.json", board)
    assert len(board) == 1332
    write("scoreboard.json", board)
    controls = [r for r in board if r["config"]["management_rule"]["mode"] == "none"]
    assert len(controls) == 36
    write("controls.json", controls)
    ranked = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    enough = [r for r in ranked if r["both_cost_frequency_passed"]]
    passers = [r for r in ranked if r["historical_passed"]]
    proposed = (
        ranked[:3]
        + enough[:4]
        + passers
        + sorted(board, key=lambda r: r["stress"]["max_loss_from_initial_pct"])[:2]
        + sorted(enough, key=lambda r: r["stress"]["max_loss_from_initial_pct"])[:2]
    )
    proposed += [max(controls, key=lambda r: r["stress"]["total_r"])]
    proposed = list({r["candidate_id"]: r for r in proposed}.values())
    shortlist, eligible, trades, seen = [], [], [], set()
    for row in proposed:
        cfg = row["config"]
        stop, route = StopRule(**cfg["stop_rule"]), ManagementRule(**cfg["management_rule"])
        item = dict(
            candidate_id=row["candidate_id"],
            config=cfg,
            combined_historical_passed=row["combined_historical_passed"],
        )
        pair = tuple(row[c.name]["execution_signature"] for c in COSTS)
        save = pair not in seen
        seen.add(pair)
        ids = members[(cfg["body_rule"], cfg["window"])]
        for cost in COSTS:
            eps = []
            for s in signals:
                if s.setup_id not in ids:
                    continue
                try:
                    ep = build_episode(
                        transform(s, series, spec, stop), series, spec, cost, route, source["swap"]
                    )
                except ValueError:
                    ep = None
                if ep is not None:
                    eps.append(ep)
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            keep = [
                t for t in ts if t["entry_time"].astimezone(NY).date().isoformat() in days[1:-1]
            ]
            item[cost.name] = (
                result
                | account_goals(result, len(days), 60)
                | dict(
                    stability=detail,
                    stability_gate=stability_gate(result, detail),
                    frequency=frequency(ts, days),
                    endpoint_exclusion_frequency=frequency(keep, days[1:-1]),
                )
            )
            if save:
                by_id = {ep["setup"].setup_id: ep for ep in eps}
                trades.extend(
                    t
                    | dict(
                        candidate_id=row["candidate_id"],
                        management_updates=by_id[t["setup_id"]]["management_updates"],
                        initial_target=by_id[t["setup_id"]]["initial_target"],
                        final_target=by_id[t["setup_id"]]["final_target"],
                        trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                    )
                    for t in ts
                )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in COSTS
        )
        if row["historical_passed"]:
            eligible.append(item)
        if save:
            shortlist.append(item)
    assert len(trades) == len({t["trade_id"] for t in trades})
    write("eligible_stability.json", eligible)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    review = dict(
        configs=len(board),
        controls=len(controls),
        historical_passers=len(passers),
        stable_configs=sum(r["provisional_stability_passed"] for r in eligible),
        both_cost_frequency_passers=len(enough),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        distinct_paired_account_paths=len(
            {tuple(r[c.name]["execution_signature"] for c in COSTS) for r in board}
        ),
        maximum_stress_r_per_month=ranked[0]["stress"]["total_r"] / 60,
        shortlist_paths=len(shortlist),
        shortlist_trades=len(trades),
        risk_measure="fixed_initial_equity_floor",
        initial_equity=10000,
    )
    write("goal_review.json", review)
    print("SUPPORTED_TP2_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
