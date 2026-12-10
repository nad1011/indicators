"""Causal transferred rankers. Labels use only native costs and fixed2.25 liquidity management."""

import math
from datetime import timedelta

import pandas as pd
from cross_asset_accounts import financing_scope, native_margin

from indicators.domain import canonical_json
from indicators.fixed_liquidity_management import manage
from indicators.fixed_structure_account import initialize
from indicators.h1_m5_management import process_bar
from indicators.research import Costs
from indicators.temporal_tiers import fit_temporal_ridge, forecast_tier


def evaluation_start(origin, start):
    months = 12 if origin == "direct-ifvg-temporal-quality" else 18
    return (pd.Timestamp(start) + pd.DateOffset(months=months)).to_pydatetime()


def forecast_passes(identity, forecast):
    if "expected_r_threshold" in identity:
        limit = identity["expected_r_threshold"]
        return limit is None or forecast["predicted_r"] >= limit
    choice = identity.get("selection_rule", "all")
    if choice == "all":
        return True
    if choice == "A_plus":
        return forecast["calibrated_tier"] in ("A", "S")
    if choice == "B_plus":
        return forecast["calibrated_tier"] in ("B", "A", "S")
    if choice == "S_only":
        return forecast["calibrated_tier"] == "S"
    if choice not in ("r0", "r01", "r02"):
        raise ValueError("unknown original learned selection rule: " + choice)
    return forecast["predicted_r"] >= dict(r0=0, r01=0.1, r02=0.2)[choice]


def opportunity_label(setup, series, spec, costs, swap, margin_rate, end):
    """One independent opportunity; no target changes or artificial deadline exits."""
    i = series.by_close.get(setup.inversion_time)
    if (
        i is None
        or i + 1 >= len(series.bars)
        or series.bars[i + 1].open_time != setup.inversion_time
    ):
        raise ValueError("no contiguous opening quote for label")
    first = series.bars[i + 1]
    state = initialize(setup, first, spec, costs, swap, target_r=2.25, stop_mode="regional")
    state["entry_index"] = i + 1
    risk = state["budget_points"] * spec.money_per_point
    lots = math.floor(min(spec.volume_max, 100 / risk) / spec.volume_step) * spec.volume_step
    if (
        lots < spec.volume_min
        or native_margin([], lots, state["sign"], first, spec, margin_rate) > 10000
    ):
        raise ValueError("native label lot/margin admission")
    deadline = min(first.open_time + timedelta(hours=24), end)
    for j in range(i + 1, len(series.bars)):
        bar = series.bars[j]
        if bar.close_time > deadline:
            break
        process_bar(state, bar, spec, gap=j > i + 1 and bool(series.unresolved[j]))
        if state["exit_time"] is not None:
            if state["uncertain"]:
                raise ValueError("uncertain opportunity label")
            return dict(
                setup_id=setup.setup_id,
                entry_time=first.open_time,
                exit_time=state["exit_time"],
                deadline=deadline,
                net_r=state["pnl_points"] * lots * spec.money_per_point / 100,
                outcome_uncertain=False,
            )
        manage(state, series, j, spec, "none", False)
    raise ValueError("opportunity not closed within original24h label horizon")


class LearnedSources:
    def __init__(self, source):
        self.source = source
        self.cache = {}
        self.audits = {}
        self.labels = {}

    def predictions(self, origin, identity, declaration):
        from cross_asset_search_sources import structural_source

        from indicators.context_tiers import entry_context
        from indicators.direct_ifvg_quality import entry_features as direct_features
        from indicators.direct_ifvg_temporal import quarterly_boundaries
        from indicators.stop_architecture import StopRule, transform
        from indicators.tier_calibration import entry_features

        direct = origin == "direct-ifvg-temporal-quality"
        schema = identity.get("schema", "base")
        rule = identity.get(
            "stop_rule", dict(mode="structural", multiple=1, buffer_atr=0, lookback=3)
        )
        key = canonical_json(
            dict(
                direct=direct,
                schema=schema,
                rule=rule,
                months=identity["training_months"],
                penalty=identity["penalty"],
                origin=origin,
                evaluation_start=evaluation_start(origin, self.source.start),
                minimum_training=declaration.get("minimum_training") or 100,
                embargo_hours=declaration.get("embargo_hours") or 24,
            )
        )
        if key in self.cache:
            return self.cache[key]
        source = self.source
        raw = source.source("ifvg_observation" if direct else "sweep_mss_ifvg")
        rows, records, denied = [], [], []
        costs = Costs(
            source.spec.symbol.lower() + "_native_historical_spread", use_historical_spread=True
        )
        with financing_scope(source.asset):
            for parent in raw:
                try:
                    shaped = transform(parent, source.series, source.spec, StopRule(**rule))
                    features = (
                        direct_features(shaped, source.series, source.spec)
                        if direct
                        else (
                            entry_context(shaped, source.series, source.spec, schema)
                            if schema != "base"
                            else entry_features(shaped, source.series, source.spec)
                        )
                    )
                    records.append(
                        dict(
                            setup_id=parent.setup_id,
                            signal_time=parent.inversion_time,
                            features=features,
                        )
                    )
                    label_key = canonical_json(dict(direct=direct, rule=rule, id=parent.setup_id))
                    if label_key not in self.labels:
                        try:
                            funded = structural_source(shaped, source.bars, source.spec, rule)
                            label = opportunity_label(
                                funded,
                                source.series,
                                source.spec,
                                costs,
                                source.swap,
                                0.5 if source.asset == "btcusd" else 0.04,
                                source.end,
                            )
                            self.labels[label_key] = label
                        except ValueError as exc:
                            self.labels[label_key] = str(exc)
                    label = self.labels[label_key]
                    if isinstance(label, str):
                        raise ValueError(label)
                    rows.append(label | dict(features=features))
                except (ValueError, KeyError) as exc:
                    denied.append(
                        dict(id=parent.setup_id, stage="feature_or_label", reason=str(exc))
                    )
        left = evaluation_start(origin, source.start)
        if direct:
            boundaries = quarterly_boundaries(left, source.end)
        else:
            boundaries = [
                d.to_pydatetime()
                for d in pd.date_range(left, source.end, freq=pd.DateOffset(months=3))
            ]
            if boundaries and boundaries[-1] != source.end:
                boundaries.append(source.end)
        forecasts, models = {}, []
        for left, right in zip(boundaries, boundaries[1:], strict=False):
            # A rolling12month model never receives a shorter available history.
            months = identity["training_months"]
            if months and pd.Timestamp(left) - pd.DateOffset(months=months) < pd.Timestamp(
                source.start
            ):
                denied.append(
                    dict(time=left, stage="fit", reason="full original training window unavailable")
                )
                continue
            try:
                model = fit_temporal_ridge(
                    rows,
                    left,
                    identity["penalty"],
                    months,
                    minimum_training=declaration.get("minimum_training") or 100,
                    embargo_hours=declaration.get("embargo_hours") or 24,
                )
            except ValueError as exc:
                denied.append(dict(time=left, stage="fit", reason=str(exc)))
                continue
            models.append(model)
            for record in records:
                if left <= record["signal_time"] < right:
                    forecasts[record["setup_id"]] = forecast_tier(model, record["features"])
        self.cache[key] = forecasts
        self.audits[key] = dict(
            origin=origin,
            identity=identity,
            labels=rows,
            models=models,
            forecasts=forecasts,
            rejections=denied,
            evaluation_start=evaluation_start(origin, source.start),
            adaptation="original warmup/schema/ridge/selection; native base-cost fixed2.25 structural/liquidity labels; no stress, extensions, partials or deadline exit",
        )
        print(
            f"LEARNED {source.asset} {origin}/{schema}: {len(rows)} labels {len(models)} models {len(forecasts)} forecasts",
            flush=True,
        )
        return forecasts
