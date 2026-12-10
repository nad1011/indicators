"""Four predeclared sweep/hold reversal profiles; base costs only."""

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
from indicators.sweep_reversal import ReversalRule, scan
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/sweep-reversal-20261009")
RULES = dict(
    V01=ReversalRule(),
    V02=ReversalRule("dual"),
    V03=ReversalRule("slope", True),
    V04=ReversalRule("fvg"),
)
LABELS = dict(
    S04="S04 gốc",
    V01="Sweep giữ mức + H1 EMA20 dốc",
    V02="Sweep giữ mức + H1 EMA20/50",
    V03="V01 + sweep chạm EMA20 H1",
    V04="Sweep giữ mức + H1 FVG đã respect",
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
        Path("src/indicators/sweep_reversal.py"),
        Path("src/indicators/trend_structure.py"),
        Path("src/indicators/structure_campaign.py"),
        Path("src/indicators/structure_campaign_account.py"),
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
            start=START,
            end=END,
            input_hash=DATABASE_HASH,
            quality_hash=QUALITY_HASH,
            original_files=preserved,
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-09-sweep-reversal-design.md")),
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
    print("Regenerate S04 and completed sweep/hold sources", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    contexts = trend_timeline(h1, spec)
    with gzip.open(OUT / "h1-contexts.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(dict(trend=contexts, fvg=original["contexts"])))
    checks = []
    for name, rule in RULES.items():
        selected_context = original["contexts"] if rule.context == "fvg" else contexts
        result = scan(bars, selected_context, spec, rule)
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["decisions"]:
                stream.write(canonical_json(d) + "\n")
        checks.append(
            dict(
                profile=name,
                setups=len(result["setups"]),
                reasons=dict(Counter(d["reason"] for d in result["decisions"])),
            )
        )
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            prefix = scan(bars[: index + 1], selected_context, spec, rule)
            assert canonical_json(prefix["setups"]) == canonical_json(
                [s for s in result["setups"] if s.inversion_time <= cutoff]
            )
            assert canonical_json(prefix["decisions"]) == canonical_json(
                [d for d in result["decisions"] if d["known_at"] <= cutoff]
            )
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True))
        profiles[name] = [s for s in result["setups"] if START <= s.inversion_time < END]
    dump(OUT / "source-checks.json", checks)
    with gzip.open(OUT / "sources.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(profiles))
    print("Sources " + str({k: len(v) for k, v in profiles.items()}), flush=True)
    evaluate_profiles(profiles, bars, spec, quality, out=OUT, labels=LABELS, preserved=preserved)
    page = (OUT / "report.html").read_text(encoding="utf-8")
    page = page.replace(
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest", "Một lệnh mỗi vùng: sweep và giữ mức"
    )
    page = page.replace("<title>Cấu trúc mới và retest</title>", "<title>Sweep và giữ mức</title>")
    page = page.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có reversal mới hoàn tất\n"
        "và cả hai cực trị nến sweep hình thành sau entry trước.",
    )
    page = page.replace(
        "</h1>",
        "</h1><p>Quét pivot M5 đã xác nhận; chờ một đến ba nến "
        "giữ cực trị sweep và đóng vượt mép đối diện. SL bao toàn đoạn "
        "sweep tới xác nhận. Cực trị sweep là giá quan sát, không là pivot.</p>",
        1,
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
