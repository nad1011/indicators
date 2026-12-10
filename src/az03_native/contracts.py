"""Offline v1 wire validator. Identity uses Python str, never this JSON encoding."""

import hashlib
import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = Path(__file__).parents[2] / "contracts/az03-native-v1.schema.json"


def _validate(value, schema, definitions, path):
    if "not" in schema:
        try:
            _validate(value, schema["not"], definitions, path)
        except ValueError:
            pass
        else:
            raise ValueError(f"{path}: forbidden field combination")
    if "$ref" in schema:
        return _validate(value, definitions[schema["$ref"].split("/")[-1]], definitions, path)
    for constraint in schema.get("allOf", []):
        _validate(value, constraint, definitions, path)
    if "if" in schema:
        try:
            _validate(value, schema["if"], definitions, path)
            matched = True
        except ValueError:
            matched = False
        branch = schema.get("then" if matched else "else")
        if branch is not None:
            _validate(value, branch, definitions, path)
    if "anyOf" in schema:
        for branch in schema["anyOf"]:
            try:
                _validate(value, branch, definitions, path)
                return
            except ValueError:
                pass
        raise ValueError(f"{path}: no declared alternative")
    kind = schema.get("type")
    valid = {"object": type(value) is dict, "array": type(value) is list,
             "string": type(value) is str, "boolean": type(value) is bool,
             "number": type(value) in (int, float) and math.isfinite(value),
             "integer": type(value) is int, "null": value is None}
    if kind and not valid[kind]:
        raise ValueError(f"{path}: expected finite {kind}")
    if "const" in schema and value != schema["const"]:
        raise ValueError(f"{path}: undeclared constant")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path}: undeclared value")
    if kind == "object":
        properties = schema["properties"]
        if set(schema.get("required", [])) - value.keys():
            raise ValueError(f"{path}: missing required fields")
        if schema.get("additionalProperties") is False and value.keys() - properties.keys():
            raise ValueError(f"{path}: undeclared fields")
        for key, item in value.items():
            if key in properties:
                _validate(item, properties[key], definitions, f"{path}.{key}")
    if kind == "array":
        for i, item in enumerate(value):
            _validate(item, schema["items"], definitions, f"{path}[{i}]")
    if kind == "string":
        if len(value) < schema.get("minLength", 0):
            raise ValueError(f"{path}: empty identifier")
        if "pattern" in schema and re.fullmatch(schema["pattern"], value) is None:
            raise ValueError(f"{path}: invalid declared string")
        if schema.get("format") == "date-time":
            # The schema pattern above enforces the shared UTC lexeme before
            # fromisoformat checks calendar semantics; its permissive syntax
            # alone must never define the wire grammar.
            try:
                stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as error:
                raise ValueError(f"{path}: invalid UTC timestamp") from error
            if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0):
                raise ValueError(f"{path}: UTC timestamp with timezone required")


def validate_record(record: dict, kind: str) -> dict:
    schema = json.loads(SCHEMA.read_text())
    definitions = schema["$defs"]
    if kind not in schema["recordKinds"]:
        raise ValueError("undeclared record kind")
    _validate(record, definitions[kind], definitions, kind)
    return record


def read_committed_snapshot(payload: bytes, marker: dict, *, previous: dict | None = None) -> dict:
    """Accept one exact body/commit pair; callers separately enforce freshness/binding."""
    if (type(payload) is not bytes or type(marker) is not dict
            or marker.get("schema") != 1 or type(marker.get("sequence")) is not int
            or marker["sequence"] <= 0
            or hashlib.sha256(payload).hexdigest() != marker.get("sha256")):
        raise ValueError("snapshot missing or mismatched commit/checksum")
    try:
        snapshot = json.loads(payload)
    except (ValueError, UnicodeError) as error:
        raise ValueError("incomplete snapshot body") from error
    if (type(snapshot) is not dict or snapshot.get("schema") != 1
            or type(snapshot.get("sequence")) is not int
            or snapshot["sequence"] != marker["sequence"]):
        raise ValueError("snapshot/commit sequence mismatch")
    definitions = json.loads(SCHEMA.read_text())["$defs"]
    _validate(snapshot, definitions["snapshot_publication"], definitions, "snapshot")
    _validate(marker, definitions["snapshot_commit"], definitions, "snapshot_commit")
    for field in ("owner_generation", "publication_sequence"):
        if (type(snapshot[field]) is not int or snapshot[field] <= 0
                or snapshot[field] != marker[field]):
            raise ValueError("snapshot publication identity mismatch")
    if snapshot["published_uptime_msc"] < 0:
        raise ValueError("snapshot publication uptime invalid")
    if previous is not None:
        prior = previous["owner_generation"], previous["publication_sequence"]
        current = snapshot["owner_generation"], snapshot["publication_sequence"]
        if (current <= prior or snapshot["sequence"] < previous["sequence"]
                or (current[0] == prior[0]
                    and snapshot["published_uptime_msc"] < previous["published_uptime_msc"])
                or snapshot.get("binding") != previous.get("binding")):
            raise ValueError("snapshot publication replay, regression or binding change")
    return snapshot
