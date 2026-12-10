from datetime import timedelta
from types import SimpleNamespace as NS

from test_az03_mt5_execution import NOW, Terminal, live_config
from test_h1_m5_account import SPEC
from test_shared_source_m5_protection import fixture


def test_startup_skips_history_then_new_close_observes_without_send(tmp_path):
    from dataclasses import replace

    from az03_mt5.runtime import Runner
    from az03_mt5.state import StateStore

    bars, setup = fixture()
    now = bars[-1].close_time
    api = Terminal()
    api.symbol_info_tick = lambda *a: NS(time=now.timestamp() + 10800, ask=100, bid=99.99)

    def scanner(*args):
        return [setup]

    store = StateStore(tmp_path / "state.json")
    runner = Runner(
        api, live_config() | dict(mode="observe"), store, scanner=scanner, clock=lambda: now
    )
    first = runner.process(bars, [], SPEC, now)
    assert first["action"] == "startup_history_skipped" and not api.sent
    next_bar = replace(bars[-1], open_time=bars[-1].close_time)
    setup = replace(setup, inversion_time=next_bar.close_time)
    now = next_bar.close_time
    second = runner.process(bars + [next_bar], [], SPEC, now)
    assert second["action"] == "new_closed_bar"
    assert second["signals"][0]["outcome"] == "observe_only"
    assert second["signals"][0]["planned_risk"] <= 100 and not api.sent
    assert runner.process(bars + [next_bar], [], SPEC, now)["action"] == "waiting_for_close"
    restarted = Runner(
        api,
        live_config() | dict(mode="observe"),
        StateStore(store.path),
        scanner,
        clock=lambda: now,
    )
    assert restarted.process(bars + [next_bar], [], SPEC, now)["action"] == "waiting_for_close"


def test_late_signal_skipped_and_feed_revision_blocks(tmp_path):
    from dataclasses import replace

    from az03_mt5.runtime import Runner
    from az03_mt5.state import StateStore

    api = Terminal()
    bars, setup = fixture()
    store = StateStore(tmp_path / "state.json")
    store.data["last_close"] = bars[-2].close_time
    r = Runner(
        api, live_config() | dict(mode="observe"), store, lambda *args: [setup], clock=lambda: now
    )
    now = bars[-1].close_time + timedelta(seconds=16)
    api.symbol_info_tick = lambda *args: NS(time=now.timestamp() + 10800, ask=100, bid=99.99)
    result = r.process(bars, [], SPEC, now)
    assert result["signals"][0]["outcome"] == "late_signal_skipped"
    assert not api.sent
    assert (
        r.process(
            [replace(bars[-1], open_time=bars[-1].open_time - timedelta(days=1))], [], SPEC, NOW
        )["action"]
        == "archive_clock_regressed"
    )


def test_calendar_export_parses_explicit_offsets_and_rejects_wrong_week():
    import pytest

    from az03_mt5.runtime import parse_calendar

    rows = [dict(country="USD", impact="High", title="CPI", date="2026-10-14T08:30:00-04:00")]
    c = parse_calendar(rows, NOW)
    assert c["events"][0]["time"] == "2026-10-14T12:30:00+00:00"
    rows[0]["date"] = "2026-09-14T08:30:00-04:00"
    with pytest.raises(ValueError):
        parse_calendar(rows, NOW)
