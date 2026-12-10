"""Predeclared intraday clock/lifespan gates with fixed causal source forecasts."""

import hashlib
import itertools
import json
import pickle
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
from indicators.intraday_gate import in_window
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

WINDOWS = dict(
    london=(120, 570),
    premarket=(360, 570),
    extended=(360, 960),
    cash=(570, 960),
    morning=(570, 720),
)


def write(folder, name, value):
    (folder / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def stability_gate(result, detail):
    reasons = acceptance(result, 160, require_positive_r=True)["reasons"]
    if (detail["mean_r"] or 0) < 0.15:
        reasons.append("mean_r_below_0.15")
    if (detail["median_rolling_r"] or 0) <= 0:
        reasons.append("nonpositive_median_rolling20")
    if (detail["positive_rolling_fraction"] or 0) < 0.6:
        reasons.append("less_than60pct_positive_rolling20")
    if (detail["positive_quarter_fraction_active"] or 0) < 0.6:
        reasons.append("less_than60pct_positive_active_quarters")
    years = detail["yearly_r"].values()
    if sum(v > 0 for v in years) / len(detail["yearly_r"]) < 0.75:
        reasons.append("less_than75pct_positive_calendar_year_bins")
    if not detail["bootstrap_mean_r_95"] or detail["bootstrap_mean_r_95"][0] <= 0:
        reasons.append("mean_bootstrap_interval_includes_nonpositive")
    return dict(passed=not reasons, reasons=reasons)


def main():
    prior = Path("reports/nas100/context-tiers")
    source_space = json.loads((prior / "search_space.json").read_text())
    start, end = map(
        datetime.fromisoformat, [source_space["evaluation_start"], source_space["end"]]
    )
    cache = Path("data/processed/nas100-five-year.sqlite")
    source_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
    assert source_hash == source_space["source_hash"]
    saved = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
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
    assert saved["key"] == source_hash + signal_hash
    signals = [s for s in saved["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    with Store(cache) as store:
        series = CandleSeries(store.load_candles("NAS100", "M5"))
        spec = SymbolSpec(**store.metadata("NAS100"))
    forecasts = json.loads((prior / "forecasts.json").read_text())
    cohorts = list(
        itertools.product(
            ["base", "geometry", "regime", "combined"],
            ["tp3_be", "tp5_bar7"],
            [24, None],
            [100, 300],
        )
    )
    cohort_frames = {
        key: {
            f["setup_id"]: f
            for f in forecasts
            if (f["schema"], f["policy"], f["training_months"], f["penalty"]) == key
        }
        for key in cohorts
    }
    policies = {
        p["name"]: p for p in source_space["policies"] if p["name"] in ["tp3_be", "tp5_bar7"]
    }
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    selections = []
    for key, choice, h1, window in itertools.product(
        cohorts, ["r0", "A_plus"], ["any", "aligned"], WINDOWS
    ):
        schema, policy, months, penalty = key
        selections.append(
            dict(
                schema=schema,
                policy=policy,
                training_months=months,
                penalty=penalty,
                selection_rule=choice,
                h1=h1,
                window=window,
            )
        )
    for policy, threshold, h1, window in itertools.product(
        policies, [55, 60, 65], ["any", "aligned"], WINDOWS
    ):
        selections.append(
            dict(policy=policy, threshold=threshold, smt="no_bonus", h1=h1, window=window)
        )
    out = Path("reports/nas100/intraday-context")
    out.mkdir(exist_ok=True)
    declaration = dict(
        source_hash=source_hash,
        source_context_implementation_hash=source_space["implementation_hash"],
        source_forecasts_hash=hashlib.sha256((prior / "forecasts.json").read_bytes()).hexdigest(),
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        start=start,
        end=end,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        minimum_trades=160,
        retrospective=True,
        independently_validated=False,
        count=len(selections) * 4,
        original_control_count=1,
        cohort_count=len(cohorts),
        cohorts=cohorts,
        selection_configurations=selections,
        windows=WINDOWS,
        hours=[1, 2, 4, 6],
        policies=policies,
        costs=[asdict(c) for c in costs],
        swap=source_space["swap"],
        limitations=[
            "Frozen rankers predict original exit-policy R, not shorter-horizon R",
            "Previously viewed history, including source model selection",
            "Causal entry-clock permission, never censor by later gap/outcome",
            "Factorized signal/cohort decision ledgers reconstruct every gate rejection",
            "Current broker economics/margin/swap proxies and candle spread proxy",
        ],
    )
    write(out, "search_space.json", declaration)
    # Factorized rejection ledger: one signal/window/H1/score row and one cohort/rule row,
    # rather than repeating identical rejected signal IDs for every lifespan/configuration.
    signal_decisions = []
    for s in signals:
        score = (s.total or 0) - (20 if s.smt_status == "divergent" else 0)
        signal_decisions.append(
            dict(
                setup_id=s.setup_id,
                signal_time=s.inversion_time,
                quality=s.quality,
                h1_status=s.h1_status,
                no_smt_score=score,
                windows={n: in_window(s.inversion_time, w) for n, w in WINDOWS.items()},
            )
        )
    model_decisions = []
    for key in cohorts:
        for s in signals:
            f = cohort_frames[key].get(s.setup_id)
            model_decisions.append(
                dict(
                    cohort=key,
                    setup_id=s.setup_id,
                    forecast_available=f is not None,
                    r0=f is not None and f["predicted_r"] >= 0,
                    A_plus=f is not None and f["calibrated_tier"] in ["A", "S"],
                    model_id=f["model_id"] if f else None,
                )
            )
    write(out, "signal_decisions.json", signal_decisions)
    write(out, "model_decisions.json", model_decisions)
    episodes, execution_ledger = {}, []
    for policy, hours, cost in itertools.product(policies, [1, 2, 4, 6], costs):
        conf = policies[policy]
        rule = replace(ExitRule(**conf["exit_rule"]), hours=hours)
        eps = []
        for s in signals:
            ep = build_episode(
                retarget(s, conf["target_r"], spec), series, spec, cost, rule, source_space["swap"]
            )
            execution_ledger.append(
                dict(
                    policy=policy,
                    hours=hours,
                    cost_scenario=cost.name,
                    setup_id=s.setup_id,
                    executable=ep is not None,
                    reason=None if ep else "entry_RR_or_deadline_not_executable",
                    deadline=ep["deadline"] if ep else None,
                )
            )
            if ep:
                eps.append(ep)
        episodes[(policy, hours, cost.name)] = eps
    write(out, "execution_decisions.json", execution_ledger)
    board, archives = {}, {}
    for index, selection in enumerate(selections, 1):
        policy = selection["policy"]
        filt = Candidate(
            h1=selection["h1"],
            threshold=selection.get("threshold", 0),
            smt=selection.get("smt", "any"),
        )
        key = (
            selection.get("schema"),
            policy,
            selection.get("training_months"),
            selection.get("penalty"),
        )
        predictions = cohort_frames.get(key, {})
        selected_ids = set()
        for s in signals:
            if not matches(s, filt) or not in_window(
                s.inversion_time, WINDOWS[selection["window"]]
            ):
                continue
            if "schema" in selection:
                f = predictions.get(s.setup_id)
                if f is None or not (
                    f["predicted_r"] >= 0
                    if selection["selection_rule"] == "r0"
                    else f["calibrated_tier"] in ["A", "S"]
                ):
                    continue
            selected_ids.add(s.setup_id)
        for hours in [1, 2, 4, 6]:
            source = policies[policy]
            config = selection | dict(
                hours=hours,
                target_r=source["target_r"],
                exit_rule=asdict(replace(ExitRule(**source["exit_rule"]), hours=hours)),
            )
            identity = stable_id("intraday-context-v1", canonical_json(config))
            row = dict(candidate_id=identity, config=config)
            eps = {
                cost.name: [
                    ep
                    for ep in episodes[(policy, hours, cost.name)]
                    if ep["setup"].setup_id in selected_ids
                ]
                for cost in costs
            }
            for cost in costs:
                result = simulate_episodes(
                    eps[cost.name], spec, start=start, end=end, margin_rate=0.04, keep_trades=False
                )
                row[cost.name] = result | dict(
                    acceptance=acceptance(result, 160, require_positive_r=True)
                )
            row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
            board[identity] = row
            archives[identity] = (eps, predictions)
        if index % 100 == 0:
            print("INTRADAY_BATCH", index, len(selections), len(board), flush=True)
    rows = list(board.values())
    write(out, "scoreboard.json", rows)
    eligible = sorted(
        [r for r in rows if r["historical_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    write(out, "eligible.json", eligible)
    # Audit all passers, so stability is not hidden by a top-R shortlist cutoff.
    detailed, trade_rows = [], []
    for row in eligible:
        eps, predictions = archives[row["candidate_id"]]
        item = dict(candidate_id=row["candidate_id"], config=row["config"], historical_passed=True)
        for cost in costs:
            result = simulate_episodes(eps[cost.name], spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            assert result["execution_signature"] == row[cost.name]["execution_signature"]
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail, stability_gate=stability_gate(result, detail)
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        detailed.append(item)
    write(out, "eligible_stability.json", detailed)
    selections_for_detail = detailed[:15]
    for schema in ["base", "geometry", "regime", "combined", None]:
        group = [r for r in detailed if r["config"].get("schema") == schema]
        if group and group[0] not in selections_for_detail:
            selections_for_detail.append(group[0])
    for row in detailed:
        if row["provisional_stability_passed"] and row not in selections_for_detail:
            selections_for_detail.append(row)
    if not selections_for_detail:
        selections_for_detail = sorted(rows, key=lambda r: r["stress"]["total_r"], reverse=True)[:5]
    shortlist = []
    for row in selections_for_detail:
        eps, predictions = archives[row["candidate_id"]]
        item = dict(
            candidate_id=row["candidate_id"],
            config=row["config"],
            historical_passed=row["historical_passed"],
        )
        for cost in costs:
            result = simulate_episodes(eps[cost.name], spec, start=start, end=end, margin_rate=0.04)
            ts = result.pop("trades")
            detail = measure(ts, start, end)
            item[cost.name] = result | dict(
                stability=detail, stability_gate=stability_gate(result, detail)
            )
            trade_rows.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                    forecast=predictions.get(t["setup_id"]),
                )
                for t in ts
            )
        item["provisional_stability_passed"] = all(
            item[c.name]["stability_gate"]["passed"] for c in costs
        )
        shortlist.append(item)
    # Original same-period TP5score65 full-day comparator, unchanged24h/flat16.
    candidate = Candidate(threshold=65, session="NY_cash", h1="aligned", smt="no_bonus")
    source = policies["tp5_bar7"]
    original = dict(
        config=dict(
            filter=asdict(candidate), policy="tp5_bar7", target_r=5, exit_rule=source["exit_rule"]
        )
    )
    for cost in costs:
        eps = [
            ep
            for s in signals
            if matches(s, candidate)
            and (
                ep := build_episode(
                    retarget(s, 5, spec),
                    series,
                    spec,
                    cost,
                    ExitRule(**source["exit_rule"]),
                    source_space["swap"],
                )
            )
        ]
        result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
        ts = result.pop("trades")
        original[cost.name] = result | dict(stability=measure(ts, start, end))
    write(out, "original_control.json", original)
    write(out, "shortlist.json", shortlist)
    write(out, "shortlist_trades.json", trade_rows)
    write(
        out,
        "selected_method.json",
        dict(
            retrospective=True,
            independently_validated=False,
            selected=shortlist[0] if eligible else None,
        ),
    )
    print(
        "INTRADAY_COMPLETE",
        len(rows),
        "eligible",
        len(eligible),
        "stable",
        sum(r["provisional_stability_passed"] for r in detailed),
        "shortlist",
        len(shortlist),
        flush=True,
    )


if __name__ == "__main__":
    main()
