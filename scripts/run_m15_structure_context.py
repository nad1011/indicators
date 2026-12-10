"""Predeclared completed M15 structure contexts; fixed 2.25R/base costs."""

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
from indicators.m15_fvg_context import aggregate
from indicators.m15_structure_context import StructureRule, scan, timeline
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/m15-structure-context-20261012")
RULES = dict(
    AF01=StructureRule(),
    AF02=StructureRule(sequence=True),
    AF03=StructureRule(sequence=True, h1_slope=True),
    AF04=StructureRule(sequence=True, cash_only=True),
)
LABELS = dict(
    S04="S04 original",
    AF01="Completed M15 BOS / mandatory swing protection",
    AF02="AF01 / observed higher-low lower-high sequence",
    AF03="AF02 / completed H1 EMA20 slope",
    AF04="AF02 / cash source and actual entry",
)


def freeze(name, value):
    with gzip.open(OUT / (name + ".json.gz"), "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(value))


def verify_prefix(prefix, full, cutoff):
    for key in ("setups", "parents"):
        assert canonical_json(prefix[key]) == canonical_json(
            [s for s in full[key] if s.inversion_time <= cutoff]
        )
    for key in (
        "decisions",
        "parent_decisions",
        "protection_decisions",
        "ifvg_decisions",
        "block_decisions",
    ):
        clock_key = "decision_time" if key in ("ifvg_decisions", "block_decisions") else "known_at"
        assert canonical_json(prefix[key]) == canonical_json(
            [d for d in full[key] if d[clock_key] <= cutoff]
        )
    for key in ("context_events", "decisions"):
        clock_key = "observed_at" if key == "context_events" else "known_at"
        assert canonical_json(prefix["m15_context"][key]) == canonical_json(
            [d for d in full["m15_context"][key] if d[clock_key] <= cutoff]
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
            Path("src/indicators/fixed_structure_account.py"),
            Path("src/indicators/fixed_liquidity_management.py"),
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
            spec_hash=digest(
                Path("docs/superpowers/specs/2026-10-12-m15-structure-context-design.md")
            ),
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
            stop_policy="full observed M5 sweep leg / mandatory intact M15 center-to-source leg "
            "+ max(tick, .25 original M5 ATR); full union regional lock",
        ),
    )
    print("Regenerate S04 / exact M15 quarters / completed pivot BOS", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    contexts = trend_timeline(h1, spec)
    quarters = aggregate(bars, spec)
    freeze("h1-trend-context", contexts)
    freeze("M15-quarters", quarters)
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        m15 = timeline(quarters, spec, rule)
        result = scan(bars, contexts, spec, rule, m15=m15)
        for key, value in result.items():
            if key != "decisions":
                freeze(name + "-" + key, value)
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
            verify_prefix(prefix, result, cutoff)
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True))
        profiles[name] = [s for s in result["setups"] if START <= s.inversion_time < END]
    dump(OUT / "source-checks.json", checks)
    freeze("sources", profiles)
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
