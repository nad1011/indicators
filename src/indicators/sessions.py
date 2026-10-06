"""Timezone-aware analysis sessions, independent of entry permission."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

SESSIONS = [
    ("Asia", "Asia/Tokyo", 9, 17),
    ("London", "Europe/London", 8, 16),
    ("New York", "America/New_York", 8, 17),
]


def session_windows(timestamp):
    result = []
    for label, zone, opening, closing in SESSIONS:
        local = timestamp.astimezone(ZoneInfo(zone))
        start = datetime.combine(local.date(), datetime.min.time(), ZoneInfo(zone)).replace(
            hour=opening
        )
        end = start.replace(hour=closing)
        if start <= local < end:
            result.append(
                (
                    start.astimezone(UTC),
                    end.astimezone(UTC),
                    f"session:{label}:{local.date()}",
                    label,
                )
            )
    return result


def session_labels(timestamp):
    return tuple(w[3] for w in session_windows(timestamp)) or ("Other",)


def day_bucket(timestamp, timezone="UTC", rollover=0):
    local = timestamp.astimezone(ZoneInfo(timezone))
    start = datetime.combine(local.date(), datetime.min.time(), ZoneInfo(timezone)).replace(
        hour=rollover
    )
    if local < start:
        start -= timedelta(days=1)
    end = start + timedelta(days=1)
    return start.astimezone(UTC), end.astimezone(UTC), f"day:{start.date()}:{timezone}:{rollover}"


class BucketTracker:
    """Only expose buckets after end; truncated/irregular buckets are withheld."""

    def __init__(self, timezone="UTC", rollover=0):
        self.timezone, self.rollover = timezone, rollover
        self.active = {}
        self.completed = {}

    def on_bar(self, bar, gap_ok=False):
        day = day_bucket(bar.open_time, self.timezone, self.rollover)
        windows = [(*day, "day"), *session_windows(bar.open_time)]
        for start, end, key, label in windows:
            bucket = self.active.setdefault(
                key,
                dict(
                    start=start,
                    end=end,
                    key=key,
                    label=label,
                    high=bar.high,
                    low=bar.low,
                    last=None,
                    valid=bar.open_time == start,
                ),
            )
            if bucket["last"] is not None and bar.open_time != bucket["last"] and not gap_ok:
                bucket["valid"] = False
            bucket["high"] = max(bucket["high"], bar.high)
            bucket["low"] = min(bucket["low"], bar.low)
            bucket["last"] = bar.close_time
        new = []
        for key, bucket in list(self.active.items()):
            if bucket["end"] <= bar.close_time:
                if bucket["valid"] and bucket["last"] == bucket["end"]:
                    self.completed[bucket["label"]] = bucket
                    new.append(bucket)
                del self.active[key]
        return new
