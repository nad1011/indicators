"""Predeclared source-close quality gates before immutable physical merging."""

import math
from dataclasses import dataclass
from decimal import Decimal

from indicators.shared_source_book import merge_sources


@dataclass(frozen=True)
class ConfirmationRule:
    s04: bool = False
    opening: bool = False

    def __post_init__(self):
        if type(self.s04) is not bool or type(self.opening) is not bool:
            raise ValueError("declared boolean family gates required")

    @property
    def cash_only(self):
        return False

    @property
    def target_r(self):
        return 2.25


def qualify(source, bar, spec):
    family = source.details.get("source_family")
    if family not in ("s04", "opening") or source.direction not in ("long", "short"):
        raise ValueError("unknown source family or direction")
    if (
        bar.timeframe != "M5"
        or bar.close_time != source.inversion_time
        or bar.symbol != source.symbol
        or source.symbol != spec.symbol
    ):
        raise ValueError("exact observed source confirmation bar required")
    atr = source.details["atr_inversion"]
    if not math.isfinite(atr) or atr <= 0:
        raise ValueError("positive original source ATR required")
    sign = 1 if source.direction == "long" else -1
    o, h, low, c, a = (Decimal(str(v)) for v in (bar.open, bar.high, bar.low, bar.close, atr))
    body = sign * (c - o)
    body_threshold = Decimal(".25") * a
    close_threshold = (
        low + Decimal(".75") * (h - low) if sign == 1 else h - Decimal(".75") * (h - low)
    )
    qualified = body > 0 and body >= body_threshold and sign * (c - close_threshold) >= 0
    return dict(
        qualified=qualified,
        body=float(body),
        body_threshold=float(body_threshold),
        close_threshold=float(close_threshold),
        original_atr=atr,
        close=bar.close,
    )


def filter_sources(candidates, bars, spec, rule):
    observed = {(b.symbol, b.close_time): b for b in bars if b.timeframe == "M5"}
    decisions, accepted = [], []
    ordered = sorted(candidates, key=lambda s: (s.inversion_time, s.details["execution_priority"]))
    for source in ordered:
        bar = observed.get((source.symbol, source.inversion_time))
        if bar is None:
            raise ValueError("missing observed source confirmation bar")
        metrics = qualify(source, bar, spec)
        family = source.details["source_family"]
        enabled = getattr(rule, family)
        allowed = not enabled or metrics["qualified"]
        decisions.append(
            dict(
                known_at=source.inversion_time,
                setup_id=source.setup_id,
                source_family=family,
                gate_enabled=enabled,
                allowed=allowed,
                reason="confirmation_quality_pass"
                if enabled and allowed
                else "confirmation_quality_rejected"
                if enabled
                else "confirmation_gate_disabled",
                **metrics,
            )
        )
        if allowed:
            accepted.append(source)
    merged = merge_sources(accepted)
    return dict(
        setups=merged["setups"], quality_decisions=decisions, merge_decisions=merged["decisions"]
    )
