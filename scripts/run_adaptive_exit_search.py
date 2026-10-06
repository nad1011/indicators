"""Retrospective risk-management comparison and descriptive tier calibration."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import itertools
import json
import pickle
import subprocess
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

import plotly.graph_objects as go

from indicators.domain import SymbolSpec, canonical_json, json_safe, stable_id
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
from indicators.tier_calibration import opportunity_rows


def write_json(path, value):
    path.write_text(
        json.dumps(json_safe(value), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def profiles():
    result = [("unchanged_stop", ExitRule())]
    result += [(f"be_{r}", ExitRule(breakeven_r=r)) for r in (0.5, 1, 1.5)]
    result += [(f"structure_be_{n}", ExitRule(structure_breakeven_bars=n)) for n in (3, 6, 12)]
    result += [
        (
            f"r_trail_{start}_{distance}",
            ExitRule(
                breakeven_r=0.5, trail_mode="r", trail_activation_r=start, trail_distance=distance
            ),
        )
        for start, distance in itertools.product((1, 2, 3), (0.5, 1, 1.5))
    ]
    result += [
        (
            f"bar_trail_{start}_{n}",
            ExitRule(
                breakeven_r=0.5,
                trail_mode="bars",
                trail_activation_r=start,
                trail_lookback=n,
                trail_distance=0.1,
            ),
        )
        for start, n in itertools.product((1, 2), (2, 3, 5))
    ]
    result += [
        (
            f"atr_trail_{start}_{multiple}",
            ExitRule(
                breakeven_r=0.5,
                trail_mode="atr",
                trail_activation_r=start,
                trail_distance=multiple,
                trail_lookback=14,
            ),
        )
        for start, multiple in itertools.product((1, 2, 3), (1, 2))
    ]
    result += [
        (f"stagnation_{n}_{r}", ExitRule(breakeven_r=0.5, stagnation_bars=n, stagnation_min_r=r))
        for n, r in itertools.product((6, 12, 24), (0.5, 1))
    ]
    return result


def filters():
    return [
        Candidate(threshold=t, session=session, direction=direction, h1=h1, smt=smt)
        for t, session, direction, h1, smt in itertools.product(
            (0, 45, 55, 60, 65, 70),
            ("all", "NY_cash", "London_or_NY"),
            ("both", "long", "short"),
            ("any", "aligned", "not_opposed"),
            ("any", "no_bonus"),
        )
        if t or smt != "no_bonus"
    ]


def stable_gate(result, detail):
    reasons = list(acceptance(result, 160, require_positive_r=True)["reasons"])
    if detail["mean_r"] is None or detail["mean_r"] < 0.15:
        reasons.append("mean_r_below_provisional_0.15")
    if detail["median_rolling_r"] is None or detail["median_rolling_r"] <= 0:
        reasons.append("nonpositive_median_rolling20_r")
    if (detail["positive_rolling_fraction"] or 0) < 0.6:
        reasons.append("less_than_60pct_positive_rolling20")
    if (detail["positive_quarter_fraction_active"] or 0) < 0.6:
        reasons.append("less_than_60pct_positive_active_quarters")
    years = list(detail["yearly_r"].values())
    if sum(v > 0 for v in years) < 4:
        reasons.append("fewer_than_four_positive_calendar_years")
    if not detail["bootstrap_mean_r_95"] or detail["bootstrap_mean_r_95"][0] <= 0:
        reasons.append("block_bootstrap_mean_r_includes_nonpositive")
    return dict(passed=not reasons, reasons=reasons)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cache", type=Path, default=Path("data/processed/nas100-five-year.sqlite")
    )
    parser.add_argument("--output", type=Path, default=Path("reports/nas100/adaptive-exits"))
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    with Store(args.cache) as store:
        keys = [("NAS100", "M5"), ("NAS100", "H1"), ("SP500", "M5"), ("SP500", "H1")]
        streams = {f"{s}_{tf}": store.load_candles(s, tf) for s, tf in keys}
        spec = SymbolSpec(**store.metadata("NAS100"))
    source_hash = hashlib.sha256(args.cache.read_bytes()).hexdigest()
    signal_files = [
        "strategy_core.py",
        "scoring.py",
        "sessions.py",
        "calendar.py",
        "research.py",
        "domain.py",
    ]
    signal_hash = hashlib.sha256(
        b"".join(Path("src/indicators", p).read_bytes() for p in signal_files)
    ).hexdigest()
    with args.cache.with_suffix(".search-setups.pkl").open("rb") as handle:
        cached = pickle.load(handle)  # Locally generated trusted cache only.
    if cached["key"] != source_hash + signal_hash:
        raise ValueError("signal cache mismatch; regenerate using original search script")
    signals = [s for s in cached["families"]["sweep_mss_ifvg"] if start <= s.inversion_time < end]
    series = CandleSeries(streams["NAS100_M5"])
    coverage = coverage_gate(streams, start, end)
    write_json(out / "data_quality.json", coverage)
    if not coverage["passed"]:
        raise ValueError("coverage/warmup failed")
    acquisition = json.loads(args.cache.with_suffix(".acquisition.json").read_text())
    snapshot = acquisition["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    configs, management = filters(), profiles()
    targets, holding = [2, 2.5, 3, 4], [(24, 16), (3, None)]
    implementation_hash = hashlib.sha256(
        b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
        + Path(__file__).read_bytes()
    ).hexdigest()
    declaration = dict(
        phase="retrospective_adaptive_exits",
        retrospective=True,
        start=start,
        end=end,
        configs=[asdict(c) for c in configs],
        profiles=[(n, asdict(p)) for n, p in management],
        targets=targets,
        holding=holding,
        count=len(configs) * len(management) * len(targets) * len(holding),
        risk_fraction=0.01,
        max_floating_drawdown_pct=10,
        account_currency=spec.account_currency,
        margin_rate=0.04,
        costs=costs,
        swap=swap,
        source_hash=source_hash,
        implementation_hash=implementation_hash,
        r_benchmarks=(
            "provisional mean>=0.15R, median20>0,60% positive rolling20/activequarters,"
            "4 positive years, bootstrap lower>0"
        ),
        limitations=[
            "All five years reused; no independent validation",
            "current margin/swap historical proxies",
            "cost-dependent RR rejection can change trade cohorts",
            "partial scale-out not implemented yet",
        ],
    )
    write_json(out / "search_space.json", declaration)
    membership = {c.candidate_id: {s.setup_id for s in signals if matches(s, c)} for c in configs}
    board, eligible = [], []
    batches = len(management) * len(targets) * len(holding)
    print("SEARCH_SPACE", declaration["count"], "profiles", len(management), flush=True)
    for batch, ((name, profile), target, (hours, flat)) in enumerate(
        itertools.product(management, targets, holding), 1
    ):
        rule = replace(profile, hours=hours, flat_hour=flat)
        episodes = {
            cost.name: [
                ep
                for s in signals
                if (ep := build_episode(retarget(s, target, spec), series, spec, cost, rule, swap))
            ]
            for cost in costs
        }
        for c in configs:
            conf = dict(filter=asdict(c), target_r=target, exit_rule=asdict(rule), profile=name)
            identity = stable_id("adaptive-exit-v1", canonical_json(conf))
            record = dict(candidate_id=identity, config=conf)
            selected_eps = {}
            for cost in costs:
                eps = [
                    ep
                    for ep in episodes[cost.name]
                    if ep["setup"].setup_id in membership[c.candidate_id]
                ]
                selected_eps[cost.name] = eps
                result = simulate_episodes(
                    eps, spec, keep_trades=False, start=start, end=end, margin_rate=0.04
                )
                record[cost.name] = result
            record["historical_cap_passed"] = all(
                acceptance(record[cost.name], 160, require_positive_r=True)["passed"]
                for cost in costs
            )
            board.append(record)
            if record["historical_cap_passed"]:
                detailed = dict(candidate_id=identity, config=conf)
                for cost in costs:
                    result = simulate_episodes(
                        selected_eps[cost.name], spec, start=start, end=end, margin_rate=0.04
                    )
                    trades = result.pop("trades")
                    detail = measure(trades, start, end)
                    detailed[cost.name] = result | dict(stability=detail)
                    detailed[cost.name + "_gate"] = stable_gate(result, detail)
                detailed["provisional_stability_passed"] = all(
                    detailed[cost.name + "_gate"]["passed"] for cost in costs
                )
                eligible.append(detailed)
        print(
            "ADAPTIVE_BATCH",
            batch,
            "/",
            batches,
            "rows",
            len(board),
            "historical_eligible",
            len(eligible),
            flush=True,
        )
        write_json(out / "checkpoint.json", dict(batch=batch, batches=batches, rows=len(board)))
        if batch % 8 == 0 or batch == batches:
            write_json(
                out / "partial_stability.json",
                dict(
                    incomplete=True,
                    batches_done=batch,
                    total_batches=batches,
                    eligible=eligible,
                    limitation="partial retrospective screen; not a frozen final winner",
                ),
            )
    write_json(out / "scoreboard.json", board)
    fields = ["candidate_id", "config", "historical_cap_passed"]
    fields += [
        f"{cost}_{key}"
        for cost in ["historical_spread", "stress"]
        for key in [
            "trade_count",
            "return_pct",
            "total_r",
            "max_equity_drawdown_pct_upper",
            "uncertain_trades",
            "risk_reserve_breaches",
            "execution_signature",
        ]
    ]
    with (out / "scoreboard.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in board:
            writer.writerow(
                {k: canonical_json(row[k]) if k == "config" else row[k] for k in fields[:3]}
                | {
                    f"{scenario}_{key}": value
                    for scenario in ["historical_spread", "stress"]
                    for key, value in row[scenario].items()
                    if f"{scenario}_{key}" in fields
                }
            )
    eligible.sort(key=lambda r: r["stress"]["total_r"], reverse=True)
    write_json(out / "eligible_stability.json", eligible)
    stable = [r for r in eligible if r["provisional_stability_passed"]]
    winner = (stable or eligible or [None])[0]
    write_json(
        out / "recommended_method.json",
        dict(
            retrospective=True,
            independently_validated=False,
            provisional_stability_passed=bool(stable),
            selected=winner,
        ),
    )
    # Descriptive calibration on common account-executed original-stop3R scenarios.
    audit, opportunity_ledger, account_audit, rejected_opportunities = [], [], [], []
    for cost in costs:
        eps = [
            ep
            for s in signals
            if (
                ep := build_episode(
                    retarget(s, 3, spec), series, spec, cost, ExitRule(hours=24, flat_hour=16), swap
                )
            )
        ]
        baseline = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
        opportunities, rejected = opportunity_rows(eps, spec, start, end, return_skipped=True)
        rejected_opportunities.extend(rejected)
        ep_ids = {ep["setup"].setup_id for ep in eps}
        rejected_opportunities.extend(
            dict(
                setup_id=s.setup_id,
                cost_scenario=cost.name,
                reason="episode_not_executable_under_entry_RR_or_deadline_rules",
            )
            for s in signals
            if s.setup_id not in ep_ids
        )
        opportunity_ledger.extend(opportunities)
        for t in ("S", "A", "B", "C"):
            group = [r for r in baseline["trades"] if r["tier"] == t]
            account_audit.append(
                dict(
                    cost=cost.name,
                    original_tier=t,
                    uncertain=sum(r["outcome_uncertain"] for r in group),
                    all_count=len(group),
                    quality="account cohort; fixed3R; no adaptive stop",
                    stats=measure([r for r in group if not r["outcome_uncertain"]], start, end),
                )
            )
            independent = [r for r in opportunities if r["tier"] == t]
            audit.append(
                dict(
                    cost=cost.name,
                    original_tier=t,
                    uncertain=sum(r["outcome_uncertain"] for r in independent),
                    all_count=len(independent),
                    quality="independent unique opportunities; separate10000USD accounts; fixed3R",
                    stats=measure(
                        [r for r in independent if not r["outcome_uncertain"]], start, end
                    ),
                )
            )
    write_json(out / "tier_audit.json", audit)
    write_json(out / "tier_opportunities.json", opportunity_ledger)
    write_json(out / "tier_account_cohort.json", account_audit)
    write_json(out / "tier_rejected_opportunities.json", rejected_opportunities)
    chosen_trades = []
    if winner:
        conf = winner["config"]
        chosen_filter = Candidate(**conf["filter"])
        for cost in costs:
            eps = [
                ep
                for s in signals
                if matches(s, chosen_filter)
                and (
                    ep := build_episode(
                        retarget(s, conf["target_r"], spec),
                        series,
                        spec,
                        cost,
                        ExitRule(**conf["exit_rule"]),
                        swap,
                    )
                )
            ]
            result = simulate_episodes(eps, spec, start=start, end=end, margin_rate=0.04)
            for t in result["trades"]:
                t.update(
                    candidate_id=winner["candidate_id"],
                    trade_id=stable_id(winner["candidate_id"], cost.name, t["setup_id"]),
                )
                chosen_trades.append(t)
    write_json(out / "recommended_trades.json", chosen_trades)
    render(out, board, eligible, stable, winner, chosen_trades, audit, declaration)
    print(
        "ADAPTIVE_COMPLETE",
        len(board),
        "eligible",
        len(eligible),
        "stable",
        len(stable),
        "winner",
        winner["candidate_id"] if winner else None,
        flush=True,
    )


def render(out, board, eligible, stable, winner, trades, audit, declaration):
    text = [
        "# NAS100: trailing stop và kiểm tra tier",
        "",
        f"Đã thử {len(board):,} cấu hình; {len(eligible)} cấu hình đạt giới hạn lịch sử; "
        f"{len(stable)} cấu hình đạt thêm các mốc R ổn định tạm đặt.",
        "",
        "Risk tối đa1% mỗi lệnh, drawdown gồm lỗ đang mở<=10%. "
        "TOÀN BỘ dữ liệu5năm đã xem; đây là nghiên cứu hồi cứu, chưa xác nhận trên dữ liệu mới.",
        "",
        "Các mốc R đều/cao tạm dùng: trung bình>=0,15R/lệnh, median chuỗi20lệnh>0, "
        ">=60% chuỗi20lệnh và quý có giao dịch cóR dương, >=4năm lịch cóR dương, "
        "khoảng bootstrap theo block không chứaR trung bình âm. "
        "Những mốc này không thay thế kiểm chứng độc lập "
        "và chưa điều chỉnh việc tìm kiếm nhiều cấu hình.",
    ]
    if winner:
        text += [
            "",
            "Cấu hình đề xuất hồi cứu:",
            canonical_json(winner["config"]),
            "",
            "| Chi phí | Lệnh | TotalR | R/lệnh | Lợi nhuận | DD gồm lỗ mở | Median20lệnhR |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for cost in ["historical_spread", "stress"]:
            r = winner[cost]
            detail = r["stability"]
            text.append(
                f"| {cost} | {r['trade_count']} | {r['total_r']:.2f} | "
                f"{detail['mean_r']:.3f} | {r['return_pct']:+.2f}% | "
                f"{r['max_equity_drawdown_pct_upper']:.2f}% | {detail['median_rolling_r']:.2f} |"
            )
        text += [
            "",
            "Lý do chưa đạt các mốc tạm đặt:",
            canonical_json({s: winner[s + "_gate"] for s in ["historical_spread", "stress"]}),
            "",
        ]
    text += [
        "",
        "## Tier gốc có dự báo tỷ lệ thắng không?",
        "",
        "Cùng mục tiêu3R, stop gốc và đóng16:00NY. Các tier là nhãn đã có ở thời điểm tín hiệu. "
        "Mỗi tín hiệu có một tài khoản chẩn đoán riêng10.000USD để lệnh tier thấp "
        "không che mất cơ hội tier cao chồng thời gian; không cộng equity của các tài khoản. "
        "Không cộng mẫu giữa các mức phí. "
        "Outcome không chắc chắn được đếm riêng và không dùng để suy ra khả năng thắng.",
        "",
        "| Chi phí | Tier | Lệnh chắc chắn | Tỷ lệ thắng | R trung bình | Win rate95% |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in audit:
        r = row["stats"]
        if r["trades"]:
            text.append(
                f"| {row['cost']} | {row['original_tier']} | {r['trades']} | "
                f"{100 * r['win_rate']:.1f}% | {r['mean_r']:.3f} | "
                f"{100 * r['win_rate_95'][0]:.1f}–{100 * r['win_rate_95'][1]:.1f}% |"
            )
    text += [
        "",
        "Tier là điểm heuristic, chưa phải xác suất thắng. "
        "Chưa tự thay ngưỡng tier sản phẩm bằng kết quả đã tối ưu trên quá khứ. "
        "Risk cho entry có thể bị từ chối theoRR sau chi phí; hãy xét số lệnh giữa hai mức phí. "
        "Chưa thử chốt từng phần trong lượt này; swap/margin lịch sử dùng snapshot hiện tại.",
    ]
    md = "\n".join(text)
    (out / "summary.md").write_text(md, encoding="utf-8")
    journal = ["# Nhật ký giao dịch của ứng viên hồi cứu", ""]
    for t in trades:
        journal += [
            f"## {t['trade_id']}",
            f"{t['cost_scenario']}: {t['direction']}, {t['entry_time']} → {t['exit_time']}; "
            f"{t['exit_reason']}, {t['net_r']:.3f}R; risk{t['risk_money']:.2f} "
            f"{declaration['account_currency']}. "
            f"Tier gốc{t['tier']}, stop thay đổi{len(t['stop_updates'])}lần; "
            f"uncertain={t['outcome_uncertain']}",
            "",
        ]
    (out / "trade_journal.md").write_text("\n".join(journal), encoding="utf-8")
    chart = ""
    if winner:
        fig = go.Figure()
        for cost in ["historical_spread", "stress"]:
            cohort = [t for t in trades if t["cost_scenario"] == cost]
            fig.add_trace(
                go.Scatter(
                    x=[t["exit_time"] for t in cohort],
                    y=[t["equity_after"] for t in cohort],
                    name=cost,
                )
            )
        fig.update_layout(template="plotly_dark", title="Số dư đóng lệnh; floatingDD trong bảng")
        chart = fig.to_html(full_html=False, include_plotlyjs=True, config={"responsive": True})
    page = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>NAS100 adaptive exits</title><style>
    body{{background:#101725;color:#e2eaf3;font:16px/1.6 system-ui;margin:24px}}
    pre{{white-space:pre-wrap;overflow-wrap:anywhere}}a{{color:#82d5f5}}</style>
    <h1>NAS100: thoát lệnh và tier</h1><pre>{html.escape(md)}</pre><p>
    <a href="scoreboard.csv">Toàn bộ cấu hình</a> ·
    <a href="eligible_stability.json">Độ ổn định R</a> ·
    <a href="tier_audit.json">Tier audit</a> ·
    <a href="recommended_trades.json">Mọi lệnh ứng viên</a> ·
    <a href="trade_journal.md">Nhật ký</a></p>{chart}</html>"""
    (out / "report.html").write_text(page, encoding="utf-8")
    write_json(
        out / "manifest.json",
        dict(
            run_id=stable_id(canonical_json(declaration)),
            created_at=datetime.now(UTC),
            source="mt5_cache",
            start=declaration["start"],
            end=declaration["end"],
            strategy_version="adaptive-exits-v1",
            performance_status="retrospective_stability_candidate"
            if stable
            else "stability_not_proven",
            commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            analysis_coverage=dict(trades=len(trades), analyses=len(trades)),
            assumptions=dict(money_mode=declaration["account_currency"], risk_fraction=0.01),
            warnings=[
                "retrospective",
                "multiple testing",
                "swap/margin proxy",
                "tier uncalibrated",
            ],
        ),
    )


if __name__ == "__main__":
    main()
