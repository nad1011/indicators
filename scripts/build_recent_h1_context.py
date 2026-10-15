"""Rebuild causal base signals/H1 contexts from only the minute-checked recent cache."""

import gzip
import hashlib
import json
import sqlite3
from pathlib import Path

from indicators.domain import Candle, SymbolSpec, canonical_json
from indicators.h1_session_continuity import SignalRule, scan

ROOT = Path("reports/nas100/recent-minute-validation")
OUT = Path("reports/nas100/recent-h1-context")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / "context-manifest.json").exists():
        raise RuntimeError("Frozen recent context cannot be overwritten")
    manifest = json.loads((ROOT / "recent-cache-manifest.json").read_text())
    review = json.loads((ROOT / "recent-cache-review.json").read_text())
    assert review["status"] == "PASS"
    database = Path(manifest["database"])
    assert hashlib.sha256(database.read_bytes()).hexdigest() == manifest["database_sha256"]
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        spec = SymbolSpec(
            **json.loads(
                db.execute("SELECT payload FROM metadata WHERE symbol=?", ("NAS100",)).fetchone()[0]
            )
        )
        streams = {
            tf: [
                Candle(**json.loads(p))
                for (p,) in db.execute(
                    "SELECT payload FROM candles WHERE symbol=? AND timeframe=? ORDER BY open_time",
                    ("NAS100", tf),
                )
            ]
            for tf in ("M5", "H1")
        }
    rule = SignalRule(
        h1_pivot_width=1,
        h1_hours=24,
        zone_bars=30,
        sweep_bars=12,
        sweep_required=False,
        entry_mode="inversion",
    )
    result = scan(streams["M5"], streams["H1"], spec, rule)
    prefix = []
    for clock in (
        "2025-07-01T00:00:00+00:00",
        "2026-01-01T00:00:00+00:00",
        "2026-05-01T00:00:00+00:00",
    ):
        from datetime import datetime

        stop = datetime.fromisoformat(clock)
        shorter_m5 = [b for b in streams["M5"] if b.close_time <= stop]
        smaller = scan(
            shorter_m5,
            [b for b in streams["H1"] if b.close_time <= stop],
            spec,
            rule,
        )
        full = [s for s in result["setups"] if s.inversion_time <= stop]
        assert canonical_json(full) == canonical_json(smaller["setups"])
        observed_end = shorter_m5[-1].close_time
        expected = [e for e in result["context_events"] if e["observed_at"] <= observed_end]
        assert canonical_json(expected) == canonical_json(smaller["context_events"])
        prefix.append(
            dict(
                clock=clock,
                observed_end=observed_end.isoformat(),
                status="PASS",
                setups=len(full),
                contexts=len(expected),
            )
        )
    path = OUT / "recent-continuity-signals.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(canonical_json(result))
    payload = dict(
        status="REBUILT_WITH_VISIBLE_MINUTE_QUALITY_FLAGS",
        database_sha256=manifest["database_sha256"],
        source_file=path.as_posix(),
        source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        rule=json.loads(canonical_json(rule)),
        counts={k: len(v) for k, v in result.items()},
        prefix_checks=prefix,
        input_counts={tf: len(bars) for tf, bars in streams.items()},
        quality_file=manifest["quality_file"],
        quality_sha256=manifest["quality_sha256"],
        warmup_start=manifest["warmup_start"],
        research_start=manifest["research_start"],
        observation_end=manifest["observation_end"],
        implementation_sha256={
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [
                Path(__file__),
                Path("src/indicators/h1_session_continuity.py"),
                Path("src/indicators/domain.py"),
                Path("src/indicators/calendar.py"),
            ]
        },
        limitations=[
            "No2021/2022 prices or contexts used",
            "Same-provider minute comparison, not independent exchange certificate",
            "Quality flags must accompany subsequent trade/account reports",
            "Source counts are not funded entries or profit estimates",
        ],
    )
    (OUT / "context-manifest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        json.dumps(dict(status=payload["status"], counts=payload["counts"], prefix_checks=prefix))
    )


if __name__ == "__main__":
    main()
