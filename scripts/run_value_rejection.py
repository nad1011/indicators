"""Four predeclared value-boundary wick rejection studies; base costs only."""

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
from indicators.value_rejection import RejectionRule, scan
from indicators.value_reversion_account import simulate

OUT = Path("reports/nas100/value-rejection-20261009")
RULES = dict(
    W01=RejectionRule(),
    W02=RejectionRule(target_r=2.25),
    W03=RejectionRule(cash_only=True),
    W04=RejectionRule(long_only=True),
)
LABELS = dict(
    S04="S04 gốc",
    W01="Quét biên và rút chân sớm · hai hướng · TP 1,5R",
    W02="Quét biên và rút chân sớm · hai hướng · TP 2,25R",
    W03="W01 · giờ cash New York",
    W04="W01 · chỉ BUY",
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
    paths = {
        Path(__file__),
        Path("scripts/run_structure_campaign.py"),
        Path("scripts/run_s04_refinement.py"),
    }
    paths.update(Path("src/indicators").glob("*.py"))
    for source in paths:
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
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-09-value-rejection-design.md")),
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
    print("Regenerate S04 and early value-boundary rejection sources", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        result = scan(bars, spec, rule)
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
            prefix = scan(bars[: index + 1], spec, rule)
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
    evaluate_profiles(
        profiles,
        bars,
        spec,
        quality,
        out=OUT,
        labels=LABELS,
        preserved=preserved,
        account_function=simulate,
        targets={p: r.target_r for p, r in RULES.items()},
    )
    page = (OUT / "report.html").read_text(encoding="utf-8")
    page = page.replace(
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest",
        "Một lệnh mỗi vùng: quét biên và rút chân sớm",
    ).replace("<title>Cấu trúc mới và retest</title>", "<title>Quét biên và rút chân sớm</title>")
    page = page.replace("TP 2,25R.", "TP 1,5R cho W01/W03/W04; 2,25R cho S04/W02.")
    page = page.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Vùng trùng bị khóa sau thoát; cần một đợt quét biên và rút chân mới hoàn tất\n"
        "với cả hai cực trị cấu trúc hình thành sau entry trước.",
    )
    page = page.replace(
        "</h1>",
        "</h1><p>Biên cố định từ trung bình 20 close và hai ATR của nến trước. "
        "Quét biên ít nhất một tick, nến rút chân xác nhận ngay hoặc trong hai nến sau; "
        "SL bao toàn đoạn quét đến xác nhận. Một cơ hội mỗi đợt; "
        "giá open thực thi phải đủ khoảng cho toàn TP trước giá trung bình. "
        "Đợt cũ chỉ mở lại sau close về mean đã khóa hoặc một cửa sổ 20 nến hoàn toàn mới "
        "và close vượt mean mới. Vùng đã có entry vẫn cần cực trị cấu trúc mới. "
        "W03 dùng giờ cash 09:30–16:00 New York, không tạo fill thoát giả lúc đóng cửa. "
        "Cực trị cấu trúc là giá quan sát, không là pivot đã xác nhận.</p>",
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
