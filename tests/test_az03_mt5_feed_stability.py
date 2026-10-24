from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace as NS

import pytest

from indicators.domain import Candle

NOW = datetime(2026, 10, 14, 12, tzinfo=UTC)


def candle(frame="M5"):
    return Candle(
        "NAS100",
        frame,
        NOW - timedelta(minutes=5 if frame == "M5" else 60),
        100,
        102,
        99,
        101,
        20,
        0.1,
    )


def test_closed_bar_waits_for_grace_and_two_seconds_of_identical_samples():
    from az03_mt5.feed import BarSettler

    gate = BarSettler()
    original = candle()
    assert not gate.ready(original, NOW)
    corrected = replace(original, close=101.1, volume=23)
    assert not gate.ready(corrected, NOW + timedelta(seconds=3))
    assert not gate.ready(corrected, NOW + timedelta(seconds=4))
    assert gate.ready(corrected, NOW + timedelta(seconds=5))


def test_revised_sample_restarts_stability_and_restart_does_not_trust_old_sample():
    from az03_mt5.feed import BarSettler

    gate = BarSettler()
    bar = candle()
    assert not gate.ready(bar, NOW + timedelta(seconds=3))
    corrected = replace(bar, close=101.2)
    assert not gate.ready(corrected, NOW + timedelta(seconds=4))
    assert not gate.ready(corrected, NOW + timedelta(seconds=5))
    assert gate.ready(corrected, NOW + timedelta(seconds=6))
    assert not BarSettler().ready(corrected, NOW + timedelta(seconds=7))


def test_true_archived_revision_records_exact_evidence_and_keeps_original(tmp_path):
    from az03_mt5.feed import Archive, BarRevisionError

    archive = Archive(tmp_path / "feed.sqlite")
    old = candle()
    archive.append([old])
    with pytest.raises(BarRevisionError) as error:
        archive.append([replace(old, close=101.1, volume=23)])
    assert error.value.details["changes"] == {
        "close": {"archived": 101.0, "native": 101.1},
        "volume": {"archived": 20.0, "native": 23.0},
    }
    assert error.value.details["opened"] == old.open_time.isoformat()
    assert archive.bars("M5") == [old]
    assert archive.revisions()[-1]["changes"] == error.value.details["changes"]


def feed_objects(tmp_path):
    from az03_mt5.feed import Archive
    from az03_mt5.state import StateStore

    archive = Archive(tmp_path / "feed.sqlite")
    m5 = candle()
    h1 = candle("H1")
    archive.append(
        [
            replace(m5, open_time=m5.open_time - timedelta(minutes=5)),
            replace(h1, open_time=h1.open_time - timedelta(hours=1)),
        ]
    )
    store = StateStore(tmp_path / "state.json")
    store.data["bootstrap"] = NOW - timedelta(days=1)
    rows = {}
    for b in [m5, h1]:

        def row(c):
            return dict(
                time=int(c.open_time.timestamp() + 10800),
                open=c.open,
                high=c.high,
                low=c.low,
                close=c.close,
                tick_volume=c.volume,
                spread=10,
            )

        rows[b.timeframe] = [row(b), row(replace(b, open_time=NOW))]
    api = NS(
        TIMEFRAME_M5="M5",
        TIMEFRAME_H1="H1",
        copy_rates_from_pos=lambda symbol, frame, start, count: rows[frame],
        symbol_info=lambda symbol: NS(point=0.01),
        symbol_info_tick=lambda symbol: NS(time=NOW.timestamp() + 10800),
    )
    return api, archive, store, rows, m5, h1


def test_temporary_missing_symbol_info_does_not_archive_or_latch_feed(tmp_path):
    from az03_mt5.execution import AccountUnavailable
    from az03_mt5.runtime import load_feed

    api, archive, store, _, _, _ = feed_objects(tmp_path)
    before = archive.bars("M5") + archive.bars("H1")
    api.symbol_info = lambda symbol: None
    with pytest.raises(AccountUnavailable, match="symbol"):
        load_feed(api, archive, store, NOW, clock=lambda: NOW)
    assert archive.bars("M5") + archive.bars("H1") == before
    assert store.data["halt"] is None


def test_hourly_boundary_waits_for_both_frames_before_exposing_new_m5(tmp_path):
    from az03_mt5.feed import FeedPending
    from az03_mt5.runtime import load_feed

    api, archive, store, rows, m5, h1 = feed_objects(tmp_path)
    for seconds in (0, 3, 4):
        with pytest.raises(FeedPending):
            load_feed(
                api,
                archive,
                store,
                NOW + timedelta(seconds=seconds),
                clock=lambda seconds=seconds: NOW + timedelta(seconds=seconds),
            )
        assert archive.bars("M5")[-1].close_time < NOW
    rows["M5"][0]["close"] = 101.1
    with pytest.raises(FeedPending):
        load_feed(
            api,
            archive,
            store,
            NOW + timedelta(seconds=5),
            clock=lambda: NOW + timedelta(seconds=5),
        )
    with pytest.raises(FeedPending):
        load_feed(
            api,
            archive,
            store,
            NOW + timedelta(seconds=6),
            clock=lambda: NOW + timedelta(seconds=6),
        )
    # Only the warmup-length guard remains once both frames have sealed.
    with pytest.raises(ValueError, match="warmup"):
        load_feed(
            api,
            archive,
            store,
            NOW + timedelta(seconds=7),
            clock=lambda: NOW + timedelta(seconds=7),
        )
    assert archive.bars("M5")[-1].close == 101.1
    assert archive.bars("H1")[-1] == h1


def test_clock_close_without_native_successor_never_archives_current_candle(tmp_path):
    from az03_mt5.feed import FeedPending
    from az03_mt5.runtime import load_feed

    api, archive, store, rows, _, _ = feed_objects(tmp_path)
    rows["H1"] = rows["H1"][:1]
    for seconds in (3, 5, 8):
        with pytest.raises(FeedPending):
            load_feed(
                api,
                archive,
                store,
                NOW + timedelta(seconds=seconds),
                clock=lambda seconds=seconds: NOW + timedelta(seconds=seconds),
            )
    assert archive.bars("M5")[-1].close_time < NOW
    assert archive.bars("H1")[-1].close_time < NOW


def test_blocked_event_deduplication_still_records_reason_changes():
    from az03_mt5.runtime import event_key

    a = dict(action="blocked", reason="revision", at=NOW.isoformat())
    assert event_key(a) == event_key(a | dict(at=(NOW + timedelta(seconds=1)).isoformat()))
    assert event_key(a) != event_key(a | dict(reason="clock changed"))
    assert event_key(dict(action="waiting_for_close")) is None


def test_recovery_archive_selection_cannot_escape_bot_home(tmp_path):
    from az03_mt5.runtime import archive_path

    assert archive_path({}, tmp_path) == tmp_path / "feed.sqlite"
    assert (
        archive_path({"archive_file": "feed-recovered.sqlite"}, tmp_path)
        == tmp_path / "feed-recovered.sqlite"
    )
    for value in ("../other.sqlite", "C:/other.sqlite", "", "nested/feed.sqlite"):
        with pytest.raises(ValueError):
            archive_path({"archive_file": value}, tmp_path)


def test_frame_revision_rolls_back_other_new_bars_in_same_batch(tmp_path):
    from az03_mt5.feed import Archive, BarRevisionError

    archive = Archive(tmp_path / "feed.sqlite")
    old = candle()
    archive.append([old])
    new = replace(old, open_time=NOW)
    with pytest.raises(BarRevisionError):
        archive.append([new, replace(old, volume=21)])
    assert archive.bars("M5") == [old]


def test_az03_volume_only_revision_warns_without_rewriting_and_admits_new_bars(tmp_path):
    from az03_mt5.feed import Archive

    archive = Archive(tmp_path / "feed.sqlite", allow_volume_revisions=True)
    old = candle()
    archive.append([old])
    revised = replace(old, volume=old.volume + 1)
    new = replace(old, open_time=NOW)
    archive.append([revised, new])
    assert archive.bars("M5") == [old, new]
    assert archive.volume_warnings == archive.revisions()
    assert archive.volume_warnings[0]["changes"] == {
        "volume": {"archived": old.volume, "native": old.volume + 1},
    }
    archive.append([revised, new])
    assert not archive.volume_warnings and len(archive.revisions()) == 1


@pytest.mark.parametrize("change", [
    {"open": 100.1}, {"high": 102.1}, {"low": 98.9}, {"close": 101.1}, {"spread": .2},
])
def test_az03_volume_permission_never_allows_price_or_spread_revision(tmp_path, change):
    from az03_mt5.feed import Archive, BarRevisionError

    archive = Archive(tmp_path / "feed.sqlite", allow_volume_revisions=True)
    old = candle()
    archive.append([old])
    with pytest.raises(BarRevisionError):
        archive.append([replace(old, open_time=NOW), replace(old, volume=21, **change)])
    assert archive.bars("M5") == [old]


def test_volume_warning_is_recorded_even_during_waiting_for_close():
    from az03_mt5.runtime import event_key

    warning = dict(timeframe="M5", changes={"volume": {"archived": 20, "native": 21}})
    report = dict(action="waiting_for_close", feed_warnings=[warning], at=NOW.isoformat())
    assert event_key(report) is not None
    assert event_key(report) == event_key(report | {"at": (NOW + timedelta(seconds=1)).isoformat()})


def test_slow_native_read_cannot_fake_two_seconds_of_stability(tmp_path):
    from az03_mt5.feed import FeedPending
    from az03_mt5.runtime import load_feed

    api, archive, store, _, _, _ = feed_objects(tmp_path)
    with pytest.raises(FeedPending):
        load_feed(
            api,
            archive,
            store,
            NOW + timedelta(seconds=3),
            clock=lambda: NOW + timedelta(seconds=10),
        )
    # The next fast read is only one second after the previous completed read.
    with pytest.raises(FeedPending):
        load_feed(
            api,
            archive,
            store,
            NOW + timedelta(seconds=11),
            clock=lambda: NOW + timedelta(seconds=11),
        )
    assert archive.bars("M5")[-1].close_time < NOW


def test_slow_calendar_does_not_mark_a_fresh_native_tick_as_future(tmp_path):
    from az03_mt5.feed import FeedPending
    from az03_mt5.runtime import load_feed

    api, archive, store, _, _, _ = feed_objects(tmp_path)
    api.symbol_info_tick = lambda symbol: NS(time=NOW.timestamp() + 10810)
    with pytest.raises(FeedPending):
        load_feed(api, archive, store, NOW, clock=lambda: NOW + timedelta(seconds=10))
