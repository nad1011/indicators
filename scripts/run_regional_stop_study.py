"""Predeclared regional stop comparison on independent monthly accounts."""

import gzip
import hashlib
import itertools
import json
from bisect import bisect_left
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from run_h1_m5_capacity import END, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore
from run_monthly_reset_journal import cycle_journal

from indicators.domain import Setup, canonical_json, stable_id
from indicators.h1_m5_margin_audit import correct
from indicators.monthly_reset import month_windows
from indicators.regional_account import simulate
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

OUT = Path("reports/nas100/regional-stop")
SOURCES = {
    "slow24": Path("reports/nas100/h1-m5-daily-three-capacity/7a183f329a5e0c7d6514f196.json.gz"),
    "fast8": Path("reports/nas100/h1-m5-daily-three-capacity-v2/75bae56dceae990d78a390a7.json.gz"),
    "fast24": Path("reports/nas100/h1-m5-daily-three-capacity-v2/e46be8e94644d9ecb4d803ab.json.gz"),
}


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
            for k in ("target_r", "stop_mode", "maximum_positions", "support_mode", "trailing")
        },
    )
    return correct(result, view, spec)


def summarize(months, trades, daily):
    full = [m for m in months if not m["partial_month"]]
    return dict(
        account_mode="monthly_reset",
        sizing_version="regional-stop-fill-cost-budget-v3",
        financing_reserve_days=0,
        initial_equity=10000,
        full_months=len(full),
        entered_trades=len(trades),
        closed_trades=sum(m["closed_trades"] for m in months),
        open_trades=sum(m["open_trades_end"] for m in months),
        realized_profit=sum(m["profit_money"] for m in months),
        total_r=sum(m["profit_r"] for m in months),
        average_monthly_trades=sum(m["entered_trades"] for m in full) / len(full),
        average_monthly_profit=sum(m["equity_profit_money"] for m in full) / len(full),
        average_monthly_realized_profit=sum(m["profit_money"] for m in full) / len(full),
        average_monthly_r=sum(m["equity_profit_r"] for m in full) / len(full),
        average_ending_equity=sum(m["equity_end"] for m in full) / len(full),
        positive_full_months=sum(m["equity_profit_money"] > 0 for m in full),
        floor_breach_months=sum(m["floor_breached"] for m in months),
        losses_exceeding_budget=sum(m["losses_exceeding_budget"] for m in months),
        margin_breach_bars=sum(m["margin_breach_bars"] for m in months),
        average_trades_per_observed_weekday=sum(daily.values()) / len(daily),
        fraction_days_at_least_three=sum(n >= 3 for n in daily.values()) / len(daily),
        deficient_days={d: n for d, n in daily.items() if n < 3},
        sizing_fill_fractions=[
            min((t["planned_risk_pct"] for t in trades), default=None),
            max((t["planned_risk_pct"] for t in trades), default=None),
        ],
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("declared run cannot be overwritten")
    windows = month_windows(START, END)
    configs = [
        dict(
            source=source,
            regional_mode=mode,
            lookback=lookback,
            buffer_atr=buffer,
            stop_mode="regional",
        )
        for source, (mode, lookback), buffer in itertools.product(
            SOURCES, (("union", 6), ("swing", 6), ("swing", 12)), (0.05, 0.25, 0.5)
        )
    ]
    for cfg in configs:
        cfg.update(target_r=2.25, maximum_positions=3, support_mode="none", trailing=False)
    files = [
        Path(__file__),
        Path("scripts/run_monthly_reset_journal.py"),
        Path("scripts/run_h1_m5_capacity.py"),
        Path("scripts/run_h1_m5_daily_three_search.py"),
        Path("src/indicators/research_search.py"),
        Path("src/indicators/domain.py"),
        Path("src/indicators/ui/trade_journal.html"),
        Path("src/indicators/regional_account.py"),
        Path("src/indicators/regional_stop.py"),
        Path("src/indicators/h1_m5_management.py"),
        Path("src/indicators/h1_m5_margin_audit.py"),
        Path("src/indicators/trade_journal_report.py"),
        Path("src/indicators/monthly_reset.py"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    source_hashes = {
        p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCES.values()
    }
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            windows=windows,
            configurations=configs,
            account_count=54,
            code_sha256=hashes,
            signal_source_sha256=source_hashes,
            cost_levels=COSTS,
            swap_proxy=SWAP,
            initial_equity=10000,
            floor=9000,
            sizing=(
                "1% current equity at stop plus exit slippage/commission; no future swap reserve"
            ),
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            same_clock_selection="parent setup ID at the same inversion clock; before outcomes",
            limitation="Reused history; no independent holdout; gap/swap overshoots retained",
        ),
    )
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    sources, cache, transformation_log = {}, {}, []
    for name, path in SOURCES.items():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            sources[name] = [
                Setup(**s)
                for s in restore(json.load(f))["setups"]
                if START <= s["inversion_time"] < END
            ]
    for cfg in configs:
        key = (cfg["source"], cfg["regional_mode"], cfg["lookback"], cfg["buffer_atr"])
        rule = RegionalRule(cfg["regional_mode"], cfg["lookback"], cfg["buffer_atr"])
        transformed, rejects = [], []
        for parent in sources[cfg["source"]]:
            try:
                transformed.append(transform(parent, m5, spec, rule))
            except ValueError as exc:
                rejects.append(dict(parent_setup_id=parent.setup_id, reason=str(exc)))
        cache[key] = transformed
        transformation_log.append(
            dict(
                config=cfg,
                source_count=len(sources[cfg["source"]]),
                accepted=len(transformed),
                rejected=rejects,
            )
        )
    write(OUT / "transformations.json", dict(rows=transformation_log))
    groups, rows = [], []
    for cfg in configs:
        ident = stable_id("regional-stop-v1", cfg)
        mode = cfg["regional_mode"]
        name = (
            f"{cfg['source']} / {mode} {cfg['lookback']} M5 / "
            f"buffer {cfg['buffer_atr']} ATR / TP 2.25R / max 3 positions"
        )
        group = dict(
            id=ident,
            code=f"G{len(groups) + 1:02d}",
            name=name,
            rules="Theo H1; M5 IFVG. SL theo vùng; risk SL + phí khớp 1% equity. "
            "BE sau nến >1R và sweep/rejection hoặc pullback FVG mạnh. "
            "Không chốt một phần; không hạn giữ lệnh; reset vốn mỗi tháng.",
            accounts={},
        )
        setups = cache[(cfg["source"], mode, cfg["lookback"], cfg["buffer_atr"])]
        for costs in COSTS:
            aid = stable_id("regional-month-account", cfg, costs)
            months, trades, daily = [], [], {}
            raw_path = OUT / f"{aid}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw:
                for window in windows:
                    result = monthly_account(setups, series, spec, costs, window, cfg)
                    month, tt = cycle_journal(result, cfg, window)
                    months.append(month)
                    trades.extend(tt)
                    daily.update(result["daily_counts"])
                    raw.write(canonical_json(dict(window=window, result=result)) + "\n")
            summary = summarize(months, trades, daily)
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
                [
                    "cycle_month",
                    "id",
                    "entry_time",
                    "exit_time",
                    "direction",
                    "entry",
                    "sl",
                    "tp",
                    "final_sl",
                    "final_tp",
                    "exit_price",
                    "lots",
                    "profit_money",
                    "profit_pct_entry_equity",
                    "net_r",
                    "planned_risk_money",
                    "planned_risk_pct",
                    "initial_stop_risk_money",
                    "financing_reserve_money",
                    "loss_exceeds_budget",
                    "outcome",
                    "exit_reason",
                    "entry_reason",
                    "sl_reason",
                    "tp_reason",
                    "outcome_reason",
                    "risk_reason",
                    "uncertain",
                ],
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
            write(OUT / "progress.json", dict(completed=len(rows), accounts=54, latest=rows[-1]))
            print(
                f"{len(rows)}/54 {group['code']}/{costs.name}: {len(trades)} trades; "
                f"{summary['average_monthly_r']:+.3f}R/month; "
                f"days>=3 {summary['fraction_days_at_least_three']:.1%}; "
                f"floor months {summary['floor_breach_months']}",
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
            strategy_count=27,
            accounts=54,
            source_sha256=source_hashes,
        ),
    )
    write(OUT / "scoreboard.json", dict(rows=rows))
    (OUT / "report.html").write_bytes(Path("src/indicators/ui/trade_journal.html").read_bytes())
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-regional-stop-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            source="frozen_h1_m5_sources",
            strategy_version="regional-stop-fill-cost-budget-v3",
            performance_status="monthly_strategy_comparison",
            assumptions=dict(initial_equity=10000, independent_months=True),
            warnings=[
                "No future swap reserve; actual swap and gap risk fully counted",
                "Terminal open P&L marked, not realized; no carry to next cycle",
            ],
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert all(
        hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in source_hashes.items()
    )
    print("DONE regional-stop monthly comparison", flush=True)


if __name__ == "__main__":
    main()
