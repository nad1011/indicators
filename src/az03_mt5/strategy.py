"""Pure AZ03 composition; never invokes a financial research runner."""

from indicators.opening_range import RangeRule
from indicators.opening_range import scan as opening_scan
from indicators.s04 import sources
from indicators.shared_source_book import BookRule, prepare_source
from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources, timeline
from indicators.shared_source_trend import TrendGateRule, filter_sources
from indicators.trend_structure import trend_timeline


def enhance(parents, bars, protection, contexts, spec):
    gate = filter_sources(parents, contexts, spec.symbol, TrendGateRule(opening=True))
    allowed = {d["setup_id"] for d in gate["trend_decisions"] if d["allowed"]}
    selected = [s for s in parents if s.setup_id in allowed]
    required = protect_sources(selected, bars, spec, M5ProtectionRule("s04_required"), protection)
    allowed = {d["parent_setup_id"] for d in required["protection_decisions"] if d["allowed"]}
    return protect_sources(
        [s for s in selected if s.setup_id in allowed],
        bars,
        spec,
        M5ProtectionRule("both_optional"),
        protection,
    )


def scan(bars, h1, spec):
    contexts = trend_timeline(h1, spec)
    original = sources(bars, h1, spec)
    opening = opening_scan(bars, contexts, spec, RangeRule(trend_filter=True))
    parents = [
        prepare_source(s, bars, spec, BookRule(), family)
        for family, result in (("s04", original), ("opening", opening))
        for s in result["setups"]
    ]
    return enhance(parents, bars, timeline(bars, spec)["context_events"], contexts, spec)["setups"]
