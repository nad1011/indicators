from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_fvg_continuity import continued
from test_h1_fvg_delivery import sample
from test_h1_m5_account import SPEC
from test_m15_context_source import source_bars

from indicators.domain import Candle, canonical_json


@pytest.mark.parametrize("short", [False, True])
def test_opposite_untested_formation_does_not_erase_respected_zone(short):
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = sample()[:18]
    bars += [
        Candle("NAS100", "H1", bars[-1].close_time, 106, 106, 101.5, 102),
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 102, 102.5, 101.5, 102),
    ]
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    out = timeline(bars, SPEC, ContextRule())
    last = out["context_events"][-1]
    assert last["direction"] == ("short" if short else "long")
    assert last["structure_known_at"] == bars[17].close_time
    assert last["h1_fvg"]["formation_known_at"] == bars[16].close_time
    assert last["pending_zones"][-1]["direction"] == ("long" if short else "short")
    assert len(last["respected_zones"]) == 1


def test_new_zone_break_keeps_older_observed_valid_zone_and_age_never_refreshes():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = continued()
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 107, 109, 106, 107))
    out = timeline(bars, SPEC, ContextRule())
    assert out["context_events"][-1]["h1_fvg"]["formation_known_at"] == bars[16].close_time
    for _ in range(21):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, 107, 109, 106, 107))
    assert timeline(bars, SPEC, ContextRule())["context_events"][-1]["direction"] is None


def test_failed_touch_never_retries_and_distal_close_breaks():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = sample()[:18]
    bars[-1] = replace(bars[-1], open=105, close=104)
    bars.append(Candle("NAS100", "H1", bars[-1].close_time, 104, 108, 103, 107))
    out = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert all(e["direction"] is None for e in out["context_events"])
    bars = sample()
    assert timeline(bars, SPEC, ContextRule())["context_events"][-1]["direction"] is None


def test_unknown_gap_discards_all_zones_and_future_prefix_exact():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = continued()[:20]
    bars.append(
        Candle("NAS100", "H1", bars[-1].close_time + timedelta(hours=1), 113, 114, 112, 113)
    )
    out = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert not out["context_events"][-1]["respected_zones"]
    assert not out["context_events"][-1]["pending_zones"]
    cut = timeline(bars[:-1], SPEC, ContextRule(multiple_pending=True))
    assert canonical_json(cut["context_events"]) == canonical_json(out["context_events"][:-1])
    assert cut["decisions"] == [d for d in out["decisions"] if d["known_at"] <= bars[-2].close_time]


def test_third_recurring_closure_retains_active_but_clears_pending():
    from indicators.retained_h1_respect import ContextRule, timeline

    day = sample()[:18]
    day[0] = replace(day[0], open=104, high=105, low=103, close=104)
    bars = [replace(b, open_time=b.open_time + timedelta(days=d)) for d in range(4) for b in day]
    out = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert out["context_events"][18]["direction"] is None
    assert out["context_events"][54]["direction"] == "long"
    assert not out["context_events"][54]["pending_zones"]


def test_source_adapter_preserves_m5_geometry_and_context_freshness():
    from indicators.retained_h1_respect import ContextRule, scan

    bars = source_bars()
    start = bars[0].open_time.replace(minute=0)
    contexts = []
    while start <= bars[-1].close_time:
        contexts.append(
            dict(
                observed_at=start,
                structure_known_at=start,
                direction="long",
                protected_level=99,
                h1_fvg=dict(id="observed-fixture-zone"),
            )
        )
        start += timedelta(hours=1)
    out = scan(bars, contexts, SPEC, ContextRule())
    assert out["setups"]
    s = out["setups"][0]
    assert s.details["target_r"] == 2.25 and s.details["sweep"]
    assert s.details["campaign_region"] == s.details["stop_regions"]["regional"]
    assert s.details["m5_structure"]["protected"]["formed_at"] < s.inversion_time
    assert not scan(
        bars,
        [contexts[-1] | dict(observed_at=bars[-1].close_time + timedelta(hours=1))],
        SPEC,
        ContextRule(),
    )["setups"]
    assert not scan(bars, contexts, SPEC, ContextRule(cash_only=True))["setups"]


def test_rule_fixed_target_and_boolean_inputs():
    from indicators.retained_h1_respect import ContextRule

    assert ContextRule().target_r == 2.25
    for field in ("multiple_pending", "h1_slope", "cash_only"):
        with pytest.raises(ValueError):
            ContextRule(**{field: 1})


def test_opposing_respected_zones_are_neutral_until_one_distal_close_fails():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = sample()[:18]
    for row in (
        (106, 106, 101.5, 102),
        (102, 102.5, 101.5, 102),
        (103, 103, 101.6, 102),
        (102, 104, 101.6, 103.1),
    ):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, *row))
    out = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert out["context_events"][-2]["direction"] is None
    assert len(out["context_events"][-2]["respected_zones"]) == 2
    assert out["context_events"][-1]["direction"] == "long"
    assert out["context_events"][-1]["h1_fvg"]["formation_known_at"] == bars[16].close_time


def test_multiple_pending_retains_older_first_touch_opportunity():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = sample()[:17]
    for row in ((105, 111, 105, 110), (110, 112, 109, 111), (105, 108, 103, 107)):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, *row))
    single = timeline(bars, SPEC, ContextRule())
    multi = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert single["context_events"][-1]["direction"] is None
    assert multi["context_events"][-1]["direction"] == "long"
    assert multi["context_events"][-1]["h1_fvg"]["formation_known_at"] == bars[16].close_time


def test_untouched_pending_deadline_is_from_formation_and_inclusive():
    from indicators.retained_h1_respect import ContextRule, timeline

    bars = sample()[:17]
    for _ in range(13):
        bars.append(Candle("NAS100", "H1", bars[-1].close_time, 107, 108, 106, 107))
    out = timeline(bars, SPEC, ContextRule(multiple_pending=True))
    assert out["context_events"][-2]["pending_zones"]
    assert not out["context_events"][-1]["pending_zones"]


def test_h1_slope_filter_needs_one_hundred_completed_observations():
    from indicators.retained_h1_respect import ContextRule, timeline

    out = timeline(sample()[:18], SPEC, ContextRule(h1_slope=True))
    assert out["context_events"][-1]["respected_zones"]
    assert out["context_events"][-1]["direction"] is None
