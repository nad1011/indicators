"""Predeclared complementary sources in one structural account; fixed2.25R."""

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
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.shared_source_book import BookRule, merge_sources, prepare_source
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/shared-source-book-20261012")
RULES = dict(
    AE01=BookRule(sources="s04"),
    AE02=BookRule(sources="opening"),
    AE03=BookRule(),
    AE04=BookRule(full_sweep=True),
)
LABELS = dict(
    S04="S04 original",
    AE01="S04 original union one full-risk region",
    AE02="O02 source fixed manager one full-risk region",
    AE03="AE01 plus AE02 one shared book",
    AE04="AE03 full sweep leg on S04 sources",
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
                Path("docs/superpowers/specs/2026-10-12-shared-source-book-design.md")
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
            "original S04/O02 union; full sweep leg on S04 for AE04; "
            "+ max(tick, .25 original ATR); original formation tokens unchanged",
        ),
    )
    print("Regenerate S04 and opening-range sources for one shared account", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    contexts = trend_timeline(h1, spec)
    with gzip.open(OUT / "h1-trend-context.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(contexts))
    opening = opening_scan(bars, contexts, spec, RangeRule(trend_filter=True))
    for family, result in (("s04", original), ("opening", opening)):
        for key in ("setups",):
            with gzip.open(
                OUT / (family + "-parent-" + key + ".json.gz"), "wt", encoding="utf-8"
            ) as stream:
                stream.write(canonical_json(result[key]))
    with gzip.open(OUT / "opening-parent-decisions.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(opening["decisions"]))
    prior = json.load(gzip.open("reports/nas100/opening-range-20261009/sources.json.gz", "rt"))[
        "O02"
    ]
    assert canonical_json(
        [s for s in opening["setups"] if START <= s.inversion_time < END]
    ) == canonical_json(prior)
    dump(
        OUT / "opening-source-parity.json",
        dict(
            exact=True,
            monetary_parity_claimed=False,
            prior="reports/nas100/opening-range-20261009/sources.json.gz",
        ),
    )
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        candidate = []
        for family, result in (("s04", original), ("opening", opening)):
            if rule.sources in (family, "both"):
                candidate.extend(
                    prepare_source(s, bars, spec, rule, family) for s in result["setups"]
                )
        result = merge_sources(candidate)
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
            prefix_candidates = []
            for family, parents in (("s04", original["setups"]), ("opening", opening["setups"])):
                if rule.sources in (family, "both"):
                    prefix_candidates.extend(
                        prepare_source(s, bars[: index + 1], spec, rule, family)
                        for s in parents
                        if s.inversion_time <= cutoff
                    )
            prefix = merge_sources(prefix_candidates)
            assert canonical_json(prefix["setups"]) == canonical_json(
                [s for s in result["setups"] if s.inversion_time <= cutoff]
            )
            assert canonical_json(prefix["decisions"]) == canonical_json(
                [d for d in result["decisions"] if d["known_at"] <= cutoff]
            )
            oprefix = opening_scan(bars[: index + 1], contexts, spec, RangeRule(trend_filter=True))
            assert canonical_json(oprefix["setups"]) == canonical_json(
                [s for s in opening["setups"] if s.inversion_time <= cutoff]
            )
            assert canonical_json(oprefix["decisions"]) == canonical_json(
                [d for d in opening["decisions"] if d["known_at"] <= cutoff]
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
