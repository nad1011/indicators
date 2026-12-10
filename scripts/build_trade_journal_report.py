"""Export every saved H1/M5 account into plain per-trade/monthly journals."""

import csv
import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import END, START, write
from run_h1_m5_daily_three_search import restore

from indicators.domain import canonical_json, stable_id
from indicators.trade_journal_report import journal

OUT = Path("reports/nas100/trade-journal")
BOARD = Path("reports/nas100/h1-m5-daily-three/scoreboard.combined.json")
SOURCES = {
    "7a183f329a5e0c7d6514f196": "H1 swing chậm / hướng gần 24h",
    "75bae56dceae990d78a390a7": "H1 swing nhanh / hướng gần 8h",
    "e46be8e94644d9ecb4d803ab": "H1 swing nhanh / hướng gần 24h",
}


def csv_file(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    board = json.loads(BOARD.read_text(encoding="utf-8"))
    groups, source_hashes, total_trades = {}, {}, 0
    for n, row in enumerate(board["rows"]):
        config = row["config"]
        ident = stable_id("journal-strategy", canonical_json(config))
        if ident not in groups:
            stop = {"ifvg": "SL sau IFVG", "sweep": "SL sau sweep", "origin": "SL sau vùng đẩy"}[
                config["stop_mode"]
            ]
            support = config["support_mode"]
            target = f"TP {config['target_r']:g}R"
            if support != "none":
                target += " → 4R khi " + (
                    "phá cấu trúc" if support == "breakout" else "FVG tiếp diễn"
                )
            if config["trailing"]:
                target += " + trailing theo vùng"
            name = f"{SOURCES[config['source_id']]} · {stop} · {target}"
            groups[ident] = dict(
                id=ident,
                code=f"S{len(groups) + 1:02d}",
                name=name + f" · tối đa {config['maximum_positions']} lệnh cùng lúc",
                rules=(
                    "Entry M5 theo H1 và inversion IFVG. " + stop + ". " + target + ". "
                    "BE khi đã có nến đóng trên 1R trước đó "
                    "và có sweep/rejection hoặc hồi FVG mạnh. "
                    "Không chốt một phần; không giới hạn thời gian giữ lệnh."
                ),
                accounts={},
            )
        source = Path(row["account_folder"]) / f"{row['id']}.json.gz"
        source_hashes[source.as_posix()] = hashlib.sha256(source.read_bytes()).hexdigest()
        with gzip.open(source, "rt", encoding="utf-8") as stream:
            saved = restore(json.load(stream))
        result = saved["result"]
        data = journal(result, config, START, END)
        data.update(
            account_id=row["id"],
            cost=row["cost"],
            strategy=groups[ident]["name"],
            source=source.as_posix(),
            source_sha256=source_hashes[source.as_posix()],
        )
        assert data["summary"]["entered_trades"] == row["result"]["trade_count"]
        total_trades += len(data["trades"])
        path = OUT / f"{row['id']}.json"
        path.write_text(canonical_json(data), encoding="utf-8")
        monthly = OUT / f"{row['id']}-months.csv"
        trades = OUT / f"{row['id']}-trades.csv"
        csv_file(
            monthly,
            data["months"],
            [
                "month",
                "entered_trades",
                "closed_trades",
                "wins",
                "losses",
                "flat",
                "profit_money",
                "profit_r",
                "balance_start",
                "balance_end",
                "equity_end",
                "floating_money",
                "open_trades_end",
                "equity_observed_at",
                "partial_month",
                "no_entry_reason",
            ],
        )
        csv_file(
            trades,
            data["trades"],
            [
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
                "net_r",
                "outcome",
                "exit_reason",
                "entry_reason",
                "sl_reason",
                "tp_reason",
                "outcome_reason",
                "planned_risk_money",
                "planned_risk_pct",
                "initial_stop_risk_money",
                "financing_reserve_money",
                "profit_pct_entry_equity",
                "loss_exceeds_budget",
                "risk_reason",
                "entry_equity",
                "uncertain",
            ],
        )
        groups[ident]["accounts"][row["cost"]] = dict(
            id=row["id"],
            file=path.name,
            monthly_csv=monthly.name,
            trade_csv=trades.name,
            summary=data["summary"],
        )
        print(
            f"{n + 1}/78 {groups[ident]['code']}/{row['cost']}: {len(data['trades'])} trades",
            flush=True,
        )
    assert len(groups) == 39
    assert all(len(g["accounts"]) == 2 for g in groups.values())
    write(
        OUT / "index.json",
        dict(
            created_at=datetime.now(UTC),
            timezone="America/New_York",
            currency="USD",
            strategies=list(groups.values()),
            accounts=78,
            strategy_count=len(groups),
            trade_records=total_trades,
            source_sha256=source_hashes,
            scoreboard_sha256=hashlib.sha256(BOARD.read_bytes()).hexdigest(),
        ),
    )
    (OUT / "report.html").write_bytes(Path("src/indicators/ui/trade_journal.html").read_bytes())
    write(
        OUT / "manifest.json",
        dict(
            run_id="nas100-trade-journal-2026-10-07",
            created_at=datetime.now(UTC),
            start=START,
            end=END,
            source="saved_account_backtests",
            strategy_version="39-strategies-78-account-journals",
            performance_status="trade_and_monthly_report",
            analysis_coverage=dict(
                trades=total_trades,
                analyses=total_trades,
            ),
            assumptions=dict(money_mode="10,000 USD per simulated account"),
            warnings=["Historical simulation; separate account per strategy/cost"],
        ),
    )
    assert all(
        hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in source_hashes.items()
    )
    print(f"JOURNAL_REPORT 39 strategies / 78 accounts / {total_trades} trade records")


if __name__ == "__main__":
    main()
