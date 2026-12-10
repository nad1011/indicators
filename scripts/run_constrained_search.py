"""Search a preregistered IFVG family at 1% risk, with equity DD <=10% gates."""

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

from indicators.domain import StrategyConfig, SymbolSpec, canonical_json, json_safe, stable_id
from indicators.research import Costs, ifvg_control
from indicators.research_search import (
    Candidate,
    CandleSeries,
    ExitRule,
    acceptance,
    build_episode,
    coverage_gate,
    frozen_winner,
    matches,
    retarget,
    simulate_episodes,
    unique_shortlist,
)
from indicators.storage import Store
from indicators.strategy_core import replay


def write_json(path, data):
    path.write_text(json.dumps(json_safe(data), ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: canonical_json(v) if isinstance(v, (dict, list, tuple)) else v
                    for k, v in json_safe(row).items()
                }
            )


def grid():
    filters = []
    for family in ("sweep_mss_ifvg", "ifvg_observation"):
        for threshold, session, direction, h1, smt in itertools.product(
            (0, 45, 55, 60, 65, 70, 75) if family == "sweep_mss_ifvg" else (0,),
            ("all", "Asia", "London", "New York", "NY_cash", "London_or_NY"),
            ("both", "long", "short"),
            ("any", "aligned", "not_opposed", "opposed")
            if family == "sweep_mss_ifvg"
            else ("any",),
            ("any", "divergent", "no_bonus") if family == "sweep_mss_ifvg" else ("any",),
        ):
            # Removing SMT points at threshold 0 is identical to not filtering.
            if threshold == 0 and smt == "no_bonus":
                continue
            filters.append(Candidate(family, threshold, session, direction, h1, smt))
    return filters


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cache", type=Path, default=Path("data/processed/nas100-five-year.sqlite")
    )
    parser.add_argument("--output", type=Path, default=Path("reports/nas100/constrained-search"))
    parser.add_argument(
        "--breakeven", action="store_true", help="Exploratory follow-up exit search"
    )
    parser.add_argument(
        "--exploratory-full",
        action="store_true",
        help="Retrospective full-history fit; no untouched validation claim",
    )
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    start = datetime(2021, 10, 6, 17, 20, tzinfo=UTC)
    selection_end = datetime(2024, 10, 6, 17, 20, tzinfo=UTC)
    validation_end = datetime(2025, 10, 6, 17, 20, tzinfo=UTC)
    end = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
    fit_end = end if args.exploratory_full else selection_end
    with Store(args.cache) as store:
        streams = [
            store.load_candles(symbol, tf)
            for symbol, tf in [("NAS100", "M5"), ("NAS100", "H1"), ("SP500", "M5"), ("SP500", "H1")]
        ]
        spec = SymbolSpec(**store.metadata("NAS100"))
    source_hash = hashlib.sha256(args.cache.read_bytes()).hexdigest()
    models_hash = hashlib.sha256(
        b"".join(p.read_bytes() for p in sorted(Path("src/indicators").glob("*.py")))
        + Path(__file__).read_bytes()
    ).hexdigest()
    setup_file = args.cache.with_suffix(".search-setups.pkl")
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
    cache_key = source_hash + signal_hash
    families = None
    if setup_file.exists():
        # This is an internally generated local cache, never an arbitrary external pickle.
        with setup_file.open("rb") as handle:
            saved = pickle.load(handle)
        if saved["key"] == cache_key:
            families = saved["families"]
    if families is None:
        print("REPLAY_START", flush=True)
        new = replay(*streams, StrategyConfig(threshold=0), spec)
        print("SWEEP_SETUPS", len(new), flush=True)
        control = ifvg_control(streams[0])
        families = {"sweep_mss_ifvg": new, "ifvg_observation": control}
        with setup_file.open("wb") as handle:
            pickle.dump(dict(key=cache_key, families=families), handle)
    print("SETUP_COUNTS", {k: len(v) for k, v in families.items()}, flush=True)
    series = CandleSeries(streams[0])
    stream_dict = dict(
        zip(["NAS100_M5", "NAS100_H1", "SP500_M5", "SP500_H1"], streams, strict=True)
    )
    coverage = coverage_gate(stream_dict, start, end)
    write_json(out / "data_quality.json", coverage)
    if not coverage["passed"]:
        raise ValueError("Five-year coverage/warmup gate failed: " + str(coverage["reasons"]))
    margin_rate = 0.04
    currency = spec.account_currency
    costs = [
        Costs("historical_spread", use_historical_spread=True),
        Costs("stress", 2, 1, use_historical_spread=True),
    ]
    # Current MT5 snapshot: swap_mode=points, signed charge converted to price points.
    acquisition = json.loads(args.cache.with_suffix(".acquisition.json").read_text())
    snapshot = acquisition["swap_snapshot"]
    swap = dict(
        long=max(0, -snapshot["swap_long"] * spec.point),
        short=max(0, -snapshot["swap_short"] * spec.point),
        triple_weekday=(snapshot["swap_rollover3days"] + 6) % 7,
    )
    filters = grid()
    targets = [None, 1.25, 1.5, 2.0, 2.5, 3.0]
    exits = [(1, None), (3, None), (6, None), (24, None), (24, 16)]
    breakeven_levels = (
        [None, 0.5, 1.0, 1.5]
        if args.exploratory_full
        else [0.5, 1.0, 1.5]
        if args.breakeven
        else [None]
    )
    preregistered = dict(
        schema="constrained-search-v1",
        risk_fraction=0.01,
        max_drawdown_pct=10,
        candidate_count=len(filters) * len(targets) * len(exits) * len(breakeven_levels),
        filters=[asdict(f) for f in filters],
        targets=targets,
        exits=exits,
        breakeven_levels=breakeven_levels,
        phase="exploratory_followup" if args.breakeven else "first_preregistered_screen",
        selection_start=start,
        selection_end=selection_end,
        fitting_end=fit_end,
        retrospective=args.exploratory_full,
        validation_end=validation_end,
        end=end,
        selection_criterion="stress return/DD on development; dedupe; evaluate every dev passer",
        execution="next_open",
        costs=costs,
        swap=swap,
        margin_rate=margin_rate,
        margin_evidence="MT5 snapshot: 400 USD per1lot NAS100 at10000, buy/sell; historical proxy",
        account_currency=currency,
        financing_assumption="current swap snapshot; UTC midnight rollover; historical proxy",
        equity_drawdown="conservative floating OHLC upper bound; balance separately",
        multiple_testing="large search, validation needed; reused last six months not pristine OOS",
        source_hash=source_hash,
        implementation_hash=models_hash,
        limitations="data holes; observation-control differs from position-dependent legacy/Pine",
    )
    write_json(out / "search_space.json", preregistered)
    # Filter membership is fixed using setup-time fields, before any outcomes are inspected.
    membership = {
        f.candidate_id: {s.setup_id for s in families[f.family] if matches(s, f)} for f in filters
    }
    scoreboard = []
    for batch, (target, (hours, flat_hour), breakeven_r) in enumerate(
        itertools.product(targets, exits, breakeven_levels), 1
    ):
        for family, signals in families.items():
            episodes = {}
            for cost in costs:
                episodes[cost.name] = [
                    ep
                    for s in signals
                    if start <= s.inversion_time < fit_end
                    and (
                        ep := build_episode(
                            retarget(s, target, spec),
                            series,
                            spec,
                            cost,
                            ExitRule(hours=hours, flat_hour=flat_hour, breakeven_r=breakeven_r),
                            swap,
                        )
                    )
                    is not None
                ]
            for f in (f for f in filters if f.family == family):
                candidate = replace(
                    f, target_r=target, hours=hours, flat_hour=flat_hour, breakeven_r=breakeven_r
                )
                ids = membership[f.candidate_id]
                row = dict(candidate_id=candidate.candidate_id, **asdict(candidate))
                for cost in costs:
                    selected = [ep for ep in episodes[cost.name] if ep["setup"].setup_id in ids]
                    result = simulate_episodes(
                        selected,
                        spec,
                        keep_trades=False,
                        start=start,
                        end=fit_end,
                        margin_rate=margin_rate,
                    )
                    row[cost.name] = result
                gate = acceptance(row["stress"], 100)
                base_gate = acceptance(row["historical_spread"], 100)
                row["development_passed"] = gate["passed"] and base_gate["passed"]
                row["rejection_reasons"] = gate["reasons"] + [
                    "historical_" + r for r in base_gate["reasons"]
                ]
                dd = row["stress"]["max_equity_drawdown_pct_upper"]
                row["rank_score"] = (
                    row["stress"]["return_pct"]
                    if args.exploratory_full
                    else row["stress"]["return_pct"] / max(dd, 1)
                )
                row["selection_period"] = (
                    "retrospective_full" if args.exploratory_full else "development"
                )
                scoreboard.append(row)
        print(
            "SEARCH_BATCH",
            batch,
            "/",
            30 * len(breakeven_levels),
            "rows",
            len(scoreboard),
            flush=True,
        )
        write_json(out / "checkpoint.json", dict(batch=batch, rows=len(scoreboard)))
    write_json(out / "scoreboard.json", scoreboard)
    flat_rows = [
        {k: v for k, v in row.items() if k not in ("historical_spread", "stress")}
        | {
            f"{scenario}_{k}": v
            for scenario in ("historical_spread", "stress")
            for k, v in row[scenario].items()
            if k != "trades"
        }
        for row in scoreboard
    ]
    write_csv(out / "scoreboard.csv", flat_rows)
    passing = sorted(
        [r for r in scoreboard if r["development_passed"]],
        key=lambda r: r["rank_score"],
        reverse=True,
    )
    fallback = sorted(
        [r for r in scoreboard if r["stress"]["trade_count"] >= 100],
        key=lambda r: r["rank_score"],
        reverse=True,
    )
    shortlist = unique_shortlist(passing) if passing else unique_shortlist(fallback, 30)
    if args.exploratory_full:
        shortlist = shortlist[:30]
    write_json(out / "frozen_development_shortlist.json", shortlist)
    print("FROZEN_SHORTLIST", len(shortlist), "development_passers", len(passing), flush=True)
    # Validation is opened only after the shortlist above has been frozen on development.
    write_json(
        out / "frozen_selection.json",
        dict(
            winner=shortlist[0]["candidate_id"] if shortlist else None,
            rule="retrospective full-history fit"
            if args.exploratory_full
            else "development rank frozen before validation/audit; alternatives exploratory",
        ),
    )
    evaluated = []
    all_trades = []
    for row in shortlist:
        candidate = Candidate(**{k: row[k] for k in asdict(Candidate())})
        signals = [s for s in families[candidate.family] if matches(s, candidate)]
        record = dict(
            candidate_id=candidate.candidate_id,
            config=asdict(candidate),
            development_passed=row["development_passed"],
            development=row["stress"],
            fitting=row["stress"],
        )
        for cost in costs:
            eps = [
                ep
                for s in signals
                if start <= s.inversion_time < end
                and (
                    ep := build_episode(
                        retarget(s, candidate.target_r, spec),
                        series,
                        spec,
                        cost,
                        ExitRule(
                            hours=candidate.hours,
                            flat_hour=candidate.flat_hour,
                            breakeven_r=candidate.breakeven_r,
                        ),
                        swap,
                    )
                )
            ]
            for split, left, right in [
                ("development", start, selection_end),
                ("validation", selection_end, validation_end),
                ("audit_partly_reused", validation_end, end),
                ("full", start, end),
            ]:
                result = simulate_episodes(
                    eps, spec, start=left, end=right, margin_rate=margin_rate
                )
                for t in result.pop("trades"):
                    t.update(
                        candidate_id=candidate.candidate_id,
                        split=split,
                        trade_id=stable_id(candidate.candidate_id, cost.name, split, t["setup_id"]),
                    )
                    all_trades.append(t)
                record[split + "_" + cost.name] = result
        record["validation_gate"] = acceptance(record["validation_stress"], 30)
        record["development"] = record["development_stress"]
        record["audit_gate"] = acceptance(record["audit_partly_reused_stress"], 30)
        record["full_gate"] = acceptance(record["full_stress"], 160)
        for split in ("validation", "audit_partly_reused", "full"):
            key = "audit_gate" if split == "audit_partly_reused" else split + "_gate"
            base_gate = acceptance(record[split + "_historical_spread"], 30)
            record[key]["passed"] &= base_gate["passed"]
            record[key]["reasons"] += ["historical_" + r for r in base_gate["reasons"]]
        evaluated.append(record)
    write_json(out / "shortlist_validation.json", evaluated)
    robust = [
        r
        for r in evaluated
        if r["development_passed"]
        and r["validation_gate"]["passed"]
        and r["audit_gate"]["passed"]
        and r["full_gate"]["passed"]
    ]
    selected = frozen_winner(evaluated)
    selected_passed = bool(selected and selected in robust)
    write_json(
        out / "selected_method.json",
        dict(
            passed_all_gates=selected_passed,
            retrospective=args.exploratory_full,
            historical_cap_passed=bool(selected and selected["full_gate"]["passed"]),
            selected=selected,
            exploratory_alternatives_passing=[r["candidate_id"] for r in robust],
        ),
    )
    write_json(out / "shortlist_trades.json", all_trades)
    write_csv(out / "shortlist_trades.csv", all_trades)
    journal = [
        "# Nhận xét mọi giao dịch của shortlist",
        "",
        "Mô phỏng next-open; risk tối đa 1% gồm reserve chi phí. Các split/scenario chồng lấn.",
        "",
    ]
    for t in all_trades:
        journal += [
            f"## {t['trade_id']}",
            "",
            f"Setup {t['setup_id']}; candidate {t['candidate_id']}; "
            f"{t['split']} / {t['cost_scenario']}. "
            f"{t['direction']}, entry {t['entry_time']}, thoát {t['exit_time']}: "
            f"{t['exit_reason']}; net {t['net_r']:.3f}R, P/L {t['pnl_money']:.2f} {currency}. "
            f"Risk {t['risk_money']:.2f} {currency}; "
            f"financing {t['financing_money']:.2f} {currency}. "
            f"Điểm {t['total']}, H1 {t['h1_status']}, SMT {t['smt_status']}; "
            f"outcome_uncertain={t['outcome_uncertain']}. "
            "Đây là giải thích quy tắc, không phải xác suất thắng.",
            "",
        ]
    (out / "trade_journal.md").write_text("\n".join(journal), encoding="utf-8")
    render(out, scoreboard, evaluated, selected, selected_passed, all_trades, preregistered)
    print(
        json.dumps(
            dict(
                candidates=len(scoreboard),
                development_passers=len(passing),
                all_gate_passers=len(robust),
                selected=selected,
            ),
            default=str,
        ),
        flush=True,
    )


def render(out, scoreboard, evaluated, selected, passed, trades, manifest):
    status = (
        "Có ứng viên đạt các cổng kiểm tra lịch sử"
        if passed
        else "Chưa tìm được phương pháp đạt đủ yêu cầu"
    )
    if manifest.get("retrospective"):
        status = "Sàng lọc hồi cứu — cần forward demo để xác nhận"
    text = [
        "# Nghiên cứu NAS100: risk 1%, equity drawdown tối đa 10%",
        "",
        status,
        f"Đã thử {len(scoreboard):,} cấu hình; khóa {len(evaluated)} ứng viên khác nhau.",
        "Validation một năm; audit năm cuối có sáu tháng đã xem trước. "
        "Không bảo đảm kết quả tương lai.",
        "Drawdown gồm lỗ thả nổi, dùng upper bound OHLC bảo thủ. "
        "Swap dùng snapshot hiện tại, không phải lịch sử phí thật.",
        "",
    ]
    if manifest.get("retrospective"):
        text += [
            "TOÀN BỘ 5 NĂM ĐÃ DÙNG ĐỂ CHỌN CẤU HÌNH. Các split chỉ là phân tích lại, "
            "không phải validation độc lập. Không xem kết quả này là chứng minh edge.",
            "",
        ]
    if selected:
        text += [
            "Cấu hình đứng đầu hồi cứu:"
            if manifest.get("retrospective")
            else "Cấu hình ứng viên đứng đầu theo development:",
            canonical_json(selected["config"]),
            "",
        ]
        for split in [
            "development",
            "validation_stress",
            "audit_partly_reused_stress",
            "full_stress",
        ]:
            r = selected[split]
            text += [
                f"- {split}: {r['trade_count']} trades, return {r['return_pct']:.2f}%, "
                f"equity DD upper {r['max_equity_drawdown_pct_upper']:.2f}%, "
                f"uncertain {r['uncertain_trades']}."
            ]
    (out / "summary.md").write_text("\n".join(text), encoding="utf-8")
    rows = []
    for record in evaluated:
        config = record["config"]
        r = record["full_stress"]
        rows.append(
            "<tr>"
            + "".join(
                f"<td>{html.escape(str(v))}</td>"
                for v in [
                    record["candidate_id"],
                    canonical_json(config),
                    r["trade_count"],
                    f"{r['return_pct']:.2f}%",
                    f"{r['max_equity_drawdown_pct_upper']:.2f}%",
                    record["validation_gate"]["passed"],
                    record["audit_gate"]["passed"],
                    record["full_gate"]["reasons"],
                ]
            )
            + "</tr>"
        )
    chart = ""
    if selected:
        chosen = [
            t
            for t in trades
            if t["candidate_id"] == selected["candidate_id"]
            and t["split"] == "full"
            and t["cost_scenario"] == "stress"
        ]
        fig = go.Figure(
            go.Scatter(
                x=[t["exit_time"] for t in chosen],
                y=[t["equity_after"] for t in chosen],
                name="Closed equity",
            )
        )
        fig.update_layout(
            title="Ứng viên đầu: closed equity; floating DD nằm trong bảng", template="plotly_dark"
        )
        chart = fig.to_html(full_html=False, include_plotlyjs=True)
    page = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>NAS100 constrained search</title><style>
    body{{font:15px system-ui;background:#101725;color:#dee6ef;margin:24px}}
    table{{border-collapse:collapse;font-size:12px}}
    td,th{{padding:10px;border-bottom:1px solid #40536d}}a{{color:#6ec8ed}}
    .scroll{{overflow:auto}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}</style><h1>{status}</h1>
    <pre>{html.escape(chr(10).join(text))}</pre><p>
    <a href="scoreboard.csv">Toàn bộ cấu hình CSV</a> ·
    <a href="search_space.json">Phép thử đã khai báo</a> ·
    <a href="shortlist_validation.json">Validation</a> ·
    <a href="shortlist_trades.csv">Mọi trade shortlist</a> ·
    <a href="trade_journal.md">Nhận xét</a></p>{chart}
    <div class="scroll"><table><thead><tr><th>ID</th><th>Cấu hình</th><th>Lệnh full</th>
    <th>Return stress</th><th>Equity DD upper</th><th>Validation pass</th>
    <th>Audit pass</th><th>Lý do loại full</th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></div></html>"""
    (out / "report.html").write_text(page, encoding="utf-8")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    write_json(
        out / "manifest.json",
        dict(
            run_id=stable_id(canonical_json(manifest)),
            source="mt5_cache",
            created_at=datetime.now(UTC),
            strategy_version="constrained-search-v1",
            performance_status="research_candidate" if passed else "no_method_passes_all_gates",
            start=manifest["selection_start"],
            end=manifest["end"],
            commit=commit,
            analysis_coverage=dict(trades=len(trades), analyses=len(trades)),
            warnings=["multiple testing", "swap proxy", "partly reused audit", "unverified gaps"],
            assumptions=dict(money_mode=manifest["account_currency"], risk_fraction=0.01),
        ),
    )


if __name__ == "__main__":
    main()
