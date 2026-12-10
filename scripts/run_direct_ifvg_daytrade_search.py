"""Original direct IFVG observations with causal context and full daytrade gates."""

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
from indicators.direct_ifvg_context import annotate, features, permits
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
from indicators.storage import Store

OUT = Path("reports/nas100/direct-ifvg-daytrade")


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def main():
    OUT.mkdir(exist_ok=True)
    source, start, end, _, series, spec = load_context()
    cache = Path("data/processed/nas100-five-year.sqlite")
    saved = pickle.loads(cache.with_suffix(".search-setups.pkl").read_bytes())
    raw = [s for s in saved["families"]["ifvg_observation"] if start <= s.inversion_time < end]
    assert len(raw) == len({s.setup_id for s in raw})
    with Store(cache) as store:
        h1 = store.load_candles("NAS100", "H1")
    rules = ["none", "body0.5", "body1", "zone0.1", "zone0.25"]
    windows = dict(cash=(570, 960), extended=(360, 960), london=(120, 960))
    biases = ["any", "aligned", "not_opposed"]
    stops = [StopRule("structural"), StopRule("zone", buffer_atr=0.1)]
    ps = {k: v for k, v in policies().items() if k in ["tp2_be", "tp3_be", "tp5_bar7"]}
    ps["original_tp"] = dict(target_r=None, exit_rule=asdict(ExitRule(hours=24, flat_hour=16)))
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    days = market_days(series.bars, start, end)
    prefix = datetime(2022, 10, 6, 17, 20, tzinfo=UTC)
    files = sorted(Path("src/indicators").glob("*.py")) + [
        Path(__file__),
        Path("scripts/run_adaptive_exit_search.py"),
        Path("scripts/run_daytrade_frequency.py"),
        Path("scripts/run_regime_management_search.py"),
        Path("scripts/run_stop_architecture_search.py"),
    ]
    implementation_hash = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    declaration = dict(
        declared_at=datetime.now(UTC),
        start=start,
        end=end,
        source_hash=source["source_hash"],
        source_signal_cache_key=saved["key"],
        source_family="ifvg_observation",
        source_setups=len(raw),
        source_setups_sha256=hashlib.sha256(canonical_json(raw).encode()).hexdigest(),
        implementation_hash=implementation_hash,
        implementation_files_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        rules=rules,
        windows=windows,
        h1=biases,
        stops=[asdict(s) for s in stops],
        policies=ps,
        costs=[asdict(c) for c in costs],
        swap=source["swap"],
        prefix_cutoff=prefix,
        count=len(rules) * len(windows) * len(biases) * len(stops) * len(ps),
        control_count=3,
        months=60,
        observed_market_days=days,
        risk_fraction=0.01,
        maximum_drawdown_pct=10,
        margin_rate=0.04,
        minimum_average_trades_per_day=1,
        maximum_average_trades_per_day=2,
        minimum_average_net_r_per_month=3,
        desired_average_net_r_per_month=5,
        retrospective=True,
        independently_validated=False,
        limitations=[
            "Direct original IFVG observation scanner, not mandatory Sweep/MSS",
            "Observation scanner independent of each account position lifecycle; "
            "not exact Pine execution parity",
            "Closed default reducer SMA14 true range and fresh EMA50/H1candle bias; "
            "require14 ranges/100H1 warmup",
            "Originalentry/SL/TP/IDs unchanged by annotation; zone stops are research alternatives",
            "Viewed history, prior comparisons and source geometry restrictions",
            "Current economics/margin/swap/OHLCspread proxies; "
            "uncertain exposures remain ineligible",
        ],
    )
    write("search_space.json", declaration)
    metadata_cache = OUT / "annotated_setups.pkl"
    key = stable_id(
        source["source_hash"], implementation_hash, declaration["source_setups_sha256"], prefix
    )
    if metadata_cache.exists():
        cached = pickle.loads(metadata_cache.read_bytes())  # Internally generated local cache only.
        assert cached["key"] == key, "Annotation cache hash mismatch"
        signals, audit = cached["signals"], cached["audit"]
    else:
        print("DIRECT_IFVG_ANNOTATION_START", len(raw), flush=True)
        signals = annotate(raw, series.bars, h1, spec)
        earlier_raw = [s for s in raw if s.inversion_time <= prefix]
        earlier = annotate(
            earlier_raw,
            [b for b in series.bars if b.close_time <= prefix],
            [b for b in h1 if b.close_time <= prefix],
            spec,
        )
        expected = [s for s in signals if s.inversion_time <= prefix]
        assert canonical_json(earlier) == canonical_json(expected)
        audit = dict(
            prefix_cutoff=prefix,
            annotated_setups=len(signals),
            prefix_setups=len(earlier),
            exact_full_prefix_annotation=True,
            original_plan_fields_preserved=True,
        )
        metadata_cache.write_bytes(pickle.dumps(dict(key=key, signals=signals, audit=audit)))
    for before, after in zip(raw, signals, strict=True):
        for field in [
            "setup_id",
            "entry",
            "stop_loss",
            "take_profit",
            "actual_rr",
            "fvg_time",
            "zone_low",
            "zone_high",
            "inversion_time",
        ]:
            assert getattr(before, field) == getattr(after, field)
    write("causality_audit.json", audit)
    write("annotated_setups.json", signals)
    feature_map = {s.setup_id: features(s, series) for s in signals}
    write("features.json", feature_map)
    write(
        "feature_availability.json",
        [
            dict(
                setup_id=s.setup_id,
                h1=s.h1_status,
                atr=s.details.get("atr_inversion"),
                missing=[k for k, v in feature_map[s.setup_id].items() if v is None],
            )
            for s in signals
        ],
    )
    members = {
        (rule, window, bias): {
            s.setup_id
            for s in signals
            if permits(rule, feature_map[s.setup_id])
            and matches(s, Candidate(h1=bias))
            and in_window(s.inversion_time, windows[window])
        }
        for rule, window, bias in itertools.product(rules, windows, biases)
    }
    write(
        "signal_decisions.json",
        [dict(rule=r, window=w, h1=h, setup_ids=sorted(ids)) for (r, w, h), ids in members.items()],
    )
    union = set().union(*members.values())
    stop_ids = {s: stable_id("stop-geometry-v1", canonical_json(asdict(s))) for s in stops}
    episodes, execution = {}, []
    for stop, policy, cost in itertools.product(stops, ps, costs):
        archive = {}
        for s in signals:
            if s.setup_id not in union:
                continue
            rejection = None
            try:
                shaped = retarget(transform(s, series, spec, stop), ps[policy]["target_r"], spec)
                ep = build_episode(
                    shaped, series, spec, cost, ExitRule(**ps[policy]["exit_rule"]), source["swap"]
                )
                if ep is None:
                    rejection = "entry_RR_or_deadline_not_executable"
            except ValueError as error:
                ep, rejection = None, str(error)
            execution.append(
                dict(
                    setup_id=s.setup_id,
                    stop_id=stop_ids[stop],
                    policy=policy,
                    cost_scenario=cost.name,
                    executable=ep is not None,
                    reason=rejection,
                )
            )
            if ep:
                archive[s.setup_id] = ep
        episodes[(stop_ids[stop], policy, cost.name)] = archive
    write("execution_decisions.json", execution)
    jobs = [
        (r, w, b, s, p, False)
        for r, w, b, s, p in itertools.product(rules, windows, biases, stops, ps)
    ]
    jobs += [("none", w, "any", stops[0], "tp5_bar7", True) for w in windows]
    populations, board, detailed = {}, [], []
    for n, (rule, window, bias, stop, policy, control) in enumerate(jobs, 1):
        cfg = dict(
            rule=rule,
            window=window,
            h1=bias,
            stop_rule=asdict(stop),
            policy=policy,
            control=control,
        )
        identity = stable_id("direct-ifvg-daytrade-v1", canonical_json(cfg))
        row = dict(candidate_id=identity, config=cfg)
        selected = members[(rule, window, bias)]
        if control:
            selected = {
                s.setup_id
                for s in raw
                if in_window(s.inversion_time, windows[window]) and s.quality == "valid"
            }
        population = {}
        for cost in costs:
            archive = episodes[(stop_ids[stop], policy, cost.name)]
            eps = [
                archive[s.setup_id]
                for s in signals
                if s.setup_id in selected and s.setup_id in archive
            ]
            population[cost.name] = eps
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
                passed=result["acceptance"]["passed"]
                and result["monthly_goal"]["passed"]
                and result["frequency_gate"]["passed"]
            )
            row[cost.name] = result
        populations[identity] = population
        row["historical_passed"] = all(row[c.name]["acceptance"]["passed"] for c in costs)
        row["both_cost_frequency_passed"] = all(
            row[c.name]["frequency_gate"]["passed"] for c in costs
        )
        row["combined_historical_passed"] = all(
            row[c.name]["combined_historical_gate"]["passed"] for c in costs
        )
        board.append(row)
        if row["historical_passed"]:
            item = dict(candidate_id=identity, config=cfg)
            for cost in costs:
                result = simulate_episodes(
                    population[cost.name], spec, start=start, end=end, margin_rate=0.04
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
        if n % 60 == 0:
            print("DIRECT_IFVG_BATCH", n, len(jobs), len(detailed), flush=True)
    controls = [r for r in board if r["config"]["control"]]
    for control in controls:
        normal = next(r for r in board if r["config"] == control["config"] | dict(control=False))
        for cost in costs:
            assert (
                control[cost.name]["execution_signature"]
                == normal[cost.name]["execution_signature"]
            )
    write("scoreboard.json", [r for r in board if not r["config"]["control"]])
    write("controls.json", controls)
    detailed.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write("eligible_stability.json", detailed)
    by_r = sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True)
    by_frequency = sorted(
        [r for r in board if r["both_cost_frequency_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    by_count = sorted(board, key=lambda r: r["stress"]["trade_count"], reverse=True)
    contenders = by_r[:3] + by_count[:2] + by_frequency[:5] + detailed[:5] + controls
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
                populations[row["candidate_id"]][cost.name],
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
                acceptance=acceptance(result, 160, require_positive_r=True),
                monthly_goal=monthly_goal(result["total_r"], 60),
                frequency=frequency(ts, days),
                combined_historical_gate=row[cost.name]["combined_historical_gate"],
            )
            trades.extend(
                t
                | dict(
                    candidate_id=row["candidate_id"],
                    trade_id=stable_id(row["candidate_id"], cost.name, t["setup_id"]),
                )
                for t in ts
            )
        shortlist.append(item)
    write("shortlist.json", shortlist)
    write("shortlist_trades.json", trades)
    review = dict(
        configs=len(board),
        original_ifvg_setups=len(raw),
        historical_passers=len(detailed),
        stable_configs=sum(r["provisional_stability_passed"] for r in detailed),
        both_cost_frequency_passers=len(by_frequency),
        combined_historical_passers=sum(r["combined_historical_passed"] for r in board),
        maximum_reported_stress_r=by_r[0]["stress"]["total_r"],
        maximum_reported_r_per_month=by_r[0]["stress"]["total_r"] / 60,
        maximum_stress_trade_count=by_count[0]["stress"]["trade_count"],
        best_frequency_pass_stress_r=by_frequency[0]["stress"]["total_r"] if by_frequency else None,
        best_old_pass_stress_r=detailed[0]["stress"]["total_r"] if detailed else None,
        shortlist_unique_paths=len(shortlist),
        shortlist_trades=len(trades),
    )
    write("goal_review.json", review)
    assert len(board) == declaration["count"] + declaration["control_count"]
    assert len(trades) == len({t["trade_id"] for t in trades})
    print("DIRECT_IFVG_COMPLETE", json.dumps(review), flush=True)


if __name__ == "__main__":
    main()
