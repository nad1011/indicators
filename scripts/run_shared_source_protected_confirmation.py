"""Predeclared complementary sources in one structural account; fixed2.25R."""

import gzip
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from run_shared_source_required_local_protection import RequiredProtectionRule, apply_protection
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
from indicators.shared_source_confirmation import ConfirmationRule, filter_sources
from indicators.shared_source_m5_protection import timeline as protection_timeline
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/shared-source-protected-confirmation-20261012")


@dataclass(frozen=True)
class ProtectedConfirmationRule:
    s04: bool = False

    def __post_init__(self):
        if type(self.s04) is not bool:
            raise ValueError("declared boolean S04 confirmation gate required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


RULES = dict(AW01=ProtectedConfirmationRule(), AW02=ProtectedConfirmationRule(s04=True))
LABELS = dict(
    S04="S04 original reference",
    AW01="AV02 exact protected book control",
    AW02="Protected book with S04 confirmation quality",
)
BASE = Path("reports/nas100/shared-source-required-local-protection-20261012")


def apply_confirmation(candidate, bars, protection_contexts, spec, rule):
    # Validate the complete parent set before any rejection can hide duplicates.
    # The merged result is deliberately unused; all allowed parents survive.
    merge_sources(candidate)
    quality = filter_sources(candidate, bars, spec, ConfirmationRule(s04=rule.s04))
    allowed = {d["setup_id"] for d in quality["quality_decisions"] if d["allowed"]}
    result = apply_protection(
        [s for s in candidate if s.setup_id in allowed],
        bars,
        protection_contexts,
        spec,
        RequiredProtectionRule("s04_required_opening_optional"),
    )
    return result | dict(quality_decisions=quality["quality_decisions"])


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
        Path("scripts/run_shared_source_required_local_protection.py"),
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
                Path(
                    "docs/superpowers/specs/2026-10-12-shared-source-protected-confirmation-design.md"
                )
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
            "original S04/O02 union plus eligible adverse M5 center-to-source leg; "
            "+ max(tick, .25 original ATR); original formation tokens unchanged",
        ),
    )
    print("Regenerate S04 and opening-range sources for one shared account", flush=True)
    bars, h1, spec, _, quality = load_recent()
    original = sources(bars, h1, spec)
    save_source_evidence(OUT, original)
    contexts = trend_timeline(h1, spec)
    protection = protection_timeline(bars, spec)
    protection_contexts = protection["context_events"]
    for kind, rows in protection.items():
        with gzip.open(
            OUT / ("m5-protection-" + kind + ".json.gz"), "wt", encoding="utf-8"
        ) as stream:
            stream.write(canonical_json(rows))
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
    shared = BookRule()
    for name, rule in RULES.items():
        candidate = []
        for family, result in (("s04", original), ("opening", opening)):
            if shared.sources in (family, "both"):
                candidate.extend(
                    prepare_source(s, bars, spec, shared, family) for s in result["setups"]
                )
        result = apply_confirmation(candidate, bars, protection_contexts, spec, rule)
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["merge_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-protection-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["protection_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-quality-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["quality_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-required-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["required_decisions"]:
                stream.write(canonical_json(d) + "\n")
        checks.append(
            dict(
                profile=name,
                setups=len(result["setups"]),
                reasons=dict(Counter(d["reason"] for d in result["merge_decisions"])),
            )
        )
        for index in (len(bars) // 3, len(bars) * 2 // 3):
            cutoff = bars[index].close_time
            prefix_candidates = []
            for family, parents in (("s04", original["setups"]), ("opening", opening["setups"])):
                if shared.sources in (family, "both"):
                    prefix_candidates.extend(
                        prepare_source(s, bars[: index + 1], spec, shared, family)
                        for s in parents
                        if s.inversion_time <= cutoff
                    )
            prefix = apply_confirmation(
                prefix_candidates, bars[: index + 1], protection_contexts, spec, rule
            )
            assert canonical_json(prefix["setups"]) == canonical_json(
                [s for s in result["setups"] if s.inversion_time <= cutoff]
            )
            assert canonical_json(prefix["merge_decisions"]) == canonical_json(
                [d for d in result["merge_decisions"] if d["known_at"] <= cutoff]
            )
            assert canonical_json(prefix["required_decisions"]) == canonical_json(
                [d for d in result["required_decisions"] if d["known_at"] <= cutoff]
            )
            assert canonical_json(prefix["protection_decisions"]) == canonical_json(
                [d for d in result["protection_decisions"] if d["known_at"] <= cutoff]
            )
            assert canonical_json(prefix["quality_decisions"]) == canonical_json(
                [d for d in result["quality_decisions"] if d["known_at"] <= cutoff]
            )
            protection_prefix = protection_timeline(bars[: index + 1], spec)
            for kind in ("context_events", "decisions"):
                clock_key = "observed_at" if kind == "context_events" else "known_at"
                assert canonical_json(protection_prefix[kind]) == canonical_json(
                    [d for d in protection[kind] if d[clock_key] <= cutoff]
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
    frozen = json.load(gzip.open(BASE / "sources.json.gz", "rt"))["AV02"]
    assert canonical_json(profiles["AW01"]) == canonical_json(frozen)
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
    with gzip.open(OUT / "AW01-cycles.jsonl.gz", "rt") as current:
        with gzip.open(BASE / "AV02-cycles.jsonl.gz", "rt") as previous:
            assert current.read() == previous.read()
    dump(OUT / "control-account-parity.json", dict(exact=True, cycles=22, reference=str(BASE)))
    summary = json.loads((OUT / "summary.json").read_text())
    reference = next(
        p
        for p in json.loads(
            Path("reports/nas100/shared-source-book-20261012/summary.json").read_text()
        )["profiles"]
        if p["profile"] == "AE03"
    )
    for p in summary["profiles"]:
        p["promotion_eligible"] = p["profile"] not in ("S04", "AW01") and all(
            (
                p["net_win_rate"] > reference["net_win_rate"],
                p["mean_monthly_r"] > 4,
                p["median_monthly_r"] >= 0,
                p["positive_months"] > reference["positive_months"],
                p["monthly_std_r"] <= reference["monthly_std_r"],
                p["zero_entry_days"] < 108,
                p["mean_monthly_entries"] >= 40,
                p["floor_breach_months"]
                == p["risk_budget_violations"]
                == p["repeated_region_violations"]
                == 0,
                p["margin_breach_bars"] == 0,
            )
        )
    summary["comparison_base"] = "AW01 exact AV02"
    summary["selected"] = "AW01"
    summary["status"] = "RESEARCH_BATCH_COMPLETE_REQUIRES_ACTUAL_REVIEW"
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
