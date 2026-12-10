from dataclasses import replace

from test_h1_m5_account import SPEC
from test_opening_followthrough import example

from indicators.domain import canonical_json
from indicators.shared_source_m5_protection import timeline


def test_control_is_exact_av02_and_delayed_source_retains_original_extrema():
    from run_av02_opening_followthrough import RULES, apply_followthrough
    from run_shared_source_required_local_protection import RULES as AV
    from run_shared_source_required_local_protection import apply_protection

    bars, s, right = example()
    allbars = bars + [right]
    context = timeline(allbars, SPEC)["context_events"]
    actual = apply_followthrough([s], allbars, context, SPEC, RULES["AX01"])
    expected = apply_protection([s], allbars, context, SPEC, AV["AV02"])
    assert canonical_json({k: actual[k] for k in expected}) == canonical_json(expected)
    child = apply_followthrough([s], allbars, context, SPEC, RULES["AX02"])["setups"][0]
    assert child.inversion_time == right.close_time
    assert child.details["m5_structure"] == s.details["m5_structure"]
    assert child.details["execution_priority"] == s.details["execution_priority"]


def test_same_clock_collision_and_missing_required_s04_never_revives():
    from run_av02_opening_followthrough import RULES, apply_followthrough

    bars, opening, right = example()
    s04 = replace(
        opening,
        setup_id="s04",
        inversion_time=right.close_time,
        details=opening.details | dict(source_family="s04", execution_priority="z"),
    )
    out = apply_followthrough([opening, s04], bars + [right], [], SPEC, RULES["AX02"])
    assert len(out["setups"]) == 1
    assert out["setups"][0].details["source_family"] == "opening"
    assert len(out["required_decisions"]) == 2
    assert len(out["protection_decisions"]) == 1


def test_two_profiles_and_immutable_target():
    import run_av02_opening_followthrough as r

    assert list(r.RULES) == ["AX01", "AX02"]
    assert r.BASE.name == "shared-source-required-local-protection-20261012"
    assert all(v.target_r == 2.25 and not v.cash_only for v in r.RULES.values())
