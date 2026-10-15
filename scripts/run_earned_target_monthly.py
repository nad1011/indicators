"""Predeclared earned target and trailing study; independent monthly accounts."""

import gzip
import hashlib
import itertools
import json
import math
from bisect import bisect_left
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
from indicators.earned_account import simulate
from indicators.h1_m5_margin_audit import correct
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/earned-target-monthly-v2")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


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
        minimum_extension_r=config["minimum_extension_r"],
        **{
            k: config[k]
            for k in ("target_r", "stop_mode", "maximum_positions", "support_mode", "trailing")
        },
    )
    return correct(result, view, spec)


def main():
    from indicators.monthly_reset import month_windows

    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared run cannot be overwritten")
    windows = month_windows(START, END)
    policies = [
        ("none", False, None),
        ("breakout", False, None),
        ("breakout", False, 1),
        ("breakout", False, 2),
        ("either", True, 1),
        ("either", True, 2),
    ]
    configs = [
        dict(
            source="continuity_fast24",
            entry_mode="direct",
            regional_mode="swing",
            lookback=lookback,
            buffer_atr=0.05,
            stop_mode="regional",
            target_r=2.25,
            maximum_positions=3,
            support_mode=support,
            trailing=trailing,
            minimum_extension_r=minimum,
            spread_floor_points=1.52,
        )
        for lookback, (support, trailing, minimum) in itertools.product((6, 12), policies)
    ]
    paths = [
        Path(__file__),
        Path("scripts/build_trade_journal_report.py"),
        Path("scripts/run_h1_session_continuity_study.py"),
        Path("scripts/run_continuity_reclaim_monthly.py"),
        Path("scripts/run_monthly_reset_journal.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_daily_three_search.py"),
        *[
            Path(f"src/indicators/{name}.py")
            for name in (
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
            extension_rule="same completed close must earn threshold and current support",
            threshold_arithmetic="decimal quote components for earned extension/trailing/BE",
            selection="unchanged original parent ID at same inversion close",
            hypothesis=(
                "Earned supported targets may improve stability relative to early4R extensions"
            ),
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            limitations=[
                "Reused history; no unused holdout; no fitted tier labels",
                "1.52-point floor is a sensitivity assumption, not verified historic spreads",
                "Actual financing and gap fills may exceed planned loss and account floor",
                "Observed NY weekdays; zero and deficient days retained",
                "Commission zero and swap/margin proxies not independently live-validated",
            ],
        ),
    )
    bars, _, spec = load(DATABASE)
    original = CandleSeries(bars)
    with gzip.open(SOURCE, "rt", encoding="utf-8") as stream:
        saved = restore(json.load(stream))
    parents = [Setup(**s) for s in saved["setups"] if START <= s["inversion_time"] < END]
    cache, region_skips = {}, []
    for lookback in (6, 12):
        transformed = []
        for setup in parents:
            try:
                transformed.append(
                    transform(setup, bars, spec, RegionalRule("swing", lookback, 0.05))
                )
            except ValueError as exc:
                region_skips.append(dict(lookback=lookback, id=setup.setup_id, reason=str(exc)))
        cache[lookback] = transformed
    write(OUT / "regional-skips.json", region_skips)
    # Signal evidence remains on observed bid bars. Only execution ask quotes change.
    original.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("earned-target-monthly-v2", cfg)
        support = "TP cố định" if cfg["support_mode"] == "none" else "full TP4R có support"
        minimum = cfg["minimum_extension_r"]
        earned = "đối chứng" if minimum is None else f"nến đóng >{minimum}R"
        name = f"SL {cfg['lookback']} M5 / {support} / {earned} / trailing {cfg['trailing']}"
        group = dict(
            id=ident,
            code=f"E{len(groups) + 1:02d}",
            name=name,
            rules=(
                "H1 hoàn tất cùng hướng; M5 IFVG. "
                f"Entry {cfg['entry_mode']}; SL sau vùng {cfg['lookback']} nến M5 +0.05 ATR. "
                "Risk SL và phí khớp 1% equity; full TP 2.25R trước phí. "
                + (
                    f"TP lên 4R khi support {cfg['support_mode']}, {earned}. "
                    if cfg["support_mode"] != "none"
                    else ""
                )
                + ("Trailing khi support và vùng mới khóa >2R. " if cfg["trailing"] else "")
                + "BE sau nến trước >1R, rồi sweep/rejection hoặc pullback FVG mạnh. "
                "Không chốt một phần, không hạn giữ lệnh; tối đa 3 vị thế đồng thời. "
                "Reset vốn mỗi tháng; spread tối thiểu 1.52 điểm là giả định độ nhạy."
            ),
            accounts={},
        )
        setups = cache[cfg["lookback"]]
        for costs in COSTS:
            aid = stable_id("earned-target-account-v2", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw:
                for window in windows:
                    result = monthly_account(setups, original, spec, costs, window, cfg)
                    month, tt = cycle_journal(result, cfg, window)
                    for trade, public in zip(result["trades"], tt, strict=True):
                        for update, note in zip(
                            trade["management_updates"], public["management"], strict=True
                        ):
                            ev = update["evidence"]
                            if "minimum_extension_r" in ev:
                                note["note"] += (
                                    f" Nến đóng đạt {ev['extension_close_r']:.3f}R gross, "
                                    f"vượt {ev['minimum_extension_r']}R trước khi nâng TP."
                                )
                    months.append(month)
                    trades.extend(tt)
                    daily.update(result["daily_counts"])
                    raw.write(canonical_json(dict(window=window, result=result)) + "\n")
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
    (OUT / "monthly_distribution.js").write_bytes(
        Path("src/indicators/ui/monthly_distribution.js").read_bytes()
    )
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-earned-target-monthly-v2-2026-10-07",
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
    print("DONE earned target monthly study", flush=True)


if __name__ == "__main__":
    main()
