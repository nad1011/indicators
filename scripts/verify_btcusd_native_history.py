"""Independent additive audit of raw BTCUSD acquisition; no financial simulation."""

import csv
import gzip
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from indicators.domain import Candle
from indicators.minute_history_validation import compare_minutes, prices

OUT = Path("reports/btcusd/az03-validation-20261013")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if (OUT / "publication-audit.json").exists():
        raise FileExistsError("Completed audit cannot be overwritten")
    declaration = json.loads((OUT / "acquisition-declaration.json").read_text())
    summary = json.loads((OUT / "validation-summary.json").read_text())
    contract = json.loads((OUT / "contract-snapshot.json").read_text())
    integrity = json.loads((OUT / "input-integrity.json").read_text())
    end = int(datetime.fromisoformat(declaration["native_closed_end_literal"]).timestamp())
    database = Path(summary["database"])
    assert sha(database) == summary["database_sha256"] == integrity["database_sha256"]
    assert sha(OUT / "raw-manifest.json") == summary["raw_manifest_sha256"]
    assert sha(OUT / "bar-quality.jsonl.gz") == summary["quality_sha256"]
    original_implementation = {}
    for file, expected in declaration["implementation_sha256"].items():
        relative = Path(file).resolve().relative_to(Path.cwd().resolve())
        snapshot = OUT / "acquisition-implementation" / relative
        assert sha(snapshot) == expected
        original_implementation[str(relative)] = dict(
            declared_sha256=expected, snapshot=str(snapshot), current_sha256=sha(file)
        )
    manifest = json.loads((OUT / "raw-manifest.json").read_text())["records"]
    assert len(manifest) == 69
    streams = {tf: [] for tf in ("M1", "M5", "H1")}
    monthly = {}
    forming = []
    for item in manifest:
        path = Path(item["file"])
        assert sha(path) == item["sha256"] and item["error"] == [1, "Success"]
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            payload = json.load(stream)
        tf = item["timeframe"]
        duration = {"M1": 60, "M5": 300, "H1": 3600}[tf]
        rows = payload["rows"]
        assert len(rows) == item["count"]
        assert payload["symbol"] == "BTCUSD" and payload["timeframe"] == tf
        clocks = [r["time"] for r in rows]
        assert clocks == sorted(set(clocks))
        for bar in rows:
            prices(bar)
            assert bar["time"] % duration == 0
            assert bar["spread"] >= 0 and bar["tick_volume"] >= 0
            if bar["time"] + duration <= end:
                streams[tf].append(bar)
            else:
                forming.append((tf, bar["time"]))
        month = path.name[:7]
        monthly.setdefault(month, dict(month=month))[tf] = sum(
            bar["time"] + duration <= end for bar in rows
        )
    assert forming == [(r["timeframe"], r["bar"]["time"]) for r in summary["excluded_forming"]]
    assert {tf: len(rows) for tf, rows in streams.items()} == summary["counts"]
    index = {r["time"]: r for r in streams["M1"]}
    assert len(index) == len(streams["M1"])
    issues = []
    statuses = Counter()
    partial_conflicts = []
    for tf, duration in [("M5", 5), ("H1", 60)]:
        for bar in streams[tf]:
            observed = [
                index[t] for t in range(bar["time"], bar["time"] + 60 * duration, 60) if t in index
            ]
            check = compare_minutes(observed, bar, duration)
            statuses[f"{tf}_{check['status']}"] += 1
            if check["status"] != "matched":
                issues.append(
                    dict(
                        timeframe=tf, time=bar["time"], status=check["status"], reconciliation=check
                    )
                )
                # Missing minutes cannot validate extremes; all observed points
                # must at least lie inside the native bar's preserved bounds.
                conflicts = [
                    m["time"]
                    for m in observed
                    if m["high"] > bar["high"]
                    or m["low"] < bar["low"]
                    or (m["time"] == bar["time"] and m["open"] != bar["open"])
                    or (
                        m["time"] == bar["time"] + 60 * (duration - 1)
                        and m["close"] != bar["close"]
                    )
                ]
                if conflicts:
                    partial_conflicts.append(
                        dict(timeframe=tf, time=bar["time"], conflicts=conflicts)
                    )
                month = datetime.fromtimestamp(bar["time"], UTC).strftime("%Y-%m")
                key = tf + "_flags"
                monthly[month][key] = monthly[month].get(key, 0) + 1
        print(f"Independent {tf} audit done", flush=True)
    with gzip.open(OUT / "bar-quality.jsonl.gz", "rt", encoding="utf-8") as f:
        saved_issues = [json.loads(line) for line in f]
    assert issues == saved_issues and dict(statuses) == summary["reconciliation"]
    orphan_minutes = {}
    for tf, duration in [("M5", 300), ("H1", 3600)]:
        opens = {r["time"] for r in streams[tf]}
        orphan_minutes[tf] = [
            t
            for t in index
            if t // duration * duration + duration <= end and t // duration * duration not in opens
        ]
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        assert (
            json.loads(
                db.execute("SELECT payload FROM metadata WHERE symbol='BTCUSD'").fetchone()[0]
            )
            == contract["spec"]
        )
        for tf in ("M5", "H1"):
            records = [
                Candle(**json.loads(p))
                for (p,) in db.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
                    ("BTCUSD", tf),
                )
            ]
            assert len(records) == len(streams[tf])
            for cached, raw in zip(records, streams[tf], strict=True):
                assert cached.open_time.timestamp() == raw["time"]
                assert all(
                    getattr(cached, k) == raw[k] for k in ("open", "high", "low", "close", "spread")
                )
                assert cached.volume == raw["tick_volume"]
    assert not partial_conflicts, partial_conflicts
    assert not any(orphan_minutes.values()), orphan_minutes
    spreads = np.array([r["spread"] * contract["symbol"]["point"] for r in streams["M5"]])
    for row in monthly.values():
        row.setdefault("M5_flags", 0)
        row.setdefault("H1_flags", 0)
    with (OUT / "monthly-data-quality.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["month", "M1", "M5", "H1", "M5_flags", "H1_flags"])
        writer.writeheader()
        writer.writerows(monthly.values())
    audit = dict(
        status="RAW_DATA_AUDIT_PASS_UTC_REMAINS_UNVERIFIED",
        counts=summary["counts"],
        raw_files_verified=len(manifest),
        database_sha256=sha(database),
        reconciliation=dict(statuses),
        quality_flags_verified=len(issues),
        partial_observation_conflicts=partial_conflicts,
        orphan_minutes=orphan_minutes,
        diagnostic_status=integrity["status"],
        calendar_backtest_eligible=False,
        financial_runs=0,
        strategy_parameter_changes=0,
        spread_price_quantiles=dict(
            zip(
                ["minimum", "median", "p95", "p99", "maximum"],
                np.quantile(spreads, [0, 0.5, 0.95, 0.99, 1]).tolist(),
                strict=True,
            )
        ),
        zero_spread_bars=int(sum(spreads == 0)),
        original_implementation=original_implementation,
        current_auditor_sha256=sha(__file__),
        limitations=[
            "Same-provider resolution consistency is not independent market truth",
            "Timezone research unresolved: no calendar-dependent performance claim",
            "Missing minutes include session boundaries and sparse observations; no repairs",
        ],
    )
    (OUT / "publication-audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    render(summary, contract, audit, list(monthly.values()))
    print(
        json.dumps(
            {k: v for k, v in audit.items() if k not in ("original_implementation", "limitations")}
        )
    )


def render(summary, contract, audit, rows):
    # Financial report is published separately after the clock/economics preflight.
    return None


if __name__ == "__main__":
    main()
