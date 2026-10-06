"""Entry-only New York clock windows for research, no broker actions."""

from zoneinfo import ZoneInfo

from indicators.domain import utc


def in_window(time, window):
    left, right = window
    if not all(isinstance(value, int) for value in window) or not 0 <= left < right <= 1440:
        raise ValueError("entry window must be integer minutes within a NY calendar day")
    local = utc(time).astimezone(ZoneInfo("America/New_York"))
    minute = local.hour * 60 + local.minute + local.second / 60 + local.microsecond / 60e6
    return left <= minute < right
