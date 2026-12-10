"""Freeze causal ordinary continuation sources; no monetary simulation."""

import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from run_h1_continuity_execution_monthly import freeze
from run_h1_continuity_execution_monthly import prepare_sources as load_prior
from run_h1_continuity_stop_region_monthly import region_child
from run_h1_m5_capacity import write
from run_h1_m5_daily_three_search import restore

from indicators.domain import canonical_json
from indicators.h1_continuation_fvg import FvgRule, merge, regionalize, scan
from indicators.recent_input_quality import DATABASE, QUALITY, load_recent

OUT = Path("reports/nas100/h1-continuation-fvg-source")
PRIOR = Path("reports/nas100/h1-fvg-continuity-source")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / "declaration.json").exists(), "preserve declared source"
    paths = [
        DATABASE,
        QUALITY,
        Path(__file__),
        Path("src/indicators/h1_continuation_fvg.py"),
        Path("scripts/run_h1_continuation_fvg_monthly.py"),
        Path("docs/superpowers/2026-10-08-h1-continuation-fvg-research.md"),
        Path("reports/nas100/h1-continuation-fvg-research/input-integrity.json"),
        *PRIOR.iterdir(),
    ]
    write(
        OUT / "declaration.json",
        dict(
            created_at=datetime.now(UTC),
            monetary_run=False,
            files={p.as_posix(): sha(p) for p in paths if p.is_file()},
            streams=6,
            account_paths=12,
        ),
    )
    bars, h1, spec, base, quality = load_recent()
    import run_h1_continuity_execution_monthly as loader

    loader.OUT = OUT / "prior-source-copies"
    loader.OUT.mkdir()
    previous, _, _ = load_prior(bars, h1, spec, base)
    with gzip.open(PRIOR / "h1-continuity-context.json.gz", "rt", encoding="utf-8") as f:
        contexts = restore(json.load(f))["continuity"]["context_events"]
    with gzip.open(PRIOR / "previous-day-levels.json.gz", "rt", encoding="utf-8") as f:
        levels = restore(json.load(f))["levels"]
    streams = {"control": dict(setups=previous["continuity_combined"])}
    checks = []
    for edge in ("near", "midpoint"):
        result = scan(bars, contexts, spec, FvgRule(edge), levels)
        for cutoff in (datetime(2025, 7, 1, tzinfo=UTC), datetime(2026, 5, 1, tzinfo=UTC)):
            small = scan(
                [b for b in bars if b.close_time <= cutoff],
                [c for c in contexts if c["observed_at"] <= cutoff],
                spec,
                FvgRule(edge),
                [v for v in levels if v["known_at"] <= cutoff],
            )
            assert canonical_json(small["setups"]) == canonical_json(
                [s for s in result["setups"] if s.inversion_time <= cutoff]
            )
            assert canonical_json(small["decisions"]) == canonical_json(
                [d for d in result["decisions"] if d["known_at"] <= cutoff]
            )
            checks.append(dict(edge=edge, cutoff=cutoff, status="PASS"))
        streams[f"ordinary_{edge}"] = result
        streams[f"combined_{edge}"] = dict(
            setups=merge(streams["control"]["setups"], result["setups"])
        )
    streams["ordinary_union"] = dict(
        setups=merge(streams["ordinary_near"]["setups"], streams["ordinary_midpoint"]["setups"])
    )
    manifest, geometry = {}, {}
    for family, result in streams.items():
        selected = [
            s
            for s in result["setups"]
            if datetime(2025, 1, 1, 5, tzinfo=UTC)
            <= s.inversion_time
            < datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
        ]
        manifest[family] = freeze(OUT / f"{family}-signals.json.gz", result) | dict(
            selected=len(selected)
        )
        children = [
            s
            if family == "control" or s.details.get("source_kind") != "ordinary_fvg"
            else regionalize(s, bars, spec)
            for s in selected
        ]
        children = [region_child(s, bars, spec, "union", 0.25) for s in children]
        geometry[family] = freeze(OUT / f"{family}-geometry.json.gz", dict(setups=children)) | dict(
            selected=len(children)
        )
    write(OUT / "source-manifest.json", manifest)
    write(OUT / "geometry-manifest.json", geometry)
    write(OUT / "prefix-checks.json", dict(checks=checks))
    write(
        OUT / "source-preparation.json",
        dict(
            status="COMPLETE_SOURCE_ONLY",
            monetary_run=False,
            counts={k: v["selected"] for k, v in geometry.items()},
            quality_flags=dict(M5=40, H1=958),
        ),
    )
    print(
        json.dumps(
            dict(
                status="COMPLETE_SOURCE_ONLY",
                counts={k: v["selected"] for k, v in geometry.items()},
            )
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
