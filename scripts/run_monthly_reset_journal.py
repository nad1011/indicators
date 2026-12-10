"""Run the existing 39 methods as independent monthly accounts, with journals."""

import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from build_trade_journal_report import csv_file
from run_h1_m5_capacity import END, START, load, write
from run_h1_m5_daily_three_search import COSTS, SWAP, restore

from indicators.domain import Setup, canonical_json
from indicators.monthly_reset import month_windows, simulate_month
from indicators.research_search import CandleSeries
from indicators.trade_journal_report import trade_note

OUT = Path("reports/nas100/monthly-reset")
OLD = Path("reports/nas100/trade-journal")


def cycle_journal(result, config, window):
    trades = [trade_note(t, config) | {"cycle_month": window["month"]} for t in result["trades"]]
    closed = [t for t in trades if t["profit_money"] is not None]
    profit = sum(t["profit_money"] for t in closed)
    assert abs(result["balance"] - result["initial_equity"] - profit) < 1e-6
    rejections = {}
    for d in result["entry_decisions"]:
        if not d["allowed"]:
            rejections[d["reason"]] = rejections.get(d["reason"], 0) + 1
    no_entry = None
    if not trades:
        no_entry = (
            "Tín hiệu bị chặn để giữ sàn vốn."
            if "initial_floor_admission" in rejections
            else "Không có tín hiệu được khớp trong chu kỳ này."
        )
    month = dict(
        month=window["month"],
        partial_month=window["partial_month"],
        entered_trades=len(trades),
        closed_trades=len(closed),
        wins=sum(t["outcome"] == "win" for t in closed),
        losses=sum(t["outcome"] == "loss" for t in closed),
        flat=sum(t["outcome"] == "flat" for t in closed),
        profit_money=profit,
        profit_r=result["total_r"],
        balance_start=result["initial_equity"],
        balance_end=result["balance"],
        equity_end=result["equity"],
        floating_money=result["equity"] - result["balance"],
        equity_profit_money=result["equity"] - result["initial_equity"],
        equity_profit_r=(result["equity"] - result["initial_equity"])
        / (0.01 * result["initial_equity"]),
        equity_observed_at=(result["equity_book"][-1]["time"] if result["equity_book"] else None),
        open_trades_end=result["unresolved_open_positions"],
        entry_rejections=rejections,
        no_entry_reason=no_entry,
        losses_exceeding_budget=sum(t["loss_exceeds_budget"] for t in trades),
        minimum_equity_bound=result["minimum_equity_bound"],
        floor_breached=result["minimum_equity_bound"] < 0.9 * result["initial_equity"] - 1e-6,
        uncertain_trades=result["uncertain_trades"],
        margin_breach_bars=result["margin_breach_bars"],
    )
    return month, trades


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise ValueError("monthly study already declared; choose a new output version")
    index = json.loads((OLD / "index.json").read_text(encoding="utf-8"))
    windows = month_windows(START, END)
    code = [
        Path(__file__),
        Path("src/indicators/monthly_reset.py"),
        Path("src/indicators/h1_m5_account.py"),
        Path("src/indicators/h1_m5_management.py"),
        Path("src/indicators/h1_m5_margin_audit.py"),
        Path("src/indicators/trade_journal_report.py"),
    ]
    hashes = {p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code}
    source_files = {}
    for s in index["strategies"]:
        prior = json.loads((OLD / s["accounts"][COSTS[0].name]["file"]).read_text())
        cfg = prior["config"]
        source = Path(cfg["source_folder"]) / f"{cfg['source_id']}.json.gz"
        source_files[source.as_posix()] = hashlib.sha256(source.read_bytes()).hexdigest()
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            initial_equity=10000,
            floor=9000,
            windows=windows,
            strategies=39,
            cost_levels=2,
            cycles=78 * len(windows),
            code_sha256=hashes,
            signal_source_sha256=source_files,
            account_mode="monthly_reset",
            open_end_policy="mark_to_market_no_carry_no_fake_exit",
            sizing="unchanged: 1% current equity budget includes 7-day financing reserve",
            mean_policy="full calendar months primary; partial endpoints shown separately",
        ),
    )
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    cached = {}
    completed = total_trades = 0
    for s in index["strategies"]:
        for cost in COSTS:
            old_account = s["accounts"][cost.name]
            prior = json.loads((OLD / old_account["file"]).read_text())
            config = prior["config"]
            ident = old_account["id"]
            source_id = config["source_id"]
            if source_id not in cached:
                source = Path(config["source_folder"]) / f"{source_id}.json.gz"
                with gzip.open(source, "rt", encoding="utf-8") as stream:
                    saved = restore(json.load(stream))
                cached[source_id] = [Setup(**t) for t in saved["setups"]]
            months, trades = [], []
            raw_path = OUT / f"{ident}-cycles.jsonl.gz"
            with gzip.open(raw_path, "wt", encoding="utf-8") as raw:
                for window in windows:
                    result = simulate_month(
                        cached[source_id], series, spec, cost, SWAP, window, config
                    )
                    month, cycle_trades = cycle_journal(result, config, window)
                    months.append(month)
                    trades.extend(cycle_trades)
                    raw.write(canonical_json(dict(window=window, result=result)) + "\n")
            full = [m for m in months if not m["partial_month"]]
            summary = dict(
                account_mode="monthly_reset",
                initial_equity=10000,
                entered_trades=len(trades),
                closed_trades=sum(m["closed_trades"] for m in months),
                open_trades=sum(m["open_trades_end"] for m in months),
                realized_profit=sum(m["profit_money"] for m in months),
                total_r=sum(m["profit_r"] for m in months),
                full_months=len(full),
                average_monthly_trades=sum(m["entered_trades"] for m in full) / len(full),
                average_monthly_profit=sum(m["equity_profit_money"] for m in full) / len(full),
                average_monthly_realized_profit=sum(m["profit_money"] for m in full) / len(full),
                average_monthly_r=sum(m["equity_profit_r"] for m in full) / len(full),
                average_ending_equity=sum(m["equity_end"] for m in full) / len(full),
                positive_full_months=sum(m["equity_profit_money"] > 0 for m in full),
                floor_breach_months=sum(m["floor_breached"] for m in months),
                losses_exceeding_budget=sum(m["losses_exceeding_budget"] for m in months),
            )
            data = dict(
                account_id=ident,
                account_mode="monthly_reset",
                cost=cost.name,
                config=config,
                currency="USD",
                timezone="America/New_York",
                strategy=s["name"],
                months=months,
                trades=trades,
                summary=summary,
                source=raw_path.as_posix(),
                source_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
            )
            write(OUT / old_account["file"], data)
            csv_file(
                OUT / old_account["monthly_csv"],
                months,
                [k for k in months[0] if k != "entry_rejections"],
            )
            csv_file(
                OUT / old_account["trade_csv"],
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
            old_account["summary"] = summary
            completed += 1
            total_trades += len(trades)
            write(
                OUT / "progress.json",
                dict(
                    completed=completed,
                    accounts=78,
                    latest_strategy=s["code"],
                    cost=cost.name,
                    summary=summary,
                ),
            )
            print(
                f"{completed}/78 {s['code']}/{cost.name}: {len(trades)} trades; "
                f"{summary['average_monthly_r']:+.3f}R/month; "
                f"{summary['floor_breach_months']} floor-breach months",
                flush=True,
            )
    index.update(
        created_at=datetime.now(UTC),
        account_mode="monthly_reset",
        trade_records=total_trades,
        source_sha256=source_files,
    )
    write(OUT / "index.json", index)
    (OUT / "report.html").write_bytes(Path("src/indicators/ui/trade_journal.html").read_bytes())
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-monthly-reset-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            strategy_version="39-methods-independent-monthly-cycles",
            performance_status="monthly_reset_journal",
            source="frozen_h1_m5_setups",
            assumptions=dict(initial_equity=10000, independent_months=True),
            warnings=[
                "End-open P&L is marked, not realized; no carry into the next cycle",
                "Seven-day financing reserve retained; gap losses may exceed planned risk",
            ],
        ),
    )
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in hashes.items())
    assert all(
        hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in source_files.items()
    )
    print(f"DONE {completed * len(windows)} cycles / {total_trades} trades", flush=True)


if __name__ == "__main__":
    main()
