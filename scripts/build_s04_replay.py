"""Rebuild only frozen S04, compare every account field, then export offline data."""

import argparse
import gzip
import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path

from run_h1_continuity_stop_region_monthly import END, START, monthly_account

from indicators.domain import canonical_json, json_safe
from indicators.monthly_reset import month_windows
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, load_recent
from indicators.research import Costs
from indicators.research_search import CandleSeries
from indicators.s04 import configuration, sources

ORIGINAL = Path("reports/nas100/h1-continuity-stop-region-monthly")
ACCOUNT = ORIGINAL / "c7d7630ed44c574493e48e3d.json"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    Path(path).write_text(canonical_json(value), encoding="utf-8")


def verify_account(output_root):
    output_root = Path(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    if (output_root / "manifest.json").exists():
        raise ValueError("verified replay cannot be overwritten; use a new output")
    before = {str(p): digest(p) for p in ORIGINAL.iterdir() if p.is_file()}
    account = json.loads(ACCOUNT.read_text(encoding="utf-8"))
    assert configuration() == account["config"]
    bars, h1, spec, _, quality = load_recent()
    source = sources(bars, h1, spec)
    selected = [s for s in source["setups"] if START <= s.inversion_time < END]
    # Exact original physical geometry, not just matching headline profit.
    geometry_root = Path("reports/nas100/h1-continuity-stop-region-source")
    geometry_manifest = json.loads((geometry_root / "geometry-manifest.json").read_text())
    record = geometry_manifest["union_0.25"]
    assert digest(geometry_root / record["file"]) == record["sha256"]
    with gzip.open(geometry_root / record["file"], "rt", encoding="utf-8") as stream:
        assert canonical_json(dict(setups=selected)) == canonical_json(json.load(stream))
    series = CandleSeries(bars)
    series.bars = [replace(b, spread=max(b.spread, math.ceil(1.52 / spec.point))) for b in bars]
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    with gzip.open(account["source"], "rt", encoding="utf-8") as stream:
        archived = [json.loads(line) for line in stream]
    months = []
    for window, old in zip(month_windows(START, END), archived, strict=True):
        result = monthly_account(selected, series, spec, costs, window, configuration())
        for trade in result["trades"]:
            end = trade["exit_time"] or (
                result["equity_book"][-1]["time"] if result["equity_book"] else window["end"]
            )
            trade["minute_quality"] = quality.exposure(trade["setup"], trade["entry_time"], end)
        assert canonical_json(dict(window=window, result=result)) == canonical_json(old), window
        # Include all known chart inputs for view construction; snapshots cut by clock.
        view_start = window["start"] - __import__("datetime").timedelta(days=7)
        month = dict(
            window=window,
            result=result,
            bars={
                tf: [b for b in data if view_start <= b.open_time < window["end"]]
                for tf, data in (("M5", bars), ("H1", h1))
            },
            contexts=[
                c for c in source["contexts"] if view_start <= c["observed_at"] < window["end"]
            ],
            setups=[s for s in selected if window["start"] <= s.inversion_time < window["end"]],
            review=[t for t in account["trades"] if t["cycle_month"] == window["month"]],
        )
        dump(output_root / f"{window['month']}.json", month)
        months.append(
            dict(
                month=window["month"],
                partial_month=window["partial_month"],
                start=window["start"],
                end=window["end"],
                entries=len(result["trades"]),
                raw_account_exact=True,
            )
        )
        print(f"{window['month']}: exact account, {len(result['trades'])} entries", flush=True)
    dump(
        output_root / "index.json",
        dict(
            version="s04-v1",
            months=months,
            symbol_spec=spec,
            configuration=configuration(),
            summary=account["summary"],
            quality_flags=dict(M5=40, H1=958),
            mode="offline_replay",
            limitations=[
                "same-provider M1 consistency, not independent market truth",
                "reused history; no untouched holdout",
                "OHLC event sequence unverified",
            ],
        ),
    )
    for path, value in before.items():
        assert digest(path) == value, path
    assert digest(DATABASE) == DATABASE_HASH
    dump(
        output_root / "manifest.json",
        dict(
            status="EXACT_S04_REPLAY_VERIFIED",
            source_count=len(selected),
            cycles=len(months),
            trade_records=sum(m["entries"] for m in months),
            database_sha256=DATABASE_HASH,
            original_account_sha256=digest(ACCOUNT),
            preserved_original_files=before,
            files={p.name: digest(p) for p in output_root.glob("*.json")},
            source_code_sha256=digest("src/indicators/s04.py"),
            stress_run=False,
            terminal_connected=False,
        ),
    )
    return json_safe(months)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/nas100/s04-replay"))
    verify_account(parser.parse_args().output)
