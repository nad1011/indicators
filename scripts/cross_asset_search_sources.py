"""Transfer archived executed entry grids; no new thresholds or exit searches."""

import gzip
import json
from bisect import bisect_right
from dataclasses import replace
from pathlib import Path

from cross_asset_strategy_catalog import digest

from indicators.domain import StrategyConfig, canonical_json
from indicators.h1_m5_management import rounded
from indicators.research_search import Candidate, CandleSeries, matches

GENERATOR_SHA256 = digest(__file__)
MAP = Path(
    "reports/cross-asset/all-strategies-20261013-review/executed-search-entry-identity-map.json"
)


def entry_status(identity):
    filters = identity.get("filter", identity)
    if filters.get("smt") == "divergent":
        return "UNAVAILABLE_SMT_PEER"
    if (identity.get("training_months") or 0) >= 24:
        return "INSUFFICIENT_TRAINING_WINDOW"
    return "TRANSFERABLE"


def structural_source(setup, bars, spec, rule=None):
    """Funding stop covers actual original gap/sweep leg, irrespective of old percent/ATR SL."""
    rule = rule or dict(mode="structural", multiple=1, buffer_atr=0, lookback=3)
    i = bisect_right(bars, setup.inversion_time, key=lambda b: b.close_time) - 1
    assert i >= 0 and bars[i].close_time == setup.inversion_time
    region = {}
    if setup.fvg_time and setup.zone_low is not None and setup.zone_high is not None:
        region["ifvg"] = dict(low=setup.zone_low, high=setup.zone_high, known_at=setup.fvg_time)
    left_clock = min(t for t in (setup.sweep_time, setup.fvg_time, setup.inversion_time) if t)
    left = bisect_right(bars, left_clock, key=lambda b: b.close_time) - 1
    left = max(0, left)
    if rule["mode"] == "bars":
        left = min(left, max(0, i - rule["lookback"] + 1))
    window = bars[left : i + 1]
    # A whole observed leg cannot silently bridge an unobserved interval.
    if any(a.close_time != b.open_time for a, b in zip(window, window[1:], strict=False)):
        raise ValueError("noncontiguous original protection leg")
    region["sweep" if setup.sweep_time else "origin"] = dict(
        low=min(b.low for b in window),
        high=max(b.high for b in window),
        known_at=setup.inversion_time,
    )
    buffer = max(0.05, rule.get("buffer_atr", 0))
    union = dict(
        low=min(r["low"] for r in region.values()),
        high=max(r["high"] for r in region.values()),
        known_at=setup.inversion_time,
    )
    sign = 1 if setup.direction == "long" else -1
    atr = setup.details["atr_inversion"]
    if atr is None or atr <= 0:
        raise ValueError("original ATR unavailable")
    stop = rounded(
        (union["low"] if sign == 1 else union["high"]) - sign * max(spec.tick_size, buffer * atr),
        spec.tick_size,
        sign == -1,
    )
    components = [dict(name=k, **r) for k, r in region.items()]
    return replace(
        setup,
        stop_loss=stop,
        details=setup.details
        | dict(
            stop_regions=region | dict(regional=union),
            region_buffer_atr=buffer,
            regional_evidence=dict(
                components=components, mode="observed_original_source_leg", original_atr=atr
            ),
            execution_rule=dict(cash_only=False),
            execution_priority=setup.details.get("source_ordinal", setup.setup_id),
            legacy_stop_adaptation=dict(
                original_rule=rule,
                original_stop=setup.stop_loss,
                funding="observed gap/sweep-to-confirmation union plus tick/ATR buffer",
            ),
        ),
    )


class SearchSources:
    def __init__(self, bars, h1, spec, start, end, *, asset=None, swap=None):
        self.bars, self.h1, self.spec, self.start, self.end = bars, h1, spec, start, end
        self.series = CandleSeries(bars)
        self.memo = {}
        self.asset, self.swap = asset, swap
        from cross_asset_learned_sources import LearnedSources

        self.learned = LearnedSources(self)

    def source(self, family="sweep_mss_ifvg", definition=None):
        from indicators.direct_ifvg_context import annotate
        from indicators.research import ifvg_control
        from indicators.strategy_core import replay

        key = family, definition
        if key not in self.memo:
            if family == "ifvg_observation":
                result = annotate(ifvg_control(self.bars), self.bars, self.h1, self.spec)
            else:
                if definition:
                    from run_signal_architecture_search import definitions

                    cfg = definitions()[definition]
                else:
                    cfg = StrategyConfig(threshold=0)
                result = replay(self.bars, self.h1, [], [], cfg, self.spec)
            self.memo[key] = [
                replace(s, details=s.details | dict(source_ordinal=f"{i:09d}"))
                for i, s in enumerate(result)
                if self.start <= s.inversion_time < self.end
            ]
            print(f"REGENERATED search {family}/{definition}: {len(self.memo[key])}", flush=True)
        return self.memo[key]

    def static(self, origin, identity, declaration):
        from run_component_selection_search import universes

        from indicators.component_selection import ComponentGate
        from indicators.component_selection import snapshot as components
        from indicators.direct_ifvg_context import features, permits
        from indicators.entry_confirmation import EntryRule, confirm
        from indicators.entry_economics import EconomicsGate
        from indicators.entry_economics import snapshot as economics
        from indicators.intraday_gate import in_window
        from indicators.stop_architecture import StopRule, transform

        status = entry_status(identity)
        if status != "TRANSFERABLE":
            return [], [], status
        predictions = (
            self.learned.predictions(origin, identity, declaration)
            if "training_months" in identity
            else None
        )
        filt = identity.get("filter", {})
        if not filt and "family" in identity:
            filt = {
                k: identity[k]
                for k in ("family", "threshold", "session", "direction", "h1", "smt")
                if k in identity
            }
        if "h1" in identity:
            filt = filt | dict(h1=identity["h1"])
        direct = origin.startswith("direct-ifvg") or origin in (
            "confirmed-tp2-daytrade",
            "supported-tp2-fixed-floor",
        )
        if direct:
            filt = dict(family="ifvg_observation", h1=identity.get("h1", "any"))
        universe = identity.get("universe")
        windows = declaration.get("windows", {})
        window = windows.get(identity.get("window")) if isinstance(windows, dict) else None
        if universe:
            if universe in universes():
                u = universes()[universe]
            else:
                u = declaration["universes"][universe]
            window, filt = u["window"], dict(h1=u["h1"])
        if "threshold" in identity and identity["threshold"] is not None:
            filt["threshold"] = identity["threshold"]
        rule = identity.get(
            "stop_rule", dict(mode="structural", multiple=1, buffer_atr=0, lookback=3)
        )
        entry = identity.get("entry_rule", dict(mode="immediate"))
        if isinstance(entry, str):
            entry = dict(mode=entry)
        gate = identity.get("economics_gate")
        if origin == "entry-economics":
            gate = identity.get("gate")
        body = identity.get("body_rule", identity.get("rule", "none"))
        result, rejected = [], []
        for setup in self.source(filt.get("family", "sweep_mss_ifvg"), identity.get("definition")):
            if not matches(setup, Candidate(**filt)):
                rejected.append(dict(id=setup.setup_id, reason="original_filter"))
                continue
            if window and not in_window(setup.inversion_time, window):
                rejected.append(dict(id=setup.setup_id, reason="original_entry_window"))
                continue
            if direct and not permits(body, features(setup, self.series)):
                rejected.append(dict(id=setup.setup_id, reason="original_body_rule"))
                continue
            if universe and not ComponentGate(
                tuple((identity.get("gate") or {}).get("atoms", ()))
            ).allows(components(setup)):
                rejected.append(dict(id=setup.setup_id, reason="original_component_gate"))
                continue
            if predictions is not None:
                from cross_asset_learned_sources import forecast_passes

                forecast = predictions.get(setup.setup_id)
                if forecast is None or not forecast_passes(identity, forecast):
                    rejected.append(
                        dict(
                            id=setup.setup_id,
                            reason="forecast_unavailable"
                            if forecast is None
                            else "original_forecast_gate",
                        )
                    )
                    continue
            try:
                shaped = transform(setup, self.series, self.spec, StopRule(**rule))
                decision = confirm(shaped, self.series, EntryRule(**entry))
                if not decision["allowed"]:
                    rejected.append(dict(id=setup.setup_id, reason=decision["reason"]))
                    continue
                child = decision["setup"]
                if window and not in_window(child.inversion_time, window):
                    rejected.append(dict(id=setup.setup_id, reason="confirmation_entry_window"))
                    continue
                if gate:
                    if direct:
                        from indicators.direct_ifvg_economics import decision as economics_decision
                        from indicators.direct_ifvg_economics import snapshot_known

                        values, cause = snapshot_known(shaped, self.series, self.spec)
                        allowed = economics_decision(EconomicsGate(**gate), values, cause)[
                            "allowed"
                        ]
                    else:
                        allowed = EconomicsGate(**gate).allow(
                            economics(shaped, self.series, self.spec)
                        )["allowed"]
                    if not allowed:
                        rejected.append(dict(id=setup.setup_id, reason="original_economics_gate"))
                        continue
                # Original rule still governs entry permissions. Structural union governs actual funding.
                child = replace(
                    child, details=child.details | dict(original_signal_time=setup.inversion_time)
                )
                result.append(structural_source(child, self.bars, self.spec, rule))
            except ValueError as exc:
                rejected.append(dict(id=setup.setup_id, reason=str(exc)))
        return result, rejected, "REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED"


def generate_search_case(asset, mode, only=None):
    from cross_asset_strategy_catalog import ROOT
    from run_cross_asset_all_strategies import START, dump, load_case

    streams, spec, _, end, binding = load_case(asset, mode)
    calibration = json.loads(
        Path(f"reports/{asset}/az03-validation-20261013/contract-snapshot.json").read_text()
    )["calibration"]
    swap = dict(
        long=calibration["long_points_per_day"],
        short=calibration["short_points_per_day"],
        triple_weekday=calibration["triple_weekday"],
    )
    sources = SearchSources(streams["M5"], streams["H1"], spec, START, end, asset=asset, swap=swap)
    for record in json.loads(MAP.read_text()):
        origin = record["origin"]
        if only and origin not in only:
            continue
        out = ROOT / asset / mode / "search-sources" / origin
        out.mkdir(parents=True, exist_ok=True)
        manifest = out / "adapter-binding.json"
        if manifest.exists():
            saved = json.loads(manifest.read_text())
            if saved.get("generator_sha256") == GENERATOR_SHA256 and saved.get(
                "learned_adapter_sha256"
            ) == digest("scripts/cross_asset_learned_sources.py"):
                assert saved["input_sha256"] == binding["database_sha256"]
                assert saved["source_sha256"] == digest(out / "sources.json.gz")
                assert saved["catalog_sha256"] == digest(MAP)
                assert saved["declaration_sha256"] == digest(record["declaration"])
                print(f"SKIP search {asset}/{mode}/{origin}", flush=True)
                continue
            # Source-only revisions are preserved; no completed financial book is overwritten.
            import shutil

            archived = (
                ROOT
                / asset
                / mode
                / "source-errors-archived"
                / "search-adapter-versions"
                / f"{origin}-{digest(manifest)[:12]}"
            )
            assert (
                ROOT.resolve() in out.resolve().parents
                and ROOT.resolve() in archived.resolve().parents
            )
            archived.parent.mkdir(parents=True, exist_ok=True)
            assert not archived.exists()
            shutil.move(out, archived)
            out.mkdir()
        declaration = json.loads(Path(record["declaration"]).read_text())
        profiles, statuses, rejected = {}, {}, {}
        for index, identity in enumerate(record["identities"]):
            key = f"G{index + 1:04d}"
            profile, denied, status = sources.static(origin, identity, declaration)
            statuses[key] = dict(status=status, identity=identity, count=len(profile))
            if status == "REGENERATED_ENTRY_STRUCTURAL_MANAGER_ADAPTED":
                profiles[key] = profile
            if denied:
                rejected[key] = denied
        path = out / "sources.json.gz"
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(profiles))
        with gzip.open(out / "rejections.json.gz", "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(rejected))
        with gzip.open(out / "learned-audit.json.gz", "wt", encoding="utf-8") as stream:
            stream.write(canonical_json(sources.learned.audits))
        dump(
            manifest,
            dict(
                runner="search:" + origin,
                generator_sha256=GENERATOR_SHA256,
                catalog_sha256=digest(MAP),
                declaration_sha256=digest(record["declaration"]),
                declaration=record["declaration"],
                input_sha256=binding["database_sha256"],
                source_sha256=digest(path),
                execution_evidence=record["execution_evidence"],
                executed_rows=record["executed_rows"],
                profiles=statuses,
                status=record["status"],
                manager_adaptation=True,
                learned_adapter_sha256=digest("scripts/cross_asset_learned_sources.py"),
                rejections_sha256=digest(out / "rejections.json.gz"),
                learned_audit_sha256=digest(out / "learned-audit.json.gz"),
                entry_economics_assumption="original4absolute pricepoints plus lagged native spread; uncalibrated archived entry filter only; actual account native base costs",
                permissions_geometry="original stop rule for confirmation/economics/features; observed full regional union for funding",
                peer_assumption="no SMT peer; divergent unavailable; other scored sources recomputed without peer bonus",
                config=dict(maximum_positions=1, target_r=2.25),
            ),
        )
        print(
            f"COMPLETE search {asset}/{mode}/{origin}: {len(profiles)} entry variants", flush=True
        )
