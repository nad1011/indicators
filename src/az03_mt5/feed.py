"""Conservative live clock conversion and immutable completed-bar archive."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from indicators.domain import Candle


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


def infer_offset(epoch, now):
    difference = epoch - now.timestamp()
    offset = round(difference / 3600)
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
    def __init__(self, path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS bars (
                symbol TEXT, timeframe TEXT, opened TEXT,
                o REAL, h REAL, l REAL, c REAL, v REAL, spread REAL,
                PRIMARY KEY(symbol,timeframe,opened))""")
            db.execute("""CREATE TABLE IF NOT EXISTS revisions (
                details TEXT PRIMARY KEY)""")

    def append(self, bars):
        revision = None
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
                    db.execute(
                        "INSERT OR IGNORE INTO revisions VALUES (?)",
                        (json.dumps(revision, sort_keys=True),),
                    )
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
