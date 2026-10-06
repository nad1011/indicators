from dataclasses import replace
from datetime import UTC, datetime

from indicators import domain, storage


def test_sqlite_upsert_refresh_and_restart(tmp_path):
    path = tmp_path / 'research.sqlite'
    bar = domain.Candle('NAS100', 'M5', datetime(2024, 1, 1, tzinfo=UTC),
                        100, 102, 99, 101, 1)
    with storage.Store(path) as store:
        store.upsert_candles([bar])
        store.upsert_candles([replace(bar, close=100.5)])
        store.save_setup({'setup_id': 'abc', 'entry': 100})
        store.save_setup({'setup_id': 'abc', 'entry': 100})
    with storage.Store(path) as store:
        bars = store.load_candles('NAS100', 'M5')
        assert len(bars) == 1
        assert bars[0].close == 100.5
        assert len(store.setups()) == 1


def test_finite_json_preserves_reason_for_undefined_metrics():
    value = domain.json_safe({'profit_factor': float('inf'), 'expectancy': float('nan')})
    assert value['profit_factor'] is None
    assert value['expectancy'] is None
    assert value['nonfinite_reasons']['profit_factor']
