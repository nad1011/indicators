from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest
from test_h1_m5_structure import candles

NOW = datetime(2026, 10, 14, 12, tzinfo=UTC)


class Pricing:
    ORDER_TYPE_BUY = 0
    ORDER_TYPE_SELL = 1

    def symbol_info(self, symbol):
        return NS(volume_min=0.01, volume_step=0.01, volume_max=500, trade_tick_size=0.01)

    def order_calc_profit(self, side, symbol, lots, entry, stop):
        return (stop - entry) * lots * (1 if side == 0 else -1)


@pytest.mark.parametrize("side,stop", [("long", 950), ("short", 1050)])
def test_cash_sizing_floors_including_cost_reserve(side, stop):
    from az03_mt5.risk import size_order

    result = size_order(Pricing(), "NAS100", side, 1000, stop, 7)
    assert result["volume"] == 1.75
    assert result["planned_risk"] == 99.75
    assert result["tp"] == (1112.5 if side == "long" else 887.5)


def test_min_lot_and_nonfinite_profit_reject():
    from az03_mt5.risk import size_order

    with pytest.raises(ValueError, match="minimum"):
        size_order(Pricing(), "NAS100", "long", 100000, 1, 0)
    api = Pricing()
    api.order_calc_profit = lambda *args: float("nan")
    with pytest.raises(ValueError):
        size_order(api, "NAS100", "long", 100, 50, 0)


def config():
    return dict(
        login=7,
        server="test",
        rules_confirmed=True,
        costs_confirmed=True,
        initial_balance=100000,
        total_floor=90000,
        daily_loss_limit=5000,
        daily_baseline=98000,
        daily_start=(NOW - timedelta(hours=12)).isoformat(),
        daily_end=(NOW + timedelta(hours=12)).isoformat(),
        buffer_usd=200,
        magic=420225,
    )


def account():
    return NS(
        login=7,
        server="test",
        currency="USD",
        balance=97999.13,
        equity=97999.13,
        margin_free=97999.13,
        trade_allowed=True,
        trade_expert=True,
        margin_mode=2,
    )


def test_bound_account_manual_exposure_missing_stop_and_daily_expiry():
    from az03_mt5.guards import entry_guard

    c, a = config(), account()
    assert not entry_guard(c, a, [], [], NOW, 0, 2500)
    assert "unprotected_account_position" in entry_guard(c, a, [NS(sl=0)], [], NOW, 0, 0)
    assert "pending_account_orders" in entry_guard(c, a, [], [NS()], NOW, 0, 0)
    a.login = 8
    assert "account_binding" in entry_guard(c, a, [], [], NOW, 0, 0)
    a.login = 7
    c["daily_end"] = NOW.isoformat()
    assert "daily_baseline_expired" in entry_guard(c, a, [], [], NOW, 0, 0)
    c = config()
    assert "daily_headroom" in entry_guard(c, a, [], [], NOW, 4900, 0)


def test_news_requires_explicit_timezone_coverage_freshness_and_two_minutes():
    from az03_mt5.guards import news_guard

    calendar = dict(
        verified=True,
        fetched_at=NOW.isoformat(),
        start=(NOW - timedelta(days=1)).isoformat(),
        end=(NOW + timedelta(days=1)).isoformat(),
        events=[dict(currency="USD", impact="High", time=NOW.isoformat())],
    )
    assert "high_impact_usd_news" in news_guard(calendar, NOW + timedelta(seconds=120))
    assert not news_guard(calendar, NOW + timedelta(seconds=121))
    calendar["events"][0]["time"] = "2026-10-14T12:00:00"
    assert "calendar_invalid" in news_guard(calendar, NOW)
    assert "calendar_unverified" in news_guard({}, NOW)


def test_be_requires_earlier_one_r_and_contiguous_liquidity_rejection():
    from az03_mt5.management import be_stop

    bars = candles([(112, 114, 110, 113)] * 6 + [(115, 115, 111, 112)], "M5")
    assert be_stop(bars, 100, 90, 90, 8, True, "long", 0.01, 1)[0] == 101
    assert be_stop(bars, 100, 90, 90, 8, False, "long", 0.01, 1)[0] is None
    from dataclasses import replace

    broken = bars[:-1] + [replace(bars[-1], open_time=bars[-1].open_time + timedelta(minutes=5))]
    assert be_stop(broken, 100, 90, 90, 8, True, "long", 0.01, 1)[0] is None
    assert be_stop(bars, 100, 90, 102, 8, True, "long", 0.01, 1)[0] is None
