"""Freeze widened structural regions on original signals; no account simulation."""

import hashlib
import json
import shutil
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from run_h1_continuity_execution_monthly import OUT as PRIOR
from run_h1_continuity_execution_monthly import prepare_sources as load_sources
from run_h1_continuity_stop_region_monthly import configurations, freeze, region_child
from run_h1_m5_capacity import write

from indicators.domain import canonical_json
from indicators.recent_input_quality import load_recent

OUT = Path("reports/nas100/h1-continuity-stop-region-source")
ORIGINAL = Path("reports/nas100/h1-fvg-continuity-source")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / "declaration.json").exists(), "preserve declared source run"
    paths = [
        Path(__file__),
        Path("scripts/run_h1_continuity_stop_region_monthly.py"),
        Path("docs/superpowers/2026-10-08-h1-continuity-stop-region-research.md"),
        Path("reports/nas100/h1-continuity-stop-region-research/input-integrity.json"),
        PRIOR / "verification.json",
        *ORIGINAL.iterdir(),
    ]
    write(
        OUT / "declaration.json",
        dict(
            declared_at=datetime.now(UTC),
            source_only=True,
            monetary_run=False,
            configurations=configurations(),
            files={p.as_posix(): sha(p) for p in paths if p.is_file()},
        ),
    )
    verified = json.loads((PRIOR / "verification.json").read_text())
    for name, digest in verified["artifact_sha256"].items():
        assert sha(PRIOR / name) == digest, name
    bars, h1, spec, base, quality = load_recent()
    # The existing loader is byte-identical. Its publication copies go to a
    # separate subdirectory, preserving source-stage names for this study.
    import run_h1_continuity_execution_monthly as loader

    loader.OUT = OUT / "prior-source-copies"
    loader.OUT.mkdir()
    cache, original_manifest, _ = load_sources(bars, h1, spec, base)
    parents = cache["continuity_combined"]
    signal_record = original_manifest["continuity_combined"]
    shutil.copyfile(ORIGINAL / signal_record["file"], OUT / signal_record["file"])
    write(OUT / "source-manifest.json", dict(continuity_combined=signal_record))
    geometry, rows, skips = {}, [], []
    shapes = {c["geometry_key"]: c for c in configurations()}
    cutoff = datetime(2026, 1, 1, tzinfo=UTC)
    prefix = [b for b in bars if b.close_time <= cutoff]
    for key, config in shapes.items():
        selected, checks = [], 0
        for parent in parents:
            try:
                child = region_child(
                    parent, bars, spec, config["regional_mode"], config["buffer_atr"]
                )
            except ValueError as exc:
                skips.append(
                    dict(
                        geometry=key,
                        setup_id=parent.setup_id,
                        decision_time=parent.inversion_time,
                        reason=str(exc),
                    )
                )
                continue
            selected.append(child)
            if child.inversion_time <= cutoff:
                truncated = region_child(
                    parent, prefix, spec, config["regional_mode"], config["buffer_atr"]
                )
                assert canonical_json(child) == canonical_json(truncated)
                checks += 1
        geometry[key] = freeze(OUT / f"{key}-geometry.json.gz", dict(setups=selected)) | dict(
            selected=len(selected)
        )
        rows.append(
            dict(
                geometry=key,
                selected=len(selected),
                parents=len(parents),
                prefix_checks=checks,
                skips=len(parents) - len(selected),
            )
        )
    write(OUT / "geometry-manifest.json", geometry)
    write(
        OUT / "geometry-decisions.json",
        dict(rows=rows, skips=skips, skip_reasons=dict(Counter(s["reason"] for s in skips))),
    )
    write(
        OUT / "source-preparation.json",
        dict(
            status="COMPLETE_SOURCE_ONLY",
            monetary_run=False,
            parent_children=len(parents),
            geometry_count=len(geometry),
            region_children=sum(r["selected"] for r in rows),
            rows=rows,
            quality_flags=dict(M5=40, H1=958),
            original_source_sha256=sha(ORIGINAL / "geometry-manifest.json"),
        ),
    )
    print(
        json.dumps(dict(status="COMPLETE_SOURCE_ONLY", shapes=len(geometry), rows=rows)), flush=True
    )


if __name__ == "__main__":
    main()
