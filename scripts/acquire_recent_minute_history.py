"""Archive exact read-only native MT5 M1/M5/H1 calls in a separate directory."""

import gzip
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import MetaTrader5 as mt5

OUT = Path("reports/nas100/recent-minute-validation")
RAW = Path("data/raw/nas100-recent-minute")
START = datetime(2024, 12, 1, tzinfo=UTC)
END = datetime(2026, 10, 6, 17, 20, tzinfo=UTC)
TERMINAL = "C:/Program Files/Five Percent Online MetaTrader 5/terminal64.exe"


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    if (OUT / "declaration.json").exists():
        raise RuntimeError("Declared acquisition must not be overwritten")
    files = [Path(__file__), Path("src/indicators/minute_history_validation.py")]
    write(
        OUT / "declaration.json",
        dict(
            start=START.isoformat(),
            end=END.isoformat(),
            symbol="NAS100",
            timeframes=["M1", "M5", "H1"],
            source="native MT5 API",
            terminal_path=TERMINAL,
            declared_at=datetime.now(UTC).isoformat(),
            implementation_sha256={
                p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
            },
            limitations=[
                "Same provider across resolutions; not an independent venue feed",
                "Missing minutes are preserved; no interpolation or inferred prices",
            ],
        ),
    )
    manifest = []
    if not mt5.initialize(path=TERMINAL, timeout=10000):
        write(OUT / "acquisition-completion.json", dict(status="FAILED", error=mt5.last_error()))
        return 1
    try:
        account = mt5.account_info()
        write(
            OUT / "terminal-provenance.json",
            dict(version=mt5.version(), server=None if account is None else account.server),
        )
        cursor = START
        while cursor < END:
            next_month = datetime(
                cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1, tzinfo=UTC
            )
            end = min(next_month, END)
            for label, tf in [
                ("M1", mt5.TIMEFRAME_M1),
                ("M5", mt5.TIMEFRAME_M5),
                ("H1", mt5.TIMEFRAME_H1),
            ]:
                rates = mt5.copy_rates_range("NAS100", tf, cursor, end)
                error = mt5.last_error()
                rows = (
                    []
                    if rates is None
                    else [
                        {k: r[k].item() for k in rates.dtype.names}
                        for r in rates
                        if cursor.timestamp() <= r["time"] < end.timestamp()
                    ]
                )
                times = [r["time"] for r in rows]
                if len(times) != len(set(times)) or times != sorted(times):
                    raise ValueError("Duplicate/unordered native clocks")
                path = RAW / f"{cursor:%Y-%m}-{label}.json.gz"
                if path.exists():
                    raise RuntimeError(f"Raw archive exists: {path}")
                payload = dict(
                    symbol="NAS100",
                    timeframe=label,
                    native_timeframe=tf,
                    start=cursor.isoformat(),
                    end=end.isoformat(),
                    observed_at=datetime.now(UTC).isoformat(),
                    error=error,
                    rows=rows,
                )
                with gzip.open(path, "wt", encoding="utf-8") as stream:
                    json.dump(payload, stream, separators=(",", ":"))
                manifest.append(
                    dict(
                        file=path.as_posix(),
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                        symbol="NAS100",
                        timeframe=label,
                        month=cursor.strftime("%Y-%m"),
                        start=cursor.isoformat(),
                        end=end.isoformat(),
                        count=len(rows),
                        first=times[0] if times else None,
                        last=times[-1] if times else None,
                        native_call_success=rates is not None,
                        error=error,
                    )
                )
                write(OUT / "raw-manifest.json", dict(records=manifest))
                write(
                    OUT / "acquisition-progress.json",
                    dict(completed=len(manifest), latest=manifest[-1]),
                )
                print(f"{cursor:%Y-%m} {label}: {len(rows)} bars, API {error}", flush=True)
            cursor = end
    except Exception as error:
        write(
            OUT / "acquisition-completion.json",
            dict(
                status="FAILED",
                completed_chunks=len(manifest),
                error_type=type(error).__name__,
                error=str(error),
            ),
        )
        raise
    finally:
        mt5.shutdown()
    write(
        OUT / "acquisition-completion.json",
        dict(
            status="DONE",
            chunks=len(manifest),
            raw_sha256=hashlib.sha256((OUT / "raw-manifest.json").read_bytes()).hexdigest(),
            declared_implementation_unchanged=all(
                hashlib.sha256(p.read_bytes()).hexdigest()
                == json.loads((OUT / "declaration.json").read_text())["implementation_sha256"][
                    p.as_posix()
                ]
                for p in files
            ),
        ),
    )
    print("DONE native recent-minute acquisition", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
