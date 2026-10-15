from dataclasses import replace

from test_h1_m5_account import SPEC
from test_opening_liquidity_sweep import example

from indicators.domain import canonical_json
from indicators.opening_liquidity_sweep import sweep_timeline
from indicators.shared_source_m5_protection import timeline


def test_control_exact_av02_and_sweep_refusal_reveals_s04_parent():
    from run_av02_opening_liquidity_sweep import RULES, apply_sweep
    from run_shared_source_required_local_protection import RULES as AV
    from run_shared_source_required_local_protection import apply_protection

    bars, opening = example()
    s04 = replace(
        opening,
        setup_id="s04",
        details=opening.details | dict(source_family="s04", execution_priority="z"),
    )
    protection = timeline(bars, SPEC)["context_events"]
    sweep = sweep_timeline(bars, SPEC)
    out = apply_sweep([opening, s04], bars, protection, sweep, SPEC, RULES["AY01"])
    expected = apply_protection([opening, s04], bars, protection, SPEC, AV["AV02"])
    assert canonical_json({k: out[k] for k in expected}) == canonical_json(expected)
    out = apply_sweep(
        [opening, s04], bars, protection, sweep | dict(events=[]), SPEC, RULES["AY02"]
    )
    assert len(out["setups"]) == 1 and out["setups"][0].details["source_family"] == "s04"
    assert len(out["required_decisions"]) == 1


def test_both_allowed_unmerged_parents_reach_required_stage_and_tokens_unchanged():
    from run_av02_opening_liquidity_sweep import RULES, apply_sweep

    bars, opening = example()
    s04 = replace(
        opening,
        setup_id="s04",
        details=opening.details | dict(source_family="s04", execution_priority="z"),
    )
    out = apply_sweep(
        [opening, s04],
        bars,
        timeline(bars, SPEC)["context_events"],
        sweep_timeline(bars, SPEC),
        SPEC,
        RULES["AY02"],
    )
    assert len(out["required_decisions"]) == len(out["protection_decisions"]) == 2
    child = out["setups"][0]
    assert child.details["m5_structure"] == opening.details["m5_structure"]
    assert child.actual_rr == 2.25 and child.inversion_time == opening.inversion_time


def test_two_profiles_fixed_target_and_declared_bool():
    import pytest
    import run_av02_opening_liquidity_sweep as r

    assert list(r.RULES) == ["AY01", "AY02"]
    assert r.BASE.name == "shared-source-required-local-protection-20261012"
    assert all(v.target_r == 2.25 and not v.cash_only for v in r.RULES.values())
    with pytest.raises(ValueError):
        r.OpeningSweepRule(opening=1)
