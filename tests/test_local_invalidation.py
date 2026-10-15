from dataclasses import replace
from datetime import timedelta

import pytest
from test_regional_stop import SPEC, initialize, sample

from indicators.local_invalidation import InvalidationRule, transform
from indicators.regional_stop import RegionalRule
from indicators.regional_stop import transform as regional_transform
from indicators.research import Costs


@pytest.mark.parametrize("direction", ["long", "short"])
@pytest.mark.parametrize("region", ["ifvg", "sweep", "origin"])
def test_local_stop_is_outside_entire_known_region_and_keeps_original_signal(direction, region):
    p, bars = sample()
    p = replace(p, direction=direction)
    known = dict(id="original-zone", low=98, high=102, known_at=bars[2].close_time)
    p = replace(p, details=p.details | dict(stop_regions={region: known}))
    out = transform(p, bars, SPEC, InvalidationRule(region))
    assert out.inversion_time == p.inversion_time and out.entry == p.entry
    assert out.details["parent_setup_id"] == p.setup_id
    evidence = out.details["regional_evidence"]
    assert evidence["components"] == [dict(name=region, **known)]
    assert evidence["original_atr"] == p.details["atr_inversion"]
    assert "regional" not in p.details["stop_regions"]
    first = replace(bars[-1], open_time=p.inversion_time)
    state = initialize(out, first, SPEC, Costs(), None, stop_mode="regional")
    assert state["initial_stop"] == pytest.approx(97.9 if direction == "long" else 102.1)
    assert state["setup"] is out and state["financing_reserve_points"] == 0


def test_control_exact_delegation_and_future_ohlc_cannot_change_geometry():
    p, bars = sample()
    assert transform(p, bars, SPEC, InvalidationRule()) == regional_transform(
        p, bars, SPEC, RegionalRule("swing", 6, 0.05)
    )
    future = replace(bars[-1], open_time=p.inversion_time, low=1, high=200)
    assert transform(p, bars + [future], SPEC, InvalidationRule("ifvg")) == transform(
        p, bars, SPEC, InvalidationRule("ifvg")
    )


def test_missing_future_malformed_and_already_breached_regions_reject():
    p, bars = sample()
    for region, pattern in [
        (None, "missing"),
        (dict(low=98, high=99, known_at=p.inversion_time + timedelta(minutes=5)), "future"),
        (dict(low=102, high=98, known_at=p.inversion_time), "invalid"),
        (dict(low=101, high=102, known_at=p.inversion_time), "breached"),
    ]:
        parent = replace(p, details=p.details | dict(stop_regions={"origin": region}))
        with pytest.raises(ValueError, match=pattern):
            transform(parent, bars, SPEC, InvalidationRule("origin"))


def test_exact_signal_close_required_and_unknown_rules_rejected():
    p, bars = sample()
    with pytest.raises(ValueError, match="observed"):
        transform(p, bars[:-1], SPEC, InvalidationRule("ifvg"))
    with pytest.raises(ValueError, match="declared"):
        InvalidationRule("random")
