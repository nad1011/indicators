"""Causal recognition of repeated observed broker breaks, never future schedule inference."""

from collections import Counter
from datetime import timedelta


def gap_signature(start, end):
    duration = int((end - start).total_seconds())
    weekday = start.weekday() if duration >= 24 * 3600 else "daily"
    return f"{weekday}:{start:%H:%M}:{end:%H:%M}:{duration}"


class ObservedCalendar:
    def __init__(self, approved=()):
        self.counts = Counter()
        self.approved = set(approved)

    def observe(self, start, end):
        if end <= start:
            return end == start
        signature = gap_signature(start, end)
        self.counts[signature] += 1
        return (start, end) in self.approved or self.counts[signature] >= 3

    def known(self, start, end):
        return (
            start == end
            or (start, end) in self.approved
            or (end - start > timedelta(0) and self.counts[gap_signature(start, end)] >= 3)
        )
