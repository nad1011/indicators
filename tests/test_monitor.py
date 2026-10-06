from datetime import timedelta

from indicators import monitor
from indicators.cli import fixture_streams
from indicators.domain import SymbolSpec
from indicators.notifications import Outbox


class Reader:
    def __init__(self):
        self.streams = fixture_streams()

    def metadata(self, symbol):
        return SymbolSpec(symbol=symbol)

    def history(self, symbol, timeframe, start, end):
        return [bar for bar in self.streams[symbol + "_" + timeframe] if bar.close_time <= end]


def test_monitor_replays_closed_bars_and_only_queues_recent_eligible_signal(tmp_path):
    reader = Reader()
    end = reader.streams["NAS100_M5"][-2].close_time
    with Outbox(tmp_path / "outbox.db") as box:
        first = monitor.scan_once(reader, box, end)
        assert first["queued"] == 1
        assert first["latest_setup"]["eligible"]
        assert monitor.scan_once(reader, box, end)["queued"] == 0
        assert monitor.scan_once(reader, box, end + timedelta(hours=1))["queued"] == 0
