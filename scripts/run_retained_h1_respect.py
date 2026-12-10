"""Retained respected H1 protection studies; fixed2.25R/base costs."""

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
from indicators.retained_h1_respect import ContextRule, scan, timeline
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/retained-h1-respect-20261012")
RULES = dict(
    AA01=ContextRule(),
    AA02=ContextRule(multiple_pending=True),
    AA03=ContextRule(multiple_pending=True, h1_slope=True),
    AA04=ContextRule(multiple_pending=True, cash_only=True),
)
LABELS = dict(
    S04="S04 original",
    AA01="Retained H1 respect single pending",
    AA02="Retained H1 respect multiple pending",
    AA03="AA02 completed H1EMA20 slope",
    AA04="AA02 cash New York",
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
                Path("docs/superpowers/specs/2026-10-12-retained-h1-respect-design.md")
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
            stop_policy="outside IFVG/OB/sweep/origin union and full sweep-to-confirmation leg "
            "+ max(tick, .25 priorATR)",
        ),
    )
    print("Regenerate S04 and retained H1 respect contexts/sources", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    trend = trend_timeline(h1, spec)
    save_source_evidence(OUT, original)
    with gzip.open(OUT / "h1-trend-context.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(trend))
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        higher = timeline(h1, spec, rule)
        contexts = higher["context_events"]
        for key in ("decisions", "formation_decisions"):
            with gzip.open(OUT / f"{name}-h1-{key}.json.gz", "wt", encoding="utf-8") as stream:
                stream.write(canonical_json(higher[key]))
        for cut in (len(h1) // 3, len(h1) * 2 // 3):
            clock = h1[cut].close_time
            prefix_higher = timeline(h1[: cut + 1], spec, rule)
            assert canonical_json(prefix_higher["context_events"]) == canonical_json(
                contexts[: cut + 1]
            )
            assert canonical_json(prefix_higher["decisions"]) == canonical_json(
                [d for d in higher["decisions"] if d["known_at"] <= clock]
            )
        result = scan(bars, contexts, spec, rule)
        with gzip.open(OUT / f"{name}-contexts.json.gz", "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(contexts))
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for decision in result["decisions"]:
                stream.write(canonical_json(decision) + "\n")
        for key in ("ifvg_decisions", "block_decisions", "supplied_contexts"):
            with gzip.open(OUT / f"{name}-{key}.json.gz", "wt", encoding="utf-8") as stream:
                stream.write(canonical_json(result[key]))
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
