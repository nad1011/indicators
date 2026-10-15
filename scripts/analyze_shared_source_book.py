"""Descriptive attribution of frozen AE03 fills; never simulate accounts."""

import gzip
import html
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from run_s04_refinement import digest, dump

from indicators.recent_input_quality import load_recent
from indicators.shared_source_confirmation import qualify

BASE = Path("reports/nas100/shared-source-book-20261012")
OUT = Path("reports/nas100/shared-source-confirmation-20261012")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bars, _, spec, _, _ = load_recent()
    observed = {b.close_time: b for b in bars}
    sources = json.load(gzip.open(BASE / "sources.json.gz", "rt"))["AE03"]
    by_id = {s["setup_id"]: s for s in sources}
    groups = defaultdict(list)
    records = []
    for line in gzip.open(BASE / "AE03-cycles.jsonl.gz", "rt"):
        cycle = json.loads(line)
        for trade in cycle["result"]["trades"]:
            source = by_id[trade["setup"]["setup_id"]]
            assert source == trade["setup"]
            clock = datetime.fromisoformat(source["inversion_time"])
            view = SimpleNamespace(**(source | dict(inversion_time=clock)))
            metrics = qualify(view, observed[clock], spec)
            family = source["details"]["source_family"]
            local = clock.astimezone(ZoneInfo("America/New_York"))
            opening = source["details"].get("opening_range", {})
            row = dict(
                setup_id=source["setup_id"],
                family=family,
                direction=source["direction"],
                month=cycle["window"]["month"],
                partial=cycle["window"]["partial_month"],
                window=datetime.fromisoformat(opening["start"])
                .astimezone(ZoneInfo("America/New_York"))
                .strftime("%H:%M")
                if opening
                else "S04",
                ny_hour=local.hour,
                quality_pass=metrics["qualified"],
                closed=bool(trade["exit_time"]),
                pnl=trade.get("pnl_money"),
                be_updates=len(trade["management_updates"]),
                early_sl=bool(
                    trade["exit_time"]
                    and "stop_loss" in trade["exit_reason"]
                    and (
                        datetime.fromisoformat(trade["exit_time"])
                        - datetime.fromisoformat(trade["entry_time"])
                    ).total_seconds()
                    <= 1800
                ),
                setup_quality=bool(trade["minute_quality"]["setup_flag_ids"]),
                holding_quality=bool(trade["minute_quality"]["holding_flag_ids"]),
            )
            records.append(row)
            period = "partial" if row["partial"] else "full"
            for dimension, value in (
                ("total", "AE03"),
                ("family", family),
                ("family_quality", f"{family}: {row['quality_pass']}"),
                ("family_window", f"{family}: {row['window']}"),
                ("direction", row["direction"]),
                ("year", row["month"][:4]),
                ("month", row["month"]),
                ("family_hour", f"{family}: {local.hour:02}"),
            ):
                groups[(period, dimension, value)].append(row)
    summaries = []
    for (period, dimension, value), rows in sorted(groups.items()):
        closed = [r for r in rows if r["closed"]]
        summaries.append(
            dict(
                period=period,
                dimension=dimension,
                value=value,
                entries=len(rows),
                closed=len(closed),
                unresolved=len(rows) - len(closed),
                wins=sum(r["pnl"] > 1e-8 for r in closed),
                win_rate=sum(r["pnl"] > 1e-8 for r in closed) / len(closed) if closed else None,
                realized_account_r=sum(r["pnl"] for r in closed) / 100,
                be_updates=sum(r["be_updates"] for r in rows),
                early_sl=sum(r["early_sl"] for r in rows),
                setup_quality=sum(r["setup_quality"] for r in rows),
                holding_quality=sum(r["holding_quality"] for r in rows),
            )
        )
    evidence = {
        str(p): digest(p) for p in (BASE / "sources.json.gz", BASE / "AE03-cycles.jsonl.gz")
    }
    dump(
        OUT / "diagnostic.json",
        dict(
            descriptive_only=True,
            accounts_simulated=False,
            fixed_predeclared_gate=True,
            frozen_evidence=evidence,
            summaries=summaries,
            records=records,
        ),
    )
    header = "Nguồn | Entry | Win ròng | R đã chốt | SL ≤30 phút | BE"
    compact = [
        r
        for r in summaries
        if r["period"] == "full" and r["dimension"] in ("family", "family_quality", "total")
    ]
    lines = [header, "---|---:|---:|---:|---:|---:"]
    for r in compact:
        lines.append(
            f"{r['value']} | {r['entries']} | {r['win_rate']:.2%} | "
            f"{r['realized_account_r']:.2f} | {r['early_sl']} | {r['be_updates']}"
        )
    note = (
        "Phân rã lệnh thực của cùng tài khoản AE03, 21 tháng đủ. R đã chốt không "
        "gồm floating cuối tháng; không phải backtest riêng từng nguồn. Bộ lọc đã "
        "chốt trước khi đọc kết quả. Lịch sử cùng nhà cung cấp, không có holdout mới."
    )
    (OUT / "diagnostic.md").write_text(note + "\n\n" + "\n".join(lines), encoding="utf-8")
    cells = (
        "period",
        "dimension",
        "value",
        "entries",
        "closed",
        "unresolved",
        "wins",
        "win_rate",
        "realized_account_r",
        "early_sl",
        "be_updates",
        "setup_quality",
        "holding_quality",
    )
    table = "<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>"
    for row in summaries:
        table += "<tr>" + "".join(f"<td>{html.escape(str(row[c]))}</td>" for c in cells) + "</tr>"
    (OUT / "diagnostic.html").write_text(
        '<!doctype html><html lang="vi"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>AE03 phân rã nguồn</title><style>body{font:14px system-ui;margin:24px;"
        "background:#f5f7fa;color:#243246}td,th{padding:7px;border-bottom:1px solid #ddd}"
        "table{border-collapse:collapse;background:white}</style><h1>AE03: lệnh thực "
        "theo nguồn và chất lượng xác nhận</h1><p>" + note + '</p><div style="overflow:auto">'
        "<table>" + table + "</table></div></html>",
        encoding="utf-8",
    )
    print("\n".join(lines))


if __name__ == "__main__":
    main()
