from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles

from indicators.domain import Setup, canonical_json
from indicators.shared_source_book import BookRule


def fixture(short=False):
    bars = candles([(100, 105, low, 100) for low in (96, 95, 90, 94, 95)], "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    region = dict(id="original", low=96, high=104, known_at=bars[-1].close_time)
    source = Setup(
        "parent",
        "NAS100",
        "short" if short else "long",
        bars[-1].close_time,
        100,
        106 if short else 94,
        86.5 if short else 113.5,
        2.25,
        details=dict(
            atr_inversion=8,
            source_family="s04",
            execution_priority="a",
            shared_parent_setup_id="original-parent",
            execution_rule=BookRule(),
            stop_regions=dict(regional=region),
            campaign_region=region,
            campaign_evidence=dict(id="original-evidence", known_at=bars[0].close_time),
            m5_structure=dict(
                id="original-token",
                known_at=bars[-1].close_time,
                broken=dict(price=104, formed_at=bars[0].close_time),
                protected=dict(price=96, formed_at=bars[1].close_time),
            ),
            regional_evidence=dict(components=[dict(name="original", **region)]),
        ),
    )
    return bars, source


@pytest.mark.parametrize("short", [False, True])
def test_two_wings_and_mirrored_whole_union_original_tokens_rounding(short):
    from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources, timeline

    bars, s = fixture(short)
    assert not timeline(bars[:-1], SPEC)["context_events"][-1]["pivots"]
    p = timeline(bars, SPEC)["context_events"][-1]["pivots"][0]
    assert p["formed_at"] == bars[2].close_time and p["known_at"] == bars[4].close_time
    assert p["side"] == ("high" if short else "low")
    before = canonical_json(s)
    out = protect_sources([s], bars, SPEC, M5ProtectionRule("s04_optional"))
    new = out["setups"][0]
    assert new.details["stop_regions"]["regional"]["high" if short else "low"] == (
        110 if short else 90
    )
    assert new.stop_loss == (112 if short else 88)
    assert new.take_profit == (73 if short else 127)
    assert new.details["campaign_region"] == new.details["stop_regions"]["regional"]
    for field in (
        "atr_inversion",
        "m5_structure",
        "campaign_evidence",
        "execution_priority",
        "execution_rule",
        "source_family",
        "shared_parent_setup_id",
    ):
        assert new.details[field] == s.details[field]
    assert new.setup_id != s.setup_id and new.inversion_time == s.inversion_time
    assert canonical_json(s) == before


def test_strict_neighbor_equal_not_pivot_and_close_break_vs_wick():
    from indicators.shared_source_m5_protection import timeline

    bars, _ = fixture()
    equal = [replace(b, low=90) if i == 1 else b for i, b in enumerate(bars)]
    assert not timeline(equal, SPEC)["context_events"][-1]["pivots"]
    for close in (100, 90, 89.99):
        extra = candles([(100, 105, 89, close)], "M5", bars[-1].close_time)
        out = timeline(bars + extra, SPEC)
        assert bool(out["context_events"][-1]["pivots"]) == (close >= 90)
    assert out["decisions"][-1]["reason"] == "m5_protective_close_broken"


def test_sixty_minute_age_inclusive_gap_and_prefix():
    from indicators.shared_source_m5_protection import timeline

    bars, _ = fixture()
    extra = candles([(100, 105, 95, 100)] * 11, "M5", bars[-1].close_time)
    full = timeline(bars + extra, SPEC)
    assert full["context_events"][-2]["pivots"]
    assert not full["context_events"][-1]["pivots"]
    prefix = timeline((bars + extra)[:8], SPEC)
    assert prefix["context_events"] == full["context_events"][:8]
    assert prefix["decisions"] == [
        d for d in full["decisions"] if d["known_at"] <= (bars + extra)[7].close_time
    ]
    gap = [replace(extra[0], open_time=extra[0].open_time + timedelta(minutes=5))]
    g = timeline(bars + gap, SPEC)
    assert not g["context_events"][-1]["pivots"]
    assert g["decisions"][-1]["reason"] == "m5_protection_gap_reset"


def test_optional_identity_required_refusal_before_collision_and_disabled_family():
    from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources

    bars, s = fixture()
    opening = replace(
        s, setup_id="o", details=s.details | dict(source_family="opening", execution_priority="z")
    )
    out = protect_sources([s, opening], bars, SPEC, M5ProtectionRule("s04_required"), contexts=[])
    assert out["setups"] == [opening] and out["setups"][0] is opening
    assert len(out["merge_decisions"]) == 1
    assert (
        protect_sources([s], bars, SPEC, M5ProtectionRule("s04_optional"), contexts=[])["setups"][0]
        is s
    )
    assert (
        protect_sources([opening], bars, SPEC, M5ProtectionRule("s04_optional"))["setups"][0]
        is opening
    )


def test_future_or_stale_context_and_future_known_pivot_refuse():
    from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources, timeline

    bars, s = fixture()
    context = timeline(bars, SPEC)["context_events"][-1]
    rule = M5ProtectionRule("s04_required")
    for edit in (
        dict(observed_at=s.inversion_time + timedelta(minutes=5)),
        dict(observed_at=s.inversion_time - timedelta(minutes=5)),
        dict(
            pivots=[context["pivots"][0] | dict(known_at=s.inversion_time + timedelta(minutes=5))]
        ),
    ):
        assert not protect_sources([s], bars, SPEC, rule, contexts=[context | edit])["setups"]


def test_full_center_leg_wick_included_prefix_no_future_influence():
    from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources

    bars, s = fixture()
    extra = candles([(100, 106, 89, 101)], "M5", bars[-1].close_time)
    later = replace(s, setup_id="later", inversion_time=extra[0].close_time, entry=101)
    rule = M5ProtectionRule("s04_optional")
    full = protect_sources([s, later], bars + extra, SPEC, rule)
    assert full["setups"][-1].details["stop_regions"]["regional"]["low"] == 89
    prefix = protect_sources([s], bars, SPEC, rule)
    assert prefix["setups"] == full["setups"][:1]
    assert prefix["protection_decisions"] == full["protection_decisions"][:1]


def test_validation_policy_duplicates_geometry_and_source():
    from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources, timeline

    bars, s = fixture()
    assert M5ProtectionRule().target_r == 2.25 and not M5ProtectionRule().cash_only
    with pytest.raises(ValueError):
        M5ProtectionRule("tighter")
    for bad in (
        [s, s],
        [replace(s, symbol="X")],
        [replace(s, details=s.details | dict(source_family="X"))],
    ):
        with pytest.raises(ValueError):
            protect_sources(bad, bars, SPEC, M5ProtectionRule())
    c = timeline(bars, SPEC)["context_events"][-1]
    bad = c | dict(pivots=[c["pivots"][0] | dict(price=89)])
    with pytest.raises(ValueError):
        protect_sources([s], bars, SPEC, M5ProtectionRule("s04_optional"), contexts=[bad])
    with pytest.raises(ValueError):
        protect_sources([s], bars, SPEC, M5ProtectionRule(), contexts=[c, c])
