"""Pure incremental closed-candle strategy reducer."""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import timedelta

from indicators.calendar import ObservedCalendar
from indicators.domain import Candle, Level, Setup, StrategyConfig, SymbolSpec, stable_id
from indicators.fvg import detect_fvg_from_bars
from indicators.scoring import mss_score, price_plan, score_setup, sweep_score
from indicators.sessions import BucketTracker, session_labels


@dataclass
class Sequence:
    direction: str
    bar: Candle
    index: int
    levels: tuple
    representative: float
    frozen: Level
    sweep_points: dict
    smt_status: str
    mss_bar: Candle | None = None
    mss_points: dict = field(default_factory=dict)
    zones: list = field(default_factory=list)


class StrategyEngine:
    def __init__(self, config=None, spec=None, allowed_gaps=()):
        self.config = config or StrategyConfig()
        self.spec = spec or SymbolSpec()
        self.bars = []
        self.h1 = []
        self.levels = []
        self.consumed = set()
        self.sequences = {}
        self.events = []
        self.atr_values = deque(maxlen=self.config.atr_window)
        self.atr = None
        self.h1_ema = None
        self.buckets = BucketTracker(self.config.day_timezone, self.config.day_rollover_hour)
        self.sp_buckets = BucketTracker(self.config.day_timezone, self.config.day_rollover_hour)
        self.allowed_gaps = set(allowed_gaps)
        self.m5_calendar = ObservedCalendar(allowed_gaps)
        self.h1_calendar = ObservedCalendar(allowed_gaps)
        self.segment_start = 0
        self.last_approved_break = None

    def _event(self, reason, bar, direction=None):
        self.events.append(
            dict(reason=reason, time=bar.close_time.isoformat(), direction=direction)
        )

    def _pivots(self, bars, source, index):
        w = self.config.pivot_window
        if len(bars) < 2 * w + 1:
            return
        window = bars[-(2 * w + 1) :]
        calendar = self.m5_calendar if source == "M5" else self.h1_calendar
        if any(
            not calendar.known(a.close_time, b.open_time)
            for a, b in zip(window, window[1:], strict=False)
        ):
            return
        center = window[w]
        neighbors = window[:w] + window[w + 1 :]
        for side, price, confirmed in [
            ("high", center.high, all(center.high > b.high for b in neighbors)),
            ("low", center.low, all(center.low < b.low for b in neighbors)),
        ]:
            if confirmed:
                self.levels.append(
                    Level(
                        stable_id(source, side, center.close_time),
                        side,
                        price,
                        source,
                        center.close_time,
                        bars[-1].close_time,
                        index - w,
                    )
                )

    def _bucket_levels(self, bar, gap_ok):
        for bucket in self.buckets.on_bar(bar, gap_ok):
            self.levels = [
                level
                for level in self.levels
                if not (level.source == bucket["label"] and level.anchor is not None)
            ]
            for side in ("high", "low"):
                self.levels.append(
                    Level(
                        stable_id(bucket["key"], side),
                        side,
                        bucket[side],
                        bucket["label"],
                        bucket["start"],
                        bucket["end"],
                        len(self.bars) - 1,
                        bucket["key"],
                    )
                )

    def _clusters(self, side, prev_atr, bar):
        tolerance = max(2 * self.spec.tick_size, 0.05 * prev_atr)
        candidates = sorted(
            (
                level
                for level in self.levels
                if level.side == side
                and level.level_id not in self.consumed
                and level.confirmed_at < bar.close_time
            ),
            key=lambda level: (level.price, level.level_id),
        )
        clusters = []
        for level in candidates:
            if not clusters or level.price - clusters[-1][0].price > tolerance:
                clusters.append([level])
            else:
                clusters[-1].append(level)
        return clusters

    def _smt(self, levels, side, sp500):
        anchors = [level for level in levels if level.anchor]
        if not anchors:
            return "no_corresponding_anchor"
        if sp500 is None:
            return "missing_synchronized_bar"
        matches = []
        for level in anchors:
            bucket = self.sp_buckets.completed.get(level.source)
            if bucket and bucket["key"] == level.anchor:
                matches.append(bucket[side])
        if not matches:
            return "missing_corresponding_anchor"
        # Any corresponding anchor penetrated invalidates the divergence bonus.
        breached = any(sp500.low < p if side == "low" else sp500.high > p for p in matches)
        return "comparison_breached" if breached else "divergent"

    def _bias(self, direction):
        if len(self.h1) < self.config.h1_warmup or self.h1_ema is None:
            return "unavailable"
        last = self.h1[-1]
        observation = self.bars[-1].close_time
        if observation - last.close_time > timedelta(hours=1):
            gap = self.last_approved_break
            within_reopening = (
                gap
                and gap[0] - timedelta(hours=1) <= last.close_time <= gap[1]
                and observation - gap[1] <= timedelta(hours=1)
            )
            if not within_reopening:
                return "unavailable"
        bias = (
            1
            if last.close >= self.h1_ema and last.close > last.open
            else -1
            if (last.close <= self.h1_ema and last.close < last.open)
            else 0
        )
        if not bias:
            return "neutral"
        return "aligned" if bias == (1 if direction == "long" else -1) else "opposed"

    def on_bar(self, bar, sp500=None, h1=()):
        if bar.symbol != self.spec.symbol or bar.timeframe != "M5":
            raise ValueError("engine expects configured NAS100 M5 candles")
        if self.bars and bar.open_time <= self.bars[-1].open_time:
            if bar == self.bars[-1]:
                return []
            raise ValueError("events must be chronological; revised data requires replay")
        if sp500 and (
            sp500.timeframe != "M5"
            or sp500.open_time != bar.open_time
            or sp500.close_time != bar.close_time
        ):
            sp500 = None
        gap_ok = False
        if self.bars and bar.open_time != self.bars[-1].close_time:
            previous = self.bars[-1]
            gap = (previous.close_time, bar.open_time)
            gap_ok = self.m5_calendar.observe(*gap)
            self._event("observed_break" if gap_ok else "unresolved_gap", bar)
            if gap_ok:
                self.last_approved_break = gap
            if not gap_ok:
                self.sequences.clear()
                self.levels.clear()
                self.atr_values.clear()
                self.atr = None
                self.segment_start = len(self.bars)
                self.last_approved_break = None
        for hb in h1:
            if (
                hb.timeframe != "H1"
                or hb.symbol != self.spec.symbol
                or hb.close_time > bar.close_time
            ):
                continue
            if self.h1 and hb.open_time <= self.h1[-1].open_time:
                continue
            if (
                self.h1
                and hb.open_time != self.h1[-1].close_time
                and not (self.h1_calendar.observe(self.h1[-1].close_time, hb.open_time))
            ):
                self.h1 = []
                self.h1_ema = None
                self.levels = [level for level in self.levels if level.source != "H1"]
            self.h1.append(hb)
            alpha = 2 / (self.config.ema_window + 1)
            self.h1_ema = (
                hb.close if self.h1_ema is None else (alpha * hb.close + (1 - alpha) * self.h1_ema)
            )
            self._pivots(self.h1, "H1", len(self.h1) - 1)
        prev_atr = self.atr
        prev_close = self.bars[-1].close if self.bars else bar.close
        self.bars.append(bar)
        index = len(self.bars) - 1
        self.atr_values.append(
            max(bar.high - bar.low, abs(bar.high - prev_close), abs(bar.low - prev_close))
        )
        self.atr = sum(self.atr_values) / len(self.atr_values)
        self._pivots(self.bars, "M5", index)
        self._bucket_levels(bar, gap_ok)
        if sp500:
            self.sp_buckets.on_bar(sp500, gap_ok)
        self.levels = [
            level
            for level in self.levels
            if level.source not in ("M5", "H1")
            or (index if level.source == "M5" else len(self.h1) - 1) - level.bar_index
            <= self.config.lookback
        ]
        if prev_atr is None:
            return []
        epsilon = max(self.spec.tick_size, 0.02 * prev_atr)
        sweeps = {}
        for direction, side in [("long", "low"), ("short", "high")]:
            hits = []
            for cluster in self._clusters(side, prev_atr, bar):
                price = (
                    min(level.price for level in cluster)
                    if side == "low"
                    else max(level.price for level in cluster)
                )
                if (
                    (bar.low < price - epsilon and bar.close > price)
                    if side == "low"
                    else (bar.high > price + epsilon and bar.close < price)
                ):
                    hits.append((cluster, price))
            if hits:
                # Prefer the strongest anchor, then penetration nearest the outer price.
                hits.sort(
                    key=lambda hit: (
                        -int(any(level.source != "M5" for level in hit[0])),
                        hit[1] if side == "low" else -hit[1],
                        min(level.level_id for level in hit[0]),
                    )
                )
                sweeps[direction] = hits[0]
                self.consumed.update(level.level_id for hit in hits for level in hit[0])
        if len(sweeps) == 2:
            self._event("ambiguous_sweep", bar)
            sweeps = {}
        for direction, (levels, price) in sweeps.items():
            opposing = "high" if direction == "long" else "low"
            structure = [
                level
                for level in self.levels
                if level.source == "M5"
                and level.side == opposing
                and level.confirmed_at < bar.close_time
            ]
            if not structure:
                self._event("missing_frozen_structure", bar, direction)
                continue
            frozen = max(structure, key=lambda level: (level.pivot_time, level.level_id))
            if direction in self.sequences:
                self._event("superseded", bar, direction)
            penetration = (price - bar.low if direction == "long" else bar.high - price) / prev_atr
            location = (
                (bar.close - bar.low if direction == "long" else bar.high - bar.close)
                / (bar.high - bar.low)
                if bar.high > bar.low
                else 0
            )
            self.sequences[direction] = Sequence(
                direction,
                bar,
                index,
                tuple(levels),
                price,
                frozen,
                sweep_score([level.source for level in levels], penetration, location),
                self._smt(levels, "low" if direction == "long" else "high", sp500),
            )
        candidates = []
        raw = None
        if index - self.segment_start >= 2:
            raw = detect_fvg_from_bars(
                high_two_bars_ago=self.bars[-3].high,
                low_two_bars_ago=self.bars[-3].low,
                current_high=bar.high,
                current_low=bar.low,
                created_bar=index,
            )
        for direction, seq in list(self.sequences.items()):
            age = index - seq.index
            if age > self.config.sequence_expiry or (
                seq.mss_bar is None and age > self.config.mss_expiry
            ):
                self._event("expired", bar, direction)
                del self.sequences[direction]
                continue
            long = direction == "long"
            if age > 0 and (bar.close < seq.bar.low if long else bar.close > seq.bar.high):
                self._event("invalidated", bar, direction)
                del self.sequences[direction]
                continue
            if (
                age > 0
                and seq.mss_bar is None
                and (
                    (bar.close > seq.frozen.price + self.spec.tick_size)
                    if long
                    else (bar.close < seq.frozen.price - self.spec.tick_size)
                )
            ):
                seq.mss_bar = bar
                seq.mss_points = mss_score(
                    abs(bar.close - bar.open) / prev_atr,
                    abs(bar.close - bar.open) / (bar.high - bar.low) if bar.high > bar.low else 0,
                    abs(bar.close - seq.frozen.price) / prev_atr,
                )
            seq.zones = [z for z in seq.zones if index - z.created_bar <= self.config.zone_expiry]
            for zone in list(seq.zones):
                if index <= zone.created_bar:
                    continue
                if bar.close > zone.zone_high if long else bar.close < zone.zone_low:
                    seq.zones.remove(zone)
                    if seq.mss_bar is None:
                        self._event("inversion_before_mss", bar, direction)
                        continue
                    setup = self._setup(seq, zone, bar)
                    if setup:
                        candidates.append(setup)
            if raw and raw.direction == ("bearish" if long else "bullish"):
                seq.zones.append(raw)
        directions = {s.direction for s in candidates}
        if len(directions) > 1:
            self._event("ambiguous_entry", bar)
            for d in directions:
                del self.sequences[d]
            return []
        if candidates:
            chosen = min(
                candidates,
                key=lambda s: (-s.total, -s.actual_rr, -s.fvg_time.timestamp(), s.setup_id),
            )
            del self.sequences[chosen.direction]
            return [chosen]
        return []

    def _setup(self, seq, zone, bar):
        long = seq.direction == "long"
        same = [
            level
            for level in self.levels
            if level.source == "M5" and level.side == ("low" if long else "high")
        ]
        support = max(same, key=lambda level: level.pivot_time).price if same else None
        targets = [
            level.price
            for level in self.levels
            if level.side == ("high" if long else "low")
            and level.level_id not in self.consumed
            and level.confirmed_at <= bar.close_time
        ]
        plan = price_plan(
            seq.direction,
            bar.close,
            zone.zone_low,
            zone.zone_high,
            seq.bar.low if long else seq.bar.high,
            support,
            targets,
            self.atr,
            self.spec.tick_size,
        )
        if not plan:
            self._event("invalid_price_plan", bar, seq.direction)
            return None
        h1 = self._bias(seq.direction)
        score = score_setup(
            sweep=seq.sweep_points,
            mss=seq.mss_points,
            smt=seq.smt_status == "divergent" and self.config.smt_enabled,
            h1=h1,
            rr=plan["actual_rr"],
            risk_atr=plan["risk_atr"],
        )
        fvg_time = self.bars[zone.created_bar].close_time
        setup_id = stable_id(
            self.config.version,
            bar.symbol,
            seq.direction,
            seq.bar.close_time,
            seq.mss_bar.close_time,
            fvg_time,
            bar.close_time,
        )
        return Setup(
            setup_id,
            bar.symbol,
            seq.direction,
            bar.close_time,
            bar.close,
            plan["stop_loss"],
            plan["take_profit"],
            plan["actual_rr"],
            seq.bar.close_time,
            seq.mss_bar.close_time,
            fvg_time,
            zone.zone_low,
            zone.zone_high,
            score,
            score["total"],
            score["tier"],
            score["total"] >= self.config.threshold,
            tuple(sorted({level.source for level in seq.levels})),
            seq.smt_status,
            h1,
            session_labels(bar.open_time),
            plan["warnings"],
            config=asdict(self.config),
            details=dict(
                swept_levels=[asdict(level) for level in seq.levels],
                frozen_structure=asdict(seq.frozen),
                atr_inversion=self.atr,
                target_source=plan["target_source"],
                nearest_obstacle=plan["nearest_obstacle"],
            ),
        )


def replay(
    nas_m5, nas_h1, sp_m5, sp_h1, config=None, spec=None, allowed_gaps=(), return_events=False
):
    engine = StrategyEngine(config, spec, allowed_gaps)
    sp_by_open = {b.open_time: b for b in sp_m5}
    h1 = iter(nas_h1)
    next_h1 = next(h1, None)
    setups = []
    for bar in nas_m5:
        available = []
        while next_h1 is not None and next_h1.close_time <= bar.close_time:
            available.append(next_h1)
            next_h1 = next(h1, None)
        setups.extend(engine.on_bar(bar, sp_by_open.get(bar.open_time), available))
    return (setups, engine.events) if return_events else setups
