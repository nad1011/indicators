"""Bound, read-only legacy transfer to the native Simple version-1 format.

The schema comes only from this installation's reviewed Types.mqh. Source-home
code is never imported. This module supplies data, never entry permission.
"""

import argparse
import copy
import ctypes
import hashlib
import json
import math
import os
import shutil
import stat
import struct
import tempfile
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from types import SimpleNamespace

from az03_native.migration import _binding, _journal_records, binding_directory_hash
from az03_native.replay_codec import save_closure
from az03_native.state_codec import decode_state_with_trailer

MAX_BYTES = 8 * 1024 * 1024
MAX_JOURNAL_BYTES = 512 * 1024 * 1024
_ROOT = Path(__file__).resolve().parents[2]
_TYPES = (_ROOT / "mt5/Include/AZ03/Types.mqh").read_text(encoding="utf-8")
_LAYOUT = save_closure(_TYPES, roots=("AZState", "AZCalendarEvidence"))
_PROFILE = [
    ("AZBinding", "binding", None),
    *[("string", n, None) for n in ("id", "version", "source_id", "source_digest")],
    ("long", "created_utc", None),
    ("long", "expires_utc", None),
    ("AZSymbolSpec", "spec", None),
    ("AZClockMap", "clock", None),
    ("AZExecutionEconomics", "economics", ""),
    ("AZBEPolicy", "be_policy", None),
    ("AZBrokerHistory", "anchor", None),
    ("AZDailyEvidence", "baseline", None),
    ("AZCalendarEvidence", "calendar", None),
]
_CACHES = [
    ("long", n, None)
    for n in (
        "calendar_checked_utc",
        "current_checked_server",
        "current_checked_utc",
        "current_expires_server",
    )
]
_CACHES += [
    ("int", "current_offset_seconds", None),
    ("string", "utc_source_a", None),
    ("string", "utc_source_b", None),
]
_LAYOUT["AZSimpleProfile"] = _PROFILE + _CACHES
_LAYOUT["AZNativeRequest"] = [
    (k, n, None)
    for k, n in (
        ("int", "action"),
        ("long", "magic"),
        ("long", "order"),
        ("string", "symbol"),
        ("double", "volume"),
        ("double", "price"),
        ("double", "stoplimit"),
        ("double", "sl"),
        ("double", "tp"),
        ("long", "deviation"),
        ("int", "type"),
        ("int", "type_filling"),
        ("int", "type_time"),
        ("long", "expiration"),
        ("string", "comment"),
        ("long", "position"),
        ("long", "position_by"),
    )
]
_LAYOUT["AZSimpleRequest"] = [("string", "intent_id", None), ("AZNativeRequest", "request", None)]
_ENGINE = [("AZEnvelope", "envelope", None), ("string", "id", None)] + [
    ("AZ" + kind + "Checkpoint", name, None)
    for kind, name in (
        ("Feed", "feed"),
        ("H1", "h1"),
        ("Liquidity", "liquidity"),
        ("Ifvg", "ifvg"),
        ("OB", "order_block"),
        ("Strategy", "strategy"),
    )
]
_LAYOUT["AZSimpleControls"] = [("AZDailyEvidence", "baseline", None)]
_ENGINE += [("AZSimpleControls", "controls", None)] + [
    (kind, name, "")
    for kind, name in (
        ("AZPositionState", "positions"),
        ("AZConsumedRegion", "consumed_regions"),
        ("AZAttempt", "attempts"),
        ("AZIntent", "intents"),
    )
]
_LAYOUT["AZSimpleEngine"] = _ENGINE
_LAYOUT["AZSimpleState"] = [
    ("AZBinding", "binding", None),
    ("string", "profile_id", None),
    ("string", "profile_version", None),
    ("long", "generation", None),
    ("AZSimpleEngine", "engine", None),
    ("AZBar", "pending_m5", ""),
    ("AZBar", "pending_h1", ""),
    ("int", "m5_cursor", None),
    ("int", "h1_cursor", None),
    ("long", "startup_cutoff", None),
    ("long", "last_strategy_close", None),
    ("string", "reconciliation_phase", None),
    ("long", "reconciled_server", None),
    ("AZSimpleRequest", "requests", ""),
    ("AZClockMap", "clock", None),
    ("AZCalendarEvidence", "calendar", None),
    *_CACHES,
]


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


class _IO:
    def __init__(self, data=None):
        self.data, self.at, self.parts = data, 0, []

    def take(self, size):
        if size < 0 or size > len(self.data) - self.at:
            raise ValueError("partial binary payload")
        result = self.data[self.at : self.at + size]
        self.at += size
        return result

    def primitive(self, kind, value=None):
        reading = self.data is not None
        if kind == "string":
            if reading:
                size = self.primitive("int")
                if size == -1:
                    return None
                if not 0 <= size <= 1048576:
                    raise ValueError("text bound")
                raw = self.take(size)
                value = raw.decode("utf-8", errors="strict")
                if "\x00" in value:
                    raise ValueError("embedded text NUL")
                return value
            if value is None:
                self.primitive("int", -1)
                return
            if not isinstance(value, str) or "\x00" in value:
                raise ValueError("invalid text")
            raw = value.encode("utf-8")
            if len(raw) > 1048576:
                raise ValueError("text bound")
            self.primitive("int", len(raw))
            self.parts.append(raw)
            return
        fmt = {"bool": "<i", "int": "<i", "long": "<q", "double": "<d"}[kind]
        if reading:
            value = struct.unpack(fmt, self.take(struct.calcsize(fmt)))[0]
        if kind == "bool":
            if value not in (0, 1):
                raise ValueError("noncanonical boolean")
            value = bool(value)
        elif kind == "double":
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("nonfinite binary double")
        elif type(value) is not int:
            raise ValueError("integer required")
        if reading:
            return value
        self.parts.append(struct.pack(fmt, value))

    def code(self, kind, value=None):
        if kind not in _LAYOUT:
            return self.primitive(kind, value)
        reading = self.data is not None
        result = {} if reading else value
        if not isinstance(result, dict):
            raise ValueError("typed record required")
        for child, name, size in _LAYOUT[kind]:
            if size is None:
                item = self.code(child, None if reading else value[name])
            else:
                n = int(size) if size else (self.primitive("int") if reading else len(value[name]))
                if size == "" and not reading:
                    self.primitive("int", n)
                if (
                    n < 0
                    or n > 65536
                    or (reading and n > (len(self.data) - self.at) // _width(child))
                ):
                    raise ValueError("array resource bound")
                items = [None] * n if reading else value[name]
                if len(items) != n:
                    raise ValueError("fixed array length")
                item = [self.code(child, v) for v in items]
            if reading:
                result[name] = item
        return result


def _width(kind):
    if kind not in _LAYOUT:
        return 8 if kind in ("long", "double") else 4
    return sum(
        4 if size == "" else _width(child) * (1 if size is None else int(size))
        for child, _, size in _LAYOUT[kind]
    )


def _encode(kind, value):
    io = _IO()
    io.code(kind, value)
    raw = b"".join(io.parts)
    if len(raw) > MAX_BYTES:
        raise ValueError("binary payload size bound")
    return raw


def _decode(kind, raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("binary payload size bound")
    io = _IO(raw)
    try:
        value = io.code(kind)
    except (UnicodeError, struct.error, KeyError, TypeError) as exc:
        raise ValueError("malformed typed payload") from exc
    if io.at != len(raw) or _encode(kind, value) != raw:
        raise ValueError("noncanonical or trailing typed payload")
    return value


def encode_legacy(state):
    """Encode the reviewed full AZState, without an operating trailer."""
    return _encode("AZState", state)


def decode_legacy(raw):
    """Decode exact legacy bytes; caller separately validates the journal."""
    return _decode("AZState", raw)


def _wrap(kind, value):
    payload = _encode("AZSimple" + kind.title(), value)
    io = _IO()
    io.primitive("string", "az03-simple-" + kind)
    io.primitive("int", 1)
    io.primitive("int", len(payload))
    io.parts.append(payload)
    io.primitive("string", _sha(payload))
    return b"".join(io.parts)


def _unwrap(kind, raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES + 256:
        raise ValueError("compact size bound")
    io = _IO(raw)
    if io.primitive("string") != "az03-simple-" + kind or io.primitive("int") != 1:
        raise ValueError("compact tag/schema")
    size = io.primitive("int")
    if not 0 <= size <= MAX_BYTES:
        raise ValueError("compact payload bound")
    payload = io.take(size)
    if io.primitive("string") != _sha(payload) or io.at != len(raw):
        raise ValueError("compact checksum/trailing bytes")
    return _decode("AZSimple" + kind.title(), payload)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _bound(actual, binding):
    _require(actual == binding, "account binding mismatch")


def _spec(spec, binding):
    _bound(spec["envelope"]["binding"], binding)
    _require(
        all(
            spec[k] > 0
            for k in (
                "tick_size",
                "tick_value",
                "point",
                "contract_size",
                "volume_min",
                "volume_step",
            )
        )
        and spec["volume_max"] >= spec["volume_min"]
        and 0 <= spec["digits"] <= 8
        and spec["currency"] == "USD",
        "invalid native symbol specification",
    )


def _map(clock, binding):
    _bound(clock["envelope"]["binding"], binding)
    _require(
        clock["id"]
        and clock["map_version"]
        and clock["verified"]
        and clock["evidence_id"]["present"]
        and clock["evidence_id"]["value"],
        "historical map evidence required",
    )
    for name, start, end in (
        ("rows", "server_from", "server_until"),
        ("ny_rows", "utc_from", "utc_until"),
    ):
        rows = clock[name]
        _require(1 <= len(rows) <= 4096, "historical map row bound")
        previous = 0
        for row in sorted(rows, key=lambda r: r[start]):
            _require(
                0 < row[start] < row[end] <= 32535216000
                and row[start] >= previous
                and row["provenance"]
                and row["version"],
                "invalid or overlapping map interval",
            )
            previous = row[end]
            if name == "rows":
                _require(
                    -86400 <= row["offset_seconds"] <= 86400
                    and row["server_from"] - row["offset_seconds"] == row["utc_from"]
                    and row["server_until"] - row["offset_seconds"] == row["utc_until"],
                    "map UTC interval mismatch",
                )
            else:
                _require(row["offset_seconds"] in (-18000, -14400), "invalid dated NY offset")


def _mapped(clock, server):
    matches = [r for r in clock["rows"] if r["server_from"] <= server < r["server_until"]]
    _require(len(matches) == 1, "historical mapping unavailable for retained instant")
    return server - matches[0]["offset_seconds"]


def _map_extends(original, current, binding):
    """Market.mqh's complete interval check; no endpoint-only sampling."""
    _map(original, binding)
    _map(current, binding)
    _require(
        (original["id"], original["map_version"]) == (current["id"], current["map_version"]),
        "effective map identity conflict",
    )
    for field, start, end in (
        ("rows", "server_from", "server_until"),
        ("ny_rows", "utc_from", "utc_until"),
    ):
        rows = sorted(current[field], key=lambda r: r[start])
        at = 0
        for old in sorted(original[field], key=lambda r: r[start]):
            cursor = old[start]
            while cursor < old[end]:
                while at < len(rows) and rows[at][end] <= cursor:
                    at += 1
                _require(
                    at < len(rows)
                    and rows[at][start] <= cursor < rows[at][end]
                    and rows[at]["offset_seconds"] == old["offset_seconds"],
                    "effective historical mapping changed or removed",
                )
                cursor = min(old[end], rows[at][end])


def _be(policy, binding):
    _bound(policy["binding"], binding)
    _require(
        policy["id"]
        and policy["source_id"]
        and policy["version"]
        and policy["reserve_per_lot"]["present"]
        and policy["reserve_per_lot"]["value"] >= 0,
        "original BE evidence required",
    )


def _baseline(v, binding):
    if not v["id"]:
        _require(not v["verified"] and not v["official"], "partial baseline")
        return
    _bound(v["envelope"]["binding"], binding)
    from datetime import UTC, datetime

    _require(
        v["verified"]
        and v["source_id"]
        and v["history_id"]
        and _hex(v["ledger_digest"])
        and v["boundary_server"] > 0
        and v["boundary_server"] % 86400 == 0
        and v["day"] == datetime.fromtimestamp(v["boundary_server"], UTC).strftime("%Y-%m-%d")
        and v["valid_until_server"] == v["boundary_server"] + 86400
        and v["daily_fraction"] == 0.03
        and v["total_floor"] == 90000
        and v["operational_buffer"] == 200
        and all(v[k] > 0 for k in ("starting_balance", "starting_equity", "current_ledger_balance"))
        and (
            (
                v["method"] == "flat_ledger"
                and not v["official"]
                and abs(v["starting_equity"] - v["starting_balance"]) <= 0.005
            )
            or (v["method"] == "the5ers_official" and v["official"] and v["source_id"] == "The5ers")
        ),
        "invalid genuine baseline",
    )


def _hex(text):
    return isinstance(text, str) and len(text) == 64 and all(c in "0123456789abcdef" for c in text)


def _history_digest(h):
    io = _IO()
    io.code("AZBinding", h["envelope"]["binding"])
    for kind, name in (
        ("string", "id"),
        ("string", "coverage_id"),
        ("long", "from_server"),
        ("long", "until_server"),
        ("bool", "synchronized"),
        ("bool", "complete"),
        ("bool", "flat_at_start"),
        ("double", "opening_balance"),
    ):
        io.primitive(kind, h[name])
    # Broker AZHistoryDigest has a different AZCashDeal order from StateCodec.
    for array, fields in (
        (
            "deals",
            [("string", n) for n in ("id", "kind", "position_id", "direction")]
            + [
                ("long", "server_epoch"),
                ("long", "server_msc"),
                ("double", "cash"),
                ("double", "lots"),
            ]
            + [("string", n) for n in ("order_id", "symbol", "magic", "reason")]
            + [("double", "price")],
        ),
        ("orders", [(k, n) for k, n, _ in _LAYOUT["AZHistoryOrder"]]),
    ):
        io.primitive("int", len(h[array]))
        for item in h[array]:
            for kind, name in fields:
                io.primitive(kind, item[name])
    return _sha(b"".join(io.parts))


def _plan_digest(p):
    """Readiness.mqh AZPlanDigest, including original setup and cost bytes."""
    io = _IO()
    io.code("AZBinding", p["envelope"]["binding"])
    for kind, name in (
        [("string", n) for n in ("id", "setup_id", "quote_id", "direction")]
        + [("double", n) for n in ("entry", "stop", "target", "lots", "planned_price_loss")]
        + [
            ("string", "snapshot_id"),
            ("string", "economics_id"),
            ("long", "server_epoch"),
            ("double", "cost_reserve"),
            ("double", "required_margin"),
        ]
    ):
        io.primitive(kind, p[name])
    io.code("AZSetup", p["setup"])
    c = p["costs"]
    io.code("AZBinding", c["envelope"]["binding"])
    io.primitive("double", c["spread"])
    for name in ("commission", "slippage", "financing"):
        io.code("AZOptionalNumber", c[name])
    for kind, name in (
        ("bool", "proxy"),
        ("string", "economics_id"),
        ("long", "valid_from"),
        ("long", "valid_until"),
    ):
        io.primitive(kind, c[name])
    return _sha(b"".join(io.parts))


def _caches(v, binding):
    c = v["calendar"]
    if not c["id"]:
        _require(
            c["binding"] in (binding, dict.fromkeys(binding, ""))
            and not c["source_id"]
            and c["from_utc"] == c["until_utc"] == v["calendar_checked_utc"] == 0
            and not c["events"],
            "partial calendar evidence",
        )
    else:
        _bound(c["binding"], binding)
        _require(
            c["source_id"]
            and 0 < c["from_utc"] < c["until_utc"]
            and v["calendar_checked_utc"] >= 0
            and len(c["events"]) <= 4096,
            "invalid calendar evidence",
        )
        for event in c["events"]:
            _require(
                event["id"]
                and event["currency"]
                and c["from_utc"] <= event["from_utc"] <= event["until_utc"] <= c["until_utc"],
                "invalid calendar event",
            )
    if not v["current_checked_server"]:
        _require(
            all(not v[n] for _, n, _ in _CACHES if n != "calendar_checked_utc"),
            "partial current clock cache",
        )
    else:
        _require(
            v["current_checked_utc"] > 0
            and v["current_expires_server"] > v["current_checked_server"]
            and -86400 <= v["current_offset_seconds"] <= 86400
            and v["current_checked_server"] - v["current_checked_utc"]
            == v["current_offset_seconds"]
            and v["utc_source_a"]
            and v["utc_source_b"]
            and v["utc_source_a"] != v["utc_source_b"],
            "invalid current clock cache",
        )


def _profile_valid(v, binding):
    _bound(v["binding"], binding)
    _require(
        v["id"]
        and v["version"]
        and v["source_id"]
        and _hex(v["source_digest"])
        and 0 < v["created_utc"] < v["expires_utc"],
        "invalid profile provenance/expiry",
    )
    _spec(v["spec"], binding)
    _map(v["clock"], binding)
    _be(v["be_policy"], binding)
    _require(1 <= len(v["economics"]) <= 128, "economics policy bound")
    seen = set()
    for e in v["economics"]:
        _require(
            e["symbol"] not in seen
            and e["id"]
            and e["source_id"]
            and 0 < e["valid_from"] < e["valid_until"],
            "invalid evidenced economics",
        )
        seen.add(e["symbol"])
        _spec(e["spec"], dict(binding, symbol=e["symbol"]))
        _require(
            all(
                e[k] >= 0
                for k in (
                    "volume_limit",
                    "commission_per_lot",
                    "future_swap_per_lot",
                    "deviation_per_lot",
                )
            ),
            "invalid economics costs",
        )
    _require(binding["symbol"] in seen, "own economics policy missing")
    h = v["anchor"]
    _bound(h["envelope"]["binding"], binding)
    _require(
        h["complete"]
        and h["synchronized"]
        and h["flat_at_start"]
        and h["id"]
        and h["coverage_id"]
        and 0 < h["from_server"] <= h["until_server"]
        and h["opening_balance"] > 0
        and _history_digest(h) == h["ledger_digest"],
        "invalid genuine anchor ledger digest",
    )
    _baseline(v["baseline"], binding)
    _caches(v, binding)


def _state_valid(v, binding):
    _bound(v["binding"], binding)
    e = v["engine"]
    _bound(e["envelope"]["binding"], binding)
    _require(
        e["envelope"]["version"] == "az03-native-v1"
        and e["envelope"]["kind"] == "state"
        and v["profile_id"]
        and v["profile_version"]
        and v["generation"] >= 0
        and v["reconciliation_phase"]
        and min(v["startup_cutoff"], v["last_strategy_close"], v["reconciled_server"]) >= 0,
        "invalid compact lifecycle identity",
    )
    _baseline(e["controls"]["baseline"], binding)
    _caches(v, binding)
    if v["clock"]["id"]:
        _map(v["clock"], binding)
    else:
        _require(
            not e["strategy"]["configured"]
            and not e["feed"]["map_id"]
            and not v["clock"]["rows"]
            and not v["clock"]["ny_rows"],
            "initialized state missing effective map",
        )
    for name, limit in (("pending_m5", 255), ("pending_h1", 127)):
        bars = v[name]
        _require(
            len(bars) <= limit and 0 <= v[name[8:10].lower() + "_cursor"] <= len(bars),
            "pending cursor/batch bound",
        )
        previous = -1
        for bar in bars:
            _bound(bar["envelope"]["binding"], binding)
            _require(
                bar["id"]
                and bar["server_open"] > previous
                and bar["server_close"] > bar["server_open"],
                "invalid pending bar ordering",
            )
            previous = bar["server_open"]
    for parent, field, limit in (
        (e["feed"], "m5", 200),
        (e["feed"], "h1", 100),
        (e["strategy"], "history", 200),
        (e["strategy"], "selected", 2),
        (e["feed"], "volume_revisions", 384),
        (e["feed"], "volume_fingerprints", 768),
        (e, "positions", 4096),
        (e, "intents", 4096),
        (e, "attempts", 65536),
        (e, "consumed_regions", 65536),
    ):
        _require(len(parent[field]) <= limit, "lifecycle array bound")
    if e["strategy"]["configured"]:
        _spec(e["strategy"]["spec"], binding)
        m = e["strategy"]["map"]
        _bound(m["envelope"]["binding"], binding)
        _require(
            (e["feed"]["map_id"], e["feed"]["map_version"])
            == (m["id"], m["map_version"])
            == (v["clock"]["id"], v["clock"]["map_version"]),
            "strategy/feed effective map identity mismatch",
        )
    f = e["feed"]
    _require(
        0 <= f["last_acknowledged_revision"] < f["next_revision_sequence"]
        and len(f["volume_revisions"])
        == f["next_revision_sequence"] - f["last_acknowledged_revision"] - 1,
        "missing volume revision evidence",
    )
    _require(
        all(
            r["sequence"] == f["last_acknowledged_revision"] + i + 1
            for i, r in enumerate(f["volume_revisions"])
        ),
        "volume revision order",
    )
    for array, key in (("intents", "id"), ("attempts", "id"), ("positions", "ticket")):
        ids = [r[key] for r in e[array]]
        _require(all(ids) and len(set(ids)) == len(ids), "duplicate or missing lifecycle identity")
    for intent in e["intents"]:
        _bound(intent["envelope"]["binding"], binding)
    for p in e["positions"]:
        _bound(p["envelope"]["binding"], binding)
        _bound(p["setup"]["envelope"]["binding"], binding)
        _require(
            p["ticket"].isdecimal() and int(p["ticket"]) > 0 and p["setup_id"] == p["setup"]["id"],
            "invalid original position identity",
        )
        _be(p["be_policy"], binding)
    for r in e["consumed_regions"]:
        _require(
            r["region_id"]
            and r["setup_id"]
            and r["evidence_id"]
            and 0 < r["low"] <= r["high"]
            and r["entered"] > 0,
            "invalid consumed region",
        )
    ids = [r["intent_id"] for r in v["requests"]]
    _require(len(ids) <= 4096 and len(ids) == len(set(ids)), "duplicate native request")
    intent_ids = {r["id"] for r in e["intents"]}
    for r in v["requests"]:
        request = r["request"]
        _require(
            r["intent_id"] in intent_ids
            and request["symbol"] == binding["symbol"]
            and request["magic"] == int(binding["magic"])
            and request["action"] in (1, 6),
            "invalid native request binding",
        )


def encode_profile(profile):
    _profile_valid(profile, _binding(profile["binding"]))
    return _wrap("profile", profile)


def decode_profile(raw, binding):
    profile = _unwrap("profile", raw)
    _profile_valid(profile, _binding(binding))
    return profile


def encode_state(state):
    _state_valid(state, _binding(state["binding"]))
    return _wrap("state", state)


def decode_state(raw, binding):
    state = _unwrap("state", raw)
    _state_valid(state, _binding(binding))
    return state


def _empty(kind):
    if kind not in _LAYOUT:
        return {"string": "", "bool": False, "int": 0, "long": 0, "double": 0.0}[kind]
    return {
        name: ([] if size == "" else [_empty(child) for _ in range(int(size))])
        if size is not None
        else _empty(child)
        for child, name, size in _LAYOUT[kind]
    }


def _envelope(kind, binding):
    return dict(
        version="az03-native-v1",
        kind=kind,
        time_basis="broker",
        binding=dict(binding),
        utc=dict(present=False, value=""),
    )


def write_interop_fixture(destination):
    """Write nonprivate native decoder fixtures. No journal/authority is created."""
    binding = dict(server="AZ03-Simple-Fixture", login="10001", symbol="NAS100", magic="93401")
    p = _empty("AZSimpleProfile")
    p.update(
        binding=binding,
        id="fixture-profile",
        version="1",
        source_id="fixture-import",
        source_digest="a" * 64,
        created_utc=1699990000,
        expires_utc=1700100000,
    )
    p["spec"].update(
        envelope=_envelope("symbol_spec", binding),
        tick_size=0.01,
        tick_value=1.0,
        point=0.01,
        contract_size=100.0,
        volume_min=0.01,
        volume_max=100.0,
        volume_step=0.01,
        digits=2,
        currency="USD",
    )
    p["clock"].update(
        envelope=_envelope("clock_map", binding),
        id="fixture-map",
        map_version="1",
        verified=True,
        evidence_id=dict(present=True, value="fixture-dated-map"),
        server_from=1699900000,
        server_until=1700200000,
        offset_seconds=7200,
        rows=[
            dict(
                server_from=1699900000,
                server_until=1700200000,
                utc_from=1699892800,
                utc_until=1700192800,
                offset_seconds=7200,
                provenance="fixture historical evidence",
                version="1",
            )
        ],
        ny_rows=[
            dict(
                utc_from=1699892800,
                utc_until=1700192800,
                offset_seconds=-18000,
                provenance="fixture dated NY evidence",
                version="1",
            )
        ],
    )
    p["economics"] = [
        dict(
            symbol="NAS100",
            id="actual-policy",
            source_id="fixture-policy",
            valid_from=1699990000,
            valid_until=1700100000,
            spec=copy.deepcopy(p["spec"]),
            volume_limit=0.0,
            commission_per_lot=3.5,
            future_swap_per_lot=2.0,
            deviation_per_lot=1.0,
        )
    ]
    p["be_policy"].update(
        binding=binding,
        id="original-be",
        source_id="fixture-be",
        version="1",
        reserve_per_lot=dict(present=True, value=6.5),
    )
    p["anchor"].update(
        envelope=_envelope("broker_history", binding),
        id="genuine-imported-anchor",
        coverage_id="fixture-complete",
        from_server=1699900000,
        until_server=1699900000,
        synchronized=True,
        complete=True,
        flat_at_start=True,
        opening_balance=100000.0,
    )
    p["anchor"]["ledger_digest"] = _history_digest(p["anchor"])
    p["baseline"].update(
        envelope=_envelope("daily_evidence", binding),
        id="actual-flat-day",
        day="2023-11-14",
        source_id="fixture-ledger",
        method="flat_ledger",
        history_id=p["anchor"]["id"],
        ledger_digest=p["anchor"]["ledger_digest"],
        verified=True,
        boundary_server=1699920000,
        valid_until_server=1700006400,
        starting_balance=100000.0,
        starting_equity=100000.0,
        current_ledger_balance=100000.0,
        daily_fraction=0.03,
        total_floor=90000.0,
        operational_buffer=200.0,
    )
    p["calendar"].update(
        binding=binding,
        id="calendar",
        source_id="fixture-calendar",
        from_utc=1699990000,
        until_utc=1700100000,
        events=[
            dict(id="fixture-event", currency="USD", from_utc=1700001000, until_utc=1700001600)
        ],
    )
    p.update(
        calendar_checked_utc=1699999999,
        current_checked_server=1700000000,
        current_checked_utc=1699992800,
        current_expires_server=1700000300,
        current_offset_seconds=7200,
        utc_source_a="fixture-a",
        utc_source_b="fixture-b",
    )
    s = _empty("AZSimpleState")
    s.update(
        binding=binding,
        profile_id=p["id"],
        profile_version="1",
        generation=3,
        startup_cutoff=1700000000,
        last_strategy_close=1699999800,
        reconciliation_phase="unknown",
        reconciled_server=1699999990,
        m5_cursor=1,
        h1_cursor=0,
    )
    e = s["engine"]
    e.update(envelope=_envelope("state", binding), id="fixture-state")
    e["feed"].update(
        map_id="fixture-map", map_version="1", symbol="NAS100", next_revision_sequence=1
    )
    e["controls"]["baseline"] = copy.deepcopy(p["baseline"])
    e["strategy"].update(
        configured=True, spec=copy.deepcopy(p["spec"]), map=copy.deepcopy(p["clock"]), index=761
    )
    e["strategy"]["opening"]["windows"][1].update(phase=3, count=9)
    e["liquidity"]["index"] = 761
    e["ifvg"]["context_floor"] = 622
    e["order_block"]["index"] = 761
    e["consumed_regions"] = [
        dict(
            region_id="used-region",
            structure_id="structure",
            utc="2023-11-14T22:13:20Z",
            setup_id="setup",
            evidence_id="evidence",
            low=99.0,
            high=101.0,
            entered=1700000000,
        )
    ]
    e["attempts"] = [
        dict(id="fixture-attempt", setup_id="setup", utc="2023-11-14T22:13:20Z", status="unknown")
    ]
    intent = _empty("AZIntent")
    intent.update(
        envelope=_envelope("intent", binding),
        id="fixture-intent",
        setup_id="setup",
        action="entry",
        status="unknown",
        plan_id="fixture-plan",
        created_server=1699999990,
        requested_sl=99.0,
        requested_tp=103.0625,
        snapshot_digest="d" * 64,
    )
    intent["be_policy"] = copy.deepcopy(p["be_policy"])
    intent["plan"].update(
        envelope=_envelope("plan", binding),
        id="fixture-plan",
        setup_id="setup",
        direction="long",
        entry=100.25,
        stop=99.0,
        target=103.0625,
        lots=0.25,
        planned_price_loss=31.25,
        proof_digest="e" * 64,
    )
    intent["plan"]["setup"].update(
        envelope=_envelope("setup", binding),
        id="setup",
        direction="long",
        entry=100.25,
        stop=99.0,
        target=103.0625,
    )
    intent["plan"]["costs"]["envelope"] = _envelope("costs", binding)
    intent["plan"]["proof_digest"] = _plan_digest(intent["plan"])
    e["intents"] = [intent]
    s["requests"] = [
        dict(
            intent_id="fixture-intent",
            request=dict(
                action=1,
                magic=93401,
                order=9223372036854775807,
                symbol="NAS100",
                volume=0.25,
                price=100.25,
                stoplimit=99.75,
                sl=99.0,
                tp=103.0625,
                deviation=37,
                type=0,
                type_filling=0,
                type_time=2,
                expiration=1700003600,
                comment="fixture-intent",
                position=7654321,
                position_by=-1,
            ),
        )
    ]
    for frame, seconds, count in (("m5", 300, 2), ("h1", 3600, 1)):
        for i in range(count):
            bar = _empty("AZBar")
            bar.update(
                envelope=_envelope("bar", binding),
                id=frame + str(i),
                timeframe=frame.upper(),
                server_open=1699992000 + i * seconds,
                server_close=1699992000 + (i + 1) * seconds,
                open=100.0,
                high=101.0,
                low=99.0,
                close=100.5,
                volume=123.0,
            )
            s["pending_" + frame].append(bar)
    for name in ("clock", "calendar", *[n for _, n, _ in _CACHES]):
        s[name] = copy.deepcopy(p[name])
    destination = _path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, raw in (
        ("simple-profile.bin", encode_profile(p)),
        ("simple-state.bin", encode_state(s)),
    ):
        path = _path(destination / name)
        _require(not path.exists(), "fixture output already exists")
        path.write_bytes(raw)
        files[name] = dict(size=len(raw), sha256=_sha(raw))
    manifest = dict(version="az03-simple-interop-v1", schema=1, binding=binding, files=files)
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def _path(value):
    path = Path(value)
    _require(
        ".." not in path.parts and not str(path).startswith("\\\\"), "local bounded path required"
    )
    path = path.absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            _require(
                not item.is_symlink()
                and not (
                    getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                ),
                "reparse/symlink path refused",
            )
    return path


@cache
def _windows_files():
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetFinalPathNameByHandleW.argtypes = [
        wintypes.HANDLE,
        wintypes.LPWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
    ]
    kernel.GetFinalPathNameByHandleW.restype = wintypes.DWORD
    kernel.GetFileInformationByHandleEx.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
    return kernel


@contextmanager
def _native_open(path, *, directory=False, exclusive=False):
    """Open the named object itself; Windows handles deny rename/deletion."""
    if os.name == "nt":
        import msvcrt
        from ctypes import wintypes

        kernel = _windows_files()
        # OPEN_REPARSE_POINT never follows a final junction/symlink. Directory
        # handles also omit FILE_SHARE_DELETE, pinning each checked ancestor.
        flags = 0x00200000 | (0x02000000 if directory else 0x80)
        share = 0 if exclusive else (3 if directory else 1)
        # Attribute-only opens do not participate in Windows share-access
        # exclusion. GENERIC_READ is required to pin directory rename too.
        access = 0x80000000
        handle = kernel.CreateFileW(str(path), access, share, None, 3, flags, None)
        _require(handle != wintypes.HANDLE(-1).value, "conflicting owner or unavailable input")
        try:
            descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            kernel.CloseHandle(handle)
            raise
    else:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        if directory:
            flags |= getattr(os, "O_DIRECTORY", 0)
        descriptor = os.open(path, flags)
    if directory:
        # Python binary streams reject directory descriptors. Keep the real
        # descriptor for fstat/native identity checks without constructing IO.
        try:
            yield SimpleNamespace(fileno=lambda: descriptor)
        finally:
            os.close(descriptor)
    else:
        # fdopen owns and closes the OS handle, including on exceptions.
        with os.fdopen(descriptor, "rb") as stream:
            yield stream


def _identity(info):
    return info.st_dev, info.st_ino


def _input_stamp(info):
    return _identity(info), info.st_size, info.st_mtime_ns


def _safe_object(info, *, directory):
    _require(
        not stat.S_ISLNK(info.st_mode)
        and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        and (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)),
        "reparse or unexpected input object",
    )


def _opened_identity(path, before, stream, *, directory=False):
    opened = os.fstat(stream.fileno())
    _safe_object(opened, directory=directory)
    _require(_identity(before) == _identity(opened), "opened input identity changed")
    if os.name == "nt":
        import msvcrt
        from ctypes import wintypes

        handle = msvcrt.get_osfhandle(stream.fileno())
        kernel = _windows_files()
        attributes = (wintypes.DWORD * 2)()
        _require(
            kernel.GetFileInformationByHandleEx(handle, 9, attributes, ctypes.sizeof(attributes))
            and not (attributes[0] & 0x400),
            "opened input reparse identity unavailable",
        )
        buffer = ctypes.create_unicode_buffer(32768)
        length = kernel.GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
        _require(0 < length < len(buffer), "opened input path identity unavailable")
        final = buffer.value
        if final.startswith("\\\\?\\"):
            final = final[4:]
        _require(
            os.path.normcase(final) == os.path.normcase(str(path)),
            "opened input path identity changed",
        )
    _require(_identity(path.lstat()) == _identity(opened), "input path identity changed")
    return opened


def _check_anchors(anchors):
    for path, identity in anchors:
        current = path.lstat()
        _safe_object(current, directory=True)
        _require(_identity(current) == identity, "input ancestor identity changed")


@contextmanager
def _anchor_ancestors(path):
    """Pin existing directories from root downward before opening a leaf."""
    anchors = []
    with ExitStack() as handles:
        for parent in reversed(path.parents):
            try:
                before = parent.lstat()
            except FileNotFoundError:
                break
            _safe_object(before, directory=True)
            stream = handles.enter_context(_native_open(parent, directory=True))
            opened = _opened_identity(parent, before, stream, directory=True)
            anchors.append((parent, _identity(opened)))
        _check_anchors(anchors)
        try:
            yield anchors
        finally:
            _check_anchors(anchors)


@contextmanager
def _open_input(path, *, exclusive=False):
    path = _path(path)
    with _anchor_ancestors(path):
        before = path.lstat()
        _safe_object(before, directory=False)
        with _native_open(path, exclusive=exclusive) as stream:
            opened = _opened_identity(path, before, stream)
            _require(_input_stamp(before) == _input_stamp(opened), "input changed during open")
            try:
                yield stream
            finally:
                after = _opened_identity(path, opened, stream)
                _require(_input_stamp(after) == _input_stamp(opened), "input changed during read")


@contextmanager
def _exclusive_marker(path):
    """Take the same denied-sharing file identity used by the native owner."""
    with _open_input(path, exclusive=True) as stream:
        if os.name != "nt":
            import fcntl

            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise ValueError("conflicting owner") from exc
        yield


def _read(path, *, maximum=MAX_BYTES + 256):
    _require(
        type(maximum) is int and 0 <= maximum <= MAX_JOURNAL_BYTES, "invalid input size budget"
    )
    with _open_input(path) as stream:
        size = os.fstat(stream.fileno()).st_size
        _require(size <= maximum, "missing or oversized input")
        # At most maximum+1 bytes; expected-size+1 also detects growth without
        # preallocating the whole 512 MiB journal budget for a smaller input.
        raw = stream.read(min(maximum, size) + 1)
        _require(len(raw) <= maximum, "oversized input read")
        _require(len(raw) == size, "input changed during bounded read")
        return raw


def _expiry(clock, economics):
    starts, ends, methods = [], [], []
    for e in economics:
        starts.append(_mapped(clock, e["valid_from"]))
        try:
            ends.append(_mapped(clock, e["valid_until"]))
            methods.append("dated_map")
        except ValueError:
            ends.append(e["valid_until"] - 86400)
            methods.append("conservative_economics_bound")
    return max(starts), min(ends), sorted(set(methods))


def _transfer(state, checkpoint, binding, digest, now):
    c = state["controls"]["configuration"]
    _require(
        c["confirmed"]
        and c["id"]
        and c["version"]
        and c["source_id"]
        and _hex(c["build_hash"])
        and _hex(c["reference_hash"]),
        "confirmed official committed configuration required",
    )
    _bound(c["binding"], binding)
    _require(not state["manual"], "unsupported manual adoption state; original preserved")
    _require(
        not state["pending_events"], "unsupported unpublished legacy events; original preserved"
    )
    effective = copy.deepcopy(c["clock"])
    if checkpoint is not None:
        from az03_native.service_contracts import (
            decode_checkpoint,
            encode_checkpoint,
            encode_clock_map,
        )

        decoded = decode_checkpoint(checkpoint)
        _require(encode_checkpoint(decoded) == checkpoint, "operating checkpoint byte mismatch")
        policy = decoded["policy"]
        if policy["id"]:
            _bound(policy["binding"], binding)
            _require(
                _hex(policy["build_hash"])
                and policy["reference_hash"] == c["reference_hash"]
                and policy["config_id"] == c["id"]
                and policy["config_version"] == c["version"]
                and policy["historical_digest"] == _sha(_encode("AZClockMap", c["clock"])),
                "operating policy configuration identity mismatch",
            )
            # Approved legacy binary upgrades retained the old policy/proof
            # build identity. No authority is transferred, and all operating
            # coverage must still be absent below. Never rewrite old proof
            # identity to pretend the new configuration produced it.
        _require(len(decoded["lineages"]) <= 128, "operating lineage resource bound")
        for lineage in decoded["lineages"]:
            _bound(lineage["policy"]["binding"], binding)
            _bound(lineage["historical"]["envelope"]["binding"], binding)
            historical_bytes = encode_clock_map(lineage["historical"])
            _map(_decode("AZClockMap", historical_bytes), binding)
            _require(
                lineage["historical_digest"] == _sha(historical_bytes)
                and lineage["policy"]["historical_digest"] == lineage["historical_digest"],
                "operating lineage historical identity mismatch",
            )
            _require(
                not lineage["coverage"]["rows"],
                "unsupported operating coverage requires proof-store validation",
            )
        _require(
            not decoded["coverage"]["rows"],
            "unsupported operating coverage requires proof-store validation",
        )
    _map(effective, binding)
    if state["strategy"]["configured"]:
        _require(
            state["strategy"]["map"] == effective,
            "committed effective strategy map differs from validated historical map",
        )
    for intent in state["intents"]:
        _require(
            intent["action"] in ("entry", "sltp", "tp_correction", "protection_conflict")
            and intent["status"] in ("prepared", "unknown", "filled", "cancelled", "rejected"),
            "unsupported legacy intent action/status",
        )
        _bound(intent["envelope"]["binding"], binding)
        if intent["action"] == "entry":
            plan = intent["plan"]
            _bound(plan["envelope"]["binding"], binding)
            _bound(plan["setup"]["envelope"]["binding"], binding)
            _bound(plan["costs"]["envelope"]["binding"], binding)
            _require(
                plan["id"] == intent["plan_id"]
                and plan["setup_id"] == intent["setup_id"] == plan["setup"]["id"]
                and plan["direction"] in ("long", "short")
                and all(plan[n] > 0 for n in ("entry", "stop", "target", "lots"))
                and _hex(plan["proof_digest"]),
                "unsupported original legacy intent lineage",
            )
            _require(
                _plan_digest(plan) == plan["proof_digest"], "original legacy plan proof mismatch"
            )
        else:
            _require(
                intent["status"] in ("filled", "cancelled", "rejected"),
                "unsupported unresolved legacy amendment lacks frozen native request",
            )
        _be(intent["be_policy"], binding)
    p = _empty("AZSimpleProfile")
    p.update(
        binding=binding,
        id=c["id"],
        version=c["version"],
        source_id=c["source_id"],
        source_digest=digest,
    )
    for name in ("clock", "economics", "anchor", "be_policy"):
        p[name] = copy.deepcopy(c[name])
    own = [e for e in c["economics"] if e["symbol"] == binding["symbol"]]
    _require(len(own) == 1, "unique own economics required")
    p["spec"] = copy.deepcopy(own[0]["spec"])
    p["baseline"] = copy.deepcopy(state["controls"]["baseline"])
    p["calendar"]["binding"] = binding
    created, expires, methods = _expiry(c["clock"], c["economics"])
    p.update(created_utc=created, expires_utc=expires)
    _require(type(now) is int and created <= now < expires, "profile evidence expired or future")
    s = _empty("AZSimpleState")
    s.update(
        binding=binding,
        profile_id=p["id"],
        profile_version=p["version"],
        generation=1,
        startup_cutoff=state["controller"]["startup_server"],
        # Legacy Controller stores server_close; Simple and Opening store UTC.
        # The committed dated map is the only conversion authority.
        last_strategy_close=_mapped(effective, state["controller"]["last_strategy_close"])
        if state["controller"]["last_strategy_close"]
        else 0,
        reconciliation_phase="unknown"
        if any(i["status"] in ("prepared", "unknown") for i in state["intents"])
        else "required",
        clock=effective,
    )
    for _, name, _ in _ENGINE:
        s["engine"][name] = (
            copy.deepcopy(state[name])
            if name != "controls"
            else dict(baseline=copy.deepcopy(p["baseline"]))
        )
    for name in ("pending_m5", "pending_h1"):
        s[name] = copy.deepcopy(state["controller"][name])
    s["calendar"]["binding"] = binding
    # Controller stores remaining batches, no consumed cursor. Preserve every
    # retained bar and restart the remaining batches at zero.
    _retained_bar_mapping(s["engine"], effective, binding, allow_symbol_only=True)
    _retained_bar_mapping(s["pending_m5"], effective, binding)
    _retained_bar_mapping(s["pending_h1"], effective, binding)
    _legacy_pending_valid(s, effective)
    instant = s["engine"]["feed"]["last_server_epoch"]
    if instant:
        _mapped(effective, instant)
    return p, s, methods


def _legacy_pending_valid(state, clock):
    """Validate the remaining legacy batch against Market.PendingValid."""
    strategy = state["engine"]["strategy"]
    last = state["last_strategy_close"]
    _require(last == strategy["opening"]["last_close"], "legacy consumer watermark mismatch")
    if not strategy["configured"]:
        _require(
            last == 0 and not state["pending_m5"] and not state["pending_h1"],
            "unconfigured legacy consumer has watermark or pending inputs",
        )
    for name, seconds in (("pending_m5", 300), ("pending_h1", 3600)):
        previous_close = 0
        for bar in state[name]:
            opened = _mapped(clock, bar["server_open"])
            closed = _mapped(clock, bar["server_close"])
            _require(
                bar["timeframe"] == name[8:].upper()
                and bar["server_close"] - bar["server_open"] == seconds
                and closed - opened == seconds
                and bar["server_open"] >= previous_close,
                "invalid mapped pending interval",
            )
            for edge, instant in (("open", opened), ("close", closed)):
                stamp = bar["utc_" + edge]
                _require(
                    stamp["present"]
                    and stamp["value"]
                    == datetime.fromtimestamp(instant, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "pending UTC stamp differs from original mapping",
                )
            _require(closed > last, "pending consumer watermark mismatch")
            previous_close = bar["server_close"]


def _retained_bar_mapping(value, clock, binding, *, allow_symbol_only=False):
    if isinstance(value, list):
        for item in value:
            _retained_bar_mapping(item, clock, binding, allow_symbol_only=allow_symbol_only)
    elif isinstance(value, dict):
        if {"server_open", "server_close", "timeframe", "envelope"} <= value.keys():
            if value["server_open"] or value["server_close"]:
                actual = value["envelope"]["binding"]
                # Native legacy Feed.Read populated only symbol. Restore uses
                # that original symbol plus the bound checkpoint/map. Preserve
                # its NULL/empty account metadata exactly, never enrich it.
                symbol_only = actual["symbol"] == binding["symbol"] and all(
                    actual[k] in (None, "") for k in ("server", "login", "magic")
                )
                _require(
                    actual == binding or (allow_symbol_only and symbol_only),
                    "retained bar account binding mismatch",
                )
                _require(
                    0 < value["server_open"] < value["server_close"], "invalid retained bar mapping"
                )
                for instant in (value["server_open"], value["server_close"] - 1):
                    _mapped(clock, instant)
        for item in value.values():
            _retained_bar_mapping(item, clock, binding, allow_symbol_only=allow_symbol_only)


def export_simple_profile(source_home, destination, binding, *, now_utc):
    """Export once atomically; compatible later checkpoints are never reset."""
    binding = _binding(binding)
    home, target = _path(source_home), _path(destination)
    _require(home.name == binding_directory_hash(binding), "source home binding hash mismatch")
    _require(
        target != home
        and target not in home.parents
        and (home not in target.parents or target == home / "simple"),
        "destination overlaps legacy source",
    )
    _require(home.is_dir(), "source home missing")
    ancestor = target.parent
    while not ancestor.exists():
        ancestor = ancestor.parent
    _require(ancestor.stat().st_dev == home.stat().st_dev, "destination must share source volume")
    with _anchor_ancestors(target / ".anchor"), _exclusive_marker(home / "owner.bin"):
        before = _read(home / "journal.bin", maximum=MAX_JOURNAL_BYTES)
        records = _journal_records(before, binding)
        _, digest, payload = records[max(records)]
        legacy, checkpoint = decode_state_with_trailer(payload)
        state = decode_legacy(legacy)
        _require(encode_legacy(state) == legacy, "legacy full-state byte mismatch")
        p, s, methods = _transfer(state, checkpoint, binding, digest, now_utc)
        profile_raw, state_raw = encode_profile(p), encode_state(s)
        # Full validation before creating any destination artifact.
        decode_profile(profile_raw, binding)
        decode_state(state_raw, binding)
        status = "exported"
        if target.exists():
            _require(target.is_dir(), "conflicting destination")
            _require(
                {p.name for p in target.iterdir()}
                <= {"profile.bin", "state.bin", "owner.lock", "state.next"},
                "unrelated destination files",
            )
            actual_profile = _read(target / "profile.bin")
            actual_state = _read(target / "state.bin")
            _require(actual_profile == profile_raw, "existing Simple profile conflicts with source")
            current = decode_state(actual_state, binding)
            _require(
                current["profile_id"] == p["id"]
                and current["profile_version"] == p["version"]
                and current["generation"] >= s["generation"],
                "existing Simple lifecycle conflicts",
            )
            _require(
                current["generation"] > s["generation"] or actual_state == state_raw,
                "same-generation Simple checkpoint conflicts",
            )
            _map_extends(p["clock"], current["clock"], binding)
            if current["engine"]["strategy"]["configured"]:
                _map_extends(current["engine"]["strategy"]["map"], current["clock"], binding)
            _retained_bar_mapping(
                current["engine"], current["clock"], binding, allow_symbol_only=True
            )
            _retained_bar_mapping(current["pending_m5"], current["clock"], binding)
            _retained_bar_mapping(current["pending_h1"], current["clock"], binding)
            if not (target / "owner.lock").exists():
                _require(
                    target != home / "simple", "existing production Simple owner marker required"
                )
                _path(target / "owner.lock").touch(exist_ok=False)
            with _exclusive_marker(target / "owner.lock"):
                _require(
                    _read(home / "journal.bin", maximum=MAX_JOURNAL_BYTES) == before,
                    "source mutation during transfer",
                )
                _require(
                    _read(target / "profile.bin") == actual_profile
                    and _read(target / "state.bin") == actual_state,
                    "destination mutation during transfer",
                )
                state_raw = actual_state
                status = "preserved"
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            _path(target.parent)
            # Pin newly created parents too; the first anchor pass may have
            # stopped at a missing installer staging parent.
            with _anchor_ancestors(target / ".anchor") as publish_anchors:
                stage = Path(tempfile.mkdtemp(prefix=".simple-transfer-", dir=target.parent))
                stage_identity = _identity(stage.lstat())
                try:
                    for name, raw in (
                        ("profile.bin", profile_raw),
                        ("state.bin", state_raw),
                        ("owner.lock", b""),
                    ):
                        with (stage / name).open("xb") as stream:
                            stream.write(raw)
                            stream.flush()
                            os.fsync(stream.fileno())
                    _require(
                        _read(stage / "profile.bin") == profile_raw
                        and _read(stage / "state.bin") == state_raw,
                        "staged input changed before publication",
                    )
                    _require(
                        _read(home / "journal.bin", maximum=MAX_JOURNAL_BYTES) == before,
                        "source mutation during transfer",
                    )
                    _check_anchors(publish_anchors)
                    _path(target)
                    _path(stage)
                    _require(
                        _identity(stage.lstat()) == stage_identity,
                        "staging directory identity changed",
                    )
                    _require(not target.exists(), "destination appeared during transfer")
                    os.rename(stage, target)
                    _check_anchors(publish_anchors)
                    _path(target)
                    _require(
                        _identity(target.lstat()) == stage_identity,
                        "published directory identity changed",
                    )
                finally:
                    if stage.exists():
                        # Delete only the original task-owned temporary directory.
                        _path(stage)
                        _require(
                            stage.parent == target.parent
                            and _identity(stage.lstat()) == stage_identity,
                            "temporary cleanup identity changed",
                        )
                        shutil.rmtree(stage)
        return dict(
            status=status,
            destination=str(target),
            entries_enabled=False,
            expiry_methods=methods,
            expires_utc=p["expires_utc"],
            files={
                name: dict(path=str(target / name), size=len(raw), sha256=_sha(raw))
                for name, raw in (("profile.bin", profile_raw), ("state.bin", state_raw))
            },
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validated local Simple transfer; entries remain OFF"
    )
    parser.add_argument("--source-home", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--binding", required=True, type=Path)
    parser.add_argument("--now-utc", required=True, type=int)
    args = parser.parse_args(argv)
    try:
        from az03_native.migration import _document

        binding = _document(_read(args.binding))
        result = export_simple_profile(
            args.source_home, args.destination, binding, now_utc=args.now_utc
        )
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        # Never echo paths/content from private payloads or JSON parse errors.
        print(json.dumps(dict(status="refused", reason=type(exc).__name__)))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
