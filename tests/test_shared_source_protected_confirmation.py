from dataclasses import replace

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json
from indicators.shared_source_m5_protection import timeline


def test_disabled_quality_is_exact_av02_including_all_journals():
    from run_shared_source_protected_confirmation import RULES, apply_confirmation
    from run_shared_source_required_local_protection import RULES as AV
    from run_shared_source_required_local_protection import apply_protection

    bars, s = fixture()
    opening = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    parents = [s, opening]
    context = timeline(bars, SPEC)["context_events"]
    actual = apply_confirmation(parents, bars, context, SPEC, RULES["AW01"])
    expected = apply_protection(parents, bars, context, SPEC, AV["AV02"])
    assert canonical_json({k: actual[k] for k in expected}) == canonical_json(expected)
    assert len(actual["quality_decisions"]) == 2
    assert all(d["allowed"] and not d["gate_enabled"] for d in actual["quality_decisions"])


@pytest.mark.parametrize("short", [False, True])
def test_exact_decimal_boundary_and_rejection_reveals_ungated_opening(short):
    from run_shared_source_protected_confirmation import RULES, apply_confirmation

    bars, s = fixture(short)
    # The last source candle has body exactly .25 ATR and closes exactly at
    # the favorable quarter. Rejecting just below the boundary must reveal
    # opening rather than hide it behind the earlier physical merge.
    bars[-1] = replace(bars[-1], open=100, high=104, low=96, close=98 if short else 102)
    s = replace(s, entry=bars[-1].close)
    opening = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    context = timeline(bars, SPEC)["context_events"]
    out = apply_confirmation([s, opening], bars, context, SPEC, RULES["AW02"])
    assert [d["allowed"] for d in out["quality_decisions"]] == [True, True]
    assert len(out["required_decisions"]) == len(out["protection_decisions"]) == 2
    child = out["setups"][0]
    assert child.details["source_family"] == "s04"
    for field in ("atr_inversion", "m5_structure", "campaign_evidence", "execution_priority"):
        assert child.details[field] == s.details[field]
    assert child.actual_rr == 2.25
    bars[-1] = replace(bars[-1], close=98.01 if short else 101.99)
    weak = apply_confirmation([s, opening], bars, context, SPEC, RULES["AW02"])
    assert [d["allowed"] for d in weak["quality_decisions"]] == [False, True]
    assert len(weak["required_decisions"]) == len(weak["protection_decisions"]) == 1
    assert weak["setups"][0].details["source_family"] == "opening"


def test_required_missing_structure_does_not_revive_quality_passed_s04():
    from run_shared_source_protected_confirmation import RULES, apply_confirmation

    bars, s = fixture()
    bars[-1] = replace(bars[-1], open=100, high=104, low=96, close=102)
    opening = replace(
        s,
        setup_id="opening",
        details=s.details | dict(source_family="opening", execution_priority="z"),
    )
    out = apply_confirmation([s, opening], bars, [], SPEC, RULES["AW02"])
    assert out["setups"] == [opening] and out["setups"][0] is opening
    assert [d["allowed"] for d in out["quality_decisions"]] == [True, True]
    assert [d["allowed"] for d in out["required_decisions"]] == [False, True]


def test_prefix_future_ohlc_cannot_change_sources_or_four_journals():
    from run_shared_source_protected_confirmation import RULES, apply_confirmation

    bars, s = fixture()
    bars[-1] = replace(bars[-1], open=100, high=104, low=96, close=102)
    extra = candles([(102, 200, 40, 103)], "M5", bars[-1].close_time)
    context = timeline(bars, SPEC)["context_events"]
    for rule in RULES.values():
        prefix = apply_confirmation([s], bars, context, SPEC, rule)
        full = apply_confirmation([s], bars + extra, context, SPEC, rule)
        assert canonical_json(prefix) == canonical_json(full)


def test_policy_and_validation_original_atr_exact_clock_duplicate_identity():
    import run_shared_source_protected_confirmation as r

    assert list(r.RULES) == ["AW01", "AW02"]
    assert r.BASE.name == "shared-source-required-local-protection-20261012"
    assert r.RULES["AW02"].target_r == 2.25 and not r.RULES["AW02"].cash_only
    with pytest.raises(ValueError):
        r.ProtectedConfirmationRule(s04=1)
    bars, s = fixture()
    for bad in ([s, s], [replace(s, details=s.details | dict(atr_inversion=0))]):
        with pytest.raises(ValueError):
            r.apply_confirmation(bad, bars, [], SPEC, r.RULES["AW02"])
    with pytest.raises(ValueError, match="source"):
        r.apply_confirmation([s], bars[:-1], [], SPEC, r.RULES["AW02"])


def test_quality_rejection_cannot_hide_duplicate_physical_priority():
    from run_shared_source_protected_confirmation import RULES, apply_confirmation

    bars, s = fixture()
    other = replace(s, setup_id="other")
    with pytest.raises(ValueError, match="duplicate"):
        apply_confirmation([s, other], bars, [], SPEC, RULES["AW02"])
