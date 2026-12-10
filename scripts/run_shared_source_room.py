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
from indicators.ob_pdh_ifvg import previous_day_levels
from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.recent_input_quality import DATABASE, DATABASE_HASH, QUALITY_HASH, load_recent
from indicators.research import Costs
from indicators.s04 import sources
from indicators.shared_source_book import BookRule, prepare_source
from indicators.shared_source_room import SharedRoomRule, filter_sources
from indicators.target_liquidity_room import obstacles
from indicators.trend_structure import trend_timeline

OUT = Path("reports/nas100/shared-source-room-20261012")
RULES = dict(
    AO01=SharedRoomRule(),
    AO02=SharedRoomRule(opening=True),
    AO03=SharedRoomRule(s04=True),
    AO04=SharedRoomRule(s04=True, opening=True),
)
LABELS = dict(
    S04="S04 original reference",
    AO01="AE03 exact shared book control",
    AO02="AE03 opening opposing liquidity room",
    AO03="AE03 S04 opposing liquidity room",
    AO04="AE03 both opposing liquidity room",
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
                Path("docs/superpowers/specs/2026-10-12-shared-source-room-design.md")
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
            "unchanged AE03 S04/O02 original union; "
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
    shared = BookRule()
    costs = Costs("the5ers_historical_spread", use_historical_spread=True)
    daily = previous_day_levels(bars)["levels"]
    references = obstacles(bars, spec, daily)
    with gzip.open(OUT / "M5-obstacle-contexts.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(references["context_events"]))
    with gzip.open(OUT / "M5-obstacle-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
        for d in references["decisions"]:
            stream.write(canonical_json(d) + "\n")
    with gzip.open(OUT / "daily-parent-levels.json.gz", "wt", encoding="utf-8") as stream:
        stream.write(canonical_json(daily))
    for cut in (len(bars) // 3, len(bars) * 2 // 3):
        cutoff = bars[cut].close_time
        prefix = obstacles(bars[: cut + 1], spec, daily)
        assert canonical_json(prefix["context_events"]) == canonical_json(
            references["context_events"][: cut + 1]
        )
        assert canonical_json(
            [d for d in prefix["decisions"] if d["known_at"] < cutoff]
        ) == canonical_json([d for d in references["decisions"] if d["known_at"] < cutoff])
        checks.append(dict(obstacle_prefix_exact=True, cutoff=cutoff))
    for name, rule in RULES.items():
        candidate = []
        for family, result in (("s04", original), ("opening", opening)):
            if shared.sources in (family, "both"):
                candidate.extend(
                    prepare_source(s, bars, spec, shared, family) for s in result["setups"]
                )
        result = filter_sources(candidate, bars, spec, costs, rule, references["context_events"])
        with gzip.open(OUT / f"{name}-source-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["merge_decisions"]:
                stream.write(canonical_json(d) + "\n")
        with gzip.open(OUT / f"{name}-room-decisions.jsonl.gz", "wt", encoding="utf-8") as stream:
            for d in result["room_decisions"]:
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
                        if s.inversion_time < cutoff
                    )
            prefix = filter_sources(
                prefix_candidates,
                bars[: index + 1],
                spec,
                costs,
                rule,
                references["context_events"],
            )
            assert canonical_json(prefix["setups"]) == canonical_json(
                [s for s in result["setups"] if s.inversion_time < cutoff]
            )
            assert canonical_json(prefix["merge_decisions"]) == canonical_json(
                [d for d in result["merge_decisions"] if d["known_at"] < cutoff]
            )
            assert canonical_json(prefix["room_decisions"]) == canonical_json(
                [d for d in result["room_decisions"] if d["known_at"] < cutoff]
            )
            oprefix = opening_scan(bars[: index + 1], contexts, spec, RangeRule(trend_filter=True))
            assert canonical_json(
                [s for s in oprefix["setups"] if s.inversion_time < cutoff]
            ) == canonical_json([s for s in opening["setups"] if s.inversion_time < cutoff])
            assert canonical_json(
                [d for d in oprefix["decisions"] if d["known_at"] < cutoff]
            ) == canonical_json([d for d in opening["decisions"] if d["known_at"] < cutoff])
            checks.append(dict(profile=name, cutoff=cutoff, prefix_exact=True))
        profiles[name] = [s for s in result["setups"] if START <= s.inversion_time < END]
    frozen = json.load(gzip.open(BASE / "sources.json.gz", "rt"))["AE03"]
    assert canonical_json(profiles["AO01"]) == canonical_json(frozen)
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
    with gzip.open(OUT / "AO01-cycles.jsonl.gz", "rt") as current:
        with gzip.open(BASE / "AE03-cycles.jsonl.gz", "rt") as previous:
            assert current.read() == previous.read()
    dump(OUT / "control-account-parity.json", dict(exact=True, cycles=22, reference=str(BASE)))
    summary = json.loads((OUT / "summary.json").read_text())
    control = next(p for p in summary["profiles"] if p["profile"] == "AO01")
    for p in summary["profiles"]:
        p["promotion_eligible"] = p["profile"] not in ("S04", "AO01") and all(
            (
                p["net_win_rate"] > control["net_win_rate"],
                p["mean_monthly_r"] >= control["mean_monthly_r"],
                p["median_monthly_r"] >= 0,
                p["positive_months"] >= control["positive_months"],
                p["mean_monthly_entries"] >= 40,
                p["floor_breach_months"]
                == p["risk_budget_violations"]
                == p["repeated_region_violations"]
                == 0,
                p["margin_breach_bars"] == 0,
            )
        )
    summary["comparison_base"] = "AO01 exact AE03"
    summary["selected"] = "AO01"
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
