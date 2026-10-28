"""Encode local evidence proposals. Only MT5 Review/Confirm can apply them."""

import hashlib
import math
import os
import re
import struct
from pathlib import Path

from az03_native.replay_codec import save_closure

LIMIT = 1048576
ACTIONS = {"configuration": "AZLocalConfiguration", "baseline": "AZDailyEvidence",
           "adopt": "AZManualConsent", "release": "string"}


def _binding(value):
    if type(value) is not dict or set(value) != {"server", "login", "symbol", "magic"}:
        raise ValueError("complete exact binding required")
    if any(type(item) is not str or not item for item in value.values()):
        raise ValueError("binding fields must be nonempty strings")
    if any(not re.fullmatch(r"[0-9]+", value[key]) for key in ("login", "magic")):
        raise ValueError("binding IDs must be decimal strings")


def _text(value):
    if value is None:
        return struct.pack("<i", -1)
    if type(value) is not str:
        raise ValueError("native text requires a string or explicit null")
    try:
        raw = value.encode("utf-8")
    except UnicodeError as error:
        raise ValueError("native text requires valid UTF8") from error
    if len(raw) > LIMIT:
        raise ValueError("native text exceeds 1MiB")
    return struct.pack("<i", len(raw)) + raw


def _encode(kind, value, layout, binding):
    if kind == "string":
        return _text(value)
    if kind in ("long", "int", "bool"):
        if kind == "bool":
            if type(value) is not bool:
                raise ValueError("native bool requires an actual boolean")
            return struct.pack("<i", int(value))
        bits = 64 if kind == "long" else 32
        if type(value) is not int or not -(2 ** (bits - 1)) <= value < 2 ** (bits - 1):
            raise ValueError(f"native {kind} requires an exact signed integer")
        return struct.pack("<q" if bits == 64 else "<i", value)
    if kind == "double":
        if type(value) not in (int, float):
            raise ValueError("native double requires a finite number")
        try:
            number = float(value)
        except (OverflowError, ValueError) as error:
            raise ValueError("native double requires a finite number") from error
        if not math.isfinite(number):
            raise ValueError("native double requires a finite number")
        return struct.pack("<d", number)
    fields = layout[kind]
    if type(value) is not dict or set(value) != {name for _, name, _ in fields}:
        raise ValueError(f"{kind}: all native fields required, no undeclared fields")
    if kind == "AZBinding" and value != binding:
        raise ValueError("nested account binding disagrees with proposal")
    parts = []
    for child, name, size in fields:
        member = value[name]
        if size is None:
            parts.append(_encode(child, member, layout, binding))
        else:
            if type(member) is not list or len(member) > LIMIT // 4:
                raise ValueError("bounded native array required")
            if size == "":
                parts.append(struct.pack("<i", len(member)))
            elif len(member) != int(size):
                raise ValueError("fixed native array length mismatch")
            parts.extend(_encode(child, item, layout, binding) for item in member)
    result = b"".join(parts)
    if len(result) > LIMIT:
        raise ValueError("native evidence exceeds 1MiB")
    return result


def encode_control_proposal(document, types_source):
    if type(document) is not dict or set(document) != {"schema", "binding", "action", "value"}:
        raise ValueError("exact proposal schema, binding, action and value required")
    if document["schema"] != "az03.input.proposal.v1" or document["action"] not in ACTIONS:
        raise ValueError("unsupported local evidence proposal")
    binding, action, value = document["binding"], document["action"], document["value"]
    _binding(binding)
    if action == "release" and (type(value) is not str or not value):
        raise ValueError("release requires the exact nonempty consent ID")
    if action in ("configuration", "adopt") and (
        type(value) is not dict or value.get("confirmed") is not False
    ):
        raise ValueError("a file cannot confirm configuration or consent")
    if action == "configuration":
        for name in ("build_hash", "reference_hash"):
            if not re.fullmatch(r"[a-f0-9]{64}", value.get(name, "")):
                raise ValueError("exact native build/reference hashes required")
    kind = ACTIONS[action]
    roots = ("AZBinding",) if kind == "string" else ("AZBinding", kind)
    layout = save_closure(types_source, roots=roots)
    payload = (_encode("AZBinding", binding, layout, binding) + _text(action)
               + _encode(kind, value, layout, binding))
    if len(payload) > LIMIT:
        raise ValueError("native evidence exceeds 1MiB")
    digest = hashlib.sha256(payload).hexdigest()
    wrapped = (_text("az03-control-v1") + struct.pack("<i", len(payload))
               + _text(payload.hex()) + _text(digest) + _text("COMMITTED"))
    if len(wrapped) > LIMIT:
        raise ValueError("committed native input exceeds consumer 1MiB limit")
    return wrapped


def write_control_proposal(document, types_source, output, *, write=False):
    data = encode_control_proposal(document, types_source)
    path = Path(os.path.abspath(output))
    for current in (path, *path.parents):
        if current.is_symlink() or current.is_junction():
            raise ValueError("reparse proposal paths refused")
    if path.exists():
        raise ValueError("proposal exists; use a new versioned filename")
    if write:
        # The parent must exist: never create or infer an account namespace.
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    return {"written": bool(write), "action": document["action"], "binding": document["binding"],
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "requires_mt5_review_and_confirmation": True}
