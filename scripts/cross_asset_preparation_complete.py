"""Publish a queue completion marker only for an exhaustive, immutable source inventory."""

import argparse
import hashlib
import importlib
import json
from pathlib import Path

from cross_asset_book_registry import already_prepared, profile_config, source_gate
from cross_asset_coverage import MAP, UNAVAILABLE
from cross_asset_early_sources import FAMILIES
from cross_asset_older_sources import archived_configurations
from cross_asset_profile_stream import validate_adaptations
from cross_asset_strategy_catalog import ROOT, digest, modern_runners
from run_cross_asset_all_strategies import dump

from indicators.domain import canonical_json


def registration_errors(expected, registry):
    seen, errors = set(), []
    for row in registry.values():
        for origin in row["origins"]:
            if origin in seen:
                errors.append("duplicate " + origin)
            seen.add(origin)
            if origin not in expected:
                errors.append("unexpected " + origin)
                continue
            wanted = expected[origin]
            if not already_prepared(
                row.get("origin_provenance", {}).get(origin),
                wanted["source_binding_sha256"],
                wanted["original_config"],
                wanted["category"],
            ):
                errors.append("stale " + origin)
    return errors + ["missing " + origin for origin in sorted(set(expected) - seen)]


def declared_profile_keys(category, name, configurations=None):
    if category == "sources":
        return set(importlib.import_module(name).LABELS)
    if category == "early-sources":
        original = json.loads(Path("reports/nas100", name, "declaration.json").read_text())["configurations"]
        prefix = "D"
    else:
        module = importlib.import_module(name)
        original = module.configurations() if hasattr(module, "configurations") else archived_configurations(name)
        prefix = "O"
    if canonical_json(original) != canonical_json(configurations):
        raise ValueError("original configuration inventory mismatch: " + name)
    return {f"{prefix}{i+1:03d}" for i in range(len(original))}


def source_inventory(case):
    review = json.loads(
        Path("reports/cross-asset/all-strategies-20261013-review/"
             "exact-runner-source-config-map.json").read_text()
    )
    old_names = {
        Path(r["file"]).stem for r in review
        if not r["file"].endswith("run_ob_pdh_ifvg_monthly.py")
    } | {"run_continuity_reclaim_monthly", "run_earned_target_monthly"}
    searches = json.loads(MAP.read_text())
    required = {
        "sources": set(modern_runners()) | {"run_s04_refinement"},
        "old-sources": old_names,
        "early-sources": set(FAMILIES),
        "search-sources": {r["origin"] for r in searches},
    }
    expected, inventory, exclusions = {}, {}, {}
    for category, names in required.items():
        actual = {p.parent.name for p in (case / category).glob("*/adapter-binding.json")}
        if actual != names:
            raise ValueError(f"{category} inventory mismatch: missing {names-actual}; extra {actual-names}")
        for name in sorted(names):
            path = case / category / name / "adapter-binding.json"
            binding = json.loads(path.read_text())
            inventory[str(path)] = digest(path)
            source_gate(binding, inventory[str(path)])
            source = path.with_name("sources.json.gz")
            assert digest(source) == binding["source_sha256"], str(source)
            inventory[str(source)] = binding["source_sha256"]
            if category in ("sources", "old-sources"):
                assert digest(Path("scripts", name + ".py")) == binding["runner_sha256"]
            else:
                declaration = binding.get(
                    "declaration", str(Path("reports/nas100", name, "search_space.json"))
                )
                assert digest(declaration) == binding["declaration_sha256"]
            if category == "search-sources":
                original = next(r for r in searches if r["origin"] == name)
                keys = {f"G{i+1:04d}" for i in range(len(original["identities"]))}
                assert set(binding["profiles"]) == keys, name
            else:
                assert set(binding["profiles"]) == declared_profile_keys(
                    category, name, binding.get("configs")
                ), (category, name, "original profile inventory mismatch")
            for profile, detail in binding["profiles"].items():
                origin = name + ":" + profile
                if category == "search-sources":
                    status = detail["status"]
                    if status != "REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED":
                        assert status in UNAVAILABLE, (origin, status)
                        exclusions[origin] = status
                        continue
                expected[origin] = dict(
                    source_binding_sha256=inventory[str(path)], category=category,
                    original_config=profile_config(category, name, binding, profile),
                )
    return expected, inventory, exclusions


def publish(case):
    case = Path(case)
    registry_path = case / "book-registry.json"
    registry_bytes = registry_path.read_bytes()
    registry_hash = hashlib.sha256(registry_bytes).hexdigest()
    registry = json.loads(registry_bytes)
    expected, inventory, exclusions = source_inventory(case)
    errors = registration_errors(expected, registry)
    if errors:
        raise ValueError("registration incomplete: " + "; ".join(errors[:25]))
    ledgers, ledger_files = set(), {}
    for book, row in registry.items():
        if not row["origins"]:
            continue
        assert digest(row["source"]) == row["prepared_source_sha256"], book
        declaration = case / "books" / book / "account/declaration.json"
        if declaration.exists():
            primary = json.loads(declaration.read_text())["input_binding"]["source_provenance"]
            assert canonical_json(primary) == canonical_json(row["primary_provenance"]), book
        for provenance in [row["primary_provenance"], *row["origin_provenance"].values()]:
            key = canonical_json(provenance.get("adaptations_ref"))
            if key == "null" or key not in ledgers:
                validate_adaptations(provenance)
                ledgers.add(key)
            if "adaptations_ref" in provenance:
                ref = provenance["adaptations_ref"]
                ledger_files[ref["file"]] = ref["file_sha256"]
    assert digest(registry_path) == registry_hash, "registry changed during reconciliation"
    assert all(digest(p) == h for p, h in inventory.items()), "source inventory changed"
    marker = dict(
        status="ALL_TRANSFERABLE_PROFILES_REGISTERED", registry_sha256=registry_hash,
        source_inventory=inventory, transferable_origins=len(expected),
        adaptation_ledger_files=ledger_files,
        active_books=sum(bool(r["origins"]) for r in registry.values()),
        exclusions=exclusions, implementation_sha256=digest(__file__),
        scope="preparation only; independent monetary audit remains required",
    )
    dump(case / "preparation-complete.json", marker)
    print(case, marker["active_books"], "books", len(expected), "origins", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset", required=True, choices=("xauusd", "btcusd"))
    parser.add_argument("--mode", required=True)
    args = parser.parse_args()
    publish(ROOT / args.asset / args.mode)


if __name__ == "__main__":
    main()
