"""Predeclared tick-activity gates on reviewed broadH1zones; base costs only."""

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

from indicators.activity_confirmed_zone import ActivityRule, filter_source
from indicators.domain import canonical_json
from indicators.fixed_structure_account import simulate
from indicators.h1_trend_zone import TrendZoneRule
from indicators.h1_trend_zone import scan as parent_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/activity-confirmed-zone-20261012")
RULES = dict(
    Z01=ActivityRule(control=True),
    Z02=ActivityRule(),
    Z03=ActivityRule(ifvg_only=True),
    Z04=ActivityRule(cash_only=True),
)
LABELS = dict(
    S04="S04 original",
    Z01="Broad H1zones full sweep control",
    Z02="Z01 high tick activity",
    Z03="Z02 IFVG only",
    Z04="Z02 cash New York",
)
VOLUME_EVIDENCE = Path(
    "reports/nas100/recent-minute-validation/tick-volume-resolution-check-20261012.json"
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
    volume_check = json.loads(VOLUME_EVIDENCE.read_text())
    assert volume_check["database_sha256"] == DATABASE_HASH
    assert not volume_check["complete_volume_mismatches"]
    assert volume_check["counts"] == dict(
        complete_m5=129052, positive_cached_volume=129092, partial_m5=40
    )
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
                Path("docs/superpowers/specs/2026-10-12-activity-confirmed-zone-design.md")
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
            volume_evidence=dict(
                path=str(VOLUME_EVIDENCE), sha256=digest(VOLUME_EVIDENCE), not_exchange_volume=True
            ),
            be_policy="prior close >1R AND known six-bar liquidity sweep/rejection",
            stop_policy="outside known IFVG/OB, sweep, origin union; "
            "full sweep leg for every profile + max(tick, .25 ATR)",
        ),
    )
    print("Regenerate S04 and broad H1zone tick-activity gates", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    contexts = trend_timeline(h1, spec)
    with gzip.open(OUT / "h1-trend-context.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(contexts))
    save_source_evidence(OUT, original)
    parent = parent_scan(bars, contexts, spec, TrendZoneRule(full_sweep=True))
    with gzip.open(OUT / "parent-sources.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(parent["setups"]))
    for key in ("decisions", "ifvg_decisions", "block_decisions", "supplied_contexts"):
        with gzip.open(OUT / ("parent-" + key + ".json.gz"), "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(parent[key]))
    profiles = dict(S04=[s for s in original["setups"] if START <= s.inversion_time < END])
    checks = []
    for name, rule in RULES.items():
        result = filter_source(parent["setups"], bars, spec, rule)
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["decisions"]:
                stream.write(canonical_json(d) + "\n")
        for stage in ("ifvg_decisions", "block_decisions"):
            with gzip.open(OUT / f"{name}-{stage}.jsonl.gz", "wt", encoding="utf-8") as stream:
                for decision in parent[stage]:
                    stream.write(canonical_json(decision) + "\n")
        checks.append(
            dict(
                profile=name,
                setups=len(result["setups"]),
                reasons=dict(Counter(d["reason"] for d in result["decisions"])),
            )
        )
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            prefix = filter_source(
                [s for s in parent["setups"] if s.inversion_time <= cutoff],
                bars[: index + 1],
                spec,
                rule,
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
    current = OUT / "Z01-cycles.jsonl.gz"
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
