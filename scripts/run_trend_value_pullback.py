"""Four predeclared local trend-value pullback studies; base costs only."""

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
from indicators.fixed_structure_account import simulate
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline
from indicators.trend_value_pullback import ValuePullbackRule, scan

OUT = Path("reports/nas100/trend-value-pullback-20261012")
RULES = dict(
    U01=ValuePullbackRule(),
    U02=ValuePullbackRule(cash_only=True),
    U03=ValuePullbackRule(long_only=True),
    U04=ValuePullbackRule(h1_slope=True),
)
LABELS = dict(
    S04="S04 gốc",
    U01="Pullback xu hướng M5 · hai hướng · TP 2,25R",
    U02="U01 · giờ cash New York · TP 2,25R",
    U03="U01 · chỉ BUY · TP 2,25R",
    U04="U01 · H1 EMA20 thuận hướng · TP 2,25R",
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
            spec_hash=digest(Path("docs/superpowers/specs/2026-10-12-trend-value-pullback-design.md")),
            native_evidence=dict(
                path=str(native),
                sha256=digest(native),
                raw_files_hash_checked=len(raw["records"]),
                independent_venue=False,
            ),
            stress_run=False,
            no_untouched_holdout=True,
            immutable_target_r=2.25,
            be_policy="prior close >1R AND known six-bar liquidity sweep/rejection",
            stop_policy="outside full six-bar impulse/pullback/recovery leg + max(tick, .25 ATR)",
        ),
    )
    print("Regenerate S04 and local trend-value pullback sources", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    contexts = trend_timeline(h1, spec)
    save_source_evidence(OUT, original)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        result = scan(bars, contexts, spec, rule)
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
            prefix = scan(bars[: index + 1], contexts, spec, rule)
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
        "Một lệnh mỗi vùng: cấu trúc M5 mới và retest", "Một lệnh mỗi vùng: pullback xu hướng M5"
    ).replace("<title>Cấu trúc mới và retest</title>", "<title>Pullback M5 · TP 2,25R</title>")
    page = page.replace(
        "Vùng trùng bị khóa sau thoát; muốn dùng lại phải có phá pivot đã xác nhận\n"
        "và hai pivot hình thành sau entry trước.",
        "Vùng trùng cần pullback mới và cả hai cực trị cấu trúc sau entry trước. "
        "Mỗi lần chạm có một cơ hội; xác nhận đầu yếu cũng khóa cơ hội. "
        "Sáu nến tham chiếu kế tiếp phải bắt đầu hoàn toàn sau lần thử trước.",
    )
    page = page.replace(
        "</h1>",
        "</h1><p>TP cố định 2,25R, không kéo hoặc chốt từng phần. "
        "Xu hướng M5 EMA20/50 đã biết trước nến chạm, warmup 100 nến liên tục. "
        "Chạm EMA20 rồi một đến ba nến sau đóng vượt cực trị nến trước và lấy lại EMA20; "
        "thân thuận hướng ít nhất 0,5 ATR và close ở một phần tư ngoài cùng. "
        "SL ngoài toàn đoạn sáu nến trước, pullback và phục hồi, thêm 0,25 ATR gốc. "
        "Risk 1% tính lot. BE chỉ khi close trước >1R rồi quét thanh khoản sáu nến "
        "đã biết và đóng từ chối ngược hướng ít nhất 0,25 ATR. U02 giờ cash NY; "
        "U04 H1 EMA20 đã đóng thuận hướng. Token cực trị là quan sát, không là pivot.</p>",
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
