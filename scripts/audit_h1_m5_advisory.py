import gzip
import json
from datetime import datetime
from pathlib import Path

from indicators.domain import json_safe
from indicators.r_stability import measure

p = Path("reports/nas100/h1-m5-daily-three")
b = json.loads((p / "scoreboard.combined.json").read_text(encoding="utf-8"))
out = {}
for r in b["rows"]:
    f = Path(r["account_folder"]) / f"{r['id']}.json.gz"
    with gzip.open(f, "rt", encoding="utf-8") as stream:
        saved = json.load(stream)
    closed = sorted(
        (t for t in saved["result"]["trades"] if t["exit_time"]), key=lambda t: t["exit_time"]
    )
    stats = measure(
        closed,
        datetime.fromisoformat("2021-10-06T17:20:00+00:00"),
        datetime.fromisoformat("2026-10-06T17:20:00+00:00"),
    )
    out[r["id"]] = dict(
        stats,
        advisory_only=True,
        calendar_timezone="UTC",
        source_account_sha256=__import__("hashlib").sha256(f.read_bytes()).hexdigest(),
    )
(p / "statistical_advisory.json").write_text(
    json.dumps(json_safe(out), ensure_ascii=False, indent=2), encoding="utf-8"
)
print("ADVISORY", len(out), "accounts; thresholds do not affect acceptance")
