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
from indicators.opening_local_protection import LocalRule
from indicators.opening_local_protection import scan as local_scan
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.shared_source_book import BookRule, merge_sources, prepare_source
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/opening-local-protection-20261012")
RULES = dict(
    AQ01=LocalRule(),
    AQ02=LocalRule(),
    AQ03=LocalRule(hold=True),
    AQ04=LocalRule(hold=True, h1=True),
)
LABELS = dict(
    S04="S04 original reference",
    AQ01="AE03 exact shared book control",
    AQ02="S04 plus local protected opening retest",
    AQ03="AQ02 exactly one held retest",
    AQ04="AQ03 completed H1 at hold",
)
BASE = Path("reports/nas100/shared-source-book-20261012")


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
                Path("docs/superpowers/specs/2026-10-12-opening-local-protection-design.md")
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
            "original S04 union or local brokenedge/retest/opposingorigin union; "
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
    retest = opening_scan(bars, contexts, spec, RangeRule(entry="retest"))
    for key in ("setups", "decisions"):
        with gzip.open(
            OUT / ("retest-parent-" + key + ".json.gz"), "wt", encoding="utf-8"
        ) as stream:
            stream.write(canonical_json(retest[key]))
    prior_retest = json.load(
        gzip.open("reports/nas100/opening-range-20261009/sources.json.gz", "rt")
    )["O03"]
    assert canonical_json(
        [s for s in retest["setups"] if START <= s.inversion_time < END]
    ) == canonical_json(prior_retest)
    dump(
        OUT / "retest-source-parity.json",
        dict(exact=True, reference="O03", monetary_parity_claimed=False),
    )
    shared = BookRule()
    checks = []
    for name, rule in RULES.items():
        selected = (
            opening
            if name == "AQ01"
            else local_scan(retest["setups"], retest["decisions"], bars, contexts, spec, rule)
        )
        with gzip.open(OUT / f"{name}-local-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in [] if name == "AQ01" else selected["decisions"]:
                stream.write(canonical_json(d) + "\n")
        candidate = []
        for family, family_result in (("s04", original), ("opening", selected)):
            candidate.extend(
                prepare_source(s, bars, spec, shared, family) for s in family_result["setups"]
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
            opening_prefix = opening_scan(
                bars[: index + 1], contexts, spec, RangeRule(trend_filter=True)
            )
            retest_prefix = opening_scan(
                bars[: index + 1], contexts, spec, RangeRule(entry="retest")
            )
            for prefix_scanner, full_scanner in (
                (opening_prefix, opening),
                (retest_prefix, retest),
            ):
                assert canonical_json(prefix_scanner["setups"]) == canonical_json(
                    [s for s in full_scanner["setups"] if s.inversion_time <= cutoff]
                )
                assert canonical_json(prefix_scanner["decisions"]) == canonical_json(
                    [d for d in full_scanner["decisions"] if d["known_at"] <= cutoff]
                )
            selected_prefix = (
                opening_prefix
                if name == "AQ01"
                else local_scan(
                    retest_prefix["setups"],
                    retest_prefix["decisions"],
                    bars[: index + 1],
                    contexts,
                    spec,
                    rule,
                )
            )
            if name != "AQ01":
                assert canonical_json(selected_prefix["decisions"]) == canonical_json(
                    [d for d in selected["decisions"] if d["known_at"] <= cutoff]
                )
            prefix_candidates = []
            for family, parents in (
                ("s04", original["setups"]),
                ("opening", selected_prefix["setups"]),
            ):
                prefix_candidates.extend(
                    prepare_source(s, bars[: index + 1], spec, shared, family)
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
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True))
        profiles[name] = [s for s in result["setups"] if START <= s.inversion_time < END]
    assert canonical_json(profiles["AQ01"]) == canonical_json(
        json.load(gzip.open(BASE / "sources.json.gz", "rt"))["AE03"]
    )
    dump(OUT / "control-source-parity.json", dict(exact=True, reference=str(BASE)))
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
    assert (
        gzip.open(OUT / "AQ01-cycles.jsonl.gz", "rb").read()
        == gzip.open(BASE / "AE03-cycles.jsonl.gz", "rb").read()
    )
    dump(OUT / "control-account-parity.json", dict(exact=True, cycles=22, reference=str(BASE)))
    summary = json.loads((OUT / "summary.json").read_text())
    control = next(p for p in summary["profiles"] if p["profile"] == "AQ01")
    for p in summary["profiles"]:
        p["promotion_eligible"] = p["profile"] not in ("S04", "AQ01") and all(
            (
                p["net_win_rate"] > control["net_win_rate"],
                p["mean_monthly_r"] > 4,
                p["median_monthly_r"] >= 0,
                p["positive_months"] > control["positive_months"],
                p["mean_monthly_entries"] >= 40,
                p["floor_breach_months"]
                == p["risk_budget_violations"]
                == p["repeated_region_violations"]
                == p["margin_breach_bars"]
                == 0,
            )
        )
    summary.update(
        comparison_base="AQ01 exact AE03",
        selected="AQ01",
        status="RESEARCH_BATCH_COMPLETE_REQUIRES_ACTUAL_REVIEW",
    )
    dump(OUT / "summary.json", summary)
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
