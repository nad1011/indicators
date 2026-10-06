"""Declared quarterly context-feature ablations at unchanged full1% account risk."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from indicators.context_tiers import SCHEMAS, entry_context, forecast_context_window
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
from indicators.temporal_tiers import fit_temporal_ridge
from indicators.tier_calibration import opportunity_rows


def write(folder, name, value):
    (folder / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    out = Path("reports/nas100/context-tiers")
    out.mkdir(exist_ok=True)
    cache = Path("data/processed/nas100-five-year.sqlite")
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    evaluation = datetime(2023, 4, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    signal_hash = hashlib.sha256(
        b"".join(
            Path("src/indicators", name).read_bytes()
            for name in [
                "strategy_core.py",
                "scoring.py",
                "sessions.py",
                "calendar.py",
                "research.py",
                "domain.py",
            ]
        )
    ).hexdigest()
    saved = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    assert saved["key"] == source_hash + signal_hash
    prior = Path("reports/nas100/adaptive-exits-reviewed")
    assert json.loads((prior / "search_space.json").read_text())["source_hash"] == source_hash
    assert json.loads((prior / "data_quality.json").read_text())["passed"]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    signals = [s for s in saved["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    snapshot = json.loads(cache.with_suffix(".acquisition.json").read_text())["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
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
    windows, penalties, rules = [24, None], [30, 100, 300], ["r0", "r01", "r02", "A_plus"]
    universes = [Candidate(), Candidate(h1="aligned"), Candidate(session="NY_cash", h1="aligned")]
    boundaries = [
        s.to_pydatetime() for s in pd.date_range(evaluation, end, freq=pd.DateOffset(months=3))
    ]
    if boundaries[-1] != end:
        boundaries.append(end)
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        evaluation_start=evaluation,
        end=end,
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        retrospective=True,
        independently_validated=False,
        count=len(SCHEMAS)
        * len(policies)
        * len(windows)
        * len(penalties)
        * len(rules)
        * len(universes),
        control_count=9,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        feature_schemas=SCHEMAS,
        windows=windows,
        penalties=penalties,
        selection_rules=rules,
        universes=[asdict(c) for c in universes],
        policies=[dict(name=n, target_r=t, exit_rule=asdict(r)) for n, t, r in policies],
        costs=costs,
        swap=swap,
        model_schedule=boundaries,
        embargo_hours=24,
        minimum_training=100,
        minimum_account_trades=160,
        limitations=[
            "Full source history already viewed; not independent validation",
            "Models forecast expected netR, not probabilities",
            "Opening spread execution proxy; historical economics/margin/swap proxies",
            "Context uses observed closed bars, whose spacing can include breaks",
            "Forecast selection is independent of subsequent episode/label availability",
        ],
    )
    write(out, "search_space.json", declaration)
    feature_frames, rejected = {}, []
    feature_signals = [retarget(s, 3, spec) for s in signals]
    for schema in SCHEMAS:
        frame = {}
        for s in feature_signals:
            try:
                frame[s.setup_id] = entry_context(s, series, spec, schema)
            except ValueError as error:
                rejected.append(dict(schema=schema, setup_id=s.setup_id, reason=str(error)))
        feature_frames[schema] = frame
    write(out, "feature_snapshots.json", feature_frames)
    all_models, forecasts, board, controls, archives = {}, [], [], [], {}
    audit_rows = []
    members = [{s.setup_id for s in signals if matches(s, c)} for c in universes]
    for policy, target, exit_rule in policies:
        eps = {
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
        stress = {ep["setup"].setup_id: ep for ep in eps["stress"]}
        for cost in costs:
            executable = {ep["setup"].setup_id for ep in eps[cost.name]}
            rejected.extend(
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
            eps["stress"], spec, start, end, return_skipped=True
        )
        rejected.extend(dict(x, policy=policy) for x in skipped)
        labels = {t["setup_id"]: t for t in opportunities}
        write(out, f"{policy}_opportunities.json", opportunities)
        for schema, months, penalty in itertools.product(SCHEMAS, windows, penalties):
            frame = feature_frames[schema]
            trainable = [
                t | dict(features=frame[t["setup_id"]], deadline=stress[t["setup_id"]]["deadline"])
                for t in opportunities
                if t["setup_id"] in frame and not t["outcome_uncertain"]
            ]
            predictions = {}
            for left, right in zip(boundaries[:-1], boundaries[1:], strict=True):
                try:
                    model = fit_temporal_ridge(trainable, left, penalty, months)
                except ValueError as error:
                    rejected.append(
                        dict(
                            schema=schema,
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            decision_time=left,
                            reason=str(error),
                        )
                    )
                    continue
                model_id = stable_id("context-tier-model-v1", policy, schema, months, penalty, left)
                all_models[model_id] = model | dict(schema=schema, policy=policy)
                unavailable = []
                current = forecast_context_window(
                    model, feature_signals, series, spec, left, right, schema, rejected=unavailable
                )
                rejected.extend(x | dict(model_id=model_id) for x in unavailable)
                for s in signals:
                    if s.setup_id not in current:
                        continue
                    forecast = current[s.setup_id]
                    assert forecast.pop("features") == frame[s.setup_id]
                    forecast.update(model_id=model_id)
                    predictions[s.setup_id] = forecast
                    forecasts.append(
                        forecast
                        | dict(
                            schema=schema,
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            setup_id=s.setup_id,
                            signal_time=s.inversion_time,
                            original_tier=s.tier,
                            original_score=s.total,
                        )
                    )
            for label_type in ["original_tier", "calibrated_tier"]:
                for tier in ["S", "A", "B", "C"]:
                    ids = [
                        s.setup_id
                        for s in signals
                        if s.setup_id in predictions
                        and (
                            s.tier
                            if label_type == "original_tier"
                            else predictions[s.setup_id]["calibrated_tier"]
                        )
                        == tier
                    ]
                    sample = [
                        labels[identity]["net_r"]
                        for identity in ids
                        if identity in labels and not labels[identity]["outcome_uncertain"]
                    ]
                    audit_rows.append(
                        dict(
                            schema=schema,
                            policy=policy,
                            training_months=months,
                            penalty=penalty,
                            label_type=label_type,
                            tier=tier,
                            forecasts=len(ids),
                            certain_outcomes=len(sample),
                            mean_r=float(np.mean(sample)) if sample else None,
                            win_rate=float(np.mean(np.array(sample) > 0)) if sample else None,
                        )
                    )
            for choice, (candidate, universe) in itertools.product(
                rules, zip(universes, members, strict=True)
            ):
                minimum = {"r0": 0, "r01": 0.1, "r02": 0.2}.get(choice)
                selected_ids = {
                    identity
                    for identity, f in predictions.items()
                    if identity in universe
                    and (
                        f["calibrated_tier"] in ["A", "S"]
                        if choice == "A_plus"
                        else f["predicted_r"] >= minimum
                    )
                }
                conf = dict(
                    schema=schema,
                    policy=policy,
                    target_r=target,
                    exit_rule=asdict(exit_rule),
                    training_months=months,
                    penalty=penalty,
                    selection_rule=choice,
                    filter=asdict(candidate),
                )
                row = dict(
                    candidate_id=stable_id("context-tier-candidate-v1", canonical_json(conf)),
                    config=conf,
                )
                selected = {
                    cost.name: [ep for ep in eps[cost.name] if ep["setup"].setup_id in selected_ids]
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
                candidate_id=stable_id("context-control-v1", canonical_json(conf)), config=conf
            )
            selected = {
                cost.name: [ep for ep in eps[cost.name] if matches(ep["setup"], candidate)]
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
        print(
            "CONTEXT_POLICY", policy, "configs", len(board), "models", len(all_models), flush=True
        )
    write(out, "models.json", all_models)
    write(out, "forecasts.json", forecasts)
    write(out, "rejected.json", rejected)
    write(out, "tier_audit.json", audit_rows)
    write(out, "scoreboard.json", board)
    write(out, "controls.json", controls)
    eligible = sorted(
        [r for r in board if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write(out, "eligible.json", eligible)
    selected_rows = (
        eligible[:12] or sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)[:5]
    )
    # Keep a representative best-passing path per feature schema to inspect ablations.
    for schema in SCHEMAS:
        rows = [r for r in eligible if r["config"]["schema"] == schema]
        if rows and rows[0] not in selected_rows:
            selected_rows.append(rows[0])
    selected_rows += controls
    detailed, trades = [], []
    for row in selected_rows:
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
            for trade in ts:
                trade.update(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], cost.name, trade["setup_id"]),
                )
                trade.update(predictions.get(trade["setup_id"], {}))
            trades.extend(ts)
        detailed.append(item)
    write(out, "shortlist.json", detailed)
    write(out, "shortlist_trades.json", trades)
    write(
        out,
        "selected_method.json",
        dict(
            retrospective=True,
            independently_validated=False,
            selected=detailed[0] if eligible else None,
        ),
    )
    print(
        "CONTEXT_COMPLETE",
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
