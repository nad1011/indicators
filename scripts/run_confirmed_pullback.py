"""Predeclared confirmed swing pullback study, base costs only."""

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

from indicators.confirmed_pullback import PullbackRule, scan
from indicators.domain import canonical_json
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/confirmed-pullback-20261009")
RULES = dict(
    P01=PullbackRule("dual", True),
    P02=PullbackRule("dual", False),
    P03=PullbackRule("slope", True),
    P04=PullbackRule("dual", False, True),
)
LABELS = dict(
    S04="S04 gốc",
    P01="Swing pullback + H1 kép + chạm EMA20 M5",
    P02="Swing pullback + H1 kép",
    P03="Swing pullback + H1 EMA20 dốc + chạm EMA20 M5",
    P04="P02 + giữ thêm đúng một nến",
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
            spec_hash=digest(
                Path("docs/superpowers/specs/2026-10-09-confirmed-pullback-design.md")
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
    print("Regenerate confirmed trend swing pullbacks and S04 control", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    contexts = trend_timeline(h1, spec)
    with gzip.open(OUT / "h1-contexts.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(contexts))
    checks = []
    for name, rule in RULES.items():
        result = scan(bars, contexts, spec, rule)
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
        "Một lệnh mỗi vùng: swing pullback đã xác nhận",
    )
    report = report.replace(
        "<title>Cấu trúc mới và retest</title>", "<title>Swing pullback đã xác nhận</title>"
    )
    report = report.replace(
        "</h1>",
        "</h1><p>H1 EMA20/50 thuận hướng; M5 đóng phá swing cũ rồi hình thành "
        "swing pullback thuận hướng đã xác nhận. Entry sau nến phục hồi; "
        "P04 yêu cầu thêm đúng một nến giữ mức bằng giá đóng, cho phép wick xuyên mức.</p>",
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
                    Path("src/indicators/confirmed_pullback.py"),
                    Path("src/indicators/trend_structure.py"),
                    Path("src/indicators/structure_campaign.py"),
                    Path("src/indicators/structure_campaign_account.py"),
                )
            },
        ),
    )


if __name__ == "__main__":
    main()
