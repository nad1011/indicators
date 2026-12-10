"""Hash-bound sources and explicit normalized books, preserving every origin."""

import hashlib
import importlib
import json
from pathlib import Path

from cross_asset_profile_stream import GENERATOR_SHA256 as PREPARATION_SHA256
from cross_asset_profile_stream import ProfilePreparer, iter_profiles
from cross_asset_strategy_catalog import digest, normalized_manager

from indicators.domain import canonical_json
from indicators.structure_campaign import structure_events

LEGACY_REVIEW = Path(
    "reports/cross-asset/all-strategies-20261013-review/reviewed-source-bindings.json"
)
LEGACY_REVIEW_SHA256 = "ab69d4fc3c06a25f153808994028c21b8769fbf6f3d05d539ce379c0faea529b"
LEGACY_REVIEW_V2 = LEGACY_REVIEW.with_name("reviewed-source-bindings-v2.json")
LEGACY_REVIEW_V2_SHA256 = "611f7131e528b12d26ff34c3b7bfd4e7f2a5fe7511af5784bdbb67fcd9c81474"
LEGACY_REVIEW_V3 = LEGACY_REVIEW.with_name("reviewed-source-bindings-v3.json")
LEGACY_REVIEW_V3_SHA256 = "a45427195f8e409896cfe4be60864094091ff307e4455648fd611bf7ad55f04b"
REGISTRY_SHA256 = digest(__file__)


def source_gate(binding, binding_sha256):
    if binding.get("generator_sha256"):
        return dict(generation="captured_at_import")
    assert digest(LEGACY_REVIEW) == LEGACY_REVIEW_SHA256
    review = json.loads(LEGACY_REVIEW.read_text())
    review_hash = LEGACY_REVIEW_SHA256
    if not any(r["binding_sha256"] == binding_sha256 for r in review["bindings"]):
        assert digest(LEGACY_REVIEW_V2) == LEGACY_REVIEW_V2_SHA256
        review = json.loads(LEGACY_REVIEW_V2.read_text())
        if not any(r["binding_sha256"] == binding_sha256 for r in review["bindings"]):
            assert digest(LEGACY_REVIEW_V3) == LEGACY_REVIEW_V3_SHA256
            review = json.loads(LEGACY_REVIEW_V3.read_text())
            if not any(r["binding_sha256"] == binding_sha256 for r in review["bindings"]):
                raise ValueError("source binding is not independently reviewed")
            review_hash = LEGACY_REVIEW_V3_SHA256
        else:
            review_hash = LEGACY_REVIEW_V2_SHA256
    return dict(
        generation="unknown_legacy_generator_hash_disclosed", source_review_sha256=review_hash
    )


def book_identity(setups, config, minute_mode=None):
    manager, _ = normalized_manager(config)
    return hashlib.sha256(
        canonical_json(dict(setups=setups, manager=manager, minute_mode=minute_mode)).encode()
    ).hexdigest()


def modern_config(name, profile):
    module = importlib.import_module(name)
    target = getattr(module, "TARGETS", {}).get(profile, 2.25)
    rule = getattr(module, "RULES", {}).get(profile)
    return dict(maximum_positions=6, target_r=getattr(rule, "target_r", target))


def already_prepared(provenance, binding_hash, config, category):
    return bool(
        provenance
        and provenance.get("source_binding_sha256") == binding_hash
        and provenance.get("category") == category
        and canonical_json(provenance.get("original_config")) == canonical_json(config)
    )


def profile_config(category, name, binding, profile):
    if category in ("old-sources", "early-sources"):
        return binding["configs"][int(profile[1:]) - 1]
    if category == "search-sources":
        return binding["config"]
    return modern_config(name, profile)


def registered_books(case_root, bars, spec, only=None, existing=None):
    existing = existing or {}
    events = None
    for category in ("sources", "old-sources", "early-sources", "search-sources"):
        for source_dir in sorted((Path(case_root) / category).glob("*")):
            name = source_dir.name
            if only and name not in only:
                continue
            binding_path = source_dir / "adapter-binding.json"
            if not binding_path.exists():
                continue
            binding = json.loads(binding_path.read_text())
            gate = source_gate(binding, digest(binding_path))
            path = source_dir / "sources.json.gz"
            assert digest(path) == binding["source_sha256"]
            if category in ("sources", "old-sources"):
                assert digest(Path("scripts", name + ".py")) == binding["runner_sha256"]
            else:
                assert (
                    digest(
                        binding.get(
                            "declaration", str(Path("reports/nas100", name, "search_space.json"))
                        )
                    )
                    == binding["declaration_sha256"]
                )
            binding_hash = digest(binding_path)
            published = [
                key
                for key, value in binding["profiles"].items()
                if category != "search-sources"
                or value["status"] == "REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED"
            ]
            if published and all(
                already_prepared(
                    existing.get(name + ":" + profile),
                    binding_hash,
                    profile_config(category, name, binding, profile),
                    category,
                )
                for profile in published
            ):
                print(
                    f"SKIP registered {Path(case_root).name}/{name}: {len(published)} origins",
                    flush=True,
                )
                continue
            if events is None:
                events = structure_events(bars, spec)
            preparer = ProfilePreparer(bars, spec, events)
            for profile, raw in iter_profiles(path):
                config = profile_config(category, name, binding, profile)
                if already_prepared(
                    existing.get(name + ":" + profile), binding_hash, config, category
                ):
                    continue
                minute_mode = None
                if name == "run_minute_pullback" and profile != "S04":
                    minute_mode = "market" if profile == "M01" else "pullback"
                prepared, adaptations = preparer.prepare(raw, config.get("buffer_atr", 0.05))
                book = book_identity(prepared, config, minute_mode)
                provenance = dict(
                    origin=name + ":" + profile,
                    category=category,
                    source_binding_sha256=digest(binding_path),
                    original_source_sha256=binding["source_sha256"],
                    source_adapter_sha256=binding.get("generator_sha256"),
                    generation_provenance=gate,
                    adaptations=adaptations,
                    original_config=config,
                    manager_adaptations=[
                        "current regional one-fill locks required for every control",
                        "all prior exit/manager policies normalized to permanent fixed TP "
                        "and liquidity BE",
                    ],
                    registry_sha256=REGISTRY_SHA256,
                    preparation_utility_sha256=PREPARATION_SHA256,
                )
                yield book, prepared, config, minute_mode, provenance
