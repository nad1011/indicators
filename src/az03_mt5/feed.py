"""Conservative live clock conversion and immutable completed-bar archive."""

import hashlib
import json
import math
import sqlite3
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from indicators.domain import Candle, canonical_json


class FeedPending(ValueError):
    """A closed clock interval is still being finalized by the terminal."""


class StaleBrokerQuote(ValueError):
    """No fresh executable quote; wait without assuming the broker changed time."""

    def __init__(self, age_seconds, offset):
        self.age_seconds, self.offset = age_seconds, offset
        super().__init__(
            f"broker quote stale: age={age_seconds:.1f}s, offset=+{offset}h; waiting for fresh tick"
        )


class BarRevisionError(ValueError):
    def __init__(self, details):
        self.details = details
        super().__init__(
            "completed bar revision; archive retained: "
            + details["timeframe"]
            + " "
            + details["opened"]
            + " fields="
            + ",".join(details["changes"])
        )


class BarSettler:
    def __init__(self):
        self.samples = {}

    def ready(self, bar, now):
        if now < bar.close_time + timedelta(seconds=3):
            return False
        key = (bar.symbol, bar.timeframe)
        previous, since = self.samples.get(key, (None, now))
        if previous != bar or now < since:
            self.samples[key] = (bar, now)
            since = now
        return now >= bar.close_time + timedelta(seconds=3) and now - since >= timedelta(seconds=2)


def infer_offset(epoch, now, expected_offset=None):
    difference = epoch - now.timestamp()
    if not math.isfinite(difference):
        raise ValueError("stale or ambiguous broker clock")
    # An old tick aliases a smaller offset as its age crosses an hour. Once
    # verified, keep the clock anchor and measure age; never infer DST from age.
    offset = round(difference / 3600) if expected_offset is None else expected_offset
    age = now.timestamp() - (epoch - offset * 3600)
    if offset not in (2, 3) or age < -3:
        raise ValueError("stale or ambiguous broker clock")
    if age > 15:
        raise StaleBrokerQuote(age, offset)
    return offset


def normalize_epoch(epoch, offset):
    normalized = datetime.fromtimestamp(epoch, UTC) - timedelta(hours=offset)
    ny = 2 + bool(normalized.astimezone(ZoneInfo("America/New_York")).dst())
    eet = 2 + bool(normalized.astimezone(ZoneInfo("Europe/Helsinki")).dst())
    if ny != eet or ny != offset:
        raise ValueError("unverified historical/DST clock mapping")
    return normalized


class Archive:
    def __init__(self, path, *, allow_volume_revisions=False):
        self.path = path
        self.allow_volume_revisions = allow_volume_revisions
        self.volume_warnings = []
        with sqlite3.connect(path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS bars (
                symbol TEXT, timeframe TEXT, opened TEXT,
                o REAL, h REAL, l REAL, c REAL, v REAL, spread REAL,
                PRIMARY KEY(symbol,timeframe,opened))""")
            db.execute("""CREATE TABLE IF NOT EXISTS revisions (
                details TEXT PRIMARY KEY)""")

    def append(self, bars):
        revision = None
        self.volume_warnings = []
        with sqlite3.connect(self.path) as db:
            rows = []
            for b in bars:
                row = (
                    b.symbol,
                    b.timeframe,
                    b.open_time.isoformat(),
                    b.open,
                    b.high,
                    b.low,
                    b.close,
                    b.volume,
                    b.spread,
                )
                old = db.execute(
                    "SELECT * FROM bars WHERE symbol=? AND timeframe=? AND opened=?", row[:3]
                ).fetchone()
                if old is not None and old != row:
                    fields = (
                        "symbol",
                        "timeframe",
                        "opened",
                        "open",
                        "high",
                        "low",
                        "close",
                        "volume",
                        "spread",
                    )
                    revision = dict(
                        symbol=b.symbol,
                        timeframe=b.timeframe,
                        opened=b.open_time.isoformat(),
                        changes={
                            k: dict(archived=a, native=n)
                            for k, a, n in zip(fields, old, row, strict=True)
                            if a != n
                        },
                    )
                    warning = self.allow_volume_revisions and set(revision["changes"]) == {"volume"}
                    if warning:
                        revision["disposition"] = "volume-only; original retained; AZ03 unaffected"
                    inserted = db.execute(
                        "INSERT OR IGNORE INTO revisions VALUES (?)",
                        (json.dumps(revision, sort_keys=True),),
                    )
                    if warning:
                        if inserted.rowcount:
                            self.volume_warnings.append(revision)
                        revision = None
                        continue
                    break
                rows.append(row)
            if revision is None:
                db.executemany("INSERT OR IGNORE INTO bars VALUES (?,?,?,?,?,?,?,?,?)", rows)
        if revision is not None:
            raise BarRevisionError(revision)

    def revisions(self):
        with sqlite3.connect(self.path) as db:
            return [
                json.loads(r[0]) for r in db.execute("SELECT details FROM revisions ORDER BY rowid")
            ]

    def bars(self, timeframe):
        with sqlite3.connect(self.path) as db:
            rows = db.execute(
                "SELECT * FROM bars WHERE timeframe=? ORDER BY opened", (timeframe,)
            ).fetchall()
        return [Candle(r[0], r[1], datetime.fromisoformat(r[2]), *r[3:]) for r in rows]


def audit_volume_archive(api, archive, offset):
    """Read every archived bar against native history without modifying either."""
    spec = api.symbol_info("NAS100")
    if spec is None or not math.isfinite(spec.point) or spec.point <= 0:
        raise ValueError("valid symbol metadata required for archive reconciliation")
    result = {}
    for frame, native in (("M5", api.TIMEFRAME_M5), ("H1", api.TIMEFRAME_H1)):
        bars = archive.bars(frame)
        if not bars:
            raise ValueError("both archived timeframes required")
        rows = api.copy_rates_range(
            "NAS100", native, bars[0].open_time + timedelta(hours=offset),
            bars[-1].open_time + timedelta(hours=offset),
        )
        if rows is None or not len(rows):
            raise ValueError("full native archive range unavailable")
        by_time = {int(row["time"]): row for row in rows}
        if len(by_time) != len(rows):
            raise ValueError("duplicate native archive timestamps")
        expected = {int(bar.open_time.timestamp() + offset * 3600) for bar in bars}
        if set(by_time) != expected:
            raise ValueError("native/archive timestamp coverage mismatch")
        native_bars = []
        changes = 0
        for bar in bars:
            row = by_time.get(int(bar.open_time.timestamp() + offset * 3600))
            if row is None:
                raise ValueError("archived bar missing from native history")
            new = Candle(
                "NAS100", frame, normalize_epoch(int(row["time"]), offset),
                float(row["open"]), float(row["high"]), float(row["low"]),
                float(row["close"]), float(row["tick_volume"]),
                float(row["spread"]) * spec.point,
            )
            if any(getattr(bar, k) != getattr(new, k) for k in (
                "symbol", "timeframe", "open_time", "open", "high", "low", "close", "spread"
            )):
                raise ValueError("non-volume native archive revision; recovery refused")
            changes += bar.volume != new.volume
            native_bars.append(new)
        result[frame] = dict(
            bars=len(bars), volume_changes=changes,
            archived_sha256=hashlib.sha256(canonical_json(bars).encode()).hexdigest(),
            native_sha256=hashlib.sha256(canonical_json(native_bars).encode()).hexdigest(),
        )
    return result
