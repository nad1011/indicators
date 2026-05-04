from __future__ import annotations

import pandas as pd

from indicators.fvg import build_fvg_trade_setups, detect_fvg_zones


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


def test_builds_fvg_pullback_trade_plan() -> None:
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

    assert len(setups) == 1
    setup = setups.iloc[0]
    assert setup["case"] == "fvg_pullback"
    assert setup["side"] == "long"
    assert setup["entry"] == 11.2
    assert setup["stop_loss"] < 10.0
    assert setup["take_profit"] > setup["entry"]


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
    assert setup["entry"] == 9.7
    assert setup["stop_loss"] > 11.0
    assert setup["take_profit"] < setup["entry"]
