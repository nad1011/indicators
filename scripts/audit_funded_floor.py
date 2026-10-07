"""Reclassify saved dense IFVG accounts against the clarified initial-capital floor."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from indicators.domain import json_safe
from indicators.funded_account_floor import account_goals

ROOT = Path("reports/nas100")
OUT = ROOT / "funded-floor-audit"
FOLDERS = [
    "direct-ifvg-daytrade",
    "direct-ifvg-risk-architecture",
    "direct-ifvg-economics",
    "direct-ifvg-temporal-quality",
]
COSTS = ["historical_spread", "stress"]


def write(name, value):
    (OUT / name).write_text(
        json.dumps(json_safe(value), indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )


def read(folder, name):
    return json.loads((ROOT / folder / name).read_text(encoding="utf-8"))


def main():
    OUT.mkdir(exist_ok=True)
    inputs = {}
    for folder in FOLDERS:
        for name in ["search_space.json", "scoreboard.json", "shortlist_trades.json"]:
            path = ROOT / folder / name
            inputs[path.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    raw_controls = ROOT / "direct-ifvg-temporal-quality" / "controls.json"
    inputs[raw_controls.as_posix()] = hashlib.sha256(raw_controls.read_bytes()).hexdigest()
    files = [Path(__file__), Path("src/indicators/funded_account_floor.py")]
    write(
        "declaration.json",
        dict(
            declared_at=datetime.now(UTC),
            clarification=(
                "fixed floor90%initialcapital, includes prior realized wins/losses+floating"
            ),
            peak_drawdown_is_diagnostic=True,
            historical_initial_equity=10000,
            risk_fraction=0.01,
            input_files_sha256=inputs,
            implementation_files_sha256={
                p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
            },
            old_management_preserved=True,
            new_conditional_tp2_not_tested=True,
        ),
    )
    reviews, reclassified, path_checks = [], [], []
    for folder in FOLDERS:
        space, board = read(folder, "search_space.json"), read(folder, "scoreboard.json")
        trades = read(folder, "shortlist_trades.json")
        days = space.get("observed_market_days")
        if days is None:
            from run_daytrade_frequency import market_days
            from run_stop_architecture_search import load_context

            _, start, end, _, series, _ = load_context()
            days = market_days(series.bars, start, end)
        months = space.get("months", 60)
        rows = []
        for old in board:
            row = dict(study=folder, candidate_id=old["candidate_id"], config=old["config"])
            for cost in COSTS:
                account = old[cost]
                row[cost] = account | account_goals(account, len(days), months)
            row["basic_both_cost_passed"] = all(row[c]["acceptance"]["passed"] for c in COSTS)
            row["combined_both_cost_passed"] = all(
                row[c]["combined_historical_gate"]["passed"] for c in COSTS
            )
            rows.append(row)
        pathgroups = {}
        for t in trades:
            pathgroups.setdefault((t["candidate_id"], t["cost_scenario"]), []).append(t)
        for (identity, cost), ts in pathgroups.items():
            assert all(a["exit_time"] <= b["entry_time"] for a, b in zip(ts, ts[1:], strict=False))
            minimum = min([10000] + [t["equity_trough_bound"] for t in ts])
            loss = max(0, 100 * (10000 - minimum) / 10000)
            row = next((r for r in rows if r["candidate_id"] == identity), None)
            if row is None:
                # A temporal raw-control diagnostic is stored separately from model grid.
                raw = read(folder, "controls.json")
                row = next(r for r in raw if r["candidate_id"] == identity)
            assert abs(loss - row[cost]["max_loss_from_initial_pct"]) < 1e-8
            for t in ts:
                before = t["equity_after"] - t["pnl_money"]
                assert t["risk_money"] <= 0.01 * before + 1e-8
            path_checks.append(
                dict(
                    study=folder,
                    candidate_id=identity,
                    cost=cost,
                    trades=len(ts),
                    conservative_minimum_equity=minimum,
                    initial_floor_loss_pct=loss,
                )
            )
        reclassified.extend(rows)
        reviews.append(
            dict(
                study=folder,
                months=months,
                observed_market_days=len(days),
                configs=len(rows),
                both_cost_floor_passers=sum(
                    all(r[c]["max_loss_from_initial_pct"] <= 10 for c in COSTS) for r in rows
                ),
                basic_both_cost_passers=sum(r["basic_both_cost_passed"] for r in rows),
                combined_both_cost_passers=sum(r["combined_both_cost_passed"] for r in rows),
                prior_both_cost_peak_and_floor_passers=sum(
                    r.get("historical_passed", False) for r in board
                ),
            )
        )
    write("reclassified_scoreboard.json", reclassified)
    write("shortlist_floor_checks.json", path_checks)
    write(
        "review.json",
        dict(
            studies=reviews,
            shortlist_paths_checked=len(path_checks),
            shortlist_trades_checked=sum(p["trades"] for p in path_checks),
            combined_passers=sum(r["combined_both_cost_passed"] for r in reclassified),
            new_management_tested=False,
        ),
    )
    print("FUNDED_FLOOR_AUDIT", json.dumps(reviews), "path_checks", len(path_checks), flush=True)


if __name__ == "__main__":
    main()
