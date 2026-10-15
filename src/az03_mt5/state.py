"""Atomic typed JSON state and an OS-held singleton lock."""

import json
import os
import time
from dataclasses import fields, is_dataclass
from datetime import datetime
from pathlib import Path

from indicators.domain import Setup
from indicators.shared_source_book import BookRule


def encode(value):
    if isinstance(value, datetime):
        return {"__datetime__": value.isoformat()}
    if isinstance(value, Setup):
        return {"__setup__": {f.name: encode(getattr(value, f.name)) for f in fields(value)}}
    if isinstance(value, BookRule):
        return {"__book_rule__": {f.name: encode(getattr(value, f.name)) for f in fields(value)}}
    if is_dataclass(value):
        return {f.name: encode(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, tuple):
        return {"__tuple__": [encode(v) for v in value]}
    if isinstance(value, list):
        return [encode(v) for v in value]
    if isinstance(value, dict):
        return {k: encode(v) for k, v in value.items()}
    return value


def decode(value):
    if isinstance(value, list):
        return [decode(v) for v in value]
    if isinstance(value, dict):
        if "__datetime__" in value:
            return datetime.fromisoformat(value["__datetime__"])
        if "__setup__" in value:
            return Setup(**decode(value["__setup__"]))
        if "__book_rule__" in value:
            return BookRule(**decode(value["__book_rule__"]))
        if "__tuple__" in value:
            return tuple(decode(v) for v in value["__tuple__"])
        return {k: decode(v) for k, v in value.items()}
    return value


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(encode(value), stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    # Windows readers/antivirus may briefly deny replacing an open destination.
    # Retry only the durable file replacement, never a financial request.
    for attempt in range(6):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.05 * (attempt + 1))


class StateStore:
    def __init__(self, path):
        self.path = Path(path)
        self.data = dict(
            version=1,
            consumed=[],
            attempts=[],
            intent=None,
            position=None,
            halt=None,
            last_close=None,
            binding=None,
        )
        if self.path.exists():
            try:
                loaded = decode(json.loads(self.path.read_text(encoding="utf-8")))
                if loaded["version"] != 1 or not self.data.keys() <= loaded.keys():
                    raise ValueError("invalid state schema")
                self.data = loaded
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError("invalid durable state; refusing reset") from exc

    def save(self):
        atomic_json(self.path, self.data)


class ProcessLock:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.file = open(self.path, "a+b")
        try:
            self.file.seek(0)
            if not self.file.read(1):
                self.file.write(b"0")
                self.file.flush()
            self.file.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.file.close()
            raise RuntimeError("another bot owns the singleton lock") from exc
        return self

    def __exit__(self, *args):
        self.file.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(self.file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(self.file.fileno(), fcntl.LOCK_UN)
        self.file.close()
