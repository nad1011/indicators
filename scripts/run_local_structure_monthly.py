"""Declared local-region geometry compared on independent monthly accounts."""

import gzip
import hashlib
import itertools
import json
import math
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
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
from indicators.local_structure import LocalRule, select
from indicators.monthly_reset import month_windows
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/local-structure-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def configurations():
    policies = [
        ("swing6", None),
        ("local", LocalRule()),
        ("local_cost", LocalRule(0.2)),
        ("local_compact1.5", LocalRule(0.2, 1.5)),
        ("local_compact2", LocalRule(0.2, 2)),
    ]
    return [
        dict(
            source="continuity_fast24",
            entry_mode="direct",
            geometry=geometry,
            local_rule=rule,
            regional_mode="swing" if geometry == "swing6" else "local",
            lookback=6 if geometry == "swing6" else None,
            buffer_atr=0.05,
            stop_mode="regional",
            target_r=2.25,
            maximum_positions=3,
            support_mode=support,
            trailing=False,
            minimum_extension_r=None if geometry == "swing6" and support == "none" else 1,
            spread_floor_points=1.52,
        )
        for (geometry, rule), support in itertools.product(policies, ("none", "breakout"))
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
                "local_structure",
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
            selection="nearest eligible known real region at executable entry open",
            same_clock_order="unchanged original parent ID, before outcomes",
            hypothesis="Local structural protection may avoid unnecessarily distant full targets",
            threshold_arithmetic="exact decimal components except archived fixed swing6 control",
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            limitations=[
                "Outcome-informed exploratory compact geometry; no unused holdout or fitted tiers",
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
    cache, decision_files, region_skips = {}, {}, []
    for geometry, rule in [(c["geometry"], c["local_rule"]) for c in configs[::2]]:
        for costs in COSTS:
            selected, counts = [], Counter()
            path = OUT / f"{geometry}-{costs.name}-selection.jsonl.gz"
            with gzip.open(path, "wt", encoding="utf-8") as stream:
                for setup in parents:
                    if rule is None:
                        try:
                            child = transform(setup, bars, spec, RegionalRule("swing", 6, 0.05))
                        except ValueError as exc:
                            region_skips.append(dict(id=setup.setup_id, reason=str(exc)))
                            continue
                    else:
                        decision = select(setup, series, spec, costs, rule)
                        counts["selected" if decision["allowed"] else decision["reason"]] += 1
                        stream.write(canonical_json(decision) + "\n")
                        if not decision["allowed"]:
                            continue
                        child = decision["setup"]
                    selected.append(child)
            cache[(geometry, costs.name)] = selected
            decision_files[(geometry, costs.name)] = dict(
                file=path.name,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                counts=counts,
            )
    write(OUT / "regional-skips.json", region_skips)
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("local-structure-monthly-v1", cfg)
        support = "TP cố định2.25R" if cfg["support_mode"] == "none" else "TP4R sau >1R + breakout"
        name = f"{cfg['geometry']} / {support}"
        rule = cfg["local_rule"]
        geometry = (
            "SL sau6nến M5 hoàn tất"
            if rule is None
            else "SL sau vùng IFVG/sweep/origin hợp lệ gần nhất"
        )
        constraints = ""
        if rule and rule.maximum_friction_r:
            constraints += f" Spread +2slippage +commission ≤{rule.maximum_friction_r:g}R."
        if rule and rule.maximum_risk_atr:
            constraints += f" Khoảng entry–SL ≤{rule.maximum_risk_atr:g}ATR gốc."
        group = dict(
            id=ident,
            code=f"L{len(groups) + 1:02d}",
            name=name,
            rules=(
                "H1 hoàn tất cùng hướng, M5 IFVG; entry open M5 kế tiếp. "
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
            aid = stable_id("local-structure-account-v1", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as stream:
                for window in windows:
                    result = monthly_account(
                        cache[(cfg["geometry"], costs.name)],
                        series,
                        spec,
                        costs,
                        window,
                        cfg,
                    )
                    month, public = cycle_journal(result, cfg, window)
                    for raw, trade in zip(result["trades"], public, strict=True):
                        evidence = raw["setup"].details.get("local_evidence")
                        if evidence:
                            f = evidence["features"]
                            trade["entry_reason"] += (
                                f" Vùng {evidence['selected_region']} gần nhất thỏa cấu hình;"
                                f" khoảng SL {f['risk_atr']:.3f}ATR,"
                                f" phí ước tính {f['friction_r']:.3f}R."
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
                selection=decision_files[(cfg["geometry"], costs.name)],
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
            write(OUT / "progress.json", dict(completed=len(rows), accounts=20, latest=rows[-1]))
            print(
                f"{len(rows)}/20 {group['code']}/{costs.name}: {len(trades)} entries; "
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
            strategy_count=10,
            accounts=20,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    (OUT / "report.html").write_text(report_html(), encoding="utf-8")
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-local-structure-monthly-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            account_mode="monthly_reset",
            configurations=10,
            accounts=20,
            performance_status="research_comparison_not_viable_claim",
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == SOURCE_HASH
    print("DONE local structural monthly study", flush=True)


if __name__ == "__main__":
    main()
