from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json
from indicators.shared_source_m5_protection import M5ProtectionRule, protect_sources, timeline


def test_exact_au03_control_full_objects_and_journals():
    from run_shared_source_required_local_protection import RequiredProtectionRule, apply_protection

    bars, s = fixture()
    contexts = timeline(bars, SPEC)["context_events"]
    expected = protect_sources([s], bars, SPEC, M5ProtectionRule("s04_required"), contexts)
    actual = apply_protection([s], bars, contexts, SPEC, RequiredProtectionRule())
    assert canonical_json({k: actual[k] for k in expected}) == canonical_json(expected)
    assert actual["required_decisions"] == expected["protection_decisions"]


def test_required_refusal_never_revives_and_same_close_opening_survives():
    from run_shared_source_required_local_protection import RequiredProtectionRule, apply_protection

    bars, s = fixture()
    opening = replace(
        s, setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    out = apply_protection(
        [s, opening], bars, [], SPEC, RequiredProtectionRule("s04_required_opening_optional")
    )
    assert out["setups"] == [opening] and out["setups"][0] is opening
    assert len(out["required_decisions"]) == 2
    assert len(out["protection_decisions"]) == 1


def test_unmerged_original_parents_used_then_both_protected_with_original_tokens():
    from run_shared_source_required_local_protection import RequiredProtectionRule, apply_protection

    bars, s = fixture()
    opening = replace(
        s, setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    context = timeline(bars, SPEC)["context_events"]
    actual = apply_protection(
        [s, opening], bars, context, SPEC, RequiredProtectionRule("s04_required_opening_optional")
    )
    expected = protect_sources([s, opening], bars, SPEC, M5ProtectionRule("both_optional"), context)
    assert canonical_json({k: actual[k] for k in expected}) == canonical_json(expected)
    assert len(actual["protection_decisions"]) == 2
    child = actual["setups"][0]
    assert child.stop_loss == 88 and child.actual_rr == 2.25
    assert child.details["m5_structure"] == s.details["m5_structure"]
    assert child.details["execution_priority"] == s.details["execution_priority"]


def test_policy_two_profiles_and_duplicate_physical_identity_rejected():
    import run_shared_source_required_local_protection as r

    assert list(r.RULES) == ["AV01", "AV02"]
    assert r.BASE.name == "shared-source-base-m5-protection-20261012"
    with pytest.raises(ValueError):
        r.RequiredProtectionRule("both_optional")
    bars, s = fixture()
    with pytest.raises(ValueError, match="duplicate"):
        r.apply_protection([s, s], bars, [], SPEC, r.RULES["AV02"])
