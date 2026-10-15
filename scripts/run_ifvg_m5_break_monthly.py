"""Declared completed M5-break confirmations on independent monthly accounts."""

import gzip
import hashlib
import itertools
import json
import math
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from build_trade_journal_report import csv_file
from run_continuity_reclaim_monthly import report_html
from run_earned_target_monthly import monthly_account
from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_h1_session_continuity_study import summarize
from run_monthly_reset_journal import cycle_journal

from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.ifvg_m5_break import BreakRule, PivotBook, confirmed_source
from indicators.monthly_reset import month_windows
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/ifvg-m5-break-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def configurations():
    policies = [
        ("direct", None, None),
        ("direct_body0.5", None, 0.5),
        ("mss1", BreakRule(1, 0.25), None),
        ("mss2", BreakRule(2, 0.5), None),
        ("sweep_mss1", BreakRule(1, 0.25, sweep_required=True), None),
        ("sweep_mss2", BreakRule(2, 0.5, sweep_required=True), None),
    ]
    return [
        dict(
            source="continuity_fast24",
            entry_mode=policy,
            entry_policy=policy,
            break_rule=rule,
            minimum_inversion_body_atr=body,
            regional_mode="swing",
            lookback=6,
            buffer_atr=0.05,
            stop_mode="regional",
            target_r=2.25,
            maximum_positions=3,
            support_mode=support,
            trailing=False,
            minimum_extension_r=None if policy == "direct" and support == "none" else 1,
            spread_floor_points=1.52,
        )
        for (policy, rule, body), support in itertools.product(policies, ("none", "breakout"))
    ]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared run cannot be overwritten")
    windows, configs = month_windows(START, END), configurations()
    paths = [
        Path(__file__),
        *[
            Path(f"scripts/{name}.py")
            for name in (
                "run_earned_target_monthly",
                "build_trade_journal_report",
                "run_h1_session_continuity_study",
                "run_continuity_reclaim_monthly",
                "run_monthly_reset_journal",
                "run_h1_m5_capacity",
                "run_h1_m5_daily_three_search",
            )
        ],
        *[
            Path(f"src/indicators/{name}.py")
            for name in (
                "ifvg_m5_break",
                "h1_session_continuity",
                "continuity_reclaim",
                "earned_account",
                "earned_management",
                "h1_m5_reclaim_confirmation",
                "h1_m5_limit_entry",
                "h1_m5_management",
                "h1_m5_margin_audit",
                "regional_account",
                "regional_stop",
                "trade_journal_report",
                "monthly_reset",
                "research_search",
                "research",
                "domain",
                "calendar",
            )
        ],
        Path("src/indicators/ui/trade_journal.html"),
        Path("src/indicators/ui/monthly_distribution.js"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            database_sha256=SOURCE_HASH,
            signal_source_sha256={SOURCE.as_posix(): source_hash},
            code_sha256=hashes,
            configurations=configs,
            account_count=len(configs) * len(COSTS),
            windows=windows,
            cost_levels=COSTS,
            swap_proxy=SWAP,
            spread_floor_points=1.52,
            initial_equity=10000,
            floor=9000,
            sizing="1% entry equity for SL and modeled fill fees; no future financing reserve",
            selection="inversion or subsequent closed break of locked OPEN-known M5pivot",
            same_clock_order="unchanged original parent ID, before outcomes",
            hypothesis="Completed M5structural displacement may strengthen IFVG entry evidence",
            threshold_arithmetic="exact decimal components except archived fixed swing6 control",
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            limitations=[
                "Reused exploratory history; no unused holdout or fitted tiers",
                "1.52-point floor sensitivity assumption, not verified historical broker spread",
                "Gap/financing losses may exceed risk/floor; no loss clipping",
                "Observed NY weekdays including zero and deficient days",
                "Commission zero and swap/margin proxies unvalidated live",
            ],
        ),
    )
    bars, _, spec = load(DATABASE)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    with gzip.open(SOURCE, "rt", encoding="utf-8") as stream:
        saved = restore(json.load(stream))
    parents = [Setup(**s) for s in saved["setups"] if START <= s["inversion_time"] < END]
    timeline = ContextTimeline(saved["context_events"])
    books = {width: PivotBook(series, width, spec) for width in (1, 2)}
    cache, decision_files, region_skips = {}, {}, []
    for cfg in configs[::2]:
        policy, rule = cfg["entry_policy"], cfg["break_rule"]
        decisions, selected, counts = [], [], Counter()
        if rule is not None:
            source = confirmed_source(
                parents, series, timeline, spec, rule, books[rule.pivot_width]
            )
            decisions = source["decisions"]
            confirmed = source["setups"]
        else:
            confirmed = []
            for parent in parents:
                i = series.by_close.get(parent.inversion_time)
                body = None
                passed = i is not None
                if passed:
                    b = series.bars[i]
                    sign = 1 if parent.direction == "long" else -1
                    body = sign * (Decimal(str(b.close)) - Decimal(str(b.open)))
                    minimum = cfg["minimum_inversion_body_atr"]
                    passed = minimum is None or body >= Decimal(str(minimum)) * Decimal(
                        str(parent.details["atr_inversion"])
                    )
                decisions.append(
                    dict(
                        parent_setup_id=parent.setup_id,
                        original_inversion_time=parent.inversion_time,
                        status="direct" if passed else "inversion_body_rejected",
                        selected=passed,
                        directional_body=float(body) if body is not None else None,
                    )
                )
                if passed:
                    confirmed.append(parent)
        for child in confirmed:
            try:
                selected.append(transform(child, bars, spec, RegionalRule("swing", 6, 0.05)))
            except ValueError as exc:
                region_skips.append(dict(policy=policy, id=child.setup_id, reason=str(exc)))
        path = OUT / f"{policy}-confirmations.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            for decision in decisions:
                counts[decision["status"]] += 1
                counts["selected"] += bool(decision["selected"])
                stream.write(canonical_json(decision) + "\n")
        cache[policy] = selected
        decision_files[policy] = dict(
            file=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            counts=counts,
            regional_selected=len(selected),
        )
    write(OUT / "regional-skips.json", region_skips)
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("ifvg-m5-break-monthly-v1", cfg)
        support = "TP cố định2.25R" if cfg["support_mode"] == "none" else "TP4R sau >1R + breakout"
        name = f"{cfg['entry_policy']} / {support}"
        rule = cfg["break_rule"]
        geometry = "SL sau6nến M5 hoàn tất tại entry"
        constraints = ""
        if rule:
            constraints += (
                f" M5 phá swing pivot{rule.pivot_width} đã biết trước open inversion;"
                f" thân cùng hướng ≥{rule.body_atr:g}ATR gốc, chờ tối đa6nến."
            )
            if rule.sweep_required:
                constraints += " Sweep trước nến xác nhận, không quá60phút."
        elif cfg["minimum_inversion_body_atr"]:
            constraints += " Thân nến inversion ≥.5ATR gốc."
        group = dict(
            id=ident,
            code=f"M{len(groups) + 1:02d}",
            name=name,
            rules=(
                "H1 hoàn tất cùng hướng, M5 IFVG; entry open M5 sau nến xác nhận. "
                + geometry
                + "+.05ATR; "
                + support
                + "."
                + constraints
                + " Risk1%equity gồm SL/phí khớp; BE sau nến trước >1R rồi sweep/rejection"
                " hoặc pullback FVG mạnh. Không chốt một phần/hạn giữ lệnh."
                " Tối đa3vị thế; reset mỗi tháng10,000USD/sàn9,000USD gồm floating."
                " Spreadfloor1.52điểm là giả định độ nhạy."
            ),
            accounts={},
        )
        for costs in COSTS:
            aid = stable_id("ifvg-m5-break-account-v1", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as stream:
                for window in windows:
                    result = monthly_account(
                        cache[cfg["entry_policy"]],
                        series,
                        spec,
                        costs,
                        window,
                        cfg,
                    )
                    month, public = cycle_journal(result, cfg, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
                        evidence = raw["setup"].details.get("break_evidence")
                        if evidence:
                            detail = raw["setup"].details
                            trade["entry_reason"] = (
                                f"H1 theo hướng {trade['direction']}; IFVG gốc đảo chiều lúc"
                                f" {detail['parent_inversion_time'].isoformat()}."
                                f" M5 đóng phá swing {evidence['pivot']['price']:g}"
                                f" đã xác nhận lúc {evidence['pivot']['known_at'].isoformat()},"
                                f" thân {evidence['directional_body']:g}điểm"
                                f" sau {evidence['bars_after_inversion']}nến."
                                f" Entry open M5 sau xác nhận, giá khớp {trade['entry']:g}."
                            )
                            trade["entry_reason"] += (
                                " Có sweep trước nến xác nhận trong60phút."
                                if evidence["earlier_recent_sweep"]
                                else " Không bắt buộc sweep trước."
                            )
                        for update, note in zip(
                            raw["management_updates"],
                            trade["management"],
                            strict=True,
                        ):
                            ev = update["evidence"]
                            if "minimum_extension_r" in ev:
                                note["note"] += (
                                    f" Nến đóng đạt {ev['extension_close_r']:.3f}R gross."
                                )
                    months.append(month)
                    trades.extend(public)
                    daily.update(result["daily_counts"])
                    stream.write(canonical_json(dict(window=window, result=result)) + "\n")
            summary = summarize(months, trades, daily) | month_statistics(months)
            data = dict(
                account_id=aid,
                account_mode="monthly_reset",
                strategy=name,
                config=cfg,
                cost=costs.name,
                currency="USD",
                timezone="America/New_York",
                months=months,
                trades=trades,
                summary=summary,
                source=raw_path.as_posix(),
                source_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                selection=decision_files[cfg["entry_policy"]],
            )
            write(OUT / f"{aid}.json", data)
            csv_file(
                OUT / f"{aid}-months.csv", months, [k for k in months[0] if k != "entry_rejections"]
            )
            csv_file(
                OUT / f"{aid}-trades.csv",
                trades,
                [k for k in trades[0] if k not in ("management", "regional_evidence")]
                if trades
                else ["cycle_month", "id", "profit_money"],
            )
            group["accounts"][costs.name] = dict(
                id=aid,
                file=f"{aid}.json",
                monthly_csv=f"{aid}-months.csv",
                trade_csv=f"{aid}-trades.csv",
                summary=summary,
            )
            rows.append(
                dict(code=group["code"], id=aid, config=cfg, cost=costs.name, summary=summary)
            )
            write(OUT / "progress.json", dict(completed=len(rows), accounts=24, latest=rows[-1]))
            print(
                f"{len(rows)}/24 {group['code']}/{costs.name}: {len(trades)} entries; "
                f"mean {summary['average_monthly_r']:+.3f}R; "
                f"median {summary['median_monthly_r']:+.3f}R; "
                f"days>=3 {summary['fraction_days_at_least_three']:.1%}; "
                f"floor breaches {summary['floor_breach_months']}",
                flush=True,
            )
        groups.append(group)
    write(
        OUT / "index.json",
        dict(
            created_at=datetime.now(UTC),
            account_mode="monthly_reset",
            currency="USD",
            strategies=groups,
            strategy_count=12,
            accounts=24,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    (OUT / "report.html").write_text(report_html(), encoding="utf-8")
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-ifvg-m5-break-monthly-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            account_mode="monthly_reset",
            configurations=12,
            accounts=24,
            performance_status="research_comparison_not_viable_claim",
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == SOURCE_HASH
    print("DONE IFVG M5break monthly study", flush=True)


if __name__ == "__main__":
    main()
