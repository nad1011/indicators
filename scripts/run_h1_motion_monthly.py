"""Declared completed H1 motion comparisons on independent monthly accounts."""

import gzip
import hashlib
import itertools
import json
import math
from bisect import bisect_left
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from run_continuity_reclaim_monthly import report_html
from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_h1_session_continuity_study import summarize
from run_monthly_reset_journal import cycle_journal

from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.h1_m5_margin_audit import correct
from indicators.h1_motion import MotionRule, filter_source
from indicators.monthly_reset import month_windows
from indicators.protected_additions_account import simulate
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/h1-motion-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def configurations():
    pairs = [
        ("body_control", MotionRule(control=True), "control"),
        ("body_control", MotionRule(control=True), "protected_same_direction"),
        ("h1_body_aligned", MotionRule(), "protected_same_direction"),
        ("h1_body_opposed", MotionRule(alignment="opposed"), "protected_same_direction"),
        (
            "h1_displacement3_aligned",
            MotionRule(metric="displacement3"),
            "protected_same_direction",
        ),
        (
            "h1_displacement3_opposed",
            MotionRule(metric="displacement3", alignment="opposed"),
            "protected_same_direction",
        ),
    ]
    return [
        dict(
            source="continuity_fast24",
            entry_mode="direct",
            entry_policy=policy,
            quality_rule=rule,
            addition_policy=addition,
            be_mode="liquidity",
            regional_mode="swing",
            lookback=6,
            buffer_atr=0.05,
            stop_mode="regional",
            target_r=2.25,
            maximum_positions=3,
            support_mode=support,
            trailing=False,
            minimum_extension_r=1,
            spread_floor_points=1.52,
        )
        for (policy, rule, addition), support in itertools.product(pairs, ("none", "breakout"))
    ]


def monthly_account(setups, series, spec, costs, window, config, swap=SWAP):
    left = max(0, bisect_left(series.bars, window["start"], key=lambda b: b.open_time) - 12)
    right = bisect_left(series.bars, window["end"], key=lambda b: b.open_time)
    while right > left and series.bars[right - 1].close_time > window["end"]:
        right -= 1
    view = CandleSeries([])
    view.bars = series.bars[left:right]
    view.by_close = {b.close_time: i for i, b in enumerate(view.bars)}
    view.unresolved = series.unresolved[left:right]
    view.schedules = series.schedules[left:right]
    selected = [p for p in setups if window["start"] <= p.inversion_time < window["end"]]
    result = simulate(
        selected,
        view,
        spec,
        costs,
        swap,
        start=window["start"],
        end=window["end"],
        initial_equity=10000,
        minimum_extension_r=config["minimum_extension_r"],
        be_mode=config["be_mode"],
        addition_policy=config["addition_policy"],
        **{
            k: config[k]
            for k in ("target_r", "stop_mode", "maximum_positions", "support_mode", "trailing")
        },
    )
    return correct(result, view, spec)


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
                "pre_entry_sweep",
                "h1_motion",
                "selective_be_account",
                "protected_additions_account",
                "protected_additions",
                "selective_be_management",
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
            selection=(
                "completed H1 body/three-hour displacement aligned or opposed; "
                "same original parent IDs and account capacity retained"
            ),
            same_clock_order="unchanged original parent ID, before outcomes",
            hypothesis=(
                "Current completed H1 impulse versus retracement may distinguish "
                "viable IFVG entries within the same unchanged H1 structure"
            ),
            threshold_arithmetic=(
                "exact decimal body/close/management, archived regional buffer retained"
            ),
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
    bars, h1, spec = load(DATABASE)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    with gzip.open(SOURCE, "rt", encoding="utf-8") as stream:
        saved = restore(json.load(stream))
    parents = [Setup(**s) for s in saved["setups"] if START <= s["inversion_time"] < END]
    timeline = ContextTimeline(saved["context_events"])
    cache, decision_files, region_skips, evidence_by_policy = {}, {}, [], {}
    for cfg in configs[::2]:
        if cfg["entry_policy"] in cache:
            continue
        policy, rule = cfg["entry_policy"], cfg["quality_rule"]
        filtered = filter_source(parents, series, h1, timeline, spec, rule)
        decisions, confirmed = filtered["decisions"], filtered["setups"]
        selected, counts = [], Counter()
        evidence_by_policy[policy] = {
            d["parent_setup_id"]: d["evidence"] for d in decisions if d["allowed"]
        }
        for child in confirmed:
            try:
                selected.append(transform(child, bars, spec, RegionalRule("swing", 6, 0.05)))
            except ValueError as exc:
                region_skips.append(dict(policy=policy, id=child.setup_id, reason=str(exc)))
        path = OUT / f"{policy}-decisions.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            for decision in decisions:
                counts[decision["reason"]] += 1
                counts["allowed"] += bool(decision["allowed"])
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
        ident = stable_id("h1-motion-monthly-v1", cfg)
        support = (
            "TP cố định2.25R"
            if cfg["support_mode"] == "none"
            else "TP4R sau >1R + breakout"
            if cfg["support_mode"] == "breakout"
            else "TP4R sau >1R + support; trailing khóa >2R"
        )
        name = f"{cfg['entry_policy']} / {cfg['addition_policy']} / {support}"
        rule = cfg["quality_rule"]
        geometry = "SL sau6nến M5 hoàn tất tại entry"
        constraints = (
            " Thân inversion ≥.5ATR gốc; H1 đã đóng cùng hướng, tuổi cấu trúc không quá 24h."
        )
        if not rule.control:
            constraints += (
                f" H1 motion {rule.metric}, {rule.alignment}, signed metric strictly khác 0."
                " Chỉ H1 hoàn tất, snapshot khớp giờ; displacement3 dùng 4 close liên tục."
            )
        be_rule = {
            "either": "sweep/rejection hoặc pullback FVG mạnh",
            "liquidity": "chỉ sweep/rejection liquidity",
            "fvg_pullback": "chỉ pullback FVG mạnh",
        }[cfg["be_mode"]]
        capacity_rule = {
            "control": "Cho phép tối đa ba vị thế theo base.",
            "single": "Chỉ một vị thế đang mở; phải chờ lệnh trước đóng.",
            "protected_same_direction": (
                "Chỉ thêm cùng hướng khi mọi lệnh cùng hướng có SL bảo vệ net ≥0 tại open,"
                " sau phí/swap đã biết."
            ),
            "fresh_zone": (
                "Chỉ thêm cùng hướng khi FVG gốc mới hoàn tất sau entry"
                " của mọi lệnh cùng hướng đang mở."
            ),
        }[cfg["addition_policy"]]
        group = dict(
            id=ident,
            code=f"J{len(groups) + 1:02d}",
            name=name,
            rules=(
                "H1 hoàn tất cùng hướng, M5 IFVG; entry open M5 sau nến xác nhận. "
                + geometry
                + "+.05ATR; "
                + support
                + "."
                + constraints
                + " "
                + capacity_rule
                + f" Risk1%equity gồm SL/phí khớp; BE sau nến trước >1R rồi {be_rule}."
                " Không chốt một phần/hạn giữ lệnh."
                " Tối đa3vị thế; reset mỗi tháng10,000USD/sàn9,000USD gồm floating."
                " Spreadfloor1.52điểm là giả định độ nhạy."
            ),
            accounts={},
        )
        for costs in COSTS:
            aid = stable_id("h1-motion-account-v1", cfg, costs)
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
                        evidence = evidence_by_policy[cfg["entry_policy"]][
                            raw["setup"].details["parent_setup_id"]
                        ]
                        if not rule.control:
                            motion = evidence["h1_motion"]
                            trade["entry_reason"] += (
                                f" H1 motion {motion['metric']} {motion['alignment']}:"
                                f" signed {motion['signed_motion']:g} điểm từ "
                                f"{motion['anchor_price']:g} đến {motion['last_price']:g};"
                                f" {motion['bar_count']} nến đã đóng,"
                                f" H1 cuối đóng {motion['last_close'].isoformat()}."
                            )
                        if cfg["addition_policy"] != "control":
                            admission = raw["addition_admission"]
                            assert admission["allowed"]
                            trade["entry_reason"] += " " + capacity_rule
                            trade["entry_reason"] += (
                                f" Khi entry có {len(admission['live_evidence'])} vị thế liên quan "
                                "được kiểm tra; điều kiện capacity mới đã đạt."
                            )
                        for update, note in zip(
                            raw["management_updates"],
                            trade["management"],
                            strict=True,
                        ):
                            ev = update["evidence"]
                            if update["kind"] == "breakeven_stop" and cfg["be_mode"] != "either":
                                note["note"] += f" BE profile: {be_rule}."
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
            run_id="nas100-h1-motion-monthly-2026-10-07",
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
    print("DONE H1 motion monthly study", flush=True)


if __name__ == "__main__":
    main()
