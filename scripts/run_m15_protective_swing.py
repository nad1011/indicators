"""Predeclared intact M15 swing protection; unchanged fixed2.25R/base costs."""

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
from indicators.h1_trend_zone import TrendZoneRule
from indicators.h1_trend_zone import scan as parent_scan
from indicators.m15_fvg_context import aggregate
from indicators.m15_protective_swing import ProtectionRule, protect_source, timeline
from indicators.new_zone_structure import annotate
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.s04_refinement import protect_setup
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/m15-protective-swing-20261012")
RULES = dict(
    AD01=ProtectionRule(control=True),
    AD02=ProtectionRule(),
    AD03=ProtectionRule(required=True),
    AD04=ProtectionRule(),
)
LABELS = dict(
    S04="S04 original",
    AD01="Broad D02 full sweep control",
    AD02="AD01 optional intact M15 swing full leg",
    AD03="AD01 requires intact M15 swing full leg",
    AD04="S04 context full sweep optional M15 swing",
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
                Path("docs/superpowers/specs/2026-10-12-m15-protective-swing-design.md")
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
            stop_policy="outside known IFVG/OB, sweep, origin union; "
            "full M5 sweep leg; optional/required M15 center-to-source leg "
            "+ max(tick, .25 original ATR); original M5 formation tokens unchanged",
        ),
    )
    print("Regenerate S04/D02 and completed intact M15 protective swings", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    contexts = trend_timeline(h1, spec)
    with gzip.open(OUT / "h1-trend-context.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(contexts))
    save_source_evidence(OUT, original)
    parent = parent_scan(bars, contexts, spec, TrendZoneRule(full_sweep=True))
    for key in ("setups", "decisions", "ifvg_decisions", "block_decisions", "supplied_contexts"):
        with gzip.open(OUT / ("parent-" + key + ".json.gz"), "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(parent[key]))
    respected = [
        protect_setup(annotate(s, bars, spec), bars, spec, include_pivot=False)
        for s in original["setups"]
    ]
    with gzip.open(OUT / "respected-parents.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(respected))
    quarters = aggregate(bars, spec)
    protection = timeline(quarters, spec)
    for key, value in dict(quarters=quarters, **protection).items():
        with gzip.open(OUT / ("M15-" + key + ".json.gz"), "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(value))
    for cut in (len(quarters) // 3, len(quarters) * 2 // 3):
        cutoff = quarters[cut].close_time
        prefix = timeline(quarters[: cut + 1], spec)
        assert canonical_json(prefix["context_events"]) == canonical_json(
            protection["context_events"][: cut + 1]
        )
        assert canonical_json(prefix["decisions"]) == canonical_json(
            [d for d in protection["decisions"] if d["known_at"] <= cutoff]
        )
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        parents = respected if name == "AD04" else parent["setups"]
        result = protect_source(parents, bars, spec, rule, protection["context_events"])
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
            prefix = protect_source(
                [s for s in parents if s.inversion_time <= cutoff], bars[: index + 1], spec, rule
            )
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
    prior = Path("reports/nas100/h1-trend-zone-20261012/D02-cycles.jsonl.gz")
    current = OUT / "AD01-cycles.jsonl.gz"
    assert list(gzip.open(prior, "rt")) == list(gzip.open(current, "rt"))
    dump(
        OUT / "broad-control-check.json",
        dict(
            exact=True, prior=str(prior), prior_sha256=digest(prior), current_sha256=digest(current)
        ),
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
