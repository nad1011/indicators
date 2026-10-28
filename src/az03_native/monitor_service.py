"""M1: monitor service over the read-only telemetry adapter.

Only accepted snapshots are cached as last-good. A failed read returns
last-good data with stale/error labels, never a fabricated healthy
state. No terminal query, no state write, no MetaTrader5 import.
"""

from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

from az03_native.telemetry import MAX_DEALS, read_events, read_service_status, read_snapshot


class NativeMonitorService:
    def __init__(self, root: Path, binding: dict):
        self.root = Path(root)
        self.binding = dict(binding)
        self._last_good: dict | None = None
        self._last_receipt: datetime | None = None
        self._lock = RLock()

    def snapshot(self, days: int = 7) -> dict:
        with self._lock:
            return self._snapshot(days)

    def _snapshot(self, days: int) -> dict:
        if days not in (7, 30, 90):
            raise ValueError("snapshot days must be 7, 30 or 90")
        now = datetime.now(UTC)
        previous = None
        if self._last_good is not None:
            previous = dict(self._last_good)
            previous["_receipt_time"] = self._last_receipt
        result = read_snapshot(self.root, self.binding, now, previous=previous)
        events = read_events(self.root, limit=MAX_DEALS, binding=self.binding)
        services = read_service_status(self.root, self.binding, now)
        last_success = (
            self._last_receipt.astimezone(UTC).isoformat() if self._last_receipt else None
        )
        if result["valid"]:
            self._last_good = result["data"]
            self._last_receipt = result["data"]["_receipt_time"]
            data = result["data"]
            valid, stale, errors = True, result["stale"], list(result["errors"])
            last_success = result["last_success"]
        elif self._last_good is not None:
            data = self._last_good
            valid, stale = False, True
            errors = list(result["errors"]) + ["showing last-good data"]
        else:
            data = None
            valid, stale, errors = False, True, list(result["errors"])
            last_success = result["last_success"]
        deals = []
        truncated_deals = events["truncated"]
        if isinstance(data, dict):
            deals = data.get("deals") or []
            if not deals:
                deals = [row for row in events["events"] if row.get("proof_basis") == "native_deal"]
            server_now = data.get("server_epoch")
            filtered = []
            for deal in deals:
                stamp = deal.get("utc")
                if isinstance(stamp, str) and deal.get("time_basis") == "utc":
                    try:
                        date = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                        if (date.utcoffset() is not None
                                and (now - date).total_seconds() > days * 86400):
                            continue
                    except ValueError:
                        pass
                elif type(deal.get("server_msc")) in (int, float) and server_now:
                    if server_now - deal["server_msc"] / 1000 > days * 86400:
                        continue
                filtered.append(deal)
            deals = filtered
            if isinstance(deals, list) and len(deals) > MAX_DEALS:
                truncated_deals = True
                deals = deals[-MAX_DEALS:]
        return {
            "valid": valid,
            "stale": stale,
            "errors": errors + list(events["errors"]),
            "data": data,
            "events": events["events"][-150:],
            "events_truncated": events["truncated"] or len(events["events"]) > 150,
            "services": services,
            "deals": deals,
            "deals_truncated": truncated_deals,
            "days": days,
            "last_success": last_success,
            "age_seconds": result["age_seconds"],
        }
