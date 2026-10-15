"""Best-effort local confirmation journal. No network or trading operations."""

import json
import uuid


def record_be(home, config, position, at, source):
    try:
        row = dict(
            id=uuid.uuid4().hex,
            at=at.isoformat(),
            source=source,
            binding={k: config[k] for k in ("login", "server", "magic")},
            position={
                k: position[k]
                for k in (
                    "ticket",
                    "identifier",
                    "symbol",
                    "magic",
                    "type",
                    "volume",
                    "price_open",
                    "sl",
                    "tp",
                )
            },
        )
        with (home / "confirmed-be.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")
        return True
    except Exception:
        # Reporting must never change a confirmed trade outcome or its reconciliation.
        return False


def read_confirmations(home):
    path = home / "confirmed-be.jsonl"
    if not path.exists():
        return []
    with path.open("rb") as stream:
        stream.seek(0, 2)
        start = max(0, stream.tell() - 1048576)
        stream.seek(start)
        data = stream.read().decode("utf-8", errors="replace")
    lines = data.splitlines()
    if start:
        lines = lines[1:]
    rows = []
    for line in lines:
        try:
            row = json.loads(line)
            if isinstance(row, dict) and isinstance(row.get("position"), dict):
                rows.append(row)
        except ValueError:
            pass
    return rows
