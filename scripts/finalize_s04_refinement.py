"""Finalize finite S04 study exports from saved accounts; no simulation or selection tuning."""

import csv
import gzip
import json
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from run_s04_refinement import (
    LABELS,
    OUT,
    csv_file,
    digest,
    dump,
    render_report,
    summarize,
)

from indicators.recent_input_quality import DATABASE

NY = ZoneInfo("America/New_York")


def main():
    first = json.loads((OUT / "summary.json").read_text())
    if not (OUT / "primary-run-manifest.json").exists():
        (OUT / "primary-run-manifest.json").write_bytes((OUT / "manifest.json").read_bytes())
        (OUT / "primary-run-summary.json").write_bytes((OUT / "summary.json").read_bytes())
    with gzip.open(OUT / "sources.json.gz", "rt", encoding="utf-8") as stream:
        sources = json.load(stream)
    with sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        clocks = {
            json.loads(raw)["open_time"]
            for (raw,) in db.execute(
                "SELECT payload FROM candles WHERE timeframe='M5' ORDER BY open_time"
            )
        }
    summaries, months, trades, daily, decisions = [], [], [], [], []
    audits = {}
    for profile in LABELS:
        profile_months, profile_trades = [], []
        recorded = set()
        with (OUT / f"{profile}-months.csv").open(encoding="utf-8-sig") as stream:
            existing_months = {m["month"]: m for m in csv.DictReader(stream)}
        with gzip.open(OUT / f"{profile}-cycles.jsonl.gz", "rt", encoding="utf-8") as stream:
            for line in stream:
                item = json.loads(line)
                window = item["window"]
                result = item["result"]
                monthly_row = dict(
                    profile=profile,
                    month=window["month"],
                    partial_month=window["partial_month"],
                    entries=len(result["trades"]),
                    net_account_r=(result["equity"] - 10000) / 100,
                    ending_equity=result["equity"],
                    observed_weekdays=len(result["daily_counts"]),
                    zero_entry_days=sum(n == 0 for n in result["daily_counts"].values()),
                    floor_breach=result["minimum_equity_bound"] < 9000 - 1e-8,
                    risk_violations=result["risk_budget_violations"],
                    campaign_violations=existing_months[window["month"]]["campaign_violations"],
                    margin_breach_bars=result["margin_breach_bars"],
                )
                monthly_row["campaign_violations"] = int(monthly_row["campaign_violations"])
                profile_months.append(monthly_row)
                for date, count in result["daily_counts"].items():
                    daily.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            date=date,
                            partial_month=window["partial_month"],
                            entries=count,
                        )
                    )
                for decision in result["entry_decisions"]:
                    recorded.add(decision["setup_id"])
                    decisions.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            setup_id=decision["setup_id"],
                            decision_time=decision["decision_time"],
                            allowed=decision["allowed"],
                            reason=decision["reason"] or "accepted",
                            original_account_decision=True,
                        )
                    )
                assert len([d for d in result["entry_decisions"] if d["allowed"]]) == len(
                    result["trades"]
                )
                assert sum(result["daily_counts"].values()) == len(result["trades"])
                assert (
                    abs(
                        10000
                        + sum(t.get("pnl_money", 0) for t in result["trades"])
                        - result["balance"]
                    )
                    < 1e-7
                )
                for t in result["trades"]:
                    assert abs(t["entry_risk_budget_money"] - t["entry_equity"] * 0.01) < 1e-8
                    assert t["planned_risk_money"] <= t["entry_risk_budget_money"] + 1e-8
                    assert t["initial_gross_rr"] >= 2.25 - 1e-8
                    profile_trades.append(
                        dict(
                            profile=profile,
                            month=window["month"],
                            partial_month=window["partial_month"],
                            setup_id=t["setup"]["setup_id"],
                            source=t["setup"]["details"].get("source_kind", "IFVG"),
                            direction=t["setup"]["direction"],
                            entry_time=t["entry_time"],
                            entry=t["entry_price"],
                            initial_stop=t["initial_stop"],
                            final_stop=t["active_stop"],
                            target=t["initial_target"],
                            lots=t["lots"],
                            exit_time=t["exit_time"],
                            exit_reason=t["exit_reason"],
                            pnl_money=t.get("pnl_money") if t["exit_time"] else None,
                            risk_budget_money=t["entry_risk_budget_money"],
                            planned_risk_money=t["planned_risk_money"],
                            sweep_time=t["setup"]["details"]["sweep"]["known_at"],
                            quality_setup_flags=t["minute_quality"]["setup_m5_flags"]
                            + t["minute_quality"]["setup_h1_flags"],
                            quality_holding_flags=t["minute_quality"]["holding_m5_flags"],
                        )
                    )
        for setup in sources[profile]:
            if setup["setup_id"] in recorded:
                continue
            stamp = setup["inversion_time"]
            local = datetime.fromisoformat(stamp).astimezone(NY)
            if stamp not in clocks:
                reason = "no_contiguous_next_open"
            elif local.weekday() >= 5:
                reason = "non_weekday_entry"
            else:
                reason = "month_end_outside_account"
            decisions.append(
                dict(
                    profile=profile,
                    month=local.strftime("%Y-%m"),
                    setup_id=setup["setup_id"],
                    decision_time=stamp,
                    allowed=False,
                    reason=reason,
                    original_account_decision=False,
                )
            )
        actual = [d for d in decisions if d["profile"] == profile]
        assert len(actual) == len(sources[profile])
        assert len({d["setup_id"] for d in actual}) == len(actual)
        audits[profile] = dict(
            source_count=len(sources[profile]),
            all_decisions=len(actual),
            original_decisions=len(recorded),
            explicit_missing_execution_decisions=len(actual) - len(recorded),
            reasons=dict(Counter(d["reason"] for d in actual)),
            accounting_checks="PASS",
        )
        summaries.append(summarize(profile, profile_months, profile_trades))
        months.extend(profile_months)
        trades.extend(profile_trades)
        csv_file(OUT / f"{profile}-months.csv", profile_months)
        csv_file(OUT / f"{profile}-trades.csv", profile_trades)
    baseline = summaries[0]
    for row in summaries:
        row["promotion_eligible"] = row["profile"] != "S04" and all(
            (
                row["mean_monthly_r"] >= baseline["mean_monthly_r"],
                row["net_win_rate"] >= baseline["net_win_rate"],
                row["median_monthly_r"] >= 0,
                row["positive_months"] >= baseline["positive_months"],
                row["zero_entry_days"] < baseline["zero_entry_days"],
                row["floor_breach_months"] == 0,
                row["risk_budget_violations"] == 0,
                row["repeated_region_violations"] == 0,
            )
        )
    eligible = [r for r in summaries if r["promotion_eligible"]]
    first["profiles"] = summaries
    first["selected"] = (
        max(eligible, key=lambda r: r["mean_monthly_r"])["profile"] if eligible else "S04"
    )
    week_groups = defaultdict(list)
    for day in daily:
        date = datetime.fromisoformat(day["date"]).date()
        monday = (date - timedelta(days=date.weekday())).isoformat()
        week_groups[day["profile"], day["month"], monday].append(day)
    weekly = [
        dict(
            profile=p,
            month=m,
            week_start=w,
            observed_weekdays=len(items),
            entries=sum(d["entries"] for d in items),
            zero_entry_days=sum(d["entries"] == 0 for d in items),
            partial_month=items[0]["partial_month"],
        )
        for (p, m, w), items in sorted(week_groups.items())
    ]
    for name, rows in (
        ("monthly", months),
        ("trades", trades),
        ("daily", daily),
        ("weekly", weekly),
        ("decisions", decisions),
    ):
        csv_file(OUT / f"{name}.csv", rows)
    dump(OUT / "summary.json", first)
    dump(OUT / "export-audit.json", audits)
    dump(
        OUT / "finalization.json",
        dict(
            simulation_rerun=False,
            profiles_added=0,
            win_tolerance_usd=1e-8,
            primary_manifest_sha256=digest(OUT / "primary-run-manifest.json"),
            fixes=[
                "exclude numerical BE dust from wins",
                "open trade PnL displayed as unknown",
                "all source dispositions exported",
                "daily/weekly and risk/quality tables",
            ],
        ),
    )
    (OUT / "report.html").write_text(
        render_report(first, months, trades, daily, weekly, decisions), encoding="utf-8"
    )
    primary = json.loads((OUT / "primary-run-manifest.json").read_text())
    primary["summary"] = first
    primary["files"] = {
        p.name: digest(p) for p in OUT.iterdir() if p.is_file() and p.name != "manifest.json"
    }
    primary["finalized_implementation"] = {
        str(p): digest(p)
        for p in (
            Path(__file__),
            Path("scripts/run_s04_refinement.py"),
            Path("src/indicators/s04_refinement.py"),
            Path("src/indicators/s04_refinement_account.py"),
        )
    }
    dump(OUT / "manifest.json", primary)
    print(json.dumps(first, ensure_ascii=False))


if __name__ == "__main__":
    main()
