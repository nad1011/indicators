"""Reconcile every archived declaration/entry identity with transferred evidence."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from cross_asset_profile_stream import validate_adaptations
from cross_asset_strategy_catalog import ROOT, digest, historical_origins, modern_runners

from indicators.domain import canonical_json

MAP = Path(
    "reports/cross-asset/all-strategies-20261013-review/executed-search-entry-identity-map.json"
)

UNAVAILABLE = {"UNAVAILABLE_SMT_PEER", "INSUFFICIENT_TRAINING_WINDOW"}
TERMINAL = UNAVAILABLE | {"COMPLETED_ADAPTED", "DECLARED_NO_SAVED_EXECUTION_EVIDENCE"}
EARLY_FAMILIES = {
    "h1-m5-daily-three-capacity",
    "h1-m5-daily-three-capacity-v2",
    "h1-m5-daily-three",
    "h1-m5-daily-three-management",
    "regional-stop",
    "stop-risk-reclaim",
    "h1-session-continuity",
}
FAMILY_ALIASES = {
    # Earlier independent source review verified these exact scanner chains/configs.
    "ob-pdh-ifvg-monthly": "run_ob_pdh_ifvg_monthly_v2",
    "h1-continuity-stop-region-source": "run_h1_continuity_stop_region_monthly",
    "final-two-rounds-monthly": "run_final_two_rounds",
}


def source_family(old):
    family = old["family"]
    if family in EARLY_FAMILIES:
        return "early-sources", family
    return "old-sources", FAMILY_ALIASES.get(family, "run_" + family.replace("-", "_"))


def validated_account(case, book, record):
    folder = case / "books" / book / "account"
    summary = folder / "summary.json"
    if not summary.exists():
        return False
    declaration = json.loads((folder / "declaration.json").read_text())
    result = json.loads(summary.read_text())
    assert result["source_id"] == declaration["source"] == book
    assert digest(record["source"]) == record["prepared_source_sha256"]
    binding = declaration["input_binding"]
    validate_adaptations(record["primary_provenance"])
    assert binding["prepared_source_sha256"] == record["prepared_source_sha256"]
    assert canonical_json(binding["source_provenance"]) == canonical_json(
        record["primary_provenance"]
    )
    cycles = list((folder / "cycles").glob("*.json.gz"))
    assert len(cycles) == 22 and result["full_months"] == 21
    assert all(p.with_suffix(".sha256").exists() for p in cycles)
    return True


def reconcile_case(asset, mode):
    case = ROOT / asset / mode
    path = case / "book-registry.json"
    registry_bytes = path.read_bytes() if path.exists() else b"{}"
    registry = json.loads(registry_bytes)
    origin_books = {}
    for book, record in registry.items():
        for origin in record["origins"]:
            assert origin not in origin_books, "duplicate active origin assignment"
            origin_books[origin] = book, record
    by_config = defaultdict(list)
    sources = []
    for category in ("sources", "old-sources", "early-sources", "search-sources"):
        for path in (case / category).glob("*/adapter-binding.json"):
            binding = json.loads(path.read_text())
            for i, cfg in enumerate(binding.get("configs", [])):
                profile = ("D" if category == "early-sources" else "O") + f"{i + 1:03d}"
                if profile in binding["profiles"]:
                    by_config[category, path.parent.name, canonical_json(cfg)].append(
                        path.parent.name + ":" + profile
                    )
            sources.append(
                dict(
                    category=category,
                    name=path.parent.name,
                    binding=binding,
                    binding_sha256=digest(path),
                )
            )
    rows = []
    account_ready = {k: validated_account(case, k, r) for k, r in registry.items() if r["origins"]}

    def record(origin, aliases, evidence, status=None):
        booked = [(a, origin_books[a]) for a in aliases if a in origin_books]
        complete = [(a, k, r) for a, (k, r) in booked if account_ready[k]]
        return dict(
            origin=origin,
            status=status
            or (
                "COMPLETED_ADAPTED"
                if complete
                else "REGISTERED_PENDING_ACCOUNT"
                if booked
                else "SOURCE_READY"
                if aliases
                else "SOURCE_PENDING"
            ),
            aliases=aliases,
            books=sorted({k for _, (k, _) in booked}),
            evidence=evidence,
            completed_books=sorted({k for _, k, _ in complete}),
        )

    for old in historical_origins():
        category, family = source_family(old)
        aliases = by_config[category, family, canonical_json(old["config"])]
        evidence = old | dict(
            transferred_category=category,
            transferred_family=family,
            original_source_only=not old.get("saved_cycles", False),
        )
        rows.append(record(f"{old['family']}:declaration:{old['index']}", aliases, evidence))
    for name in modern_runners() + ["run_s04_refinement"]:
        source = next(
            (r for r in sources if r["category"] == "sources" and r["name"] == name), None
        )
        if source:
            for profile in source["binding"]["profiles"]:
                alias = name + ":" + profile
                rows.append(
                    record(alias, [alias], dict(source_binding_sha256=source["binding_sha256"]))
                )
        else:
            rows.append(record(name, [], dict(reason="modern source not yet published")))
    for search in json.loads(MAP.read_text()):
        source = next(
            (
                r
                for r in sources
                if r["category"] == "search-sources" and r["name"] == search["origin"]
            ),
            None,
        )
        if not search["identities"]:
            rows.append(
                record(search["origin"], [], search, status="DECLARED_NO_SAVED_EXECUTION_EVIDENCE")
            )
        for index, identity in enumerate(search["identities"]):
            alias = search["origin"] + ":" + f"G{index + 1:04d}"
            detail = source["binding"]["profiles"].get(f"G{index + 1:04d}") if source else None
            status = (
                detail["status"]
                if detail and detail["status"] != "REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED"
                else None
            )
            rows.append(
                record(
                    alias,
                    [alias] if detail and status is None else [],
                    dict(
                        original_identity=identity,
                        execution_evidence=search["execution_evidence"],
                        catalog_sha256=digest(MAP),
                        source_binding_sha256=source["binding_sha256"] if source else None,
                    ),
                    status=status,
                )
            )
    return dict(
        asset=asset,
        mode=mode,
        registry_sha256=hashlib.sha256(registry_bytes).hexdigest(),
        rows=rows,
        missing_sources=sum(r["status"] == "SOURCE_PENDING" for r in rows),
        unavailable_origins=sum(r["status"] in UNAVAILABLE for r in rows),
        no_saved_execution_origins=sum(
            r["status"] == "DECLARED_NO_SAVED_EXECUTION_EVIDENCE" for r in rows
        ),
        all_origins_executed=all(r["status"] == "COMPLETED_ADAPTED" for r in rows),
        incomplete=sum(r["status"] not in TERMINAL for r in rows),
        validation_scope="origin/source/account inventory; independent monetary path audit pending",
        implementation_sha256=digest(__file__),
    )


def main():
    cases = [
        reconcile_case(a, m)
        for a, m in [
            ("xauusd", "NY7"),
            ("xauusd", "EET"),
            ("btcusd", "FIXED2"),
            ("btcusd", "FIXED3"),
        ]
    ]
    out = ROOT / "origin-coverage.json"
    out.write_text(
        canonical_json(
            dict(
                cases=cases,
                status=(
                    "TRANSFERABLE_COMPLETE_WITH_EXCLUSIONS"
                    if all(c["incomplete"] == 0 for c in cases)
                    else "IN_PROGRESS"
                ),
            )
        ),
        encoding="utf-8",
    )
    for case in cases:
        print(
            case["asset"],
            case["mode"],
            len(case["rows"]),
            "origins",
            case["missing_sources"],
            "source pending",
            case["incomplete"],
            "incomplete",
        )


if __name__ == "__main__":
    main()
