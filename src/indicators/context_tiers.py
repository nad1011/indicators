"""Entry-context research features and label-independent quarterly forecasts."""

import math
from zoneinfo import ZoneInfo

import numpy as np

from indicators.domain import utc
from indicators.temporal_tiers import forecast_tier
from indicators.tier_calibration import entry_features

SCHEMAS = ("base", "geometry", "regime", "combined")


def entry_context(setup, series, spec, schema):
    """Read only completed candles and next opening bid, never opening OHLC/spread."""
    if schema not in SCHEMAS:
        raise ValueError("unknown context feature schema")
    features = entry_features(setup, series, spec)
    if schema == "base":
        return features
    i = series.by_close[setup.inversion_time]
    if i < 72:
        raise ValueError("72 closed-bar context warmup required")
    sign = 1 if setup.direction == "long" else -1
    atr = setup.details["atr_inversion"]
    prior = series.bars[i]
    geometry = {}
    if schema in ("geometry", "combined"):
        event_times = [setup.sweep_time, setup.mss_time, setup.fvg_time]
        if any(t is None or utc(t) > setup.inversion_time for t in event_times):
            raise ValueError("setup timestamps not available at signal")
        if setup.sweep_time > setup.mss_time:
            raise ValueError("MSS must follow sweep")
        sweep_index = series.by_close.get(setup.sweep_time)
        mss_index = series.by_close.get(setup.mss_time)
        levels = setup.details.get("swept_levels", [])
        structure = setup.details.get("frozen_structure")
        if sweep_index is None or mss_index is None or not levels or not structure:
            raise ValueError("closed sweep/MSS structure not available")
        if any(utc(level["confirmed_at"]) > setup.sweep_time for level in levels) or (
            utc(structure["confirmed_at"]) > setup.mss_time
        ):
            raise ValueError("level was not available at its decision")
        if setup.zone_low is None or setup.zone_high is None or setup.zone_high < setup.zone_low:
            raise ValueError("finite IFVG geometry required")
        sweep, mss = series.bars[sweep_index], series.bars[mss_index]
        penetration = max(
            (level["price"] - sweep.low if sign == 1 else sweep.high - level["price"])
            for level in levels
        )
        width = prior.high - prior.low
        geometry = dict(
            sweep_depth_atr=penetration / atr,
            mss_body_atr=abs(mss.close - mss.open) / atr,
            mss_break_atr=sign * (mss.close - structure["price"]) / atr,
            zone_width_atr=(setup.zone_high - setup.zone_low) / atr,
            inversion_body_atr=sign * (prior.close - prior.open) / atr,
            inversion_close_location=(
                prior.close - prior.low if sign == 1 else prior.high - prior.close
            )
            / width
            if width > 0
            else 0.5,
            opening_zone_distance_atr=sign
            * (series.bars[i + 1].open - (setup.zone_low + setup.zone_high) / 2)
            / atr,
            sequence_age_log=math.log1p(
                (setup.inversion_time - setup.sweep_time).total_seconds() / 300
            ),
            zone_age_log=math.log1p((setup.inversion_time - setup.fvg_time).total_seconds() / 300),
        )
        features.update(geometry)
    regime = {}
    if schema in ("regime", "combined"):
        window = series.bars[i - 72 : i + 1]
        true_ranges = np.array(
            [
                max(b.high - b.low, abs(b.high - a.close), abs(b.low - a.close))
                for a, b in zip(window, window[1:], strict=False)
            ]
        )
        average = float(true_ranges.mean())
        recent = np.array([b.close for b in window[-13:]])
        travel = float(np.abs(np.diff(recent)).sum())
        ny = setup.inversion_time.astimezone(ZoneInfo("America/New_York"))
        minute = ny.hour * 60 + ny.minute
        angle = 2 * math.pi * minute / 1440
        regime = dict(
            ny_clock_sin=math.sin(angle),
            ny_clock_cos=math.cos(angle),
            ny_cash=int(570 <= minute < 960),
            volatility_ratio=float(true_ranges[-12:].mean()) / average if average > 0 else 1,
            momentum12_atr=sign * (recent[-1] - recent[0]) / atr,
            momentum72_atr=sign * (window[-1].close - window[0].close) / atr,
            efficiency12=abs(recent[-1] - recent[0]) / travel if travel > 0 else 0,
        )
        features.update(regime)
    if schema == "combined":
        features.update(
            risk_squared=features["risk_atr"] ** 2,
            zone_width_squared=geometry["zone_width_atr"] ** 2,
            volatility_risk=regime["volatility_ratio"] * features["risk_atr"],
            aligned_momentum12=features["h1_aligned"] * regime["momentum12_atr"],
            cash_zone_width=regime["ny_cash"] * geometry["zone_width_atr"],
            cash_sweep_depth=regime["ny_cash"] * geometry["sweep_depth_atr"],
            aligned_mss_break=features["h1_aligned"] * geometry["mss_break_atr"],
        )
    if not all(math.isfinite(value) for value in features.values()):
        raise ValueError("finite context features required")
    return features


def forecast_context_window(model, setups, series, spec, start, end, schema, *, rejected=None):
    """Forecast all entry-available signals independently of later label availability."""
    result = {}
    for setup in setups:
        if not utc(start) <= setup.inversion_time < utc(end):
            continue
        try:
            features = entry_context(setup, series, spec, schema)
        except ValueError as error:
            if rejected is not None:
                rejected.append(
                    dict(
                        setup_id=setup.setup_id,
                        signal_time=setup.inversion_time,
                        reason="context_unavailable:" + str(error),
                    )
                )
            continue
        result[setup.setup_id] = forecast_tier(model, features) | dict(features=features)
    return result
