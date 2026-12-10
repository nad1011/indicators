"""Earlier source declarations and structural/reclaim books outside modern overview."""

import gzip
import json
from dataclasses import replace
from pathlib import Path

from cross_asset_strategy_catalog import ROOT, digest

from indicators.domain import canonical_json
from indicators.regional_stop import RegionalRule, transform
from indicators.research_search import CandleSeries

GENERATOR_SHA256 = digest(__file__)
FAMILIES = (
    "h1-m5-daily-three-capacity",
    "h1-m5-daily-three-capacity-v2",
    "h1-m5-daily-three",
    "h1-m5-daily-three-management",
    "regional-stop",
    "stop-risk-reclaim",
    "h1-session-continuity",
)


def protective_transform(setup, bars, spec, rule):
    child = transform(setup, bars, spec, rule)
    pullback = setup.details["stop_regions"].get("pullback")
    if pullback and rule.mode == "union":
        if pullback["known_at"] > setup.inversion_time:
            raise ValueError("future pullback region rejected")
        region = child.details["stop_regions"]["regional"]
        region = region | dict(
            low=min(region["low"], pullback["low"]), high=max(region["high"], pullback["high"])
        )
        evidence = child.details["regional_evidence"]
        evidence = evidence | dict(
            components=evidence["components"] + [dict(name="pullback", **pullback)]
        )
        child = replace(
            child,
            details=child.details
            | dict(
                stop_regions=child.details["stop_regions"] | dict(regional=region),
                regional_evidence=evidence,
            ),
        )
    return child


def generate_early_case(asset, mode, only=None):
    from run_cross_asset_all_strategies import START, dump, load_case

    from indicators import h1_m5_structure, h1_m5_structure_v2, h1_session_continuity
    from indicators.h1_m5_limit_entry import ContextTimeline
    from indicators.h1_m5_reclaim_confirmation import ReclaimRule, confirmation

    streams, spec, _, end, binding = load_case(asset, mode)
    bars, h1 = streams["M5"], streams["H1"]
    series = CandleSeries(bars)
    memo = {}

    def scanned(model, rule):
        token = model, canonical_json(rule)
        if token not in memo:
            module = dict(
                v1=h1_m5_structure, v2=h1_m5_structure_v2, continuity=h1_session_continuity
            )[model]
            memo[token] = module.scan(bars, h1, spec, module.SignalRule(**rule))
        return memo[token]

    capacity_rules = {}
    for family, model in [
        ("h1-m5-daily-three-capacity", "v1"),
        ("h1-m5-daily-three-capacity-v2", "v2"),
    ]:
        for cfg in json.loads(Path("reports/nas100", family, "declaration.json").read_text())[
            "configurations"
        ]:
            capacity_rules[cfg["id"]] = model, cfg["rule"]
    source_ids = dict(
        slow24="7a183f329a5e0c7d6514f196",
        fast8="75bae56dceae990d78a390a7",
        fast24="e46be8e94644d9ecb4d803ab",
        frozen_fast24="e46be8e94644d9ecb4d803ab",
    )
    for family in FAMILIES:
        if only and family not in only:
            continue
        out = ROOT / asset / mode / "early-sources" / family
        out.mkdir(parents=True, exist_ok=True)
        origin = Path("reports/nas100", family, "declaration.json")
        manifest = out / "adapter-binding.json"
        if manifest.exists():
            saved = json.loads(manifest.read_text())
            if saved["generator_sha256"] == GENERATOR_SHA256:
                assert saved["input_sha256"] == binding["database_sha256"]
                assert saved["declaration_sha256"] == digest(origin)
                assert saved["source_sha256"] == digest(out / "sources.json.gz")
                continue
            import shutil

            archived = (
                ROOT
                / asset
                / mode
                / "source-errors-archived"
                / "early-adapter-versions"
                / f"{family}-{digest(manifest)[:12]}"
            )
            assert (
                ROOT.resolve() in out.resolve().parents
                and ROOT.resolve() in archived.resolve().parents
            )
            archived.parent.mkdir(parents=True, exist_ok=True)
            assert not archived.exists()
            shutil.move(out, archived)
            out.mkdir()
        declaration = json.loads(origin.read_text())
        profiles, configs, rejections = {}, declaration["configurations"], {}
        for index, cfg in enumerate(configs):
            key = f"D{index + 1:03d}"
            if "rule" in cfg:
                model = "v1" if family.endswith("-capacity") else "v2"
                data = scanned(model, cfg["rule"])
            elif cfg.get("source") == "continuity_fast24":
                data = scanned("continuity", dict(h1_pivot_width=1, h1_hours=24))
            else:
                source_id = cfg.get("source_id", source_ids.get(cfg.get("source")))
                model, rule = capacity_rules[source_id]
                data = scanned(model, rule)
            selected = [s for s in data["setups"] if START <= s.inversion_time < end]
            mode_entry = cfg.get("entry_mode", "direct")
            if mode_entry != "direct":
                timeline = ContextTimeline(data["context_events"])
                decisions = [
                    confirmation(
                        s, series, timeline, spec, ReclaimRule(mode_entry, cfg["expiry_bars"])
                    )
                    for s in selected
                ]
                candidates = sorted(
                    [d["setup"] for d in decisions if d["status"] == "confirmed"],
                    key=lambda s: (
                        s.inversion_time,
                        s.details["parent_inversion_time"],
                        s.details["parent_setup_id"],
                    ),
                )
                selected, used = [], set()
                for setup in candidates:
                    if setup.inversion_time not in used:
                        used.add(setup.inversion_time)
                        if START <= setup.inversion_time < end:
                            selected.append(setup)
                rejections[key] = [
                    dict(parent=d["parent_setup_id"], status=d["status"])
                    for d in decisions
                    if d["status"] != "confirmed"
                ]
            regional = RegionalRule(
                cfg.get("regional_mode", "union"),
                cfg.get("lookback", 6),
                cfg.get("buffer_atr", 0.05),
            )
            children = []
            for setup in selected:
                try:
                    children.append(protective_transform(setup, bars, spec, regional))
                except ValueError as exc:
                    rejections.setdefault(key, []).append(
                        dict(parent=setup.setup_id, reason=str(exc))
                    )
            profiles[key] = children
            print(f"EARLY {asset}/{mode}/{family}/{key}: {len(children)}", flush=True)
        path = out / "sources.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(profiles))
        with gzip.open(out / "rejections.json.gz", "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(rejections))
        dump(
            out / "adapter-binding.json",
            dict(
                runner="early:" + family,
                generator_sha256=GENERATOR_SHA256,
                declaration=str(origin),
                declaration_sha256=digest(origin),
                configs=configs,
                input_sha256=binding["database_sha256"],
                source_sha256=digest(path),
                profiles={k: len(v) for k, v in profiles.items()},
                rejections_sha256=digest(out / "rejections.json.gz"),
                manager_adaptation="structural union for earlier single-anchor stops; fixed TP/liquidity BE/locks",
                original_source_only=family in FAMILIES[:2],
            ),
        )
