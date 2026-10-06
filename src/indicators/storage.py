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
        self.connection.execute('PRAGMA journal_mode=WAL')
        self.connection.executescript('''
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT, timeframe TEXT, open_time TEXT, payload TEXT NOT NULL,
                PRIMARY KEY(symbol, timeframe, open_time));
            CREATE TABLE IF NOT EXISTS setups (setup_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS metadata (symbol TEXT PRIMARY KEY, payload TEXT NOT NULL);
            PRAGMA user_version=1;
        ''')

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.connection.close()

    def upsert_candles(self, candles):
        with self.connection:
            self.connection.executemany('INSERT INTO candles VALUES (?,?,?,?) '
                                        'ON CONFLICT(symbol,timeframe,open_time) DO UPDATE '
                                        'SET payload=excluded.payload',
                                        [(b.symbol, b.timeframe, b.open_time.isoformat(),
                                          canonical_json(b)) for b in candles])

    def load_candles(self, symbol, timeframe):
        rows = self.connection.execute('SELECT payload FROM candles WHERE symbol=? AND '
                                       'timeframe=? ORDER BY open_time', (symbol, timeframe))
        bars = []
        for (payload,) in rows:
            data = json.loads(payload)
            data['open_time'] = utc(data['open_time'])
            bars.append(Candle(**data))
        return bars

    def _save(self, table, key_name, key, payload):
        # Table/key names are constants from the public methods, never user input.
        with self.connection:
            self.connection.execute(f'INSERT INTO {table} VALUES (?,?) '
                                    f'ON CONFLICT({key_name}) DO UPDATE SET '
                                    'payload=excluded.payload', (key, canonical_json(payload)))

    def save_setup(self, setup):
        data = asdict(setup) if not isinstance(setup, dict) else setup
        self._save('setups', 'setup_id', data['setup_id'], data)

    def save_run(self, run):
        self._save('runs', 'run_id', run['run_id'], run)

    def save_metadata(self, spec):
        self._save('metadata', 'symbol', spec.symbol, spec)

    def metadata(self, symbol):
        row = self.connection.execute('SELECT payload FROM metadata WHERE symbol=?',
                                      (symbol,)).fetchone()
        return json.loads(row[0]) if row else None

    def setups(self):
        return [json.loads(r[0]) for r in self.connection.execute('SELECT payload FROM setups')]
