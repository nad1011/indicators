"""Encode local evidence proposals. Only MT5 Review/Confirm can apply them."""

import hashlib
import math
import os
import re
import struct
from pathlib import Path

from az03_native.replay_codec import save_closure
from az03_native.service_contracts import (
    candidate_request_digest as _candidate_request_digest,
)
from az03_native.service_contracts import (
    decode_candidate_request_file as _decode_candidate_request_file,
)
from az03_native.service_contracts import (
    decode_candidate_result_file as _decode_candidate_result_file,
)
from az03_native.service_contracts import (
    decode_policy_authority_file as _decode_policy_authority_file,
)
from az03_native.service_contracts import (
    decode_transition_descriptor as _decode_transition_descriptor,
)
from az03_native.service_contracts import (
    encode_candidate_request_file as _encode_candidate_request_file,
)
from az03_native.service_contracts import (
    encode_candidate_result_file as _encode_candidate_result_file,
)
from az03_native.service_contracts import (
    encode_policy_authority_file as _encode_policy_authority_file,
)
from az03_native.service_contracts import (
    encode_transition_descriptor as _encode_transition_descriptor,
)
from az03_native.service_contracts import (
    transition_descriptor_digest as _transition_descriptor_digest,
)
from az03_native.service_contracts import (
    transition_lineage_id as _transition_lineage_id,
)

LIMIT = 1048576
ACTIONS = {"configuration": "AZLocalConfiguration", "clock_extension": "AZLocalConfiguration",
           "baseline": "AZDailyEvidence",
           "adopt": "AZManualConsent", "release": "string",
           "clock_lease_policy": "AZClockLeasePolicy",
           "clock_recovery": "AZClockRecoveryProposal"}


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


def _check_output_path(output):
    """Reject UNC/network paths before any encoding or write is attempted.

    A leading ``\\\\`` or ``//`` is a network path on Windows and, for ``//``,
    implementation-defined on POSIX; neither is a local proposal file. The
    caller still runs the reparse check on the resolved local path.
    """
    raw = os.fspath(output)
    if type(raw) is not str:
        raise ValueError("proposal output path must be text")
    if raw.startswith(("\\\\", "//", "\\\\?\\", "\\??\\")):
        raise ValueError("UNC/network proposal paths refused")
    path = Path(os.path.abspath(raw))
    if str(path).startswith("//"):
        raise ValueError("UNC/network proposal paths refused")
    return path


def _check_input_bound(document, types_source):
    """Bounded pre-encode check: refuse oversized input before any payload,
    hex expansion, or codec work is allocated.

    Traverses the already-in-memory document once, counting UTF-8 string
    bytes plus a fixed per-node overhead and rejecting any single string,
    list, or total over the 1MiB consumer limit. This runs before
    ``save_closure`` and ``_encode`` so a hostile proposal cannot force the
    encoder to build a multi-megabyte payload and its doubled hex form
    first and only fail at the wrapped-size check.
    """
    if type(types_source) is not str:
        raise ValueError("native types source must be text")
    try:
        types_size = len(types_source.encode("utf-8"))
    except UnicodeError as error:
        raise ValueError("native types source requires valid UTF8") from error
    if types_size > LIMIT:
        raise ValueError("native types source exceeds 1MiB")
    total = 0
    nodes = 0
    stack = [document]
    while stack:
        item = stack.pop()
        nodes += 1
        if nodes > 1000000:
            raise ValueError("native evidence exceeds 1MiB")
        if type(item) is str:
            try:
                size = len(item.encode("utf-8"))
            except UnicodeError as error:
                raise ValueError("native text requires valid UTF8") from error
            if size > LIMIT:
                raise ValueError("native evidence exceeds 1MiB")
            total += size + 4
        elif type(item) is dict:
            for key, child in item.items():
                if type(key) is str:
                    try:
                        total += len(key.encode("utf-8")) + 4
                    except UnicodeError as error:
                        raise ValueError("native text requires valid UTF8") from error
                stack.append(child)
            total += 8
        elif type(item) is list:
            if len(item) > LIMIT // 4:
                raise ValueError("bounded native array required")
            total += 4
            stack.extend(item)
        elif type(item) in (int, float, bool, type(None)):
            if type(item) is float and not math.isfinite(item):
                raise ValueError("native double requires a finite number")
            total += 8
        else:
            # Unknown leaf types are refused by the typed encoder below;
            # count them here so the bound itself never raises TypeError.
            total += 8
        if total > LIMIT:
            raise ValueError("native evidence exceeds 1MiB")


def encode_control_proposal(document, types_source):
    if type(document) is not dict or set(document) != {"schema", "binding", "action", "value"}:
        raise ValueError("exact proposal schema, binding, action and value required")
    # Type checks run before any membership test: an unhashable action
    # (list/dict) must refuse with a controlled ValueError, never TypeError.
    if (type(document["schema"]) is not str
            or document["schema"] != "az03.input.proposal.v1"):
        raise ValueError("unsupported local evidence proposal")
    if type(document["action"]) is not str or document["action"] not in ACTIONS:
        raise ValueError("unsupported local evidence proposal")
    binding, action, value = document["binding"], document["action"], document["value"]
    _binding(binding)
    if action == "release" and (type(value) is not str or not value):
        raise ValueError("release requires the exact nonempty consent ID")
    if action in ("configuration", "clock_extension", "adopt",
                    "clock_lease_policy", "clock_recovery") and (
        type(value) is not dict or value.get("confirmed") is not False
        if action != "clock_recovery" else
        type(value.get("policy", {})) is not dict
        or value["policy"].get("confirmed") is not False
    ):
        raise ValueError("a file cannot confirm configuration or consent")
    if action in ("configuration", "clock_extension"):
        for name in ("build_hash", "reference_hash"):
            # re.fullmatch raises TypeError on a non-string; check first.
            hashed = value.get(name, "")
            if type(hashed) is not str or not re.fullmatch(r"[a-f0-9]{64}", hashed):
                raise ValueError("exact native build/reference hashes required")
    if action == "clock_lease_policy":
        for name in ("build_hash", "reference_hash"):
            hashed = value.get(name, "")
            if type(hashed) is not str or not re.fullmatch(r"[a-f0-9]{64}", hashed):
                raise ValueError("exact native build/reference hashes required")
    if action == "clock_recovery":
        policy = value.get("policy", {})
        for name in ("build_hash", "reference_hash"):
            hashed = policy.get(name, "")
            if type(hashed) is not str or not re.fullmatch(r"[a-f0-9]{64}", hashed):
                raise ValueError("exact native build/reference hashes required")
    _check_input_bound(document, types_source)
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
    # UNC/network and reparse validation runs before encoding, so a refused
    # path never pays for (or leaks through) a payload build.
    path = _check_output_path(output)
    for current in (path, *path.parents):
        if current.is_symlink() or current.is_junction():
            raise ValueError("reparse proposal paths refused")
    data = encode_control_proposal(document, types_source)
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


# --- ROUND14 Task A / C1b: pure provisioning codec entrypoints ---
# Thin delegates to the service_contracts sidecar codecs. They encode
# bytes only: they add no proposal action (ACTIONS is unchanged above),
# no journal read, no Stage/Confirm, and no readiness. A candidate
# result or authority descriptor produced here is shape, not permission.


def encode_provisioning_candidate_request(request: dict) -> bytes:
    """Committed az03-clock-candidate-request-v1 file bytes."""
    return _encode_candidate_request_file(request)


def decode_provisioning_candidate_request(data: bytes) -> dict:
    return _decode_candidate_request_file(data)


def provisioning_candidate_request_digest(request: dict) -> str:
    return _candidate_request_digest(request)


def encode_provisioning_candidate_result(result: dict) -> bytes:
    """Committed az03-clock-candidate-result-v1 file bytes."""
    return _encode_candidate_result_file(result)


def decode_provisioning_candidate_result(data: bytes) -> dict:
    return _decode_candidate_result_file(data)


def encode_provisioning_policy_authority(authority: dict) -> bytes:
    """Committed az03-clock-policy-authority-v1 file bytes."""
    return _encode_policy_authority_file(authority)


def decode_provisioning_policy_authority(data: bytes) -> dict:
    return _decode_policy_authority_file(data)


def encode_provisioning_transition_descriptor(descriptor: dict) -> bytes:
    """Raw content-addressed transition descriptor bytes (no wrapper)."""
    return _encode_transition_descriptor(descriptor)


def decode_provisioning_transition_descriptor(data: bytes) -> dict:
    return _decode_transition_descriptor(data)


def provisioning_transition_descriptor_digest(descriptor: dict) -> str:
    return _transition_descriptor_digest(descriptor)


def provisioning_transition_lineage_id(descriptor: dict) -> str:
    return _transition_lineage_id(descriptor)


def require_clock_extension_or_recovery(action: str, *, operating_present: bool):
    """Bare clock_extension with operating history refuses with
    clock_recovery_required; explicit clock_recovery (and historical-only
    extension) are unaffected. The native Controller enforces the same
    rule before any state mutation."""
    if action == "clock_extension" and operating_present:
        raise ValueError("clock_recovery_required")
    if action not in ("clock_extension", "clock_recovery"):
        raise ValueError("unsupported local evidence proposal")
    return True
