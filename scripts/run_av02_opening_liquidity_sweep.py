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
from indicators.opening_liquidity_sweep import sweep_sources, sweep_timeline
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.shared_source_book import BookRule, prepare_source
from indicators.shared_source_m5_protection import timeline as protection_timeline
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/av02-opening-liquidity-sweep-20261013")


@dataclass(frozen=True)
class OpeningSweepRule:
    opening: bool = False

    def __post_init__(self):
        if type(self.opening) is not bool:
            raise ValueError("declared boolean opening liquidity sweep gate required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


RULES = dict(AY01=OpeningSweepRule(), AY02=OpeningSweepRule(opening=True))
LABELS = dict(
    S04="S04 original reference",
    AY01="AV02 exact protected book control",
    AY02="AV02 opening requires known liquidity sweep",
)
BASE = Path("reports/nas100/shared-source-required-local-protection-20261012")


def apply_sweep(candidate, bars, protection_contexts, sweep_context, spec, rule):
    sweep = sweep_sources(
        candidate,
        bars,
        spec,
        enabled=rule.opening,
        events=sweep_context["events"],
        daily_levels=sweep_context["levels"],
    )
    result = apply_protection(
        sweep["setups"],
        bars,
        protection_contexts,
        spec,
        RequiredProtectionRule("s04_required_opening_optional"),
    )
    return result | dict(sweep_decisions=sweep["sweep_decisions"])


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
                Path("docs/superpowers/specs/2026-10-13-av02-opening-liquidity-sweep-design.md")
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
            "opening full union plus observed sweep-to-source leg and liquidity price; "
            "then eligible adverse M5 center-to-source leg; "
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
    sweep_context = sweep_timeline(bars, spec)
    for kind, rows in sweep_context.items():
        with gzip.open(OUT / ("liquidity-" + kind + ".json.gz"), "wt", encoding="utf-8") as stream:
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
        result = apply_sweep(candidate, bars, protection_contexts, sweep_context, spec, rule)
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["merge_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-protection-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["protection_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(OUT / f"{name}-sweep-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["sweep_decisions"]:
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
            prefix = apply_sweep(
                prefix_candidates, bars[: index + 1], protection_contexts, sweep_context, spec, rule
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
            assert canonical_json(prefix["sweep_decisions"]) == canonical_json(
                [d for d in result["sweep_decisions"] if d["known_at"] <= cutoff]
            )
            protection_prefix = protection_timeline(bars[: index + 1], spec)
            for kind in ("context_events", "decisions"):
                clock_key = "observed_at" if kind == "context_events" else "known_at"
                assert canonical_json(protection_prefix[kind]) == canonical_json(
                    [d for d in protection[kind] if d[clock_key] <= cutoff]
                )
            sweep_prefix = sweep_timeline(bars[: index + 1], spec)
            for kind in ("events", "levels", "daily_decisions"):
                assert canonical_json(sweep_prefix[kind]) == canonical_json(
                    [d for d in sweep_context[kind] if d["known_at"] <= cutoff]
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
    assert canonical_json(profiles["AY01"]) == canonical_json(frozen)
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
    with gzip.open(OUT / "AY01-cycles.jsonl.gz", "rt") as current:
        with gzip.open(BASE / "AV02-cycles.jsonl.gz", "rt") as previous:
            assert current.read() == previous.read()
    dump(OUT / "control-account-parity.json", dict(exact=True, cycles=22, reference=str(BASE)))
    summary = json.loads((OUT / "summary.json").read_text())
    reference = next(
        p
        for p in json.loads((BASE / "summary.json").read_text())["profiles"]
        if p["profile"] == "AV02"
    )
    for p in summary["profiles"]:
        p["promotion_eligible"] = False  # Selection requires actual review/user-directed tradeoff.
        p["winrate_above40"] = p["net_win_rate"] > 0.40
        p["wins_improve_av02"] = p["net_win_rate"] > reference["net_win_rate"]
    summary["user_selected_base"] = "AV02"
    summary["desired_net_win_rate_above"] = 0.40
    summary["accepted_base_floor_deficit_usd"] = 0.22451
    summary["comparison_base"] = "AY01 exact AV02"
    summary["selected"] = "AY01"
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
