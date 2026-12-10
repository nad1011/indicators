"""Reclassify saved accounts at 1–6 trades/day without rewriting original evidence."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from indicators.daytrade_capacity import account_goals

ROOT = Path("reports/nas100")
FOLDERS = [
    "direct-ifvg-daytrade",
    "direct-ifvg-risk-architecture",
    "direct-ifvg-economics",
    "direct-ifvg-temporal-quality",
    "supported-tp2-fixed-floor",
]
COSTS = ("historical_spread", "stress")


def write(path, value):
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )


def reclassify(row, days, months):
    result = dict(row)
    for cost in COSTS:
        result[cost] = row[cost] | account_goals(row[cost], days, months)
    result["historical_passed"] = all(result[c]["acceptance"]["passed"] for c in COSTS)
    result["both_cost_frequency_passed"] = all(result[c]["frequency_gate"]["passed"] for c in COSTS)
    result["combined_historical_passed"] = all(
        result[c]["combined_historical_gate"]["passed"] for c in COSTS
    )
    return result


def main():
    out = ROOT / "daytrade-capacity-six"
    out.mkdir(exist_ok=True)
    inputs, reviews, rows = {}, [], []
    for folder in FOLDERS:
        space_path, board_path = (
            ROOT / folder / n for n in ("search_space.json", "scoreboard.json")
        )
        for p in (space_path, board_path):
            inputs[p.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        space, board = (json.loads(p.read_text(encoding="utf-8")) for p in (space_path, board_path))
        days, months = len(space["observed_market_days"]), space.get("months", 60)
        new = [reclassify(r, days, months) for r in board]
        summary = dict(
            study=folder,
            configs=len(new),
            months=months,
            observed_market_days=days,
            both_cost_frequency_passers=sum(r["both_cost_frequency_passed"] for r in new),
            basic_both_cost_passers=sum(r["historical_passed"] for r in new),
            combined_historical_passers=sum(r["combined_historical_passed"] for r in new),
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=6,
        )
        reviews.append(summary)
        rows.extend(r | dict(study=folder) for r in new)
        if folder == "supported-tp2-fixed-floor":
            original_review = json.loads((ROOT / folder / "goal_review.json").read_text())
            write(ROOT / folder / "scoreboard_cap6.json", new)
            write(
                ROOT / folder / "goal_review_cap6.json",
                original_review
                | summary
                | dict(
                    original_frequency_limit=2,
                    reclassification_only=True,
                    stability_coverage=(
                        "original basic passers unchanged; "
                        "new combined passers need separate review"
                    ),
                ),
            )
    files = [Path(__file__), Path("src/indicators/daytrade_capacity.py")]
    write(
        out / "declaration.json",
        dict(
            created_at=datetime.now(UTC).isoformat(),
            minimum_average_trades_per_day=1,
            maximum_average_trades_per_day=6,
            zero_trade_days_allowed=True,
            risk_fraction=0.01,
            floor_fraction_initial_equity=0.9,
            input_files_sha256=inputs,
            implementation_files_sha256={
                p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
            },
            reclassification_only=True,
            original_evidence_preserved=True,
            session_preference=(
                "1–2/session diagnostic, no forced quota; "
                "overlapping sessions must not double-count"
            ),
            user_steering=(
                "User permits raising daily capacity to5–6trades; previous minimum1/day retained"
            ),
        ),
    )
    write(out / "scoreboard.json", rows)
    write(
        out / "review.json",
        dict(
            studies=reviews,
            configs=len(rows),
            combined_historical_passers=sum(r["combined_historical_passed"] for r in rows),
        ),
    )
    print("DAYTRADE_CAPACITY_SIX", json.dumps(reviews), flush=True)


if __name__ == "__main__":
    main()
