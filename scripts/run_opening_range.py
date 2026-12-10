"""Predeclared fixed session opening range study, base costs only."""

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
from indicators.opening_range import RangeRule, scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/opening-range-20261009")
RULES = dict(
    O01=RangeRule("break"),
    O02=RangeRule("break", True),
    O03=RangeRule("retest"),
    O04=RangeRule("fade"),
)
LABELS = dict(
    S04="S04 gốc",
    O01="Phá vùng đầu phiên",
    O02="Phá vùng + H1 EMA20 dốc",
    O03="Phá vùng rồi retest",
    O04="False breakout đầu phiên",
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
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-09-opening-range-design.md")),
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
    print("Regenerate fixed session range sources and S04 control", flush=True)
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
        "Một lệnh mỗi vùng: vùng đầu phiên cố định",
    )
    report = report.replace(
        "<title>Cấu trúc mới và retest</title>", "<title>Vùng đầu phiên cố định</title>"
    )
    report = report.replace(
        "</h1>",
        "</h1><p>Ba cửa sổ giờ New York: 03:00, 09:30, 14:00; "
        "vùng đầu 15 phút, một cơ hội mỗi cửa sổ trong 90 phút. "
        "03:00 và 14:00 là proxy nghiên cứu. Cực trị vùng có giờ hình thành thực.</p>",
        1,
    )
    report = report.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có vùng mới hoàn tất\n"
        "và hai cực trị vùng mới hình thành sau entry trước.",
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
                    Path("src/indicators/opening_range.py"),
                    Path("src/indicators/trend_structure.py"),
                    Path("src/indicators/structure_campaign.py"),
                    Path("src/indicators/structure_campaign_account.py"),
                )
            },
        ),
    )


if __name__ == "__main__":
    main()
