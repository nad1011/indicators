"""Lossless offline SQLite pack export and untrusted native-result validation."""

import base64
import hashlib
import json
import sqlite3
from pathlib import Path


def _json_value(value):
    return {"sqlite_blob_base64": base64.b64encode(value).decode()} if isinstance(
        value, bytes
    ) else value


def export_pack(source: Path, output: Path, *, readonly: bool = True) -> dict:
    if not readonly:
        raise ValueError("archive export is always read-only")
    source, output = Path(source).resolve(), Path(output).resolve()
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    output.mkdir(parents=True, exist_ok=False)
    (output / "tables").mkdir()
    manifest = {"source_sha256": before, "files": {}, "tables": {},
                "time_basis": "unchanged; unknown epochs remain broker", "readonly": True}
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        tables = db.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        for index, (name, schema) in enumerate(tables):
            quoted = '"' + name.replace('"', '""') + '"'
            without_rowid = "WITHOUT ROWID" in schema.upper()
            query = f"SELECT * FROM {quoted}" if without_rowid else (
                f"SELECT rowid, * FROM {quoted} ORDER BY rowid"
            )
            cursor = db.execute(query)
            # Table names can contain path separators; use a safe stable fallback.
            safe = name if name.replace("_", "").isalnum() else f"table-{index}"
            target = output / "tables" / (safe + ".jsonl")
            count = 0
            with target.open("w", encoding="utf-8", newline="\n") as stream:
                for row in cursor:
                    values = row if without_rowid else row[1:]
                    stream.write(json.dumps({"rowid": None if without_rowid else row[0],
                                             "values": [_json_value(v) for v in values]}) + "\n")
                    count += 1
            manifest["tables"][name] = {"schema": schema, "columns": [column[0] for column
                in cursor.description][0 if without_rowid else 1:], "rows": count,
                "file": target.relative_to(output).as_posix()}
    for kind in ("spec", "clock", "quality"):
        sidecar = source.with_suffix(f".{kind}.json")
        if sidecar.is_file():
            (output / sidecar.name).write_bytes(sidecar.read_bytes())
    for path in sorted(output.rglob("*")):
        if path.is_file():
            payload = path.read_bytes()
            manifest["files"][path.relative_to(output).as_posix()] = {
                "sha256": hashlib.sha256(payload).hexdigest(), "size": len(payload),
            }
    if hashlib.sha256(source.read_bytes()).hexdigest() != before:
        raise ValueError("archive changed during export")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def validate_native_summary(summary: dict, nonce: str) -> dict:
    cases = summary.get("cases", {})
    accepted = (summary.get("nonce") == nonce and summary.get("failed") == 0
                and summary.get("case_count") == 1
                and isinstance(cases.get("actual_native_version"), int)
                and cases["actual_native_version"] > 0
                and summary.get("execution_context") == "tester"
                and summary.get("binding") == "AZ03-Test/" + nonce + "/")
    return {"accepted": accepted}
