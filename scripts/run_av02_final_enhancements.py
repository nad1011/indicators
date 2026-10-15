"""Exactly five independently declared AV02 enhancements; no further search."""

import gzip
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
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

from indicators.activity_confirmed_zone import ActivityRule
from indicators.activity_confirmed_zone import filter_source as activity_sources
from indicators.domain import canonical_json
from indicators.fixed_structure_account import simulate
from indicators.h1_m5_management import rounded
from indicators.h1_session_continuity import _validate
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.s04 import sources
from indicators.s04_refinement import protect_setup
from indicators.shared_source_book import BookRule, merge_sources, prepare_source
from indicators.shared_source_confirmation import ConfirmationRule
from indicators.shared_source_confirmation import filter_sources as quality_sources
from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources
from indicators.shared_source_m5_protection import timeline as protection_timeline
from indicators.shared_source_trend import TrendGateRule
from indicators.shared_source_trend import filter_sources as trend_sources
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/av02-final-five-enhancements-20261013")
BASE = Path("reports/nas100/shared-source-required-local-protection-20261012")


@dataclass(frozen=True)
class EnhancementRule:
    mode: str = "control"

    def __post_init__(self):
        if self.mode not in (
            "control",
            "opening_quality",
            "opening_trend",
            "opening_required",
            "s04_full_sweep",
            "opening_activity",
        ):
            raise ValueError("declared single enhancement required")

    @property
    def target_r(self):
        return 2.25

    @property
    def cash_only(self):
        return False


RULES = {
    "AZ01": EnhancementRule(),
    "AZ02": EnhancementRule("opening_quality"),
    "AZ03": EnhancementRule("opening_trend"),
    "AZ04": EnhancementRule("opening_required"),
    "AZ05": EnhancementRule("s04_full_sweep"),
    "AZ06": EnhancementRule("opening_activity"),
}
LABELS = dict(
    S04="S04 original reference",
    AZ01="AV02 exact selected control",
    AZ02="Opening confirmation quality",
    AZ03="Opening completed H1 consensus",
    AZ04="Required native M5 protection on both sources",
    AZ05="S04 whole sweep leg plus existing M5 protection",
    AZ06="Opening prior20 tick activity confirmation",
)


def apply_enhancement(candidate, bars, protection_contexts, h1_contexts, spec, rule):
    _validate(bars, "M5", spec.symbol)
    merge_sources(candidate)  # No refusal may hide a malformed physical identity.
    observed = {b.close_time for b in bars}
    ordered = sorted(candidate, key=lambda s: (s.inversion_time, s.details["execution_priority"]))
    for s in ordered:
        if (
            s.details.get("source_family") not in ("s04", "opening")
            or s.direction not in ("long", "short")
            or s.symbol != spec.symbol
            or s.inversion_time not in observed
        ):
            raise ValueError("matching prepared observed source required")
    journal = []
    selected = ordered
    if rule.mode in ("opening_quality", "opening_trend", "opening_required"):
        if rule.mode == "opening_quality":
            gate = quality_sources(ordered, bars, spec, ConfirmationRule(opening=True))
            journal = gate["quality_decisions"]
        elif rule.mode == "opening_trend":
            gate = trend_sources(ordered, h1_contexts, spec.symbol, TrendGateRule(opening=True))
            journal = gate["trend_decisions"]
        else:
            gate = protect_sources(
                ordered,
                bars,
                spec,
                M5ProtectionRule("both_optional"),
                protection_contexts,
            )
            journal = [
                d
                | dict(
                    setup_id=d["parent_setup_id"],
                    allowed=d["source_family"] == "s04" or d["protection_evidence"] is not None,
                )
                for d in gate["protection_decisions"]
            ]
        allowed = {d["setup_id"] for d in journal if d["allowed"]}
        selected = [s for s in ordered if s.setup_id in allowed]
    elif rule.mode == "opening_activity":
        openings = [s for s in ordered if s.details["source_family"] == "opening"]
        gate = activity_sources(openings, bars, spec, ActivityRule())
        indexed = {d["parent_setup_id"]: d for d in gate["decisions"]}
        journal = [
            indexed[s.setup_id] | dict(setup_id=s.setup_id, source_family="opening")
            if s.details["source_family"] == "opening"
            else dict(
                setup_id=s.setup_id,
                known_at=s.inversion_time,
                allowed=True,
                source_family="s04",
                reason="s04_activity_disabled",
            )
            for s in ordered
        ]
        allowed = {d["setup_id"] for d in journal if d["allowed"]}
        selected = [s for s in ordered if s.setup_id in allowed]
    elif rule.mode == "s04_full_sweep":
        selected = []
        for parent in ordered:
            child = parent
            if parent.details["source_family"] == "s04":
                child = protect_setup(parent, bars, spec, include_pivot=False)
                region = child.details["stop_regions"]["regional"]
                sign = 1 if child.direction == "long" else -1
                stop = rounded(
                    (region["low"] if sign == 1 else region["high"])
                    - sign * max(spec.tick_size, 0.25 * parent.details["atr_inversion"]),
                    spec.tick_size,
                    sign == -1,
                )
                child = replace(
                    child,
                    stop_loss=stop,
                    take_profit=child.entry + 2.25 * (child.entry - stop),
                    details=child.details | dict(campaign_region=region.copy()),
                )
            selected.append(child)
            journal.append(
                dict(
                    setup_id=parent.setup_id,
                    child_setup_id=child.setup_id,
                    known_at=parent.inversion_time,
                    allowed=True,
                    source_family=parent.details["source_family"],
                    reason=rule.mode,
                    region=child.details["stop_regions"]["regional"],
                )
            )
    else:
        journal = [
            dict(
                setup_id=s.setup_id,
                known_at=s.inversion_time,
                allowed=True,
                source_family=s.details["source_family"],
                reason="enhancement_disabled",
            )
            for s in ordered
        ]
    result = apply_protection(
        selected,
        bars,
        protection_contexts,
        spec,
        RequiredProtectionRule("s04_required_opening_optional"),
    )
    return result | dict(enhancement_decisions=journal)


def realized_day_metrics(cycles):
    daily = defaultdict(float)
    for c in cycles:
        if c["window"]["partial_month"]:
            continue
        for trade in c["result"]["trades"]:
            if trade["exit_time"] is not None:
                daily[trade["exit_time"][:10]] += trade["pnl_money"]
    wins, losses = sum(v > 0 for v in daily.values()), sum(v < 0 for v in daily.values())
    return dict(
        winning_realized_days_utc=wins,
        losing_realized_days_utc=losses,
        flat_realized_days_utc=sum(v == 0 for v in daily.values()),
        winning_realized_day_fraction=wins / len(daily) if daily else 0,
        realized_day_pnl_utc=dict(sorted(daily.items())),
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
                Path("docs/superpowers/specs/2026-10-13-av02-final-five-enhancements-design.md")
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
            "five independent existing entry/structural-protection enhancements; "
            "then eligible adverse M5 center-to-source leg; "
            "+ max(tick, .25 original ATR); original formation tokens unchanged",
        ),
    )
    dump(
        OUT / "trial-declaration.json",
        dict(
            cap=5,
            profiles=list(RULES)[1:],
            reference="AV02",
            combinations=False,
            no_new_trial_after_five_failures=True,
        ),
    )
    volume_evidence = Path(
        "reports/nas100/recent-minute-validation/tick-volume-resolution-check-20261012.json"
    )
    dump(
        OUT / "activity-input-evidence.json",
        dict(path=str(volume_evidence), sha256=digest(volume_evidence), not_exchange_volume=True),
    )
    print("Regenerate sources for exactly five independent AV02 enhancements", flush=True)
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
        result = apply_enhancement(candidate, bars, protection_contexts, contexts, spec, rule)
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["merge_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-protection-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["protection_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(
            OUT / f"{name}-enhancement-decisions.jsonl.gz", "wt", encoding="utf-8"
        ) as stream:
            for d in result["enhancement_decisions"]:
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
            prefix = apply_enhancement(
                prefix_candidates, bars[: index + 1], protection_contexts, contexts, spec, rule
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
            assert canonical_json(prefix["enhancement_decisions"]) == canonical_json(
                [d for d in result["enhancement_decisions"] if d["known_at"] <= cutoff]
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
    assert canonical_json(profiles["AZ01"]) == canonical_json(frozen)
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
    with gzip.open(OUT / "AZ01-cycles.jsonl.gz", "rt") as current:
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
        p["wins_improve_av02"] = p["net_win_rate"] > reference["net_win_rate"]
        p["profit_improves_av02"] = p["mean_monthly_r"] > reference["mean_monthly_r"]
        p["improves_user_criteria"] = p["wins_improve_av02"] and p["profit_improves_av02"]
        with gzip.open(OUT / (p["profile"] + "-cycles.jsonl.gz"), "rt") as stream:
            cycles = [json.loads(line) for line in stream]
        p.update(realized_day_metrics(cycles))
    summary["user_selected_base"] = "AV02"
    summary["enhancement_trial_cap"] = 5
    summary["enhancement_trials_completed"] = 5
    summary["improvement_criteria"] = (
        "higher net win rate AND mean monthly net account R than AV02; no minimum size"
    )
    summary["winrate40_aspirational_not_required"] = True
    summary["accepted_base_floor_deficit_usd"] = 0.22451
    summary["comparison_base"] = "AZ01 exact AV02"
    summary["selected"] = "AZ01"
    summary["improving_profiles"] = [
        p["profile"]
        for p in summary["profiles"]
        if p["profile"] in RULES and p["profile"] != "AZ01" and p["improves_user_criteria"]
    ]
    summary["status"] = "FIVE_TRIALS_COMPLETE_REQUIRES_ACTUAL_REVIEW"
    summary["stop_if_none_improves"] = True
    dump(
        OUT / "five-trial-ledger.json",
        dict(
            cap=5,
            completed=5,
            profiles=list(RULES)[1:],
            improving_profiles=summary["improving_profiles"],
            sixth_trial_authorized=False,
        ),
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
