"""Predeclared trend context study; reused accounting, new causal source."""

import gzip
import json
from collections import Counter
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
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.structure_campaign import structure_events
from indicators.trend_structure import TrendRule, scan, trend_timeline

OUT = Path("reports/nas100/trend-structure-20261009")
RULES = dict(
    T01=TrendRule("dual", "break"),
    T02=TrendRule("dual", "pullback"),
    T03=TrendRule("slope", "pullback"),
    T04=TrendRule("dual", "pullback", True),
)
LABELS = dict(
    S04="S04 gốc",
    T01="Xu hướng H1 kép + phá cấu trúc M5",
    T02="Xu hướng H1 kép + pullback xác nhận",
    T03="H1 EMA20 dốc + pullback",
    T04="T02 chỉ long",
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
    dump(
        OUT / "declaration.json",
        dict(
            profiles=RULES,
            labels=LABELS,
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            original_files=preserved,
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-09-trend-structure-design.md")),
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
    print("Regenerate trend context, structural events and S04 control", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    contexts = trend_timeline(h1, spec)
    events = structure_events(bars, spec)
    with gzip.open(OUT / "h1-contexts.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(contexts))
    checks = []
    for name, rule in RULES.items():
        result = scan(bars, contexts, spec, rule, events=events)
        candidates = result["setups"]
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["decisions"]:
                stream.write(canonical_json(d) + "\n")
        checks.append(
            dict(
                profile=name,
                total_setups=len(candidates),
                reasons=dict(Counter(d["reason"] for d in result["decisions"])),
            )
        )
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            prefix = scan(bars[: index + 1], contexts, spec, rule)
            assert canonical_json(prefix["setups"]) == canonical_json(
                [s for s in candidates if s.inversion_time <= cutoff]
            )
            assert canonical_json(prefix["decisions"]) == canonical_json(
                [d for d in result["decisions"] if d["known_at"] <= cutoff]
            )
            checks.append(
                dict(profile=name, cutoff=cutoff, prefix_exact=True, setups=len(prefix["setups"]))
            )
        profiles[name] = [s for s in candidates if START <= s.inversion_time < END]
    dump(OUT / "source-checks.json", checks)
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(profiles))
    print("Sources " + str({k: len(v) for k, v in profiles.items()}), flush=True)
    evaluate_profiles(profiles, bars, spec, quality, out=OUT, labels=LABELS, preserved=preserved)
    report = (OUT / "report.html").read_text(encoding="utf-8")
    report = report.replace(
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest",
        "Một lệnh mỗi vùng: xu hướng H1 và cấu trúc M5",
    )
    report = report.replace(
        "<title>Cấu trúc mới và retest</title>", "<title>Xu hướng H1 và cấu trúc M5</title>"
    )
    report = report.replace(
        "</h1>",
        "</h1><p>H1 dùng EMA20/50 từ 100 giờ đã quan sát. T01 vào sau phá pivot; "
        "T02/T03/T04 chờ pullback và đóng lấy lại cực trị nến trước. T04 chỉ long.</p>",
        1,
    )
    (OUT / "report.html").write_text(report, encoding="utf-8")
    dump(
        OUT / "manifest.json",
        dict(
            files={
                p.name: digest(p)
                for p in OUT.iterdir()
                if p.is_file() and p.name != "manifest.json"
            },
            implementation={
                str(p): digest(p)
                for p in (
                    Path(__file__),
                    Path("scripts/run_structure_campaign.py"),
                    Path("src/indicators/trend_structure.py"),
                    Path("src/indicators/structure_campaign.py"),
                    Path("src/indicators/structure_campaign_account.py"),
                )
            },
        ),
    )


if __name__ == "__main__":
    main()
