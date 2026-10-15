"""Four declared new source-formation region studies; base costs only."""

import gzip
import json
from dataclasses import replace
from pathlib import Path

from run_structure_campaign import (
    END,
    ORIGINAL,
    START,
    digest,
    dump,
    evaluate_profiles,
    save_source_evidence,
)

from indicators.domain import canonical_json
from indicators.early_sweep_account import simulate
from indicators.h1_m5_management import rounded
from indicators.new_zone_structure import annotate
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.s04_refinement import protect_setup

OUT = Path("reports/nas100/new-zone-structure-20261009")
RULES = dict(B01="original_union", B02="sweep_leg", B03="sweep_leg_pivot", B04="sweep_leg_1.5R")
TARGETS = dict(B01=2.25, B02=2.25, B03=2.25, B04=1.5)
LABELS = dict(
    S04="S04 gốc",
    B01="IFVG/OB mới mở lại vùng · SL gốc",
    B02="B01 + SL toàn đoạn sweep",
    B03="B02 + swing M5 đã xác nhận",
    B04="B02 · TP 1,5R",
)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "summary.json").exists():
        raise ValueError("completed study cannot be overwritten")
    assert (
        json.loads((OUT / "input-integrity.json").read_text())["database_sha256"] == DATABASE_HASH
    )
    native = Path("reports/nas100/s04-refinement-20261009/native-resolution-recheck.json")
    assert not json.loads(native.read_text())["mismatches"]
    raw = json.loads(Path("reports/nas100/recent-minute-validation/raw-manifest.json").read_text())
    assert all(digest(Path(r["file"])) == r["sha256"] for r in raw["records"])
    preserved = {
        str(p): digest(p)
        for p in (
            DATABASE,
            ORIGINAL,
            Path("src/indicators/s04.py"),
            Path("tradingview/s04_entry_planner.pine"),
            Path("src/indicators/s04_refinement_account.py"),
        )
    }
    implementation = {}
    for source in (
        Path(__file__),
        Path("scripts/run_structure_campaign.py"),
        Path("src/indicators/new_zone_structure.py"),
        Path("src/indicators/s04_refinement.py"),
        Path("src/indicators/early_sweep_account.py"),
        Path("src/indicators/structure_campaign.py"),
    ):
        relative = source.resolve().relative_to(Path.cwd().resolve())
        frozen = OUT / "implementation" / relative
        frozen.parent.mkdir(parents=True, exist_ok=True)
        frozen.write_bytes(source.read_bytes())
        implementation[str(relative)] = dict(snapshot=str(frozen), sha256=digest(frozen))
    dump(OUT / "implementation-snapshots.json", implementation)
    dump(
        OUT / "declaration.json",
        dict(
            profiles=RULES,
            labels=LABELS,
            targets=TARGETS,
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            original_files=preserved,
            spec_hash=digest(
                Path("docs/superpowers/specs/2026-10-09-new-zone-structure-design.md")
            ),
            native_evidence=dict(
                path=str(native),
                sha256=digest(native),
                raw_files_hash_checked=len(raw["records"]),
                independent_venue=False,
            ),
            stress_run=False,
            no_untouched_holdout=True,
        ),
    )
    print("Regenerate S04 and actual IFVG/OB formation clocks", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name in RULES:
        selected = []
        for s in profiles["S04"]:
            protected = (
                s if name == "B01" else protect_setup(s, bars, spec, include_pivot=name == "B03")
            )
            child = annotate(protected, bars, spec)
            sign = 1 if child.direction == "long" else -1
            region = child.details["stop_regions"]["regional"]
            sl = rounded(
                (region["low"] if sign == 1 else region["high"])
                - sign * max(spec.tick_size, 0.25 * child.details["atr_inversion"]),
                spec.tick_size,
                sign == -1,
            )
            child = replace(
                child,
                stop_loss=sl,
                take_profit=child.entry + TARGETS[name] * (child.entry - sl),
                actual_rr=TARGETS[name],
                details=child.details | dict(target_r=TARGETS[name]),
            )
            selected.append(child)
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            for child in selected:
                if child.inversion_time <= cutoff:
                    assert annotate(child, bars[: index + 1], spec) == child
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True))
        profiles[name] = selected
    dump(OUT / "source-checks.json", checks)
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(profiles))
    evaluate_profiles(
        profiles,
        bars,
        spec,
        quality,
        out=OUT,
        labels=LABELS,
        preserved=preserved,
        account_function=simulate,
        targets=TARGETS,
    )
    page = (OUT / "report.html").read_text(encoding="utf-8")
    page = page.replace(
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest", "Một lệnh mỗi vùng: IFVG/OB hình thành mới"
    )
    page = page.replace(
        "<title>Cấu trúc mới và retest</title>", "<title>IFVG/OB hình thành mới</title>"
    )
    page = page.replace("TP 2,25R.", "TP 2,25R; riêng B04 dùng 1,5R.")
    page = page.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có IFVG hoặc OB mới\n"
        "với cả hai cực trị vùng hình thành sau entry trước.",
    )
    page = page.replace(
        "SL bao toàn nhịp đã biết, buffer 0,25 ATR gốc.",
        "B01 dùng SL gốc làm đối chứng; B02/B04 bao toàn đoạn sweep, "
        "B03 thêm swing đã xác nhận. Buffer 0,25 ATR gốc.",
    )
    (OUT / "report.html").write_text(page, encoding="utf-8")
    dump(
        OUT / "manifest.json",
        dict(
            files={
                str(p.relative_to(OUT)): digest(p)
                for p in OUT.rglob("*")
                if p.is_file() and p.name != "manifest.json"
            },
            implementation_snapshots=implementation,
            account_results_changed=False,
        ),
    )


if __name__ == "__main__":
    main()
