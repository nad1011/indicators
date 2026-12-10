"""Clock-cut snapshots; archive outcomes are separate from causal replay."""

import json
import re
from bisect import bisect_right
from collections import OrderedDict
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from threading import RLock

from indicators.domain import SymbolSpec
from indicators.research_search import financing_points


def utc(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timezone required")
    return stamp.astimezone(UTC)


class ReplayStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self._cache = OrderedDict()
        self._lock = RLock()
        manifest = self.root / "manifest.json"
        self._hashes = json.loads(manifest.read_text())["files"] if manifest.exists() else {}
        self.index = self._read("index.json")

    def _read(self, filename):
        content = (self.root / filename).read_bytes()
        if self._hashes and sha256(content).hexdigest() != self._hashes.get(filename):
            raise ValueError("replay artifact integrity mismatch")
        return json.loads(content)

    def month(self, name):
        return self._cached_month(name)[0]

    def _cached_month(self, name):
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"\d{4}-\d{2}", name)
            or name not in {m["month"] for m in self.index["months"]}
        ):
            raise ValueError("known replay month required")
        with self._lock:
            if name not in self._cache:
                data = self._read(f"{name}.json")
                times = {
                    tf: [utc(b["open_time"]) for b in rows] for tf, rows in data["bars"].items()
                }
                self._cache[name] = (data, times)
                if len(self._cache) > 2:
                    self._cache.popitem(last=False)
            self._cache.move_to_end(name)
            return self._cache[name]

    def metadata(self, name):
        data = self.month(name)
        return dict(
            window=data["window"],
            clocks=[
                b["open_time"]
                for b in data["bars"]["M5"]
                if utc(b["open_time"]) >= utc(data["window"]["start"])
            ],
            trades=[
                dict(id=t["id"], entry_time=t["entry_time"], direction=t["direction"])
                for t in data["review"]
            ],
            mode="archive navigation; selection may jump to future trade",
        )

    def review(self, name, identity):
        return next((t for t in self.month(name)["review"] if t["id"] == identity), None)

    def snapshot(self, name, clock, *, phase="close"):
        if phase not in ("open", "close"):
            raise ValueError("open or close phase required")
        now = utc(clock)
        data, times_by_tf = self._cached_month(name)
        if not utc(data["window"]["start"]) <= now <= utc(data["window"]["end"]):
            raise ValueError("clock outside monthly cycle")
        bars, forming = {}, {}
        for tf, minutes, limit in (("M5", 5, 120), ("H1", 60, 80)):
            times = times_by_tf[tf]
            stop = bisect_right(times, now - timedelta(minutes=minutes))
            bars[tf] = data["bars"][tf][max(0, stop - limit) : stop]
            if phase == "open":
                i = bisect_right(times, now) - 1
                if i >= 0 and times[i] <= now < times[i] + timedelta(minutes=minutes):
                    bar = data["bars"][tf][i]
                    forming[tf] = dict(
                        open_time=bar["open_time"],
                        open=bar["open"],
                        high=bar["open"],
                        low=bar["open"],
                        close=bar["open"],
                        forming=True,
                    )

        def opened(time):
            return utc(time) < now or (phase == "open" and utc(time) == now)

        positions, closed = [], []
        balance, floating = 10000, 0
        spec_data = self.index.get("symbol_spec")
        spec = SymbolSpec(**spec_data) if spec_data else None
        money_point = spec.money_per_point if spec else 1
        times = times_by_tf["M5"]
        open_index = bisect_right(times, now) - 1
        current_open = (
            data["bars"]["M5"][open_index]
            if open_index >= 0 and times[open_index] == now and phase == "open"
            else None
        )
        review = {t["id"]: t for t in data["review"]}
        for raw in data["result"]["trades"]:
            if not opened(raw["entry_time"]):
                continue
            identity = raw["setup"]["setup_id"]
            # One path per processed M5 bar, including a gap exit at the open.
            # Equal clock alone cannot distinguish that exit from the previous close.
            entry_index = bisect_right(times, utc(raw["entry_time"])) - 1
            last_index = entry_index + len(raw.get("path", [])) - 1
            exit_at_open = (
                bool(raw.get("path"))
                and 0 <= last_index < len(times)
                and raw["exit_time"] is not None
                and utc(raw["exit_time"]) == times[last_index]
            ) or str(raw.get("exit_reason", "")).startswith("gap_")
            if raw["exit_time"] and (
                utc(raw["exit_time"]) < now
                or (utc(raw["exit_time"]) == now and (phase == "open" or not exit_at_open))
            ):
                balance += raw["pnl_money"]
                closed.append(
                    dict(
                        id=identity,
                        entry_time=raw["entry_time"],
                        exit_time=raw["exit_time"],
                        entry=raw["entry_price"],
                        exit_price=raw["exit_price"],
                        profit_money=raw["pnl_money"],
                        exit_reason=raw["exit_reason"],
                        outcome_reason=review.get(identity, {}).get("outcome_reason"),
                    )
                )
                continue
            updates = [u for u in raw["management_updates"] if utc(u["armed_at"]) <= now]
            active = [u for u in updates if opened(u["armed_at"]) and "stop" in u]
            pending = [u for u in updates if not opened(u["armed_at"]) and "stop" in u]
            paths = [p for p in raw.get("path", []) if utc(p["mark_time"]) <= now and not p["exit"]]
            marked = paths[-1]["mark_points"] if paths else 0
            if current_open:
                sign = raw.get("sign", 1 if raw["setup"]["direction"] == "long" else -1)
                spread = max(1.52, (current_open.get("spread") or 0) * (spec.point if spec else 0))
                quote = current_open["open"] + (spread if sign == -1 else 0)
                fee = raw.get("commission_points", 0) + raw.get("costs", {}).get(
                    "slippage_points", 0
                )
                fee += financing_points(
                    utc(raw["entry_time"]), now, raw["setup"]["direction"], raw.get("swap", {})
                )
                marked = sign * (quote - raw["entry_price"]) - fee
            floating += marked * raw["lots"] * money_point
            quality = raw.get("minute_quality", {})
            holding = [
                flag
                for flag in quality.get("holding_flag_ids", [])
                if int(flag.split(":")[1]) + 300 <= now.timestamp()
            ]
            item = dict(
                id=identity,
                direction=raw["setup"]["direction"],
                entry_time=raw["entry_time"],
                entry=raw["entry_price"],
                initial_stop=raw["initial_stop"],
                active_stop=active[-1]["stop"] if active else raw["initial_stop"],
                tp=raw["initial_target"],
                lots=raw["lots"],
                risk_budget_money=raw["entry_risk_budget_money"],
                updates=updates,
                region=raw["setup"].get("details", {}).get("stop_regions", {}),
                quality=dict(
                    setup_flag_ids=quality.get("setup_flag_ids", []),
                    holding_flag_ids=holding,
                    h1_lineage_flags=quality.get("h1_lineage_flags", 0),
                    policy="H1 lineage = possible influence; holding flags shown after bar close",
                ),
            )
            if pending:
                item["pending_stop"] = pending[-1]["stop"]
            item["mark_r"] = marked / abs(raw["entry_price"] - raw["initial_stop"])
            if identity in review:
                item["entry_reason"] = review[identity]["entry_reason"]
                item["sl_reason"] = review[identity]["sl_reason"]
            positions.append(item)
        account = dict(
            balance=balance,
            equity=balance + floating,
            time=now.isoformat(),
            open_positions=len(positions),
        )
        contexts = [c for c in data["contexts"] if utc(c["observed_at"]) <= now]
        result = dict(
            clock=now.isoformat(),
            phase=phase,
            bars=bars,
            forming=forming,
            setups=[s for s in data["setups"] if utc(s["inversion_time"]) <= now][-8:],
            context=contexts[-1] if contexts else None,
            positions=positions,
            closed_trades=closed[-20:],
            account=account,
            entry_decisions=[
                d for d in data["result"]["entry_decisions"] if opened(d["decision_time"])
            ][-20:],
            quality_policy="40 M5 / 958 H1 flags preserved; same-provider consistency only",
        )
        return deepcopy(result)
