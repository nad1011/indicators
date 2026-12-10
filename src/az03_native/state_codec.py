"""Mechanical production full-state binary codec; Journal supplies durability."""

import hashlib as _hashlib
import struct as _struct

from az03_native.replay_codec import save_closure


def state_codec_source(types):
    closure = save_closure(types, roots=("AZState",))
    lines = ["// Generated full AZState codec. Regenerate with state_codec_source.",
             "// Binary decoding alone never grants ownership or trading authority.",
             "#ifndef AZ03_STATE_CODEC_MQH", "#define AZ03_STATE_CODEC_MQH",
             '#include "Types.mqh"', '#include "BinaryIO.mqh"']
    methods = {"bool": "Bool", "int": "Int", "long": "Long", "double": "Double",
               "string": "Text"}
    def minimum_width(kind):
        if kind in methods:
            return 8 if kind in ("long", "double") else 4
        return sum(4 if size == "" else minimum_width(child) * (1 if size is None else int(size))
                   for child, _, size in closure[kind])
    for kind, fields in closure.items():
        lines += [f"bool AZStateCode{kind}(CAZBinaryIO &io,{kind} &v)", "{"]
        for primitive, name, size in fields:
            def call(value, primitive=primitive):
                return (f"io.{methods[primitive]}({value})" if primitive in methods
                        else f"AZStateCode{primitive}(io,{value})")
            target = "v." + name
            if size is None:
                lines.append(f"   if(!{call(target)}) return false;")
            else:
                if size == "":
                    lines += [f"   int n_{name}=ArraySize({target});",
                              f"   if(!io.Length(n_{name},{minimum_width(primitive)}))"
                              " return false;",
                              f"   if(io.Reading() && ArrayResize({target},n_{name})!=n_{name})"
                              " return false;"]
                bound = "n_" + name if size == "" else size
                lines.append(f"   for(int i=0;i<{bound};i++) if(!{call(target + '[i]')})"
                             " return false;")
        lines += ["   return io.Good();", "}"]
    lines += ["#endif", ""]
    return "\n".join(lines)


# --- Operating clock state trailer (Task A) ---
# The trailer is appended AFTER the complete legacy AZState encoding (whose
# final field is the migration checkpoint). Old complete state decodes with
# operating capability absent. A trailer is found only by its magic plus a
# fully valid, checksummed body at the end of the payload; a partial or
# unknown trailer is refused, never silently treated as legacy state.
# The AZState codec itself (state_codec_source) is unchanged, so the
# existing full-state inventory test still passes byte-exactly.

_TRAILER_MAGIC = b"AZ03-OPERATING-TRAILER-V1"
_TRAILER_FORMAT = "az03-state-operating-trailer-v1"


def _trailer_text(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _struct.pack("<i", len(raw)) + raw


def encode_state_trailer(checkpoint_bytes: bytes) -> bytes:
    if type(checkpoint_bytes) is not bytes:
        raise ValueError("operating trailer checkpoint must be bytes")
    body = (_trailer_text(_TRAILER_FORMAT) + _struct.pack("<i", 1)
            + _trailer_text(checkpoint_bytes.hex())
            + _trailer_text(_hashlib.sha256(checkpoint_bytes).hexdigest())
            + _trailer_text("COMMITTED"))
    return _TRAILER_MAGIC + _struct.pack("<i", len(body)) + body


def encode_state_with_trailer(legacy_bytes: bytes, checkpoint_bytes: bytes) -> bytes:
    if type(legacy_bytes) is not bytes:
        raise ValueError("operating trailer legacy state must be bytes")
    return legacy_bytes + encode_state_trailer(checkpoint_bytes)


def _decode_trailer_body(data: bytes, start: int):
    """Decode the trailer body starting after magic+length at `start`.

    Returns (checkpoint_bytes, end_offset) or raises ValueError."""
    if start + 4 > len(data):
        raise ValueError("operating trailer partial")
    (body_len,) = _struct.unpack_from("<i", data, start)
    body_start = start + 4
    body_end = body_start + body_len
    if body_len <= 0 or body_end != len(data):
        raise ValueError("operating trailer partial")
    body = data[body_start:body_end]

    def read_text(pos):
        if pos + 4 > len(body):
            raise ValueError("operating trailer partial")
        (size,) = _struct.unpack_from("<i", body, pos)
        pos += 4
        if size < 0 or pos + size > len(body):
            raise ValueError("operating trailer partial")
        return body[pos:pos + size].decode("utf-8"), pos + size

    fmt, pos = read_text(0)
    if fmt != _TRAILER_FORMAT:
        raise ValueError("operating trailer unknown")
    if pos + 4 > len(body):
        raise ValueError("operating trailer partial")
    (version,) = _struct.unpack_from("<i", body, pos)
    pos += 4
    if version != 1:
        raise ValueError("operating trailer unknown")
    hex_payload, pos = read_text(pos)
    digest, pos = read_text(pos)
    marker, pos = read_text(pos)
    if pos != len(body) or marker != "COMMITTED":
        raise ValueError("operating trailer partial")
    try:
        checkpoint = bytes.fromhex(hex_payload)
    except ValueError:
        raise ValueError("operating trailer encoding") from None
    if checkpoint.hex() != hex_payload:
        raise ValueError("operating trailer encoding")
    if _hashlib.sha256(checkpoint).hexdigest() != digest:
        raise ValueError("operating trailer checksum")
    return checkpoint, body_end


def decode_state_with_trailer(data: bytes):
    """Return (legacy_bytes, checkpoint_bytes | None).

    No magic anywhere means a legacy-only state (capability absent).
    Magic present but without a fully valid trailer at the last magic
    position refuses: a partial/unknown trailer is never legacy state.
    """
    if type(data) is not bytes:
        raise ValueError("operating trailer state must be bytes")
    last = data.rfind(_TRAILER_MAGIC)
    if last < 0:
        return data, None
    checkpoint, _ = _decode_trailer_body(data, last + len(_TRAILER_MAGIC))
    return data[:last], checkpoint
