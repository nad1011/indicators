"""Freeze eight recent-only PDH/PDL + order block research streams."""

import gzip
import hashlib
import json
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from run_h1_m5_daily_three_search import restore

from indicators.domain import canonical_json
from indicators.h1_session_continuity import SignalRule
from indicators.ob_pdh_ifvg import (
    merge_sources,
    order_block_source,
    previous_day_levels,
    regionalize,
)
from indicators.ob_pdh_ifvg_scan import scan
from indicators.recent_input_quality import DATABASE, QUALITY, SOURCE, load_recent

OUT = Path("reports/nas100/ob-pdh-ifvg-source")
CONTEXT = Path("reports/nas100/h1-fvg-delivery-source")
START = datetime(2025, 1, 1, 5, tzinfo=UTC)
END = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
NY = ZoneInfo("America/New_York")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze(name, value):
    path = OUT / name
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(canonical_json(value))
    return dict(file=name, sha256=sha(path))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / "declaration.json").exists(), "preserve declared run"
    paths = [
        DATABASE,
        QUALITY,
        SOURCE,
        Path(__file__),
        Path("scripts/run_ob_pdh_ifvg_monthly.py"),
        Path("docs/superpowers/2026-10-08-ob-pdh-ifvg-research.md"),
        Path("reports/nas100/ob-pdh-ifvg-research/input-integrity.json"),
        *Path("src/indicators").glob("*.py"),
        *CONTEXT.iterdir(),
    ]
    binding = {p.as_posix(): sha(p) for p in paths if p.is_file()}
    (OUT / "declaration.json").write_text(
        json.dumps(
            dict(
                declared_at=datetime.now(UTC).isoformat(),
                files=binding,
                streams=8,
                account_paths=16,
                start=START.isoformat(),
                end=END.isoformat(),
                source_only=True,
                monetary_run=False,
                no_2022_optimization=True,
            ),
            indent=2,
        ),
        encoding="utf-8",
    )
    bars, h1, spec, base, quality = load_recent()
    with gzip.open(CONTEXT / "h1-fvg-delivery-context.json.gz", "rt", encoding="utf-8") as f:
        contexts = restore(json.load(f))
    daily = previous_day_levels(bars)
    freeze("previous-day-levels.json.gz", daily)
    observed = sorted(
        {
            b.open_time.astimezone(NY).date().isoformat()
            for b in bars
            if START <= b.open_time < END and b.open_time.astimezone(NY).weekday() < 5
        }
    )
    opens = {b.open_time for b in bars}
    manifest, geometry, capacity, prefixes = {}, {}, [], []
    rule = SignalRule(h1_hours=24, zone_bars=30, sweep_required=True, entry_mode="inversion")
    for model in ("fresh", "respected"):
        hourly = contexts[model]["context_events"]
        full = dict(
            ifvg_pivot=scan(bars, hourly, spec, rule),
            ifvg_external=scan(bars, hourly, spec, rule, daily["levels"]),
            ob_external=order_block_source(bars, hourly, spec, daily["levels"]),
        )
        full["combined"] = dict(
            setups=merge_sources(full["ifvg_external"]["setups"], full["ob_external"]["setups"])
        )
        for cutoff in (datetime(2025, 7, 1, tzinfo=UTC), datetime(2026, 5, 1, tzinfo=UTC)):
            truncated = [b for b in bars if b.close_time <= cutoff]
            local_context = [c for c in hourly if c["observed_at"] <= truncated[-1].close_time]
            partial_day = previous_day_levels(truncated)
            assert canonical_json(partial_day) == canonical_json(
                dict(
                    levels=[
                        x for x in daily["levels"] if x["known_at"] <= truncated[-1].close_time
                    ],
                    decisions=[
                        x for x in daily["decisions"] if x["known_at"] <= truncated[-1].close_time
                    ],
                )
            )
            small = dict(
                ifvg_pivot=scan(truncated, local_context, spec, rule),
                ifvg_external=scan(truncated, local_context, spec, rule, partial_day["levels"]),
                ob_external=order_block_source(
                    truncated, local_context, spec, partial_day["levels"]
                ),
            )
            small["combined"] = dict(
                setups=merge_sources(
                    small["ifvg_external"]["setups"], small["ob_external"]["setups"]
                )
            )
            for source in full:
                expected = [s for s in full[source]["setups"] if s.inversion_time <= cutoff]
                assert canonical_json(small[source]["setups"]) == canonical_json(expected), (
                    model,
                    source,
                    cutoff,
                )
                for key in ("decisions", "block_decisions", "gap_events", "context_events"):
                    if key not in full[source]:
                        continue
                    clock_key = (
                        "known_at"
                        if key == "block_decisions"
                        else "observed_at"
                        if key in ("context_events", "gap_events")
                        else "decision_time"
                    )
                    horizon = truncated[-1].close_time if key == "context_events" else cutoff
                    assert canonical_json(small[source][key]) == canonical_json(
                        [x for x in full[source][key] if x[clock_key] <= horizon]
                    ), (model, source, key)
                prefixes.append(
                    dict(family=f"{model}_{source}", cutoff=cutoff.isoformat(), status="PASS")
                )
        for source, result in full.items():
            family = f"{model}_{source}"
            manifest[family] = freeze(f"{family}-signals.json.gz", result)
            selected = []
            for parent in result["setups"]:
                if not START <= parent.inversion_time < END:
                    continue
                if parent.details.get("source_kind") != "order_block":
                    parent = replace(parent, details=parent.details | dict(ifvg_signal_rule=rule))
                selected.append(regionalize(parent, bars, spec))
            geometry[family] = freeze(f"{family}-geometry.json.gz", dict(setups=selected)) | dict(
                selected=len(selected)
            )
            freeze(
                f"{family}-source-quality.json.gz",
                [
                    dict(
                        setup_id=s.setup_id,
                        quality=quality.exposure(s, s.inversion_time, s.inversion_time),
                    )
                    for s in selected
                ],
            )
            unique = {s.inversion_time for s in selected if s.inversion_time in opens}
            counts = Counter(t.astimezone(NY).date().isoformat() for t in unique)
            row = dict(
                family=family,
                signals=len(selected),
                unique_next_open_clocks=len(unique),
                observed_weekdays=len(observed),
                mean_weekday_signals=sum(counts[d] for d in observed) / len(observed),
                fraction_weekdays_at_least_three=sum(counts[d] >= 3 for d in observed)
                / len(observed),
                zero_weekdays=sum(counts[d] == 0 for d in observed),
                daily_sweep_signals=sum(
                    "valid_until" in s.details["sweep"]["level"] for s in selected
                ),
                daily_counts={d: counts[d] for d in observed},
            )
            capacity.append(row)
            print(json.dumps({k: v for k, v in row.items() if k != "daily_counts"}), flush=True)
    for name, value in (
        ("source-manifest.json", manifest),
        ("geometry-manifest.json", geometry),
        ("source-prefix-checks.json", prefixes),
        ("source-capacity.json", dict(rows=capacity)),
    ):
        (OUT / name).write_text(json.dumps(value, indent=2), encoding="utf-8")
    assert all(sha(p) == digest for p, digest in binding.items())
    (OUT / "source-preparation.json").write_text(
        json.dumps(
            dict(
                status="SOURCE_PREPARATION_COMPLETE",
                streams=8,
                prefixes=len(prefixes),
                signals=sum(x["signals"] for x in capacity),
                source_only=True,
                requirements_met=False,
            ),
            indent=2,
        ),
        encoding="utf-8",
    )
    print("DONE OB PDH IFVG source", flush=True)


if __name__ == "__main__":
    main()
