"""Deterministically regenerate mt5/Tests/AZ03/StateVectors.mqh oracle.

Status and honesty note (Task 14 fix round, B3): the original generator
module ``az03_native_state_vectors`` (imported by
tests/test_az03_native_state.py as ``full_state_vectors``) is NOT present
in this tree at d769dc3, and a GitHub code search for it also returns
nothing. This script does NOT pretend to be that module and does NOT
recreate it. It re-derives the fixture bytes from what IS in the tree:

* the shipped ``StateVectors.mqh`` fixture assignments themselves, and
* the tree's own codec: ``save_closure`` from
  ``src/az03_native/replay_codec.py`` (the same closure
  ``state_codec_source`` in ``src/az03_native/state_codec.py`` uses to
  generate ``mt5/Include/AZ03/StateCodec.mqh``), plus the CAZBinaryIO
  wire rules (int32 length + UTF-8 for Text, -1 for NULL, int32 for
  Bool, int64 for Long, float64 for Double, int32 count for dynamic
  arrays, no length prefix for fixed arrays).

The script inserts the missing ``AZStateFixtureAZMigrationCheckpoint``
fixture (default checkpoint: version ``az03-migration-checkpoint-v1``,
everything else empty/zero/false, exactly the AZMigrationCheckpoint
constructor defaults) as the last assignment of
``AZStateFixtureAZState``, encodes the whole fixture, and updates the
``AZ03_STATE_VECTOR_SIZE`` / ``AZ03_STATE_VECTOR_SHA256`` defines to
the computed values. It is idempotent: re-running it on an already
regenerated file reproduces the same size and digest.

A future stage that restores the original generator must produce
byte-identical output; if it does not, the difference is a real
fixture/codec discrepancy to investigate, not a rounding choice here.

Verification performed by this script before writing:
* ``mt5/Include/AZ03/StateCodec.mqh`` equals ``state_codec_source``
  of the current ``Types.mqh`` (refuses to regenerate against a
  stale codec);
* the migration suffix of the encoded fixture is exactly the 124-byte
  default-checkpoint encoding (version 4+28; six empty texts 24;
  four longs 32; bool 4; two empty texts 8; two longs 16; two empty
  texts 8);
* the encoded size without the migration suffix is 38753, the
  pre-migration oracle size, so the only change is the migration
  suffix (this also validates the encoder against the old oracle).

Usage: ``python scripts/regenerate_az03_state_vectors.py`` from the
repo root. No MT5, no network, no orders, no Live.
"""

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from az03_native.replay_codec import save_closure  # noqa: E402
from az03_native.state_codec import state_codec_source  # noqa: E402

TYPES = ROOT / "mt5/Include/AZ03/Types.mqh"
CODEC = ROOT / "mt5/Include/AZ03/StateCodec.mqh"
VECTORS = ROOT / "mt5/Tests/AZ03/StateVectors.mqh"
EXPECTED_WITHOUT_MIGRATION = 38753

MIGRATION_FIXTURE = """void AZStateFixtureAZMigrationCheckpoint(AZMigrationCheckpoint &v)
{
   v.version="az03-migration-checkpoint-v1";
   v.source_home="";
   v.artifact_hash="";
   v.reference_sha256="";
   v.source_archive_sha256="";
   v.projection_sha256="";
   v.phase="";
   v.imported_sequence=0;
   v.import_generation=0;
   v.commit_sequence=0;
   v.commit_generation=0;
   v.has_last_close=false;
   v.original_last_close_json="";
   v.last_close_utc_text="";
   v.last_close_utc=0;
   v.last_close_server=0;
   v.clock_map_id="";
   v.clock_map_hash="";
}
"""


def parse_types(source):
    src = re.sub(r"//[^\n]*", "", source)
    structs = {}
    for match in re.finditer(r"struct (AZ\w+)\s*\{(.*?)\};", src, re.S):
        kind, body = match.group(1), match.group(2)
        ctor = {}
        cm = re.search(re.escape(kind) + r"\(\)\s*\{(.*?)\}", body, re.S)
        if cm:
            for stmt in cm.group(1).split(";"):
                stmt = stmt.strip()
                if not stmt:
                    continue
                mm = re.fullmatch(r"([\w\.]+)\s*=\s*(.+)", stmt, re.S)
                if mm:
                    ctor[mm.group(1)] = mm.group(2).strip()
        pre = body.split(kind + "()", 1)[0]
        fields = []
        for decl in pre.split(";"):
            decl = decl.strip()
            if not decl:
                continue
            prim, members = decl.split(None, 1)
            for mem in members.split(","):
                mm = re.fullmatch(r"(\w+)(?:\[(\d*)\])?", mem.strip())
                fields.append((prim, mm.group(1), mm.group(2)))
        structs[kind] = (fields, ctor)
    return structs


def parse_value(raw):
    raw = raw.strip()
    if raw == "NULL":
        return None
    if raw == "true":
        return True
    if raw == "false":
        return False
    if raw.startswith('"'):
        return json.loads(raw)
    if "." in raw:
        return float(raw)
    return int(raw)


class FixtureEncoder:
    def __init__(self, types_text, fixture_text, closure):
        self.structs = parse_types(types_text)
        self.closure = closure
        self.funcs = {}
        for m in re.finditer(
            r"void (AZStateFixture\w+)\((\w+) &v\)\s*\{(.*?)\n\}", fixture_text, re.S
        ):
            name, typ, body = m.group(1), m.group(2), m.group(3)
            stmts = []
            for line in body.split("\n"):
                line = line.strip()
                if not line:
                    continue
                if line.startswith("ArrayResize("):
                    mm = re.match(r"ArrayResize\(v\.([\w\.\[\]0-9]+),(\d+)\);", line)
                    stmts.append(("resize", mm.group(1), int(mm.group(2))))
                elif re.match(r"AZStateFixture\w+\(v\.", line):
                    mm = re.match(r"AZStateFixture(\w+)\(v\.([\w\.\[\]0-9]+)\);", line)
                    stmts.append(("call", mm.group(1), mm.group(2)))
                elif line.startswith("v."):
                    mm = re.match(r"v\.([\w\.\[\]0-9]+)\s*=\s*(.+);$", line)
                    stmts.append(("assign", mm.group(1), mm.group(2)))
                else:
                    raise ValueError(f"unparsed fixture line: {line}")
            self.funcs[name] = (typ, stmts)

    def default_value(self, kind):
        fields, ctor = self.structs[kind]
        val = {}
        for prim, name, size in fields:
            if size is None:
                if prim == "bool":
                    val[name] = False
                elif prim in ("int", "long"):
                    val[name] = 0
                elif prim == "double":
                    val[name] = 0.0
                elif prim == "string":
                    val[name] = ""
                else:
                    val[name] = self.default_value(prim)
            elif size == "":
                val[name] = []
            else:
                n = int(size)
                if prim == "bool":
                    val[name] = [False] * n
                elif prim in ("int", "long"):
                    val[name] = [0] * n
                elif prim == "double":
                    val[name] = [0.0] * n
                elif prim == "string":
                    val[name] = [""] * n
                else:
                    val[name] = [self.default_value(prim) for _ in range(n)]
        for path, raw in ctor.items():
            parts = path.split(".")
            cur, curfields = val, fields
            prim = None
            for part in parts:
                for pr, nm, _sz in curfields:
                    if nm == part:
                        prim = pr
                        break
                if part != parts[-1]:
                    cur = cur[part]
                    curfields = self.structs[prim][0]
            cur[parts[-1]] = parse_value(raw)
        return val

    def _navigate(self, val, kind, path):
        parts = re.findall(r"([A-Za-z_]\w*)(?:\[(\d+)\])?", path)
        cur, curkind, curfields = val, kind, self.structs[kind][0]
        for name, idx in parts:
            prim = next(pr for pr, nm, _sz in curfields if nm == name)
            if idx != "":
                cur = cur[name][int(idx)]
                curkind, curfields = prim, self.structs[prim][0]
            else:
                cur = cur[name]
                curkind = prim
                curfields = self.structs[prim][0] if prim.startswith("AZ") else None
        return cur, curkind

    def _set_path(self, val, kind, path, raw):
        parts = re.findall(r"([A-Za-z_]\w*)(?:\[(\d+)\])?", path)
        cur, curfields = val, self.structs[kind][0]
        for i, (name, idx) in enumerate(parts):
            prim = next(pr for pr, nm, _sz in curfields if nm == name)
            is_last = i == len(parts) - 1
            if idx != "":
                arr = cur[name]
                j = int(idx)
                while len(arr) <= j:
                    if prim.startswith("AZ"):
                        arr.append(self.default_value(prim))
                    elif prim == "bool":
                        arr.append(False)
                    elif prim in ("int", "long"):
                        arr.append(0)
                    elif prim == "double":
                        arr.append(0.0)
                    else:
                        arr.append("")
                if is_last:
                    arr[j] = parse_value(raw)
                    return
                cur = arr[j]
                curfields = self.structs[prim][0]
            else:
                if is_last:
                    cur[name] = parse_value(raw)
                    return
                cur = cur[name]
                curfields = self.structs[prim][0]

    def apply_fixture(self, kind, val, funcname):
        typ, stmts = self.funcs[funcname]
        if typ != kind:
            raise ValueError(f"{funcname} is for {typ}, not {kind}")
        for st in stmts:
            if st[0] == "resize":
                path, n = st[1], st[2]
                parts = re.findall(r"([A-Za-z_]\w*)(?:\[(\d+)\])?", path)
                cur, curfields = val, self.structs[kind][0]
                for name, idx in parts:
                    prim = next(pr for pr, nm, _sz in curfields if nm == name)
                    if idx != "":
                        cur = cur[name][int(idx)]
                        curfields = self.structs[prim][0]
                    else:
                        if prim.startswith("AZ"):
                            cur[name] = [self.default_value(prim) for _ in range(n)]
                        elif prim == "bool":
                            cur[name] = [False] * n
                        elif prim in ("int", "long"):
                            cur[name] = [0] * n
                        elif prim == "double":
                            cur[name] = [0.0] * n
                        else:
                            cur[name] = [""] * n
                        break
            elif st[0] == "call":
                child, path = st[1], st[2]
                target, target_kind = self._navigate(val, kind, path)
                self.apply_fixture(child, target, "AZStateFixture" + child)
            elif st[0] == "assign":
                self._set_path(val, kind, st[1], st[2])

    @staticmethod
    def _text(value):
        if value is None:
            return struct.pack("<i", -1)
        raw = value.encode("utf-8")
        return struct.pack("<i", len(raw)) + raw

    def _prim(self, prim, value):
        if prim == "bool":
            return struct.pack("<i", 1 if value else 0)
        if prim == "int":
            return struct.pack("<i", value)
        if prim == "long":
            return struct.pack("<q", value)
        if prim == "double":
            return struct.pack("<d", value)
        if prim == "string":
            return self._text(value)
        return self.encode(prim, value)

    def encode(self, kind, val):
        out = b""
        for prim, name, size in self.closure[kind]:
            value = val[name]
            if size is None:
                out += self._prim(prim, value)
            elif size == "":
                out += struct.pack("<i", len(value))
                for item in value:
                    out += self._prim(prim, item)
            else:
                for item in value:
                    out += self._prim(prim, item)
        return out


def main():
    types_text = TYPES.read_text(encoding="utf-8")
    if CODEC.read_text(encoding="utf-8") != state_codec_source(types_text):
        raise SystemExit("refusing: StateCodec.mqh differs from state_codec_source(Types.mqh)")
    text = VECTORS.read_text(encoding="utf-8")
    if "AZStateFixtureAZMigrationCheckpoint" not in text:
        anchor = "void AZStateFixtureAZState(AZState &v)"
        if anchor not in text:
            raise SystemExit("refusing: AZStateFixtureAZState not found")
        text = text.replace(anchor, MIGRATION_FIXTURE + anchor, 1)
    if "AZStateFixtureAZMigrationCheckpoint(v.migration);" not in text:
        marker = "   AZStateFixtureAZControllerCheckpoint(v.controller);\n"
        if marker not in text:
            raise SystemExit("refusing: controller fixture call not found in AZStateFixtureAZState")
        text = text.replace(
            marker, marker + "   AZStateFixtureAZMigrationCheckpoint(v.migration);\n", 1
        )
    closure = save_closure(types_text, roots=("AZState",))
    encoder = FixtureEncoder(types_text, text, closure)
    state = encoder.default_value("AZState")
    encoder.apply_fixture("AZState", state, "AZStateFixtureAZState")
    raw = encoder.encode("AZState", state)
    migration = encoder.encode("AZMigrationCheckpoint", state["migration"])
    expected_migration = encoder.encode(
        "AZMigrationCheckpoint",
        {
            "version": "az03-migration-checkpoint-v1",
            "source_home": "",
            "artifact_hash": "",
            "reference_sha256": "",
            "source_archive_sha256": "",
            "projection_sha256": "",
            "phase": "",
            "imported_sequence": 0,
            "import_generation": 0,
            "commit_sequence": 0,
            "commit_generation": 0,
            "has_last_close": False,
            "original_last_close_json": "",
            "last_close_utc_text": "",
            "last_close_utc": 0,
            "last_close_server": 0,
            "clock_map_id": "",
            "clock_map_hash": "",
        },
    )
    if migration != expected_migration or len(migration) != 124:
        raise SystemExit(
            f"refusing: migration suffix is not the 124-byte default ({len(migration)} bytes)"
        )
    if not raw.endswith(migration):
        raise SystemExit("refusing: encoded fixture does not end with the migration checkpoint")
    if len(raw) - len(migration) != EXPECTED_WITHOUT_MIGRATION:
        raise SystemExit(
            f"refusing: pre-migration fixture size {len(raw) - len(migration)} "
            f"!= old oracle {EXPECTED_WITHOUT_MIGRATION}"
        )
    size = len(raw)
    digest = hashlib.sha256(raw).hexdigest()
    text = re.sub(
        r'#define AZ03_STATE_VECTOR_SHA256 "[0-9a-f]{64}"',
        f'#define AZ03_STATE_VECTOR_SHA256 "{digest}"',
        text,
    )
    text = re.sub(
        r"#define AZ03_STATE_VECTOR_SIZE \d+",
        f"#define AZ03_STATE_VECTOR_SIZE {size}",
        text,
    )
    VECTORS.write_text(text, encoding="utf-8")
    print(f"StateVectors size={size} sha256={digest} migration_suffix=124")


if __name__ == "__main__":
    main()
