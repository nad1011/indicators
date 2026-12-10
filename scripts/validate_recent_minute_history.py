"""Reconcile all archived recent native bars; preserve every mismatch and gap."""

import collections
import csv
import gzip
import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from indicators.minute_history_validation import compare_minutes, prices

OUT = Path("reports/nas100/recent-minute-validation")
DATABASE = Path("data/processed/nas100-five-year.sqlite")
DB_SHA = "f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484"


def write(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    if (OUT / "validation-summary.json").exists():
        raise RuntimeError("Completed validation cannot be overwritten")
    if hashlib.sha256(DATABASE.read_bytes()).hexdigest() != DB_SHA:
        raise ValueError("Frozen database changed")
    complete = json.loads((OUT / "acquisition-completion.json").read_text())
    assert complete["status"] == "DONE" and complete["chunks"] == 69
    manifest_path = OUT / "raw-manifest.json"
    manifest = json.loads(manifest_path.read_text())["records"]
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == complete["raw_sha256"]
    declaration = json.loads((OUT / "declaration.json").read_text())
    for path, digest in declaration["implementation_sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    groups = collections.defaultdict(dict)
    native_failures = []
    for r in manifest:
        assert hashlib.sha256(Path(r["file"]).read_bytes()).hexdigest() == r["sha256"]
        assert r["timeframe"] not in groups[r["month"]]
        groups[r["month"]][r["timeframe"]] = r
        if not r["native_call_success"] or not r["count"]:
            native_failures.append(r)
    assert len(groups) == 23 and all(set(v) == {"M1", "M5", "H1"} for v in groups.values())
    totals = collections.Counter()
    monthly = []
    final_end = datetime.fromisoformat(declaration["end"]).timestamp()
    db = sqlite3.connect(DATABASE.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        with (
            gzip.open(OUT / "all-bar-reconciliation.jsonl.gz", "wt", encoding="utf-8") as evidence,
            gzip.open(OUT / "native-clock-issues.jsonl.gz", "wt", encoding="utf-8") as issues,
        ):
            for month, records in sorted(groups.items()):
                streams = {}
                counts = collections.Counter()
                for label, r in records.items():
                    with gzip.open(r["file"], "rt", encoding="utf-8") as f:
                        raw = json.load(f)
                    rows = raw["rows"]
                    assert len(rows) == r["count"]
                    clocks = [v["time"] for v in rows]
                    assert len(set(clocks)) == len(clocks) and clocks == sorted(clocks)
                    start = datetime.fromisoformat(r["start"]).timestamp()
                    end = datetime.fromisoformat(r["end"]).timestamp()
                    duration = {"M1": 60, "M5": 300, "H1": 3600}[label]
                    invalid = []
                    for v in rows:
                        assert start <= v["time"] < end
                        try:
                            assert isinstance(v["time"], int) and v["time"] % duration == 0
                            prices(v)
                        except (AssertionError, ValueError):
                            invalid.append(v["time"])
                    for a, b in zip(clocks, clocks[1:], strict=False):
                        if b - a != duration:
                            counts[f"{label}_observed_gaps"] += 1
                            issues.write(
                                json.dumps(
                                    dict(
                                        month=month,
                                        timeframe=label,
                                        previous=a,
                                        next=b,
                                        delta_seconds=b - a,
                                        classification="observed_gap_unverified_calendar",
                                    )
                                )
                                + "\n"
                            )
                    for t in invalid:
                        issues.write(
                            json.dumps(
                                dict(
                                    month=month,
                                    timeframe=label,
                                    time=t,
                                    classification="invalid_native_bar",
                                )
                            )
                            + "\n"
                        )
                    counts[f"{label}_invalid"] = len(invalid)
                    counts[f"{label}_rows"] = len(rows)
                    streams[label] = {v["time"]: v for v in rows}
                minutes = streams["M1"]
                for label, duration in [("M5", 5), ("H1", 60)]:
                    cache = {
                        int(datetime.fromisoformat(t).timestamp()): json.loads(p)
                        for t, p in db.execute(
                            "SELECT open_time,payload FROM candles "
                            "WHERE symbol=? AND timeframe=? AND open_time>=? AND open_time<?",
                            ("NAS100", label, records[label]["start"], records[label]["end"]),
                        )
                    }
                    counts[f"{label}_cached_rows"] = len(cache)
                    for t, b in streams[label].items():
                        selected = [
                            minutes[t + 60 * i] for i in range(duration) if t + 60 * i in minutes
                        ]
                        result = compare_minutes(selected, b, duration)
                        if t + duration * 60 > final_end:
                            result = dict(
                                status="outside_completed_observation_window",
                                native_reconciliation=result,
                            )
                        counts[f"{label}_{result['status']}"] += 1
                        old = cache.get(t)
                        differences = (
                            []
                            if old is None
                            else [
                                k
                                for k in ("open", "high", "low", "close")
                                if prices(old)[k] != prices(b)[k]
                            ]
                        )
                        counts[f"{label}_cache_absent"] += old is None
                        counts[f"{label}_cache_revised"] += bool(differences)
                        evidence.write(
                            json.dumps(
                                dict(
                                    month=month,
                                    timeframe=label,
                                    time=t,
                                    native_bar=b,
                                    cache_present=old is not None,
                                    cached_ohlc=None
                                    if old is None
                                    else {k: old[k] for k in ("open", "high", "low", "close")},
                                    revised_fields=differences,
                                    reconciliation=result,
                                ),
                                separators=(",", ":"),
                            )
                            + "\n"
                        )
                    for t in cache:
                        if t not in streams[label]:
                            counts[f"{label}_cache_missing_from_native"] += 1
                            issues.write(
                                json.dumps(
                                    dict(
                                        month=month,
                                        timeframe=label,
                                        time=t,
                                        classification="cached_bar_missing_from_native",
                                    )
                                )
                                + "\n"
                            )
                counts["M1_without_M5"] = sum(t - t % 300 not in streams["M5"] for t in minutes)
                totals.update(counts)
                monthly.append(dict(month=month, **dict(counts)))
                write(
                    OUT / "validation-progress.json",
                    dict(completed_months=len(monthly), latest=monthly[-1]),
                )
                print(
                    f"{month}: M5 matched{counts['M5_matched']}, "
                    f"missing{counts['M5_missing_minutes']}, mismatch{counts['M5_ohlc_mismatch']}; "
                    f"H1 matched{counts['H1_matched']}, missing{counts['H1_missing_minutes']}",
                    flush=True,
                )
    finally:
        db.close()
    fields = ["month"] + sorted({k for r in monthly for k in r if k != "month"})
    with (OUT / "monthly-validation.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, restval=0)
        writer.writeheader()
        writer.writerows(monthly)
    mismatches = sum(
        totals[f"{tf}_ohlc_mismatch"]
        + totals[f"{tf}_invalid"]
        + totals[f"{tf}_invalid_minute_data"]
        + totals[f"{tf}_invalid_bar_data"]
        for tf in ("M5", "H1")
    )
    mismatches += totals["M1_invalid"]
    revisions = sum(
        totals[f"{tf}_cache_revised"]
        + totals[f"{tf}_cache_absent"]
        + totals[f"{tf}_cache_missing_from_native"]
        for tf in ("M5", "H1")
    )
    status = (
        "RECONCILED_WITH_VISIBLE_GAPS"
        if not mismatches and not revisions and not native_failures
        else "REQUIRES_REVIEW"
    )
    write(
        OUT / "validation-summary.json",
        dict(
            status=status,
            counts=dict(totals),
            months=23,
            native_failures=native_failures,
            mismatches=mismatches,
            cache_differences=revisions,
            start=declaration["start"],
            end=declaration["end"],
            database_sha256=DB_SHA,
            raw_manifest_sha256=complete["raw_sha256"],
            validation_implementation_sha256={
                p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [Path(__file__), Path("src/indicators/minute_history_validation.py")]
            },
            evidence_sha256={
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [
                    OUT / "all-bar-reconciliation.jsonl.gz",
                    OUT / "native-clock-issues.jsonl.gz",
                    OUT / "monthly-validation.csv",
                ]
            },
            limitations=[
                "Same provider across resolutions; not independent market truth",
                "Missing minute intervals kept visible; cannot certify intrabar paths",
                "No interpolation, bar mutation or claimed reconstruction of old2022 data",
                "Recent exploratory history is reused, not an untouched holdout",
            ],
        ),
    )
    assert hashlib.sha256(DATABASE.read_bytes()).hexdigest() == DB_SHA
    print("DONE recent-minute reconciliation " + status, flush=True)


if __name__ == "__main__":
    main()
