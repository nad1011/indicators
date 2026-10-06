"""Transactional research cache."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path

from indicators.domain import Candle, canonical_json, utc


class Store:
    def __init__(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if version > 2:
            self.connection.close()
            raise ValueError(f"unsupported database schema version {version}")
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT, timeframe TEXT, open_time TEXT, payload TEXT NOT NULL,
                PRIMARY KEY(symbol, timeframe, open_time));
            CREATE TABLE IF NOT EXISTS setups (setup_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS metadata (symbol TEXT PRIMARY KEY, payload TEXT NOT NULL);
        """)
        with self.connection:
            self.connection.execute(
                "CREATE TABLE IF NOT EXISTS setup_snapshots ("
                "run_id TEXT, variant TEXT, setup_id TEXT, payload TEXT NOT NULL,"
                "PRIMARY KEY(run_id,variant,setup_id))"
            )
            if version < 2:
                self.connection.execute(
                    "INSERT OR IGNORE INTO setup_snapshots "
                    "SELECT '__unscoped__','legacy_cache',setup_id,payload FROM setups"
                )
                self.connection.execute("PRAGMA user_version=2")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.connection.close()

    def upsert_candles(self, candles):
        with self.connection:
            self.connection.executemany(
                "INSERT INTO candles VALUES (?,?,?,?) "
                "ON CONFLICT(symbol,timeframe,open_time) DO UPDATE "
                "SET payload=excluded.payload",
                [
                    (b.symbol, b.timeframe, b.open_time.isoformat(), canonical_json(b))
                    for b in candles
                ],
            )

    def load_candles(self, symbol, timeframe):
        rows = self.connection.execute(
            "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
            (symbol, timeframe),
        )
        bars = []
        for (payload,) in rows:
            data = json.loads(payload)
            data["open_time"] = utc(data["open_time"])
            bars.append(Candle(**data))
        return bars

    def _save(self, table, key_name, key, payload):
        # Table/key names are constants from the public methods, never user input.
        with self.connection:
            self.connection.execute(
                f"INSERT INTO {table} VALUES (?,?) "
                f"ON CONFLICT({key_name}) DO UPDATE SET "
                "payload=excluded.payload",
                (key, canonical_json(payload)),
            )

    def save_setup(self, setup, run_id="__unscoped__", variant="legacy_cache"):
        data = asdict(setup) if not isinstance(setup, dict) else setup
        with self.connection:
            self.connection.execute(
                "INSERT INTO setup_snapshots VALUES (?,?,?,?) "
                "ON CONFLICT(run_id,variant,setup_id) DO UPDATE SET payload=excluded.payload",
                (run_id, variant, data["setup_id"], canonical_json(data)),
            )

    def save_run(self, run):
        self._save("runs", "run_id", run["run_id"], run)

    def save_metadata(self, spec):
        self._save("metadata", "symbol", spec.symbol, spec)

    def metadata(self, symbol):
        row = self.connection.execute(
            "SELECT payload FROM metadata WHERE symbol=?", (symbol,)
        ).fetchone()
        return json.loads(row[0]) if row else None

    def setups(self, run_id=None, variant=None):
        query = "SELECT payload FROM setup_snapshots WHERE 1=1"
        params = []
        if run_id is not None:
            query += " AND run_id=?"
            params.append(run_id)
        if variant is not None:
            query += " AND variant=?"
            params.append(variant)
        return [json.loads(r[0]) for r in self.connection.execute(query, params)]
