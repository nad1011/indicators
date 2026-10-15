import json
from dataclasses import replace

import pytest
from test_h1_extreme_reclaim import sample
from test_h1_m5_account import SPEC

from indicators.domain import canonical_json
from indicators.h1_extreme_entry_shape import ShapeRule, scan
from indicators.h1_extreme_reclaim import ExtremeRule
from indicators.h1_extreme_reclaim import scan as original
from indicators.ict_pattern_journal import regionalize


def normalize(value):
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items() if k != "shape"}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


@pytest.mark.parametrize("short", [False, True])
def test_strict_shape_all_prefixes_exactly_preserve_old_source(short):
    bars, h1, contexts = sample(short)
    for n in range(len(bars) + 1):
        before = original(bars[:n], h1, contexts, SPEC, ExtremeRule())
        after = scan(bars[:n], h1, contexts, SPEC, ShapeRule())
        assert normalize(json.loads(canonical_json(after))) == json.loads(canonical_json(before))


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize(
    "opening,closing,allowed",
    [
        (101, 100, {"half", "none"}),
        (98, 96, {"none"}),
        (94.5, 96, {"body", "none"}),
        (100, 100, {"half", "none"}),
    ],
)
def test_actual_reclaims_follow_only_declared_shape_predicates(short, opening, closing, allowed):
    bars, h1, contexts = sample(short)
    bars[22] = replace(
        bars[22],
        open=200 - opening if short else opening,
        close=200 - closing if short else closing,
    )
    for shape in ("body_half", "half", "body", "none"):
        out = scan(bars[:23], h1, contexts, SPEC, ShapeRule(shape=shape))
        assert bool(out["setups"]) == (shape in allowed)
        assert len([d for d in out["decisions"] if d["stage"] == "level_consumed"]) == 1
        if shape in allowed:
            child = regionalize(out["setups"][0], bars, SPEC, "sweep")
            assert child.details["atr_inversion"] == 4
            assert child.details["stop_regions"]["regional"]["low"] == bars[22].low


def test_relaxed_shape_never_bypasses_h1_firstconsumption_or_tick():
    bars, h1, contexts = sample()
    bars[22] = replace(bars[22], open=101, close=100)
    bars[23] = replace(bars[23], open=101, high=102, low=94.5, close=100)
    for shape in ("half", "body", "none"):
        rule = ShapeRule(shape=shape)
        assert (
            scan(bars[:24], h1, [c | dict(direction="short") for c in contexts], SPEC, rule)[
                "setups"
            ]
            == []
        )
        out = scan(bars[:24], h1, contexts, SPEC, rule)
        assert len(out["setups"]) <= 1
        shallow = bars[:23].copy()
        shallow[22] = replace(shallow[22], low=94.900001)
        assert scan(shallow, h1, contexts, SPEC, rule)["setups"] == []


def test_identical_physical_signal_keeps_priority_and_regional_stop_across_shapes():
    bars, h1, contexts = sample()
    sources = [
        scan(bars, h1, contexts, SPEC, ShapeRule(shape=shape))["setups"][0]
        for shape in ("body_half", "half", "body", "none")
    ]
    assert len({s.setup_id for s in sources}) == 1
    assert len({s.details["execution_priority"] for s in sources}) == 1
    children = [regionalize(s, bars, SPEC, "sweep") for s in sources]
    assert len({s.details["stop_regions"]["regional"]["id"] for s in children}) == 1


def test_shape_rule_rejects_undeclared_lookback_confirmation_and_shape():
    for changes in (dict(h1_bars=3), dict(confirmation="breakout"), dict(shape="future")):
        with pytest.raises(ValueError):
            ShapeRule(**changes)
