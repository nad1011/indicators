from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC
from test_h1_m5_structure import candles
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json
from indicators.shared_source_m5_protection import timeline


def call(parents, bars, mode, contexts=None, h1=()):
    from run_av02_final_enhancements import EnhancementRule, apply_enhancement

    return apply_enhancement(
        parents,
        bars,
        timeline(bars, SPEC)["context_events"] if contexts is None else contexts,
        h1,
        SPEC,
        EnhancementRule(mode),
    )


def opening(s, priority="a"):
    return replace(
        s,
        setup_id="opening",
        details=s.details
        | dict(
            source_family="opening",
            execution_priority=priority,
        ),
    )


def test_exact_control_and_five_only_no_policy_grid():
    from run_av02_final_enhancements import RULES, EnhancementRule
    from run_shared_source_required_local_protection import RULES as AV
    from run_shared_source_required_local_protection import apply_protection

    assert list(RULES) == ["AZ01", "AZ02", "AZ03", "AZ04", "AZ05", "AZ06"]
    assert all(r.target_r == 2.25 and not r.cash_only for r in RULES.values())
    with pytest.raises(ValueError):
        EnhancementRule("combined")
    bars, s = fixture()
    cx = timeline(bars, SPEC)["context_events"]
    expected = apply_protection([s, opening(s, "z")], bars, cx, SPEC, AV["AV02"])
    actual = call([s, opening(s, "z")], bars, "control")
    assert canonical_json({k: actual[k] for k in expected}) == canonical_json(expected)


def test_quality_rejection_exposes_s04_and_all_survivors_stay_unmerged():
    bars, s = fixture()
    s = replace(s, details=s.details | dict(execution_priority="z"))
    out = call([opening(s), s], bars, "opening_quality")
    assert out["setups"][0].details["source_family"] == "s04"
    assert len(out["required_decisions"]) == 1
    strong = list(bars)
    strong[-1] = replace(strong[-1], open=100, close=104)
    out = call([opening(s), s], strong, "opening_quality")
    assert len(out["required_decisions"]) == 2
    assert out["setups"][0].details["source_family"] == "opening"


def test_trend_future_stale_and_aligned_contexts_do_not_refresh_tokens():
    bars, s = fixture()
    clock = s.inversion_time
    for context in (
        dict(observed_at=clock + timedelta(hours=1), dual_direction="long"),
        dict(observed_at=clock.replace(minute=0) - timedelta(hours=1), dual_direction="long"),
        dict(observed_at=clock, dual_direction="short"),
    ):
        assert not call([opening(s)], bars, "opening_trend", h1=[context])["setups"]
    context = dict(observed_at=clock, dual_direction="long")
    out = call([opening(s)], bars, "opening_trend", h1=[context])
    child = out["setups"][0]
    assert child.details["m5_structure"] == s.details["m5_structure"]
    assert len(out["required_decisions"]) == 1


def test_opening_required_preserves_optional_economics_and_missing_refusal():
    bars, s = fixture()
    op = opening(s)
    assert not call([op], bars, "opening_required", contexts=[])["setups"]
    optional = call([op], bars, "control")
    required = call([op], bars, "opening_required")
    assert canonical_json(required["setups"]) == canonical_json(optional["setups"])
    assert required["enhancement_decisions"][0]["allowed"]


@pytest.mark.parametrize("short", [False, True])
def test_full_sweep_region_locks_union_and_tokens_mirrored(short):
    bars, s = fixture(short)
    prior = candles(
        [(100, 120 if short else 105, 95 if short else 80, 100)],
        "M5",
        bars[0].open_time - timedelta(minutes=5),
    )
    bars = prior + bars
    s = replace(s, details=s.details | dict(sweep=dict(known_at=bars[0].close_time)))
    before = canonical_json(s)
    out = call([s], bars, "s04_full_sweep")
    child = out["setups"][0]
    assert child.stop_loss == (122 if short else 78)
    region = child.details["stop_regions"]["regional"]
    assert region == child.details["campaign_region"]
    for k in (
        "m5_structure",
        "atr_inversion",
        "campaign_evidence",
        "execution_priority",
        "execution_rule",
        "shared_parent_setup_id",
    ):
        assert child.details[k] == s.details[k]
    assert child.actual_rr == 2.25 and canonical_json(s) == before


def test_activity_native_counts_inclusive_and_helper_child_never_enters_book():
    core, s = fixture()
    prior = candles([(100, 105, 96, 100)] * 20, "M5", core[0].open_time - timedelta(minutes=100))
    bars = [replace(b, volume=100) for b in prior + core]
    bars[-1] = replace(bars[-1], volume=150)
    op = opening(s)
    control = call([op], bars, "control")
    gated = call([op], bars, "opening_activity")
    assert canonical_json(gated["setups"]) == canonical_json(control["setups"])
    bars[-1] = replace(bars[-1], volume=149.99)
    assert not call([op], bars, "opening_activity")["setups"]
    bars[8] = replace(bars[8], volume=0)
    assert not call([op], bars, "opening_activity")["setups"]


def test_duplicates_validate_before_gate_and_required_s04_never_revives():
    bars, s = fixture()
    op = opening(s)
    with pytest.raises(ValueError, match="duplicate"):
        call([op, op], bars, "opening_activity")
    op = opening(s, "z")
    result = call([s, op], bars, "control", contexts=[])
    assert result["setups"] == [op]


def test_full_sweep_gap_cannot_supply_protective_structure():
    bars, s = fixture()
    s = replace(s, details=s.details | dict(sweep=dict(known_at=bars[0].close_time)))
    bars = bars[:1] + [replace(b, open_time=b.open_time + timedelta(minutes=5)) for b in bars[1:]]
    s = replace(s, inversion_time=bars[-1].close_time)
    with pytest.raises(ValueError, match="contiguous"):
        call([s], bars, "s04_full_sweep", contexts=[])


def test_realized_winning_days_uses_exit_date_net_sum_and_excludes_partial():
    from run_av02_final_enhancements import realized_day_metrics

    cycles = [
        dict(
            window=dict(partial_month=False),
            result=dict(
                trades=[
                    dict(exit_time="2025-01-02T00:10:00+00:00", pnl_money=100),
                    dict(exit_time="2025-01-02T22:00:00+00:00", pnl_money=-120),
                    dict(exit_time="2025-01-03T22:00:00+00:00", pnl_money=40),
                    dict(exit_time=None, pnl_money=None),
                ]
            ),
        ),
        dict(
            window=dict(partial_month=True),
            result=dict(
                trades=[
                    dict(exit_time="2026-10-01T10:00:00+00:00", pnl_money=100),
                ]
            ),
        ),
    ]
    m = realized_day_metrics(cycles)
    assert m["winning_realized_days_utc"] == m["losing_realized_days_utc"] == 1
    assert m["winning_realized_day_fraction"] == 0.5
    assert m["realized_day_pnl_utc"] == {"2025-01-02": -20, "2025-01-03": 40}
