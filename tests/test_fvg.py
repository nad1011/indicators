from __future__ import annotations

import pandas as pd

from indicators.fvg import (
    FvgZone,
    build_fvg_trade_setups,
    detect_fvg_zones,
    higher_timeframe_bias,
    maybe_resolve_fvg,
)


def test_detects_bullish_fvg_zone() -> None:
    data = pd.DataFrame(
        {
            "Open": [9.0, 10.0, 11.0],
            "High": [10.0, 10.5, 12.0],
            "Low": [8.0, 9.5, 11.0],
            "Close": [9.5, 10.25, 11.75],
            "Volume": [100, 100, 100],
        },
        index=pd.date_range("2024-01-01", periods=3),
    )

    zones = detect_fvg_zones(data)

    assert len(zones) == 1
    assert zones.iloc[0]["direction"] == "bullish"
    assert zones.iloc[0]["zone_low"] == 10.0
    assert zones.iloc[0]["zone_high"] == 11.0


def test_detects_bearish_fvg_zone() -> None:
    data = pd.DataFrame(
        {
            "Open": [10.0, 9.0, 8.0],
            "High": [11.0, 9.5, 8.0],
            "Low": [9.0, 8.5, 7.0],
            "Close": [9.5, 8.75, 7.25],
            "Volume": [100, 100, 100],
        },
        index=pd.date_range("2024-01-01", periods=3),
    )

    zones = detect_fvg_zones(data)

    assert len(zones) == 1
    assert zones.iloc[0]["direction"] == "bearish"
    assert zones.iloc[0]["zone_low"] == 8.0
    assert zones.iloc[0]["zone_high"] == 9.0


def test_does_not_build_original_fvg_continuation_trade_plan() -> None:
    data = pd.DataFrame(
        {
            "Open": [9.0, 10.0, 11.0, 11.2],
            "High": [10.0, 10.5, 12.0, 11.5],
            "Low": [8.0, 9.5, 11.0, 10.6],
            "Close": [9.5, 10.25, 11.75, 11.2],
            "Volume": [100, 100, 100, 100],
        },
        index=pd.date_range("2024-01-01", periods=4),
    )

    setups = build_fvg_trade_setups(data, risk_reward=2.0, stop_buffer_atr=0.0)

    assert setups.empty


def test_builds_ifvg_trade_plan_after_invalidation() -> None:
    data = pd.DataFrame(
        {
            "Open": [9.0, 10.0, 11.0, 9.8, 10.0],
            "High": [10.0, 10.5, 12.0, 10.2, 10.3],
            "Low": [8.0, 9.5, 11.0, 9.3, 9.4],
            "Close": [9.5, 10.25, 11.75, 9.6, 9.7],
            "Volume": [100, 100, 100, 100, 100],
        },
        index=pd.date_range("2024-01-01", periods=5),
    )

    setups = build_fvg_trade_setups(data, risk_reward=2.0, stop_buffer_atr=0.0)

    assert len(setups) == 1
    setup = setups.iloc[0]
    assert setup["case"] == "ifvg"
    assert setup["side"] == "short"
    assert setup["signal_at"] == data.index[3]
    assert setup["entry"] == 9.6
    assert setup["inverted_at"] == data.index[3]
    assert setup["stop_loss"] > 11.0
    assert setup["take_profit"] < setup["entry"]


def test_ifvg_plan_uses_structure_stop_and_liquidity_target() -> None:
    zone = FvgZone(
        direction="bearish",
        zone_low=10.0,
        zone_high=11.0,
        created_bar=2,
    )

    plan, updated_zone = maybe_resolve_fvg(
        zone,
        bar_index=3,
        high=11.4,
        low=10.8,
        close=11.2,
        atr=1.0,
        risk_reward=2.0,
        stop_buffer_atr=0.1,
        support_level=9.5,
        liquidity_target=15.0,
        min_structure_rr=1.2,
    )

    assert plan is not None
    assert plan.side == "long"
    assert plan.stop_loss < 9.5
    assert plan.take_profit == 15.0
    assert updated_zone is None


def test_ifvg_plan_falls_back_to_rr_when_liquidity_target_is_too_close() -> None:
    zone = FvgZone(
        direction="bullish",
        zone_low=10.0,
        zone_high=11.0,
        created_bar=2,
    )

    plan, _ = maybe_resolve_fvg(
        zone,
        bar_index=3,
        high=10.8,
        low=9.7,
        close=9.8,
        atr=1.0,
        risk_reward=2.0,
        stop_buffer_atr=0.1,
        resistance_level=11.5,
        liquidity_target=9.0,
        min_structure_rr=1.2,
    )

    assert plan is not None
    assert plan.side == "short"
    assert plan.take_profit < 9.0


def test_higher_timeframe_bias_tracks_trend() -> None:
    data = pd.DataFrame(
        {
            "Open": [100, 101, 102, 103, 104, 103, 102, 101, 100, 99, 98, 97],
            "High": [101, 102, 103, 104, 104, 103, 102, 101, 100, 99, 98, 97],
            "Low": [99, 100, 101, 102, 103, 102, 101, 100, 99, 98, 97, 96],
            "Close": [
                100.5,
                101.5,
                102.5,
                104.0,
                103.5,
                102.5,
                101.5,
                99.0,
                98.5,
                98.0,
                97.5,
                97.0,
            ],
            "Volume": [100] * 12,
        },
        index=pd.date_range("2024-01-01 00:15", periods=12, freq="15min"),
    )

    bias = higher_timeframe_bias(
        data["Open"], data["High"], data["Low"], data["Close"], ema_window=2
    )

    assert bias.iloc[3] == 1
    assert bias.iloc[7] == -1
    assert bias.iloc[-1] == -1


def test_bias_blocks_countertrend_setup() -> None:
    zone = FvgZone(
        direction="bullish",
        zone_low=10.0,
        zone_high=11.0,
        created_bar=2,
    )

    plan, updated_zone = maybe_resolve_fvg(
        zone,
        bar_index=3,
        high=10.8,
        low=9.7,
        close=9.8,
        atr=1.0,
        risk_reward=2.0,
        stop_buffer_atr=0.0,
        bias=1,
    )

    assert plan is None
    assert updated_zone is None

    plan, updated_zone = maybe_resolve_fvg(
        zone,
        bar_index=3,
        high=10.8,
        low=9.7,
        close=9.8,
        atr=1.0,
        risk_reward=2.0,
        stop_buffer_atr=0.0,
        bias=-1,
    )

    assert plan is not None
    assert plan.case == "ifvg"
    assert plan.side == "short"
    assert updated_zone is None
