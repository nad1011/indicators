"""Recent completed-session liquidity research with monthly account journals."""

import gzip
import hashlib
import itertools
import math
import shutil
from bisect import bisect_left
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from run_continuity_reclaim_monthly import report_html as original_report_html
from run_h1_m5_capacity import write
from run_h1_m5_daily_three_search import COSTS, SWAP
from run_h1_session_continuity_study import summarize

from indicators.continuity_reclaim import month_statistics
from indicators.domain import canonical_json, stable_id
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_consistency import consistency
from indicators.monthly_reset import month_windows
from indicators.recent_input_quality import (
    DATABASE,
    DATABASE_HASH,
    QUALITY,
    QUALITY_HASH,
    SOURCE,
    SOURCE_HASH,
    load_recent,
)
from indicators.research_search import CandleSeries
from indicators.session_liquidity import BRACKETS, scan
from indicators.session_liquidity_account import simulate
from indicators.session_liquidity_journal import cycle_journal

START = datetime(2025, 1, 1, 5, tzinfo=UTC)
END = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
OUT = Path("reports/nas100/session-liquidity-monthly")


def configurations():
    return [
        dict(
            source="session_" + confirmation,
            entry_policy="session_" + confirmation,
            confirmation=confirmation,
            require_room=room,
            entry_mode="direct",
            addition_policy=policy,
            maximum_positions=3,
            regional_mode="sequence",
            stop_mode="regional",
            lookback=None,
            buffer_atr=0.05,
            target_r=2.25,
            support_mode=support,
            trailing=False,
            minimum_extension_r=1,
            be_mode="liquidity",
            spread_floor_points=1.52,
        )
        for confirmation, room, support, policy in itertools.product(
            ("reclaim", "breakout"),
            (False, True),
            ("none", "breakout"),
            ("control", "protected_same_direction"),
        )
    ]


def regionalize(parent, spec):
    region = parent.details["stop_regions"]["sequence"]
    if region["known_at"] > parent.inversion_time:
        raise ValueError("future_session_sequence_region")
    return replace(
        parent,
        setup_id=stable_id("session-regional-v1", parent.setup_id),
        details=parent.details
        | dict(
            parent_setup_id=parent.setup_id,
            region_buffer_atr=0.05,
            stop_regions=parent.details["stop_regions"] | dict(regional=region),
            regional_evidence=dict(
                mode="sequence",
                lookback=None,
                buffer_atr=0.05,
                original_atr=parent.details["atr_inversion"],
                tick_size=spec.tick_size,
                components=[dict(name="m5_sweep_to_confirmation", **region)],
            ),
        ),
    )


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
    selected = [s for s in setups if window["start"] <= s.inversion_time < window["end"]]
    result = simulate(
        selected,
        view,
        spec,
        costs,
        swap,
        start=window["start"],
        end=window["end"],
        initial_equity=10000,
        **{
            k: config[k]
            for k in (
                "target_r",
                "stop_mode",
                "maximum_positions",
                "support_mode",
                "trailing",
                "minimum_extension_r",
                "be_mode",
                "addition_policy",
            )
        },
    )
    return correct(result, view, spec)


def freeze(path, value):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(canonical_json(value))
    return dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def sources(bars, h1, spec, base):
    return {
        "session_" + confirmation: scan(
            bars, base["context_events"], spec, confirmation=confirmation
        )
        for confirmation in ("reclaim", "breakout")
    }


def prepare_sources(bars, h1, spec, base):
    streams = sources(bars, h1, spec, base)
    checks = []
    for clock in (datetime(2025, 7, 1, tzinfo=UTC), datetime(2026, 5, 1, tzinfo=UTC)):
        shorter = [b for b in bars if b.close_time <= clock]
        sb = dict(context_events=[e for e in base["context_events"] if e["observed_at"] <= clock])
        small = sources(shorter, [], spec, sb)
        for family in streams:
            full = [s for s in streams[family]["setups"] if s.inversion_time <= clock]
            assert canonical_json(full) == canonical_json(small[family]["setups"]), family
            assert canonical_json(
                [level for level in streams[family]["session_levels"] if level["known_at"] <= clock]
            ) == canonical_json(small[family]["session_levels"])
            checks.append(dict(family=family, clock=clock, setups=len(full), status="PASS"))
    write(OUT / "source-prefix-checks.json", checks)
    manifest, geometry, cache = {}, {}, {}
    for family, stream in streams.items():
        manifest[family] = freeze(OUT / f"{family}-signals.json.gz", stream) | dict(
            setups=len(stream["setups"]), decisions=len(stream["decisions"])
        )
        selected, decisions = [], []
        for parent in stream["setups"]:
            if not START <= parent.inversion_time < END:
                continue
            decision = dict(
                parent_setup_id=parent.setup_id,
                decision_time=parent.inversion_time,
                allowed=False,
                reason=None,
            )
            try:
                child = regionalize(parent, spec)
                selected.append(child)
                decision.update(
                    allowed=True,
                    reason="known_regional_invalidation",
                    child_setup_id=child.setup_id,
                    evidence=child.details["regional_evidence"],
                    execution_priority=child.details["execution_priority"],
                )
            except ValueError as exc:
                decision["reason"] = str(exc)
            decisions.append(decision)
        geometry[family] = freeze(
            OUT / f"{family}-geometry.json.gz", dict(setups=selected, decisions=decisions)
        ) | dict(selected=len(selected), reasons=dict(Counter(d["reason"] for d in decisions)))
        cache[family] = selected
        print(
            f"SOURCE {family}: {len(stream['setups'])} signals, {len(selected)} regional",
            flush=True,
        )
    write(OUT / "source-manifest.json", manifest)
    write(OUT / "geometry-manifest.json", geometry)
    return cache, manifest, geometry


def report_html():
    warning = (
        '<p style="padding:16px;background:#fff4ce;color:#302a13">'
        "Nghiên cứu 2025–2026; dữ liệu được đối chiếu M1 cùng nhà cung cấp. "
        "Giữ 40 nến M5 và 958 nến H1 thiếu phút, ghi chú ảnh hưởng ở từng lệnh. "
        "Số liệu lợi nhuận là backtest; phí/swap/margin còn dùng giả định. "
        "Không dùng kết quả 2022 để tối ưu.</p>"
    )
    supplement = Path("src/indicators/ui/monthly_consistency.js").read_text(encoding="utf-8")
    return (
        original_report_html()
        .replace("<body>", "<body>" + warning)
        .replace("</body>", f"<script>{supplement}</script></body>")
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared recent study cannot be overwritten")
    windows, configs = month_windows(START, END), configurations()
    code_paths = [
        Path(__file__),
        *Path("src/indicators").glob("*.py"),
        *Path("src/indicators/ui").glob("*"),
        *[
            Path("scripts") / f"{n}.py"
            for n in (
                "build_trade_journal_report",
                "run_continuity_reclaim_monthly",
                "run_h1_m5_capacity",
                "run_h1_m5_daily_three_search",
                "run_h1_session_continuity_study",
                "run_monthly_reset_journal",
            )
        ],
    ]
    hashes = {
        p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths if p.is_file()
    }
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            database_sha256=DATABASE_HASH,
            source_sha256=SOURCE_HASH,
            quality_sha256=QUALITY_HASH,
            code_sha256=hashes,
            configurations=configs,
            account_count=32,
            cycle_count=704,
            windows=windows,
            costs=COSTS,
            swap=SWAP,
            margin_rate=0.04,
            floor=9000,
            initial_equity=10000,
            risk_fraction=0.01,
            source_rules=dict(
                session_brackets_NY=BRACKETS,
                confirmation=("reclaim", "breakout"),
                session_age_hours=24,
                maximum_confirmation_bars=6,
                room="opposite rawbid+entryspread for shorts; target quote geometry",
            ),
            target="full2.25R gross; optional earned4R after previous close>1R and breakout",
            month_end="mark_to_market_no_carry_no_fake_exit",
            quality_policy=(
                "keep998flags; conservative setup window/holding M5 and possible H1 lineage"
            ),
            limitations=[
                "same-provider M1 consistency, not independent market certification",
                "reused exploratory history, no untouched holdout",
                "fill/swap/margin/zero commission proxies unverified live",
                "gaps/financing may exceed budget/floor; never clipped",
                "OHLC equity bounds; intrabar event sequence unverified",
            ],
        ),
    )
    bars, h1, spec, base, quality = load_recent()
    shutil.copyfile(QUALITY, OUT / QUALITY.name)
    cache, source_manifest, geometry_manifest = prepare_sources(bars, h1, spec, base)
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    groups, rows, averages = [], [], []
    for config in configs:
        family = config["source"]
        target = "TP2.25R" if config["support_mode"] == "none" else "TP4R khi có xác nhận"
        name = f"{family} / room={config['require_room']} / {config['addition_policy']} / {target}"
        group = dict(
            id=stable_id("session-liquidity-profile-v1", config),
            code=f"S{len(groups) + 1:02d}",
            name=name,
            rules=(
                "Quét đỉnh/đáy phiên đã hoàn tất, M5 phục hồi theo cấu trúc H1; "
                "entry ở open M5 sau xác nhận; SL ngoài vùng sweep tới confirmation. "
                f"{target}. Roomcheck={config['require_room']}; {config['addition_policy']}. "
                "Risk1% equity gồm SL/phí khớp; BE sau nến trước >1R rồi liquidity rejection. "
                "Không chốt một phần/trailing/timeexit; tối đa3vị thế. "
                "Reset tháng$10,000, sàn floating$9,000; lệnh mở cuối tháng được mark."
            ),
            accounts={},
        )
        selected = cache[family]
        if config["require_room"]:
            selected = [
                replace(
                    p,
                    details=p.details
                    | dict(
                        session_target_boundary=p.details["opposite_session_boundary"],
                        session_target_boundary_known_at=p.details["sweep"]["level"]["known_at"],
                    ),
                )
                for p in selected
            ]
        for costs in COSTS:
            aid = stable_id("session-liquidity-account-v1", config, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw_file:
                for window in windows:
                    result = monthly_account(selected, series, spec, costs, window, config)
                    month, public = cycle_journal(result, config, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
                        end = raw["exit_time"] or month["equity_observed_at"] or window["end"]
                        exposure = quality.exposure(raw["setup"], raw["entry_time"], end)
                        raw["minute_quality"] = exposure
                        trade.update(
                            minute_quality=exposure,
                            setup_missing_minute_flags=len(exposure["setup_flag_ids"]),
                            holding_missing_minute_flags=len(exposure["holding_flag_ids"]),
                            possible_h1_lineage_flags=exposure["h1_lineage_flags"],
                            parent_setup_id=raw["setup"].details["parent_setup_id"],
                            execution_priority=raw["setup"].details["execution_priority"],
                        )
                        trade["entry_reason"] += (
                            " TP2.25R tại quote entry nằm trong vùng thanh khoản đối diện."
                            if config["require_room"]
                            else " Không thêm bộ lọc khoảng trống TP."
                        )
                        trade["entry_reason"] += (
                            f" Admission {config['addition_policy']}; "
                            "kiểm tra risk1%/margin/sàn trước entry."
                        )
                        note = (
                            f" Chất lượng phút: {trade['setup_missing_minute_flags']} flags trong "
                            f"cửa sổ setup, {trade['holding_missing_minute_flags']} trong khi giữ; "
                            f"{trade['possible_h1_lineage_flags']} H1 trước đó có thể ảnh hưởng "
                            "trạng thái tích lũy. Không chứng minh trực tiếp ảnh hưởng đến kết quả."
                        )
                        trade["outcome_reason"] += note
                    month.update(
                        risk_budget_violations=result["risk_budget_violations"],
                        quality_setup_exposed_trades=sum(
                            t["setup_missing_minute_flags"] > 0 for t in public
                        ),
                        quality_holding_exposed_trades=sum(
                            t["holding_missing_minute_flags"] > 0 for t in public
                        ),
                    )
                    months.append(month)
                    trades.extend(public)
                    daily.update(result["daily_counts"])
                    raw_file.write(canonical_json(dict(window=window, result=result)) + "\n")
            summary = (
                summarize(months, trades, daily)
                | month_statistics(months)
                | consistency(months, trades)
            )
            summary.update(
                quality_setup_exposed_trades=sum(m["quality_setup_exposed_trades"] for m in months),
                quality_holding_exposed_trades=sum(
                    m["quality_holding_exposed_trades"] for m in months
                ),
                risk_budget_violations=sum(m["risk_budget_violations"] for m in months),
                yearly={
                    year: dict(
                        months=sum(
                            m["month"].startswith(year) and not m["partial_month"] for m in months
                        ),
                        mean_r=sum(
                            m["equity_profit_r"]
                            for m in months
                            if m["month"].startswith(year) and not m["partial_month"]
                        )
                        / (12 if year == "2025" else 9),
                    )
                    for year in ("2025", "2026")
                },
            )
            data = dict(
                account_id=aid,
                account_mode="monthly_reset",
                config=config,
                strategy=name,
                cost=costs.name,
                currency="USD",
                timezone="America/New_York",
                months=months,
                trades=trades,
                summary=summary,
                daily_counts=daily,
                source=raw_path.as_posix(),
                source_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                selection=source_manifest[family],
                geometry_selection=geometry_manifest[family],
            )
            write(OUT / f"{aid}.json", data)
            csv_file(
                OUT / f"{aid}-months.csv", months, [k for k in months[0] if k != "entry_rejections"]
            )
            csv_file(
                OUT / f"{aid}-trades.csv",
                trades,
                [k for k in trades[0] if k not in ("management", "minute_quality")]
                if trades
                else ["id", "cycle_month", "profit_money"],
            )
            group["accounts"][costs.name] = dict(
                id=aid,
                file=f"{aid}.json",
                monthly_csv=f"{aid}-months.csv",
                trade_csv=f"{aid}-trades.csv",
                summary=summary,
            )
            row = dict(code=group["code"], id=aid, config=config, cost=costs.name, summary=summary)
            rows.append(row)
            averages.append(
                dict(
                    code=group["code"],
                    source=family,
                    policy=config["addition_policy"],
                    capacity=config["maximum_positions"],
                    room=config["require_room"],
                    support=config["support_mode"],
                    cost=costs.name,
                    **{
                        k: summary[k]
                        for k in (
                            "average_monthly_r",
                            "median_monthly_r",
                            "monthly_r_std",
                            "positive_full_months",
                            "full_months",
                            "average_monthly_trades",
                            "full_month_net_win_rate",
                            "fraction_days_at_least_three",
                            "floor_breach_months",
                            "losses_exceeding_budget",
                            "quality_holding_exposed_trades",
                        )
                    },
                    mean_2025_r=summary["yearly"]["2025"]["mean_r"],
                    mean_2026_r=summary["yearly"]["2026"]["mean_r"],
                )
            )
            write(OUT / "progress.json", dict(completed=len(rows), accounts=32, latest=row))
            print(
                f"{len(rows)}/32 {group['code']}/{costs.name}: {len(trades)} entries; "
                f"mean {summary['average_monthly_r']:+.3f}R; "
                f"days>=3 {summary['fraction_days_at_least_three']:.1%}; "
                f"floor {summary['floor_breach_months']}",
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
            strategy_count=16,
            accounts=32,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    csv_file(OUT / "monthly-averages.csv", averages, list(averages[0]))
    (OUT / "report.html").write_text(report_html(), encoding="utf-8")
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == DATABASE_HASH
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_HASH
    assert hashlib.sha256(QUALITY.read_bytes()).hexdigest() == QUALITY_HASH
    write(
        OUT / "manifest.json",
        dict(
            status="COMPLETE_RESEARCH_COMPARISON",
            accounts=32,
            cycles=704,
            start=START,
            end=END,
            requirements_met=False,
        ),
    )
    print("DONE session liquidity study", flush=True)


if __name__ == "__main__":
    main()
