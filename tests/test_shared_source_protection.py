from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_m15_protective_swing import source_fixture

from indicators.domain import canonical_json
from indicators.shared_source_book import BookRule, prepare_source


def prepared(short=False):
    bars, parents = source_fixture(short)
    return bars, [prepare_source(p, bars, SPEC, BookRule(), "s04") for p in parents]


@pytest.mark.parametrize("short", [False, True])
def test_expanded_union_outward_stop_original_tokens_atr_priority_rule(short):
    from indicators.shared_source_protection import ProtectionBookRule, protect_sources

    bars, parents = prepared(short)
    out = protect_sources(parents, bars, SPEC, ProtectionBookRule("s04_optional"))
    old, new = parents[-1], out["setups"][-1]
    assert new.setup_id != old.setup_id
    region = new.details["stop_regions"]["regional"]
    assert region["high" if short else "low"] == (110 if short else 90)
    assert region["low"] <= old.details["campaign_region"]["low"]
    assert region["high"] >= old.details["campaign_region"]["high"]
    assert new.details["campaign_region"] == region
    for field in (
        "m5_structure",
        "campaign_evidence",
        "execution_priority",
        "atr_inversion",
        "execution_rule",
        "source_family",
        "shared_parent_setup_id",
    ):
        assert new.details[field] == old.details[field]
    assert new.entry == old.entry and new.inversion_time == old.inversion_time
    assert new.actual_rr == 2.25
    sign = -1 if short else 1
    assert sign * (new.stop_loss - (region["low"] if sign == 1 else region["high"])) <= -max(
        SPEC.tick_size, 0.25 * new.details["atr_inversion"]
    )
    assert abs(new.stop_loss / SPEC.tick_size - round(new.stop_loss / SPEC.tick_size)) < 1e-8


def test_optional_fallback_exact_object_required_refuses_and_control_exact():
    from indicators.shared_source_protection import ProtectionBookRule, protect_sources

    bars, parents = prepared()
    out = protect_sources(parents, bars, SPEC, ProtectionBookRule("s04_optional"), contexts=[])
    assert all(new is old for new, old in zip(out["setups"], parents, strict=True))
    assert not protect_sources(
        parents, bars, SPEC, ProtectionBookRule("s04_required"), contexts=[]
    )["setups"]
    out = protect_sources(parents, bars, SPEC, ProtectionBookRule())
    assert canonical_json(out["setups"]) == canonical_json(parents)


def test_family_selection_required_precedes_collision():
    from indicators.shared_source_protection import ProtectionBookRule, protect_sources

    bars, parents = prepared()
    s = parents[-1]
    s = replace(s, details=s.details | dict(execution_priority="a"))
    o = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    out = protect_sources([s, o], bars, SPEC, ProtectionBookRule("s04_required"), contexts=[])
    assert out["setups"] == [o] and out["setups"][0] is o
    assert len(out["merge_decisions"]) == 1
    assert len(out["protection_decisions"]) == 2


def test_prefix_and_no_parent_mutation():
    from indicators.shared_source_protection import ProtectionBookRule, protect_sources

    bars, parents = prepared()
    before = canonical_json(parents)
    rule = ProtectionBookRule("both_optional")
    full = protect_sources(parents, bars, SPEC, rule)
    cutoff = parents[0].inversion_time
    prefix = protect_sources(
        [p for p in parents if p.inversion_time <= cutoff],
        [b for b in bars if b.close_time <= cutoff],
        SPEC,
        rule,
    )
    assert canonical_json(prefix["setups"]) == canonical_json(
        [s for s in full["setups"] if s.inversion_time <= cutoff]
    )
    assert prefix["protection_decisions"] == [
        d for d in full["protection_decisions"] if d["known_at"] <= cutoff
    ]
    assert canonical_json(parents) == before


def test_policy_family_symbol_and_duplicates():
    from indicators.shared_source_protection import ProtectionBookRule, protect_sources

    bars, parents = prepared()
    s = parents[-1]
    assert ProtectionBookRule().target_r == 2.25 and not ProtectionBookRule().cash_only
    with pytest.raises(ValueError):
        ProtectionBookRule("margin")
    for bad in (
        [s, s],
        [replace(s, symbol="bad")],
        [replace(s, details=s.details | dict(source_family="bad"))],
    ):
        with pytest.raises(ValueError):
            protect_sources(bad, bars, SPEC, ProtectionBookRule())
