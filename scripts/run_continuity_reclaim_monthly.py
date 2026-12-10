"""Predeclared continuity-H1 reclaim/region comparison; independent monthly accounts."""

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
from run_h1_m5_capacity import END, SOURCE_HASH, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_h1_session_continuity_study import monthly_account, summarize
from run_monthly_reset_journal import cycle_journal

from indicators.continuity_reclaim import confirmed_source, month_statistics
from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_reclaim_confirmation import ReclaimRule
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/continuity-reclaim-monthly")
SOURCE = Path("reports/nas100/h1-session-continuity/continuity-signals.json.gz")
DATABASE = Path("data/processed/nas100-five-year.sqlite")


def report_html():
    template = Path("src/indicators/ui/trade_journal.html").read_text(encoding="utf-8")
    supplement = Path("src/indicators/ui/monthly_distribution.js").read_text(encoding="utf-8")
    return template.replace(
        "</script></body>", f"</script><script>{supplement}</script></body>"
    ).replace(">Spread lịch sử</option>", ">Spread có sàn giả định 1.52 điểm</option>")


def main():
    from indicators.monthly_reset import month_windows

    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared run cannot be overwritten")
    windows = month_windows(START, END)
    configs = [
        dict(
            source="continuity_fast24",
            entry_mode=entry,
            expiry_bars=None if entry == "direct" else 12,
            regional_mode="swing",
            lookback=lookback,
            buffer_atr=0.05,
            stop_mode="regional",
            target_r=2.25,
            maximum_positions=3,
            support_mode=support,
            trailing=False,
            spread_floor_points=1.52,
        )
        for entry, lookback, support in itertools.product(
            ("direct", "reclaim", "strong_reclaim", "sweep_reclaim"),
            (6, 12),
            ("none", "breakout"),
        )
    ]
    paths = [
        Path(__file__),
        Path("scripts/build_trade_journal_report.py"),
        Path("scripts/run_h1_session_continuity_study.py"),
        Path("scripts/run_monthly_reset_journal.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_daily_three_search.py"),
        *[
            Path(f"src/indicators/{name}.py")
            for name in (
                "continuity_reclaim",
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
            pending_expiry="12 completed bars; no post-entry holding deadline",
            selection="earliest original inversion then original ID at same confirmed close",
            hypothesis=(
                "Confirmed reclaim with continuous H1 may improve entry geometry and stability"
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
    sources = {"direct": parents}
    counts = []
    for mode in ("reclaim", "strong_reclaim", "sweep_reclaim"):
        source = confirmed_source(
            parents, original, saved["context_events"], spec, ReclaimRule(mode, 12)
        )
        sources[mode] = source["setups"]
        with gzip.open(OUT / f"{mode}-signals.json.gz", "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(source))
        statuses = Counter(d["status"] for d in source["decisions"])
        counts.append(dict(mode=mode, selected=len(source["setups"]), statuses=dict(statuses)))
        print(f"{mode}: {len(source['setups'])} selected confirmations", flush=True)
    write(OUT / "signal-counts.json", counts)
    cache = {}
    region_skips = []
    for (mode, setups), lookback in itertools.product(sources.items(), (6, 12)):
        transformed = []
        for setup in setups:
            try:
                transformed.append(
                    transform(setup, bars, spec, RegionalRule("swing", lookback, 0.05))
                )
            except ValueError as exc:
                region_skips.append(
                    dict(mode=mode, lookback=lookback, id=setup.setup_id, reason=str(exc))
                )
        cache[(mode, lookback)] = transformed
    write(OUT / "regional-skips.json", region_skips)
    # Signal evidence remains on observed bid bars. Only execution ask quotes change.
    original.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("continuity-reclaim-monthly-v1", cfg)
        support = "TP cố định" if cfg["support_mode"] == "none" else "phá cấu trúc: TP 4R"
        name = f"{cfg['entry_mode']} / SL {cfg['lookback']} M5 / {support}"
        group = dict(
            id=ident,
            code=f"C{len(groups) + 1:02d}",
            name=name,
            rules=(
                "H1 hoàn tất cùng hướng; M5 IFVG. "
                f"Entry {cfg['entry_mode']}; SL sau vùng {cfg['lookback']} nến M5 +0.05 ATR. "
                "Risk SL và phí khớp 1% equity; full TP 2.25R trước phí. "
                + (
                    "TP lên 4R khi phá cấu trúc cùng hướng. "
                    if cfg["support_mode"] != "none"
                    else ""
                )
                + "BE sau nến trước >1R, rồi sweep/rejection hoặc pullback FVG mạnh. "
                "Không chốt một phần, không hạn giữ lệnh; tối đa 3 vị thế đồng thời. "
                "Reset vốn mỗi tháng; spread tối thiểu 1.52 điểm là giả định độ nhạy."
            ),
            accounts={},
        )
        setups = cache[(cfg["entry_mode"], cfg["lookback"])]
        for costs in COSTS:
            aid = stable_id("continuity-reclaim-account-v1", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw:
                for window in windows:
                    result = monthly_account(setups, original, spec, costs, window, cfg)
                    month, tt = cycle_journal(result, cfg, window)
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
            write(OUT / "progress.json", dict(completed=len(rows), accounts=32, latest=rows[-1]))
            print(
                f"{len(rows)}/32 {group['code']}/{costs.name}: {len(trades)} entries; "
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
            strategy_count=16,
            accounts=32,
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
            run_id="nas100-continuity-reclaim-monthly-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            account_mode="monthly_reset",
            configurations=16,
            accounts=32,
            performance_status="research_comparison_not_viable_claim",
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == SOURCE_HASH
    print("DONE continuity reclaim monthly study", flush=True)


if __name__ == "__main__":
    main()
