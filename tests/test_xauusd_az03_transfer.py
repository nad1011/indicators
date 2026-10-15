"""Clock hypotheses and monthly measurement guardrails for unchanged AZ03."""

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pytest

from indicators.domain import Candle
from indicators.monthly_reset import month_windows
from indicators.research_search import CandleSeries

module_spec = importlib.util.spec_from_file_location(
    "xau_transfer", Path("scripts/run_xauusd_az03_transfer.py")
)
transfer = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(transfer)


@pytest.mark.parametrize(
    "raw,ny_expected,eet_expected",
    [
        ("2025-01-10T15:00:00+00:00", 13, 13),
        ("2025-07-10T15:00:00+00:00", 12, 12),
        ("2025-03-14T15:00:00+00:00", 12, 13),
        ("2025-10-31T15:00:00+00:00", 12, 13),
    ],
)
def test_clock_hypotheses_include_us_europe_mismatch(raw, ny_expected, eet_expected):
    stamp = datetime.fromisoformat(raw)
    assert transfer.assumed_utc(stamp, "NY7").hour == ny_expected
    assert transfer.assumed_utc(stamp, "EET").hour == eet_expected
    assert stamp.hour == 15


def test_unobserved_dst_times_and_unknown_hypotheses_are_rejected():
    with pytest.raises(ValueError, match="DST"):
        transfer.assumed_utc(datetime(2025, 3, 30, 3, 30, tzinfo=UTC), "EET")
    with pytest.raises(ValueError, match="DST"):
        transfer.assumed_utc(datetime(2025, 10, 26, 3, 30, tzinfo=UTC), "EET")
    with pytest.raises(ValueError):
        transfer.assumed_utc(datetime(2025, 1, 1, tzinfo=UTC), "best_profit")


def test_derived_bars_keep_prices_spread_and_quality_lineage():
    raw = Candle(
        "XAUUSD",
        "M5",
        datetime(2025, 3, 14, 15, tzinfo=UTC),
        2900,
        2902,
        2899,
        2901,
        volume=123,
        spread=51,
    )
    derived = transfer.derive_bar(raw, "NY7")
    assert derived.open_time == datetime(2025, 3, 14, 12, tzinfo=UTC)
    for field in ("open", "high", "low", "close", "volume", "spread"):
        assert getattr(raw, field) == getattr(derived, field)
    flag = dict(
        timeframe="M5",
        time=int(raw.open_time.timestamp()),
        status="missing_minutes",
        reconciliation=dict(
            status="missing_minutes", missing_times=[int(raw.open_time.timestamp()) + 60]
        ),
    )
    converted = transfer.derive_quality(flag, "NY7")
    assert converted["raw_time"] == flag["time"]
    assert converted["time"] == int(derived.open_time.timestamp())
    assert converted["reconciliation"]["missing_times"] == [converted["time"] + 60]
    assert flag["time"] == int(raw.open_time.timestamp())


def test_month_view_preserves_causal_calendar_and_full_new_york_boundaries():
    bars = [
        Candle(
            "XAUUSD",
            "M5",
            datetime(2025, 1, 1, hour, tzinfo=UTC),
            2900,
            2902,
            2899,
            2901,
            spread=51,
        )
        for hour in range(12)
    ]
    series = CandleSeries(bars)
    window = month_windows(
        datetime(2025, 1, 1, 5, tzinfo=UTC), datetime(2025, 2, 1, 5, tzinfo=UTC)
    )[0]
    assert window["partial_month"] is False
    view = transfer.month_view(series, window)
    assert list(view.unresolved) == list(series.unresolved)
    assert view.schedules == series.schedules


def test_winrate_excludes_unresolved_and_partial_month_trades():
    months = [
        dict(
            partial_month=False,
            net_account_r=2,
            entries=3,
            month="2025-01",
            positive=1,
            observed_weekdays=20,
            zero_entry_days=17,
        ),
        dict(
            partial_month=True,
            net_account_r=50,
            entries=1,
            month="2025-02",
            positive=1,
            observed_weekdays=1,
            zero_entry_days=0,
        ),
    ]
    trades = [
        dict(partial_month=False, exit_time="2025-01-02", pnl_money=100),
        dict(partial_month=False, exit_time="2025-01-03", pnl_money=-50),
        dict(partial_month=False, exit_time=None, pnl_money=None),
        dict(partial_month=True, exit_time="2025-02-01", pnl_money=5000),
    ]
    result = transfer.aggregate(months, trades)
    assert result["net_win_rate"] == 0.5
    assert result["mean_monthly_r"] == 2
    assert result["mean_monthly_entries"] == 3
