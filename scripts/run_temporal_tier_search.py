"""Quarterly purged expected-R forecast replay on already-viewed MT5 history."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store
from indicators.temporal_tiers import fit_temporal_ridge, forecast_window
from indicators.tier_calibration import entry_features, opportunity_rows


def write(folder, name, value):
    (folder / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    out = Path("reports/nas100/temporal-tiers")
    out.mkdir(exist_ok=True)
    cache = Path("data/processed/nas100-five-year.sqlite")
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    evaluation = datetime(2023, 4, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", f).read_bytes()
            for f in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    cached = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    assert cached["key"] == source_hash + signal_hash
    old = Path("reports/nas100/adaptive-exits-reviewed")
    assert json.loads((old / "search_space.json").read_text())["source_hash"] == source_hash
    assert json.loads((old / "data_quality.json").read_text())["passed"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    snapshot = json.loads(cache.with_suffix(".acquisition.json").read_text())["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    policies = [
        ("tp3_be", 3, ExitRule(hours=24, flat_hour=16, breakeven_r=0.5)),
        (
            "tp4_bar5",
            4,
            ExitRule(
                hours=24,
                flat_hour=16,
                breakeven_r=0.5,
                trail_mode="bars",
                trail_activation_r=1,
                trail_lookback=5,
                trail_distance=0.1,
            ),
        ),
        (
            "tp5_bar7",
            5,
            ExitRule(
                hours=24,
                flat_hour=16,
                breakeven_r=0.5,
                trail_mode="bars",
                trail_activation_r=1,
                trail_lookback=7,
                trail_distance=0.05,
            ),
        ),
    ]
    windows = [12, 24, None]
    penalties = [10, 100, 1000]
    rules = ["all", "B_plus", "A_plus", "S_only", "r0", "r01", "r02"]
    universes = [Candidate(), Candidate(h1="aligned"), Candidate(session="NY_cash", h1="aligned")]
    boundaries = list(pd.date_range(evaluation, end, freq=pd.DateOffset(months=3)))
    if boundaries[-1].to_pydatetime() != end:
        boundaries.append(pd.Timestamp(end))
    declaration = dict(
        retrospective=True,
        independently_validated=False,
        phase="quarterly_purged_causal_replay",
        start=start,
        evaluation_start=evaluation,
        end=end,
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        count=567,
        control_count=9,
        risk_fraction=0.01,
        max_drawdown_pct=10,
        policies=[dict(name=n, target_r=t, exit_rule=asdict(r)) for n, t, r in policies],
        windows=windows,
        penalties=penalties,
        selection_rules=rules,
        universes=[asdict(c) for c in universes],
        embargo_hours=24,
        minimum_training=100,
        model_schedule=boundaries,
        costs=costs,
        swap=swap,
        limitations=[
            "Full source history previously inspected; not untouched validation",
            "Opening-bar spread is an execution-cost proxy, not a verified quote",
            "Historical margin/swap snapshot proxies",
            "Models are expectedR, not win probability",
        ],
    )
    write(out, "search_space.json", declaration)
    all_models = {}
    forecasts = []
    rejections = []
    board = []
    controls = []
    archives = {}
    ids_by_universe = [{s.setup_id for s in signals if matches(s, c)} for c in universes]
    for policy, target, exit_rule in policies:
        episodes = {
            cost.name: [
                ep
                for s in signals
                if (
                    ep := build_episode(
                        retarget(s, target, spec), series, spec, cost, exit_rule, swap
                    )
                )
            ]
            for cost in costs
        }
        stress_by_id = {ep["setup"].setup_id: ep for ep in episodes["stress"]}
        for cost in costs:
            executable = {ep["setup"].setup_id for ep in episodes[cost.name]}
            rejections.extend(
                dict(
                    policy=policy,
                    cost_scenario=cost.name,
                    setup_id=s.setup_id,
                    reason="entry_RR_or_deadline_not_executable",
                )
                for s in signals
                if s.setup_id not in executable
            )
        opportunities, skipped = opportunity_rows(
            episodes["stress"], spec, start, end, return_skipped=True
        )
        rejections.extend(dict(t, policy=policy) for t in skipped)
        observations = []
        for t in opportunities:
            ep = stress_by_id[t["setup_id"]]
            try:
                features = entry_features(ep["setup"], series, spec)
            except ValueError as error:
                rejections.append(dict(policy=policy, setup_id=t["setup_id"], reason=str(error)))
                continue
            observations.append(t | dict(deadline=ep["deadline"], features=features))
        feature_signals = [retarget(s, target, spec) for s in signals]
        trainable = [r for r in observations if not r["outcome_uncertain"]]
        for months, penalty in itertools.product(windows, penalties):
            predictions = {}
            for left, right in zip(boundaries[:-1], boundaries[1:], strict=True):
                decision = left.to_pydatetime()
                try:
                    model = fit_temporal_ridge(trainable, decision, penalty, months)
                except ValueError as error:
                    rejections.append(
                        dict(
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            decision_time=decision,
                            reason=str(error),
                        )
                    )
                    continue
                model_id = stable_id("temporal-tier-model-v1", policy, months, penalty, decision)
                all_models[model_id] = model | dict(policy=policy)
                unavailable = []
                current_predictions = forecast_window(
                    model,
                    feature_signals,
                    series,
                    spec,
                    decision,
                    right.to_pydatetime(),
                    rejected=unavailable,
                )
                rejections.extend(r | dict(policy=policy, model_id=model_id) for r in unavailable)
                current = [s for s in signals if s.setup_id in current_predictions]
                for s in current:
                    forecast = current_predictions[s.setup_id] | dict(model_id=model_id)
                    predictions[s.setup_id] = forecast
                    forecasts.append(
                        forecast
                        | dict(
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            setup_id=s.setup_id,
                            signal_time=s.inversion_time,
                            original_tier=s.tier,
                            original_score=s.total,
                        )
                    )
            for choice, (candidate, member) in itertools.product(
                rules, zip(universes, ids_by_universe, strict=True)
            ):

                def qualifies(identity, predictions=predictions, choice=choice):
                    if identity not in predictions:
                        return False
                    p = predictions[identity]
                    return (
                        choice == "all"
                        or choice == "B_plus"
                        and p["calibrated_tier"] in ["S", "A", "B"]
                        or choice == "A_plus"
                        and p["calibrated_tier"] in ["S", "A"]
                        or choice == "S_only"
                        and p["calibrated_tier"] == "S"
                        or choice == "r0"
                        and p["predicted_r"] >= 0
                        or choice == "r01"
                        and p["predicted_r"] >= 0.1
                        or choice == "r02"
                        and p["predicted_r"] >= 0.2
                    )

                conf = dict(
                    policy=policy,
                    target_r=target,
                    exit_rule=asdict(exit_rule),
                    training_months=months,
                    penalty=penalty,
                    selection_rule=choice,
                    filter=asdict(candidate),
                )
                row = dict(
                    candidate_id=stable_id("temporal-tier-candidate-v1", canonical_json(conf)),
                    config=conf,
                )
                selected = {
                    cost.name: [
                        ep
                        for ep in episodes[cost.name]
                        if ep["setup"].setup_id in member and qualifies(ep["setup"].setup_id)
                    ]
                    for cost in costs
                }
                for cost in costs:
                    row[cost.name] = simulate_episodes(
                        selected[cost.name],
                        spec,
                        start=evaluation,
                        end=end,
                        margin_rate=0.04,
                        keep_trades=False,
                    )
                row["historical_passed"] = all(
                    acceptance(row[c.name], 160, require_positive_r=True)["passed"] for c in costs
                )
                board.append(row)
                archives[row["candidate_id"]] = (selected, predictions)
        for threshold in [0, 55, 65]:
            candidate = Candidate(
                threshold=threshold, session="NY_cash", h1="aligned", smt="no_bonus"
            )
            conf = dict(
                policy=policy,
                target_r=target,
                exit_rule=asdict(exit_rule),
                filter=asdict(candidate),
            )
            row = dict(
                candidate_id=stable_id("temporal-control-v1", canonical_json(conf)), config=conf
            )
            selected = {
                cost.name: [ep for ep in episodes[cost.name] if matches(ep["setup"], candidate)]
                for cost in costs
            }
            for cost in costs:
                row[cost.name] = simulate_episodes(
                    selected[cost.name],
                    spec,
                    start=evaluation,
                    end=end,
                    margin_rate=0.04,
                    keep_trades=False,
                )
            row["historical_passed"] = all(
                acceptance(row[c.name], 160, require_positive_r=True)["passed"] for c in costs
            )
            controls.append(row)
            archives[row["candidate_id"]] = (selected, {})
        # Independent opportunity audit joins forecasts with labels only AFTER all fitting.
        labels = {t["setup_id"]: t for t in observations}
        audit = []
        for months, penalty in itertools.product(windows, penalties):
            cohort = [
                f
                for f in forecasts
                if f["policy"] == policy
                and f["training_months"] == months
                and f["penalty"] == penalty
            ]
            for label_type in ["original_tier", "calibrated_tier"]:
                for tier in ["S", "A", "B", "C"]:
                    group = [
                        labels[f["setup_id"]]
                        for f in cohort
                        if f[label_type] == tier
                        and f["setup_id"] in labels
                        and not labels[f["setup_id"]]["outcome_uncertain"]
                    ]
                    values = np.asarray([t["net_r"] for t in group])
                    audit.append(
                        dict(
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            label_type=label_type,
                            tier=tier,
                            count=len(group),
                            forecast_count=sum(f[label_type] == tier for f in cohort),
                            win_rate=float(np.mean(values > 0)) if len(values) else None,
                            mean_r=float(values.mean()) if len(values) else None,
                        )
                    )
        write(out, f"{policy}_tier_audit.json", audit)
        write(out, f"{policy}_opportunities.json", observations)
        print(
            "TEMPORAL_POLICY", policy, "models", len(all_models), "configs", len(board), flush=True
        )
    write(out, "models.json", all_models)
    write(out, "forecasts.json", forecasts)
    write(out, "rejected.json", rejections)
    write(out, "scoreboard.json", board)
    write(out, "controls.json", controls)
    eligible = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write(out, "eligible.json", eligible)
    shortlist = (
        eligible[:20] or sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)[:5]
    ) + controls
    detailed = []
    trades = []
    for row in shortlist:
        selected, predictions = archives[row["candidate_id"]]
        item = dict(
            candidate_id=row["candidate_id"],
            config=row["config"],
            historical_passed=row["historical_passed"],
        )
        for cost in costs:
            result = simulate_episodes(
                selected[cost.name], spec, start=evaluation, end=end, margin_rate=0.04
            )
            ts = result.pop("trades")
            item[cost.name] = result | dict(stability=measure(ts, evaluation, end))
            for t in ts:
                t.update(
                    candidate_id=row["candidate_id"],
                    original_tier=t["tier"],
                    original_score=t["total"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                t.update(predictions.get(t["setup_id"], {}))
                trades.append(t)
        detailed.append(item)
    write(out, "shortlist.json", detailed)
    write(out, "shortlist_trades.json", trades)
    print(
        "TEMPORAL_COMPLETE",
        len(board),
        "passers",
        len(eligible),
        "models",
        len(all_models),
        "forecasts",
        len(forecasts),
        "shortlist_trades",
        len(trades),
        flush=True,
    )


if __name__ == "__main__":
    main()
