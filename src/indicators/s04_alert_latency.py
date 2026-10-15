"""Analyze explicitly captured desktop receive times; no guessed delivery times."""

import csv
import math
import statistics
from datetime import datetime


def stamp(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timezone required in latency capture")
    return result


def distribution(values):
    if not values:
        return None
    values = sorted(values)
    return dict(
        median=statistics.median(values),
        p95=values[math.ceil(0.95 * len(values)) - 1],
        maximum=max(values),
        samples=len(values),
    )


def summarize(path):
    received, source_delays, delivery_delays, processing, missing = set(), [], [], [], 0
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"event_id", "source_utc", "generated_utc", "received_utc"} <= set(
            reader.fieldnames or []
        ):
            raise ValueError("latency CSV columns required")
        for row in reader:
            if not row["event_id"] or row["event_id"] in received:
                raise ValueError("unique event ID required")
            received.add(row["event_id"])
            source, generated = stamp(row["source_utc"]), stamp(row["generated_utc"])
            if generated < source:
                raise ValueError("generated time precedes source; check clock synchronization")
            processing.append((generated - source).total_seconds())
            if not row["received_utc"]:
                missing += 1
                continue
            end = stamp(row["received_utc"])
            if end < generated:
                raise ValueError("receive time precedes generated; check clock synchronization")
            source_delays.append((end - source).total_seconds())
            delivery_delays.append((end - generated).total_seconds())
    return dict(
        measured_receipts=len(source_delays),
        missing_receipts=missing,
        source_to_desktop_seconds=distribution(source_delays),
        generated_to_desktop_seconds=distribution(delivery_delays),
        source_to_generation_seconds=distribution(processing),
        note="User-observed receive times; generated time alone is not desktop latency.",
    )
