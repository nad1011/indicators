from datetime import UTC, datetime, timedelta

import pytest


def test_latency_requires_real_receive_timestamp_and_distinguishes_processing(tmp_path):
    from indicators.s04_alert_latency import summarize

    t = datetime(2026, 10, 8, 12, tzinfo=UTC)
    path = tmp_path / "samples.csv"
    path.write_text(
        "event_id,source_utc,generated_utc,received_utc\n"
        + f"e1,{t.isoformat()},{(t + timedelta(seconds=1)).isoformat()},"
        + f"{(t + timedelta(seconds=3)).isoformat()}\n"
        + f"e2,{t.isoformat()},{(t + timedelta(seconds=2)).isoformat()},\n"
    )
    result = summarize(path)
    assert result["measured_receipts"] == 1 and result["missing_receipts"] == 1
    assert result["source_to_desktop_seconds"]["median"] == 3
    assert result["generated_to_desktop_seconds"]["median"] == 2
    path.write_text(
        "event_id,source_utc,generated_utc,received_utc\ne1,2026-10-08T12:00:00,2026-10-08T12:00:01Z,\n"
    )
    with pytest.raises(ValueError, match="timezone"):
        summarize(path)


def test_empty_capture_does_not_invent_zero_latency(tmp_path):
    from indicators.s04_alert_latency import summarize

    path = tmp_path / "samples.csv"
    path.write_text("event_id,source_utc,generated_utc,received_utc\n")
    assert summarize(path)["source_to_desktop_seconds"] is None
