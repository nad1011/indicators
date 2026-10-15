"""Declared ICT sweep/MSS/ordinary FVG monthly comparison; unchanged account engine."""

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
from run_continuity_reclaim_monthly import report_html as original_report_html
from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_h1_session_continuity_study import summarize
from run_local_invalidation_monthly import configurations as control_configurations
from run_monthly_reset_journal import cycle_journal as original_cycle_journal

from indicators.continuity_reclaim import month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.h1_m5_margin_audit import correct
from indicators.h1_session_continuity import structure_timeline
from indicators.ict_pattern_journal import entry_reason, regionalize
from indicators.ict_sweep_fvg import PatternRule, scan
from indicators.local_invalidation import InvalidationRule, transform
from indicators.monthly_consistency import consistency
from indicators.monthly_reset import month_windows
from indicators.pre_entry_sweep import filter_source
from indicators.protected_additions_account import simulate
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/ict-sweep-fvg-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def report_html():
    supplement = Path("src/indicators/ui/monthly_consistency.js").read_text(encoding="utf-8")
    return original_report_html().replace("</body>", f"<script>{supplement}</script></body>")


def configurations():
    controls = control_configurations()[:2]
    return controls + [
        controls[0]
        | dict(
            source=f"ict_{sweep}_{window}",
            entry_policy=f"ict_{sweep}_{window}",
            quality_rule=None,
            pattern_rule=PatternRule(sweep, window),
            invalidation_region=region,
            regional_mode=region,
            lookback=None,
            support_mode=support,
        )
        for sweep, window, region, support in itertools.product(
            ("pivot", "range"),
            ("all", "silver_bullet"),
            ("sweep", "pullback"),
            ("none", "breakout"),
        )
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


def cycle_journal(result, config, window):
    month, public = original_cycle_journal(result, config, window)
    if config["invalidation_region"] != "control":
        for raw, trade in zip(result["trades"], public, strict=True):
            trade["entry_reason"] = entry_reason(raw["setup"], raw["entry_price"])
    return month, public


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
                "run_local_invalidation_monthly",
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
                "ict_sweep_fvg",
                "ict_pattern_journal",
                "local_invalidation",
                "monthly_consistency",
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
        Path("src/indicators/ui/monthly_consistency.js"),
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
                "controls body0.5; independent sweep/MSS/ordinary FVG; known sweep/pullback "
                "invalidation regions versus archived swing6 controls"
            ),
            same_clock_order="chronological source order; original parent ID for controls",
            research_sources=json.loads(
                Path("reports/nas100/ict-pattern-research/verified-sources.json").read_text(
                    encoding="utf-8"
                )
            ),
            scanner_review=json.loads(
                Path("reports/nas100/ict-pattern-research/scanner_review.json").read_text(
                    encoding="utf-8"
                )
            ),
            hypothesis=(
                "Liquidity rejection then displacement MSS and ordinary FVG retest may improve "
                "positive month-to-month consistency across volatility regimes"
            ),
            threshold_arithmetic=(
                "exact Decimal prior ATR/MSS/gap thresholds; "
                "archived buffer and account arithmetic retained"
            ),
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            objective="actual net win rate and consistent positive monthly profits",
            quantiles="linear interpolation at (n-1)*p; population std; equal month weights",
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
    cache, geometry_files, region_skips, source_hashes = {}, {}, [], {}
    filtered = filter_source(parents, series, timeline, spec, configs[0]["quality_rule"])
    decisions = filtered["decisions"]
    by_id = {parent.setup_id: parent for parent in parents}
    path = OUT / "body0.5-decisions.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as stream:
        for decision in decisions:
            stream.write(canonical_json(decision) + "\n")
    decision_files = {
        "body0.5": dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    }
    for rule in dict.fromkeys(cfg["pattern_rule"] for cfg in configs[2:]):
        key = f"ict_{rule.sweep}_{rule.window}"
        scanned = scan(bars, structure_timeline(h1, spec, pivot_width=1), spec, rule)
        path = OUT / f"{key}-signals.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(scanned))
        decision_files[key] = dict(
            file=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            setups=len(scanned["setups"]),
            decisions=len(scanned["decisions"]),
        )
        source_hashes[key] = scanned
        print(f"SOURCE {key}: {len(scanned['setups'])} setups", flush=True)
    for cfg in configs[::2]:
        region = cfg["invalidation_region"]
        key = f"{cfg['entry_policy']}-{region}"
        if key in cache:
            continue
        selected, records = [], []
        if region == "control":
            candidates = [
                (by_id[d["parent_setup_id"]], d["allowed"], d["reason"]) for d in decisions
            ]
        else:
            candidates = [
                (p, True, "ordinary_fvg_reclaimed")
                for p in source_hashes[cfg["entry_policy"]]["setups"]
                if START <= p.inversion_time < END
            ]
        for parent, allowed, reason in candidates:
            record = dict(
                parent_setup_id=parent.setup_id,
                decision_time=parent.inversion_time,
                region=region,
                allowed=False,
                reason=reason,
                evidence=None,
            )
            if allowed:
                try:
                    child = (
                        transform(parent, bars, spec, InvalidationRule("control"))
                        if region == "control"
                        else regionalize(parent, bars, spec, region)
                    )
                    selected.append(child)
                    record.update(
                        allowed=True,
                        reason="invalidation_qualified",
                        child_setup_id=child.setup_id,
                        evidence=child.details["regional_evidence"],
                    )
                except ValueError as exc:
                    record["reason"] = str(exc)
                    region_skips.append(dict(region=region, id=parent.setup_id, reason=str(exc)))
            records.append(record)
        path = OUT / f"{key}-geometry.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            for record in records:
                stream.write(canonical_json(record) + "\n")
        cache[key] = selected
        geometry_files[key] = dict(
            file=path.name,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            selected=len(selected),
            reasons=dict(Counter(r["reason"] for r in records)),
        )
    write(OUT / "source-manifest.json", decision_files)
    write(OUT / "regional-skips.json", region_skips)
    write(OUT / "geometry-manifest.json", geometry_files)
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("ict-sweep-fvg-monthly-v1", cfg)
        support = (
            "TP cố định2.25R"
            if cfg["support_mode"] == "none"
            else "TP4R sau >1R + breakout"
            if cfg["support_mode"] == "breakout"
            else "TP4R sau >1R + support; trailing khóa >2R"
        )
        ordinary = cfg["invalidation_region"] != "control"
        name = (
            f"{cfg['entry_policy']} / SL {cfg['invalidation_region']} / {support}"
            if ordinary
            else f"IFVG control / {support}"
        )
        capacity_rule = (
            "Chỉ thêm cùng hướng khi mọi lệnh cùng hướng có SL bảo vệ net ≥0 tại open,"
            " sau phí/swap đã biết."
        )
        be_rule = "chỉ sweep/rejection liquidity"
        group = dict(
            id=ident,
            code=f"I{len(groups) + 1:02d}",
            name=name,
            rules=(
                (
                    "H1 hoàn tất cùng hướng; M5 sweep trước MSS displacement, "
                    "ordinary FVG rồi retest/reclaim. "
                    "Sweep pivot xác nhận width2 hoặc range6 nến đã đóng; MSS trong12 nến, "
                    "FVG trong6 nến sau MSS, retest trong6 nến. Body MSS/middle≥.5 prior ATR14; "
                    "Silver Bullet theo giờ New York03–04,10–11,14–15 khi được chọn. "
                    if ordinary
                    else "IFVG control body≥.5ATR; SL ngoài swing6 M5. "
                )
                + f"Entry open M5 kế tiếp; SL ngoài vùng {cfg['invalidation_region']}+.05ATR; "
                + support
                + ". "
                + capacity_rule
                + " Risk1% equity gồm SL/phí khớp; BE sau nến trước >1R rồi liquidity rejection. "
                "Không chốt một phần/hạn giữ lệnh; tối đa3vị thế. "
                "Reset tháng10,000USD/sàn9,000USD gồm floating; spreadfloor1.52điểm là giả định."
            ),
            accounts={},
        )
        for costs in COSTS:
            aid = stable_id("ict-sweep-fvg-account-v1", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as stream:
                for window in windows:
                    result = monthly_account(
                        cache[f"{cfg['entry_policy']}-{cfg['invalidation_region']}"],
                        series,
                        spec,
                        costs,
                        window,
                        cfg,
                    )
                    month, public = cycle_journal(result, cfg, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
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
            summary = (
                summarize(months, trades, daily)
                | month_statistics(months)
                | consistency(months, trades)
            )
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
                geometry_selection=geometry_files[
                    f"{cfg['entry_policy']}-{cfg['invalidation_region']}"
                ],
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
            write(OUT / "progress.json", dict(completed=len(rows), accounts=36, latest=rows[-1]))
            print(
                f"{len(rows)}/36 {group['code']}/{costs.name}: {len(trades)} entries; "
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
            strategy_count=18,
            accounts=36,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    (OUT / "report.html").write_text(report_html(), encoding="utf-8")
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-ict-sweep-fvg-monthly-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            account_mode="monthly_reset",
            configurations=18,
            accounts=36,
            performance_status="research_comparison_not_viable_claim",
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == SOURCE_HASH
    print("DONE ICT sweep FVG monthly study", flush=True)


if __name__ == "__main__":
    main()
