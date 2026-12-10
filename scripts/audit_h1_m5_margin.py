"""Correct margin confidence without rewriting frozen historical account outputs."""

import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from run_h1_m5_capacity import SOURCE_HASH, load, write
from run_h1_m5_daily_three_search import restore

from indicators.daily_three_goals import evaluate
from indicators.h1_m5_margin_audit import correct
from indicators.research_search import CandleSeries


def main():
    m5, _, spec = load(Path("data/processed/nas100-five-year.sqlite"))
    series = CandleSeries(m5)
    for folder in ("h1-m5-daily-three", "h1-m5-daily-three-management"):
        out = Path("reports/nas100") / folder
        board = json.loads((out / "scoreboard.json").read_text(encoding="utf-8"))
        if (out / "margin_correction.json").exists():
            raise ValueError("correction cannot be overwritten")
        rows, corrections, sources = [], {}, {}
        for row in board["rows"]:
            path = out / f"{row['id']}.json.gz"
            sources[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            with gzip.open(path, "rt", encoding="utf-8") as f:
                saved = restore(json.load(f))
            result = correct(saved["result"], series, spec)
            goal = evaluate(result, result["daily_counts"], 60, row["config"]["target_r"])
            assert goal["numerical_goals"] == row["goal"]["numerical_goals"]
            corrected = row | dict(
                result=row["result"]
                | {
                    "margin_breach_bars": result["margin_breach_bars"],
                    "maximum_margin_money": result["maximum_margin_money"],
                },
                goal=goal,
            )
            rows.append(corrected)
            corrections[row["id"]] = dict(
                original=dict(
                    margin_breach_bars=row["result"]["margin_breach_bars"],
                    maximum_margin_money=row["result"]["maximum_margin_money"],
                    data_confidence=row["goal"]["data_confidence"],
                ),
                corrected=dict(
                    margin_breach_bars=result["margin_breach_bars"],
                    maximum_margin_money=result["maximum_margin_money"],
                    data_confidence=goal["data_confidence"],
                ),
                audit=result["margin_audit"],
            )
        write(
            out / "margin_correction.json",
            dict(
                version="exit-bar-margin-v2",
                completed_at=datetime.now(UTC),
                corrections=corrections,
                source_account_sha256=sources,
                source_sqlite_sha256=SOURCE_HASH,
                numerical_goals_unchanged=True,
                original_trade_and_book_paths_unchanged=True,
                overlay_sha256=hashlib.sha256(
                    Path("src/indicators/h1_m5_margin_audit.py").read_bytes()
                ).hexdigest(),
                audit_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                limitation="Conservative margin upper bound vs equity lower bound, not actual liquidation proof",
            ),
        )
        write(
            out / "scoreboard.corrected.json",
            board | dict(rows=rows, margin_correction="exit-bar-margin-v2"),
        )
        print(
            folder,
            len(rows),
            "margin confidence corrected; trades/numerical goals unchanged",
            flush=True,
        )


if __name__ == "__main__":
    main()
