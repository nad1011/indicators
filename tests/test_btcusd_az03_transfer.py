"""Diagnostic clocks preserve bars; BTC financing includes weekends and restores aliases."""

import importlib.util
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import pytest

from indicators import fixed_structure_account, h1_m5_management, research_search
from indicators.domain import Candle


@lru_cache
def module():
    spec = importlib.util.spec_from_file_location(
        "btc_transfer", Path("scripts/run_btcusd_az03_transfer.py")
    )
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_fixed_clock_keeps_dst_stub_and_bar_duration():
    raw = Candle("BTCUSD", "M5", datetime(2025, 3, 9, 9, tzinfo=UTC), 100, 102, 99, 101)
    for mode, hour in [("FIXED2", 7), ("FIXED3", 6)]:
        derived = module().derive_bar(raw, mode)
        assert derived.open_time.hour == hour
        assert derived.close_time - derived.open_time == raw.close_time - raw.open_time
        assert (derived.open, derived.high, derived.low, derived.close) == (100, 102, 99, 101)
    with pytest.raises(ValueError):
        module().assumed_utc(raw.open_time, "NY7")


def test_btc_daily_proxy_charges_weekend_once_and_endpoint_is_inclusive():
    start = datetime(2025, 1, 3, 23, tzinfo=UTC)
    end = datetime(2025, 1, 6, tzinfo=UTC)
    swap = {"long": 68.8, "short": 60, "triple_weekday": None}
    assert module().btc_financing_points(start, end, "long", swap) == pytest.approx(206.4)
    assert module().btc_financing_points(start, end, "short", swap) == 180
    assert module().btc_financing_points(start, start, "long", swap) == 0


def test_financing_scope_restores_all_aliases_even_after_exception():
    aliases = [research_search, h1_m5_management, fixed_structure_account]
    originals = [m.financing_points for m in aliases]
    with pytest.raises(RuntimeError):
        with module().btc_financing_scope():
            assert all(m.financing_points is module().btc_financing_points for m in aliases)
            raise RuntimeError("abort")
    assert [m.financing_points for m in aliases] == originals


def test_broker_entry_audit_uses_lots_and_preentry_equity():
    trades = [
        dict(entry_time=1, exit_time=3, lots=0.2, entry_equity=10000, entry_price=80000, sign=-1),
        dict(entry_time=2, exit_time=4, lots=0.1, entry_equity=10000, entry_price=80000, sign=-1),
    ]
    audit = module().broker_entry_audit(trades, money_per_point=1, margin_rate=0.5)
    assert len(audit) == 1
    assert audit[0]["time"] == 2
    assert audit[0]["required_margin"] == pytest.approx(12000)
    assert audit[0]["deficit"] == pytest.approx(2000)


def test_broker_margin_uses_ask_for_buys_at_the_current_open():
    trade = dict(entry_time=1, exit_time=2, lots=1, entry_equity=40001, entry_price=80010, sign=1)
    audit = module().broker_entry_audit([trade], 1, 0.5, {1: (80000, 10)})
    assert audit[0]["required_margin"] == 40005
    assert audit[0]["deficit"] == 4
