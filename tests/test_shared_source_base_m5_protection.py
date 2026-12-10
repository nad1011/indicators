from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json
from indicators.shared_source_book import merge_sources
from indicators.shared_source_m5_protection import M5ProtectionRule, timeline


def test_control_exact_physical_merge_keeps_original_objects_without_added_h1_gate():
    from run_shared_source_base_m5_protection import apply_protection

    bars, s = fixture()
    opening = replace(
        s, setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    expected = merge_sources([opening, s])
    result = apply_protection([opening, s], bars, [], SPEC, M5ProtectionRule())
    assert canonical_json(result["setups"]) == canonical_json(expected["setups"])
    assert result["merge_decisions"] == expected["decisions"]
    assert result["setups"][0] is s
    assert "trend_decisions" not in result


def test_required_s04_refusal_reveals_ungated_opening_at_same_close():
    from run_shared_source_base_m5_protection import apply_protection

    bars, s = fixture()
    opening = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    out = apply_protection([s, opening], bars, [], SPEC, M5ProtectionRule("s04_required"))
    assert out["setups"] == [opening] and out["setups"][0] is opening
    assert len(out["protection_decisions"]) == 2


@pytest.mark.parametrize("mode", ["s04_optional", "both_optional"])
def test_original_atr_tokens_priority_and_full_risk_union_survive(mode):
    from run_shared_source_base_m5_protection import apply_protection

    bars, s = fixture()
    out = apply_protection(
        [s], bars, timeline(bars, SPEC)["context_events"], SPEC, M5ProtectionRule(mode)
    )
    child = out["setups"][0]
    assert child.stop_loss == 88 and child.take_profit == 127 and child.actual_rr == 2.25
    for name in ("atr_inversion", "m5_structure", "execution_priority", "execution_rule"):
        assert child.details[name] == s.details[name]
    assert child.details["campaign_region"]["low"] == 90


def test_predeclared_four_modes_use_ae03_reference_and_separate_output():
    import run_shared_source_base_m5_protection as runner

    assert list(runner.RULES) == ["AU01", "AU02", "AU03", "AU04"]
    assert [r.mode for r in runner.RULES.values()] == [
        "none", "s04_optional", "s04_required", "both_optional"
    ]
    assert runner.BASE.name == "shared-source-book-20261012"
    assert runner.OUT.name == "shared-source-base-m5-protection-20261012"
