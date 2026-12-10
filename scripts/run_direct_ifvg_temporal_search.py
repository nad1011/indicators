"""Purged quarterly expected-R ranking on the audited direct IFVG stream."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from run_adaptive_exit_search import stable_gate
from run_daytrade_frequency import NY, frequency, market_days
from run_direct_ifvg_risk_search import COSTS, definitions, population
from run_stop_architecture_search import load_context

from indicators.direct_ifvg_quality import entry_features
from indicators.direct_ifvg_temporal import (
    account_goals,
    forecast_available,
    label_rejection,
    quarterly_boundaries,
)
from indicators.domain import canonical_json, json_safe, stable_id
from indicators.intraday_gate import in_window
from indicators.r_stability import measure
from indicators.research_search import ExitRule, build_episode, retarget, simulate_episodes
from indicators.stop_architecture import transform
from indicators.temporal_tiers import fit_temporal_ridge
from indicators.tier_calibration import opportunity_rows

BASE = Path("reports/nas100/direct-ifvg-daytrade")
PRIOR = Path("reports/nas100/direct-ifvg-economics")
OUT = Path("reports/nas100/direct-ifvg-temporal-quality")
EVALUATION = datetime(2022, 10, 6, 17, 20, tzinfo=UTC)
MONTHS = 48
TRAINING = [12, 24, None]
PENALTIES = [10, 100, 1000]
THRESHOLDS = [None, 0, 0.05, 0.1, 0.2]
WINDOWS = dict(cash=(570, 960), extended=(360, 960))


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def line(handle, value):
    handle.write(json.dumps(json_safe(value), ensure_ascii=False, allow_nan=False) + "\n")


def aggregate_tiers(cohort, labels, architecture, months, penalty):
    audit = []
    for kind, tier in itertools.product(["original_tier", "calibrated_tier"], "SABC"):
        forecasts = [f for f in cohort if f[kind] == tier]
        values = np.asarray(
            [labels[f["setup_id"]]["net_r"] for f in forecasts if f["setup_id"] in labels],
            dtype=float,
        )
        positive, negative = values[values > 0], values[values < 0]
        audit.append(
            dict(
                architecture_id=architecture,
                training_months=months,
                penalty=penalty,
                label_type=kind,
                tier=tier,
                forecast_count=len(forecasts),
                count=len(values),
                win_rate=float(np.mean(values > 0)) if len(values) else None,
                mean_r=float(values.mean()) if len(values) else None,
                median_r=float(np.median(values)) if len(values) else None,
                mean_win_r=float(positive.mean()) if len(positive) else None,
                mean_loss_r=float(negative.mean()) if len(negative) else None,
                nominal_mean_standard_error=float(values.std(ddof=1) / np.sqrt(len(values)))
                if len(values) > 1
                else None,
                independent_samples=False,
                descriptive_only=True,
            )
        )
    return audit


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    old = json.loads((BASE / "search_space.json").read_text(encoding="utf-8"))
    prior = json.loads((PRIOR / "search_space.json").read_text(encoding="utf-8"))
    assert source["source_hash"] == old["source_hash"] == prior["source_hash"]
    for space in [old, prior]:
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
    annotation_hash = hashlib.sha256(canonical_json(signals).encode()).hexdigest()
    assert annotation_hash == prior["source_annotation_sha256"]
    assert all(start <= s.inversion_time < end for s in signals)
    stops, policies = definitions()
    stops = [s for s in stops if s.mode == "structural"]
    policies = {k: v for k, v in policies.items() if k in ("tp3_be0.5", "tp5_bar7")}
    days = market_days(series.bars, EVALUATION, end)
    assert len(days) == 1034
    boundaries = quarterly_boundaries(EVALUATION, end)
    files = (
        sorted(Path("src/indicators").glob("*.py"))
        + [Path(__file__)]
        + [
            Path("scripts", name)
            for name in [
                "run_direct_ifvg_risk_search.py",
                "run_stop_architecture_search.py",
                "run_adaptive_exit_search.py",
                "run_daytrade_frequency.py",
                "run_regime_management_search.py",
            ]
        ]
    )
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    declaration = dict(
        declared_at=datetime.now(UTC),
        source_hash=source["source_hash"],
        source_start=start,
        evaluation_start=EVALUATION,
        end=end,
        months=MONTHS,
        observed_market_days=days,
        source_family="ifvg_observation",
        source_setups=len(signals),
        source_annotation_sha256=annotation_hash,
        annotation_reference=str(BASE),
        prior_source_reference=str(PRIOR),
        implementation_files_sha256=hashes,
        implementation_hash=hashlib.sha256(canonical_json(hashes).encode()).hexdigest(),
        stops=[asdict(s) for s in stops],
        policies=policies,
        training_windows=TRAINING,
        penalties=PENALTIES,
        thresholds=THRESHOLDS,
        windows=WINDOWS,
        model_schedule=boundaries,
        embargo_hours=24,
        minimum_training=100,
        count=540,
        raw_control_count=12,
        costs=[asdict(c) for c in COSTS],
        risk_fraction=0.01,
        margin_rate=0.04,
        swap=source["swap"],
        maximum_drawdown_pct=10,
        minimum_average_trades_per_day=1,
        maximum_average_trades_per_day=2,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        retrospective=True,
        independently_validated=False,
        limitations=old["limitations"]
        + [
            "Reused history: causal replay is not fresh independent validation",
            "Research expected-R tiers are not probabilities or production tier replacements",
            "Overlapping independent opportunities are correlated diagnostic samples",
            "Observed cash dates include partial endpoints; broker historical holidays unverified",
            "Uncertain and financing-reserve-breached labels rejected, entry forecasts retained",
        ],
    )
    assert len(stops) * len(policies) * len(TRAINING) * len(PENALTIES) * len(THRESHOLDS) * 2 == 540
    write("search_space.json", declaration)
    features_by_stop, feature_ledger = {}, []
    for stop in stops:
        stop_id = stable_id("stop-geometry-v1", canonical_json(asdict(stop)))
        records = []
        for s in signals:
            try:
                values = entry_features(transform(s, series, spec, stop), series, spec)
                reason = None
            except ValueError as error:
                values, reason = None, str(error)
            record = dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                features=values,
                unavailable_reason=reason,
            )
            records.append(record)
            feature_ledger.append(record | dict(stop_id=stop_id))
        features_by_stop[stop_id] = records
    write("entry_features.json", feature_ledger)
    members = {
        w: {
            s.setup_id
            for s in signals
            if EVALUATION <= s.inversion_time < end and in_window(s.inversion_time, hours)
        }
        for w, hours in WINDOWS.items()
    }
    board, controls, rejections, models, audits, opportunities, permissions = (
        [],
        [],
        [],
        {},
        [],
        [],
        [],
    )
    architecture_map = {}
    with (
        (OUT / "forecasts.jsonl").open("w", encoding="utf-8") as forecast_log,
        (OUT / "execution_decisions.jsonl").open("w", encoding="utf-8") as execution_log,
    ):
        for stop, (policy, management) in itertools.product(stops, policies.items()):
            stop_id = stable_id("stop-geometry-v1", canonical_json(asdict(stop)))
            arch = dict(stop_rule=asdict(stop), policy=policy, **management)
            arch_id = stable_id("direct-ifvg-temporal-architecture-v1", canonical_json(arch))
            architecture_map[arch_id] = arch
            records = features_by_stop[stop_id]
            by_feature = {r["setup_id"]: r for r in records}
            episodes = {}
            for cost in COSTS:
                eps = []
                for s in signals:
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
                        reason = None if ep is not None else "entry_RR_or_deadline_not_executable"
                    except ValueError as error:
                        ep, reason = None, str(error)
                    line(
                        execution_log,
                        dict(
                            architecture_id=arch_id,
                            setup_id=s.setup_id,
                            cost_scenario=cost.name,
                            executable=ep is not None,
                            reason=reason,
                        ),
                    )
                    if ep is not None:
                        eps.append(ep)
                episodes[cost.name] = eps
            stress = {ep["setup"].setup_id: ep for ep in episodes["stress"]}
            rows, skipped = opportunity_rows(
                episodes["stress"], spec, start, end, return_skipped=True
            )
            rejections.extend(
                r | dict(architecture_id=arch_id, stage="opportunity") for r in skipped
            )
            labels = []
            for t in rows:
                ep, feature = stress[t["setup_id"]], by_feature[t["setup_id"]]
                reason = label_rejection(ep)
                if reason is None and feature["features"] is None:
                    reason = "features_unavailable:" + feature["unavailable_reason"]
                if reason:
                    rejections.append(
                        dict(
                            architecture_id=arch_id,
                            stage="label",
                            setup_id=t["setup_id"],
                            reason=reason,
                        )
                    )
                    continue
                labels.append(t | dict(deadline=ep["deadline"], features=feature["features"]))
            opportunities.extend(r | dict(architecture_id=arch_id) for r in labels)
            label_ids = {r["setup_id"]: r for r in labels}
            for months, penalty in itertools.product(TRAINING, PENALTIES):
                predictions, cohort = {}, []
                for left, right in zip(boundaries[:-1], boundaries[1:], strict=True):
                    model_id = stable_id(
                        "direct-ifvg-temporal-model-v1", arch_id, months, penalty, left
                    )
                    try:
                        model = fit_temporal_ridge(labels, left, penalty, months)
                    except ValueError as error:
                        rejections.append(
                            dict(
                                architecture_id=arch_id,
                                model_id=model_id,
                                stage="model",
                                decision_time=left,
                                reason=str(error),
                            )
                        )
                        continue
                    models[model_id] = model | dict(architecture_id=arch_id)
                    unavailable = []
                    current = forecast_available(model, records, left, right, unavailable)
                    rejections.extend(
                        r | dict(architecture_id=arch_id, model_id=model_id, stage="forecast")
                        for r in unavailable
                    )
                    for s in signals:
                        if s.setup_id not in current:
                            continue
                        forecast = current[s.setup_id] | dict(
                            architecture_id=arch_id,
                            model_id=model_id,
                            training_months=months,
                            penalty=penalty,
                            setup_id=s.setup_id,
                            signal_time=s.inversion_time,
                            original_tier=s.tier,
                            original_score=s.total,
                        )
                        predictions[s.setup_id] = forecast
                        cohort.append(forecast)
                        line(forecast_log, forecast)
                audits.extend(aggregate_tiers(cohort, label_ids, arch_id, months, penalty))
                for threshold, window in itertools.product(THRESHOLDS, WINDOWS):
                    ids = {
                        identity
                        for identity, f in predictions.items()
                        if identity in members[window]
                        and (threshold is None or f["predicted_r"] >= threshold)
                    }
                    config = arch | dict(
                        training_months=months,
                        penalty=penalty,
                        expected_r_threshold=threshold,
                        window=window,
                    )
                    row = dict(
                        candidate_id=stable_id(
                            "direct-ifvg-temporal-candidate-v1", canonical_json(config)
                        ),
                        config=config,
                        architecture_id=arch_id,
                    )
                    permissions.append(
                        dict(
                            candidate_id=row["candidate_id"],
                            setup_ids=sorted(ids),
                            forecast_required=True,
                        )
                    )
                    for cost in COSTS:
                        result = simulate_episodes(
                            [ep for ep in episodes[cost.name] if ep["setup"].setup_id in ids],
                            spec,
                            start=EVALUATION,
                            end=end,
                            margin_rate=0.04,
                            keep_trades=False,
                        )
                        row[cost.name] = result | account_goals(result, len(days), MONTHS)
                    flags(row)
                    board.append(row)
            for window in WINDOWS:
                config = arch | dict(window=window, raw_control=True)
                row = dict(
                    candidate_id=stable_id("direct-ifvg-temporal-raw-v1", canonical_json(config)),
                    config=config,
                    architecture_id=arch_id,
                )
                permissions.append(
                    dict(
                        candidate_id=row["candidate_id"],
                        setup_ids=sorted(members[window]),
                        forecast_required=False,
                    )
                )
                for cost in COSTS:
                    result = simulate_episodes(
                        [
                            ep
                            for ep in episodes[cost.name]
                            if ep["setup"].setup_id in members[window]
                        ],
                        spec,
                        start=EVALUATION,
                        end=end,
                        margin_rate=0.04,
                        keep_trades=False,
                    )
                    row[cost.name] = result | account_goals(result, len(days), MONTHS)
                flags(row)
                controls.append(row)
            print("DIRECT_TEMPORAL_BATCH", len(board), 540, "models", len(models), flush=True)
    assert len(board) == 540 and len(controls) == 12
    write("architectures.json", architecture_map)
    write("opportunities.json", opportunities)
    write("models.json", models)
    write("rejected.json", rejections)
    write("tier_audit.json", audits)
    write("signal_decisions.json", permissions)
    write("scoreboard.json", board)
    write("controls.json", controls)
    ranked = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    enough = [r for r in ranked if r["both_cost_frequency_passed"]]
    passers = [r for r in ranked if r["historical_passed"]]
    proposed = (
        ranked[:3]
        + enough[:3]
        + passers
        + sorted(board, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])[:2]
        + sorted(enough, key=lambda r: r["stress"]["max_equity_drawdown_pct_upper"])[:2]
    )
    proposed += [max(controls, key=lambda r: r["stress"]["total_r"])]
    proposed = list({r["candidate_id"]: r for r in proposed}.values())
    by_permissions = {r["candidate_id"]: set(r["setup_ids"]) for r in permissions}
    shortlist, eligible, trades, seen = [], [], [], set()
    for row in proposed:
        ids = by_permissions[row["candidate_id"]]
        selected = [s for s in signals if s.setup_id in ids]
        item = dict(
            candidate_id=row["candidate_id"],
            architecture_id=row["architecture_id"],
            config=row["config"],
            historical_passed=row["historical_passed"],
            combined_historical_passed=row["combined_historical_passed"],
        )
        pair = tuple(row[c.name]["execution_signature"] for c in COSTS)
        save_path = pair not in seen
        seen.add(pair)
        for cost in COSTS:
            eps = population(selected, series, spec, source, row["config"], cost)
            result = simulate_episodes(eps, spec, start=EVALUATION, end=end, margin_rate=0.04)
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            ts = result.pop("trades")
            stability = measure(ts, EVALUATION, end)
            endpoint_free = [
                t for t in ts if t["entry_time"].astimezone(NY).date().isoformat() in days[1:-1]
            ]
            item[cost.name] = (
                result
                | account_goals(result, len(days), MONTHS)
                | dict(
                    stability=stability,
                    stability_gate=stable_gate(result, stability),
                    frequency=frequency(ts, days),
                    endpoint_exclusion_frequency=frequency(endpoint_free, days[1:-1]),
                )
            )
            if save_path:
                trades.extend(
                    t
                    | dict(
                        candidate_id=row["candidate_id"],
                        original_tier=t["tier"],
                        original_score=t["total"],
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
        raw_controls=len(controls),
        models=len(models),
        evaluation_months=MONTHS,
        observed_market_days=len(days),
        historical_passers=len(passers),
        stable_configs=sum(r["provisional_stability_passed"] for r in eligible),
        both_cost_frequency_passers=len(enough),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        maximum_stress_r_per_month=ranked[0]["stress"]["total_r"] / MONTHS,
        minimum_stress_drawdown_pct=min(
            r["stress"]["max_equity_drawdown_pct_upper"] for r in board
        ),
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    print("DIRECT_TEMPORAL_COMPLETE", json.dumps(review), flush=True)


def flags(row):
    row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in COSTS)
    row["both_cost_frequency_passed"] = all(row[c.name]["frequency_gate"]["passed"] for c in COSTS)
    row["combined_historical_passed"] = all(
        row[c.name]["combined_historical_gate"]["passed"] for c in COSTS
    )


if __name__ == "__main__":
    main()
