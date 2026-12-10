"""Research expected-R tiers with training-only ridge standardization/labels."""

from __future__ import annotations

import argparse
import hashlib
import html
import itertools
import json
import pickle
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from indicators.domain import SymbolSpec, json_safe, stable_id
from indicators.r_stability import measure
from indicators.research import Costs
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    coverage_gate,
    matches,
    retarget,
    simulate_episodes,
)
from indicators.storage import Store
from indicators.tier_calibration import entry_features, fit_ridge, opportunity_rows, predict_r


def write(path, value):
    path.write_text(
        json.dumps(json_safe(value), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def tier_label(value, cuts):
    return (
        "S" if value >= cuts[2] else "A" if value >= cuts[1] else "B" if value >= cuts[0] else "C"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("reports/nas100/tier-calibration"))
    parser.add_argument(
        "--cache", type=Path, default=Path("data/processed/nas100-five-year.sqlite")
    )
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    cutoff = datetime(2024, 10, 6, 17, 20, tzinfo=UTC)
    audit_cutoff = datetime(2025, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    with Store(args.cache) as store:
        keys = [("NAS100", "M5"), ("NAS100", "H1"), ("SP500", "M5"), ("SP500", "H1")]
        streams = {f"{s}_{tf}": store.load_candles(s, tf) for s, tf in keys}
        spec = SymbolSpec(**store.metadata("NAS100"))
    coverage = coverage_gate(streams, start, end)
    if not coverage["passed"]:
        raise ValueError("coverage/warmup failed")
    write(out / "data_quality.json", coverage)
    source_hash = hashlib.sha256(args.cache.read_bytes()).hexdigest()
    cached = pickle.loads(args.cache.with_suffix(".search-setups.pkl").read_bytes())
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
    if cached["key"] != source_hash + signal_hash:
        raise ValueError("signal cache mismatch")
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    series = CandleSeries(streams["NAS100_M5"])
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    penalties, thresholds = [10, 100, 1000], [None, -0.1, 0, 0.05, 0.1, 0.15, 0.2]
    filters = [
        Candidate(threshold=0, session=session, direction=direction, h1=h1)
        for session, direction, h1 in itertools.product(
            ["all", "NY_cash", "London_or_NY"],
            ["both", "long", "short"],
            ["any", "aligned", "not_opposed"],
        )
    ]
    rule = ExitRule(hours=24, flat_hour=16, breakeven_r=0.5)
    declaration = dict(
        source_hash=source_hash,
        implementation_hash=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
            + Path(__file__).read_bytes()
        ).hexdigest(),
        start=start,
        cutoff=cutoff,
        end=end,
        retrospective=True,
        count=len(penalties) * len(thresholds) * len(filters),
        penalties=penalties,
        thresholds=thresholds,
        filters=[asdict(c) for c in filters],
        exit_rule=asdict(rule),
        target_r=3,
        risk_fraction=0.01,
        max_drawdown_pct=10,
        training="netR labels from certain independent stress opportunities exited before cutoff",
        selection=(
            "development-only account totalR; freeze before evaluating later descriptive splits"
        ),
        tier_cutpoints="training prediction quantiles50/80/95, never refit on later outcomes",
        prediction="expected netR at next-open bid; lagged spread only; not probability of win",
        execution_cost_limit=(
            "opening bar spread is a sensitivity proxy, not timestamp-verified opening quote"
        ),
        development_evaluation=(
            "in-sample fitted model; full contains in-sample; not causal historical deployment"
        ),
        limitation="Five-year history already viewed; causal split is not untouched validation",
        account_currency=spec.account_currency,
    )
    write(out / "search_space.json", declaration)
    eps = {
        cost.name: [
            ep
            for s in signals
            if (ep := build_episode(retarget(s, 3, spec), series, spec, cost, rule))
        ]
        for cost in costs
    }
    opportunities, rejected = opportunity_rows(eps["stress"], spec, start, end, return_skipped=True)
    by_id = {ep["setup"].setup_id: ep for ep in eps["stress"]}
    observations = [
        t | dict(features=entry_features(by_id[t["setup_id"]]["setup"], series, spec))
        for t in opportunities
        if not t["outcome_uncertain"]
    ]
    write(
        out / "uncertain_opportunities.json", [t for t in opportunities if t["outcome_uncertain"]]
    )
    rejected.extend(
        dict(
            setup_id=s.setup_id,
            cost_scenario="stress",
            reason="entry_RR_or_deadline_not_executable",
        )
        for s in signals
        if s.setup_id not in by_id
    )
    write(out / "rejected_opportunities.json", rejected)
    models, scores, tier_audit, board = {}, {}, [], []
    for penalty in penalties:
        model = fit_ridge(observations, cutoff, penalty)
        models[penalty] = model
        training_scores = [
            predict_r(model, r["features"])
            for r in observations
            if r["setup_id"] in set(model["training_setup_ids"])
        ]
        cuts = np.quantile(training_scores, [0.5, 0.8, 0.95]).tolist()
        model["tier_cutpoints"] = cuts
        scores[penalty] = {
            cost.name: {
                ep["setup"].setup_id: predict_r(model, entry_features(ep["setup"], series, spec))
                for ep in eps[cost.name]
            }
            for cost in costs
        }
        for threshold, candidate in itertools.product(thresholds, filters):
            identity = stable_id("ridge-tier-v1", penalty, threshold, candidate)
            record = dict(
                candidate_id=identity,
                penalty=penalty,
                min_predicted_r=threshold,
                filter=asdict(candidate),
            )
            for cost in costs:
                selected = [
                    ep
                    for ep in eps[cost.name]
                    if matches(ep["setup"], candidate)
                    and (
                        threshold is None
                        or scores[penalty][cost.name][ep["setup"].setup_id] >= threshold
                    )
                ]
                record[cost.name] = simulate_episodes(
                    selected, spec, keep_trades=False, start=start, end=cutoff, margin_rate=0.04
                )
            record["development_passed"] = all(
                acceptance(record[cost.name], 100, require_positive_r=True)["passed"]
                for cost in costs
            )
            board.append(record)
        print(
            "TIER_MODEL",
            penalty,
            "training",
            model["training_count"],
            "configs",
            len(board),
            flush=True,
        )
    write(out / "models.json", models)
    write(out / "development_scoreboard.json", board)
    passers = sorted(
        [r for r in board if r["development_passed"]],
        key=lambda r: r["stress"]["total_r"],
        reverse=True,
    )
    winner = (passers or sorted(board, key=lambda r: r["stress"]["total_r"], reverse=True))[0]
    write(
        out / "frozen_selection.json",
        dict(
            candidate_id=winner["candidate_id"],
            development_passed=winner["development_passed"],
            selected=winner,
        ),
    )
    # Later outcome labels are described only after development selection is frozen.
    for penalty in penalties:
        cuts = models[penalty]["tier_cutpoints"]
        for name, left, right in [
            ("development", start, cutoff),
            ("later_year4", cutoff, audit_cutoff),
            ("later_year5_partly_reused", audit_cutoff, end),
        ]:
            for tier in ["S", "A", "B", "C"]:
                group = []
                for row in observations:
                    if not left <= datetime.fromisoformat(str(row["exit_time"])) < right:
                        continue
                    value = scores[penalty]["stress"][row["setup_id"]]
                    label = tier_label(value, cuts)
                    if label == tier:
                        group.append(row)
                tier_audit.append(
                    dict(penalty=penalty, split=name, tier=tier, stats=measure(group, left, right))
                )
    write(out / "tier_rank_audit.json", tier_audit)
    write(
        out / "scored_opportunities.json",
        [
            row
            | dict(
                original_tier=row["tier"],
                original_score=row["total"],
                predictions={
                    str(p): dict(
                        predicted_r=scores[p]["stress"][row["setup_id"]],
                        calibrated_tier=tier_label(
                            scores[p]["stress"][row["setup_id"]], models[p]["tier_cutpoints"]
                        ),
                        model_cutoff=models[p]["cutoff"],
                    )
                    for p in penalties
                },
            )
            for row in observations
        ],
    )
    evaluated = {}
    all_trades = []
    for cost in costs:
        selected = [
            ep
            for ep in eps[cost.name]
            if matches(ep["setup"], Candidate(**winner["filter"]))
            and (
                winner["min_predicted_r"] is None
                or scores[winner["penalty"]][cost.name][ep["setup"].setup_id]
                >= winner["min_predicted_r"]
            )
        ]
        for name, left, right in [
            ("development", start, cutoff),
            ("year4", cutoff, audit_cutoff),
            ("year5_partly_reused", audit_cutoff, end),
            ("full", start, end),
        ]:
            result = simulate_episodes(selected, spec, start=left, end=right, margin_rate=0.04)
            trades = result.pop("trades")
            for t in trades:
                t.update(
                    split=name,
                    candidate_id=winner["candidate_id"],
                    trade_id=stable_id(winner["candidate_id"], cost.name, name, t["setup_id"]),
                    original_tier=t["tier"],
                    original_score=t["total"],
                    predicted_r=scores[winner["penalty"]][cost.name][t["setup_id"]],
                    calibrated_tier=tier_label(
                        scores[winner["penalty"]][cost.name][t["setup_id"]],
                        models[winner["penalty"]]["tier_cutpoints"],
                    ),
                    model_cutoff=models[winner["penalty"]]["cutoff"],
                )
                all_trades.append(t)
            result["stability"] = measure(trades, left, right)
            result["gate"] = acceptance(
                result,
                160 if name == "full" else 100 if name == "development" else 30,
                require_positive_r=True,
            )
            evaluated[name + "_" + cost.name] = result
    write(
        out / "selected_evaluation.json",
        dict(
            frozen_winner=winner,
            evaluation=evaluated,
            retrospective=True,
            independently_validated=False,
        ),
    )
    write(out / "selected_trades.json", all_trades)
    lines = [
        "# Hiệu chuẩn tier theo R kỳ vọng",
        "",
        f"Đã thử{len(board)} cấu hình, {len(passers)} cấu hình đạt cổng development.",
        "Mô hình dùng nhãn đã đóng trước cutoff; chuẩn hóa và ngưỡng tier chỉ học từ training.",
        "Toàn bộ5năm đã xem ở nghiên cứu trước; các năm sau là phân tích hồi cứu, "
        "chưa kiểm chứng độc lập.",
        "Điểm dự báo là R kỳ vọng sau chi phí tại entry, không phải xác suất thắng.",
        "Development chấm lại chính nhãn đã dùng để học (in-sample); full5năm có chứa đoạn này. "
        "Đây không phải lịch sử vận hành causal của mô hình. "
        "Feature chỉ dùng openingbid và spread nến trước; "
        "spread nến đang mở chỉ dùng làm giả định phí, "
        "chưa xác minh được quote tại thời điểm mở.",
        "",
        json.dumps(winner, ensure_ascii=False),
        "",
        "## Kết quả ứng viên đã khóa",
        "",
    ]
    for name, r in evaluated.items():
        lines.append(
            f"- {name}: {r['trade_count']}lệnh, {r['total_r']:.2f}R, "
            f"return{r['return_pct']:+.2f}%, DD{r['max_equity_drawdown_pct_upper']:.2f}%, "
            f"gate={r['gate']['passed']}, reasons={r['gate']['reasons']}"
        )
    md = "\n".join(lines)
    (out / "summary.md").write_text(md, encoding="utf-8")
    page = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Tier calibration</title>
    <style>body{{background:#101725;color:#eee;font:16px/1.6 system-ui;margin:24px}}
    pre{{white-space:pre-wrap;overflow-wrap:anywhere}}a{{color:#82d5f5}}</style>
    <h1>Tier theo R kỳ vọng</h1><pre>{html.escape(md)}</pre>
    <a href="tier_rank_audit.json">Tier theo giai đoạn</a> ·
    <a href="models.json">Mô hình đã khóa</a> ·
    <a href="selected_trades.json">Các lệnh</a></html>"""
    (out / "report.html").write_text(page, encoding="utf-8")
    write(
        out / "manifest.json",
        dict(
            run_id=stable_id(declaration),
            created_at=datetime.now(UTC),
            source="mt5_cache",
            strategy_version="ridge-tier-research-v1",
            start=start,
            end=end,
            performance_status="retrospective_tier_research",
            analysis_coverage=dict(trades=len(all_trades), analyses=len(all_trades)),
            assumptions=dict(money_mode=spec.account_currency, risk_fraction=0.01),
            warnings=[
                "reused data",
                "expectedR at entry",
                "not production tier",
                "independent validation missing",
            ],
        ),
    )
    print("TIER_COMPLETE", md, flush=True)


if __name__ == "__main__":
    main()
