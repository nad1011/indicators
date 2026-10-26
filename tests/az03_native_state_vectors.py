"""Independent stdlib byte oracle from a reviewed full-member inventory.

This module does not import the production codec generator or its parser.
"""

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).parents[1]


def state_wire_fixture(common):
    """Populate unrelated required wire sections for focused checkpoint tests.

    These are schema placeholders, never executable component Restore evidence.
    The caller replaces the checkpoint it actually asserts on.
    """
    schema = json.loads((ROOT / "contracts/az03-native-v1.schema.json").read_text())

    def sample(spec):
        if "$ref" in spec:
            return sample(schema["$defs"][spec["$ref"].split("/")[-1]])
        if "anyOf" in spec:
            return None
        if "const" in spec:
            return spec["const"]
        if "enum" in spec:
            return spec["enum"][0]
        kind = spec["type"]
        if kind == "object":
            record = {key: sample(value) for key, value in spec["properties"].items()}
            if "binding" in record:
                record["binding"] = dict(common["binding"])
            if record.get("time_basis") == "utc":
                record["utc"] = common["utc"]
                if record.get("kind") == "bar":
                    record.update(utc_open=common["utc"], utc_close=common["utc"])
            return record
        if kind == "array":
            return [sample(spec["items"]) for _ in range(spec.get("minItems", 0))]
        return {"string": common["utc"] if spec.get("format") == "date-time" else "1",
                "number": 1.0, "integer": 1, "boolean": False}[kind]

    record = sample(schema["$defs"]["state"])
    record.update({k: common[k] for k in ("version", "binding", "utc", "time_basis")})
    return record


def full_state_vectors():
    inventory = json.loads((ROOT / "tests/fixtures/az03_native_full_state_fields.json").read_text())
    index = 0
    values = {}
    for kind, fields in inventory.items():
        for primitive, name, _ in fields:
            if primitive in ("bool", "int", "long", "double", "string"):
                index += 1
                values[kind, name] = {"bool": True, "int": 101 + index,
                                     "long": 9007199254740993 + index,
                                     "double": index + 0.125,
                                     "string": (None if index % 7 == 0 else "" if index % 7 == 1
                                                else "é/" + kind + "." + name)}[primitive]

    def scalar(primitive, value):
        if primitive == "string":
            raw = value.encode() if value is not None else b""
            return struct.pack("<i", len(raw) if value is not None else -1) + raw
        return struct.pack(
            {"bool": "<i", "int": "<i", "long": "<q", "double": "<d"}[primitive], value)

    def encode(kind):
        data = b""
        for primitive, name, size in inventory[kind]:
            if size == "":
                data += struct.pack("<i", 1)
            count = 1 if size in (None, "") else int(size)
            for _ in range(count):
                data += (encode(primitive) if primitive.startswith("AZ")
                         else scalar(primitive, values[kind, name]))
        return data

    lines = ["// Test-only full-member sentinel fixture and independent Python byte oracle.",
             "#ifndef AZ03_STATE_VECTORS_MQH", "#define AZ03_STATE_VECTORS_MQH"]
    for kind, fields in inventory.items():
        lines += [f"void AZStateFixture{kind}({kind} &v)", "{"]
        for primitive, name, size in fields:
            if size == "":
                lines.append(f"   ArrayResize(v.{name},1);")
            count = 1 if size in (None, "") else int(size)
            for i in range(count):
                target = f"v.{name}" + (f"[{i}]" if size is not None else "")
                if primitive.startswith("AZ"):
                    lines.append(f"   AZStateFixture{primitive}({target});")
                else:
                    value = values[kind, name]
                    literal = ("NULL" if value is None else json.dumps(value, ensure_ascii=False))
                    lines.append(f"   {target}={literal};")
        lines += ["}"]
    data = encode("AZState")
    lines += [f'#define AZ03_STATE_VECTOR_SHA256 "{hashlib.sha256(data).hexdigest()}"',
              f"#define AZ03_STATE_VECTOR_SIZE {len(data)}", "#endif", ""]
    return "\n".join(lines), data
