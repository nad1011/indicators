from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, START, candles, signal

from indicators import h1_motion
from indicators.h1_m5_limit_entry import ContextTimeline
from indicators.pre_entry_sweep import SweepRule
from indicators.pre_entry_sweep import evaluate as baseline
from indicators.research_search import CandleSeries


def fixture(short=False):
    h1 = candles(
        [(100, 102, 99, 101), (101, 103, 100, 102), (102, 104, 101, 103), (103, 105, 102, 104)],
        "H1",
    )
    m5 = candles([(103, 105, 102, 104)] * 3, "M5", start=h1[-1].close_time - timedelta(minutes=5))
    if short:
        h1 = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in h1
        ]
        m5 = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in m5
        ]
    context = dict(
        direction="short" if short else "long",
        observed_at=h1[-1].close_time,
        structure_known_at=START,
    )
    parent = replace(
        signal(),
        direction=context["direction"],
        inversion_time=m5[0].close_time,
        details=signal().details | dict(atr_inversion=2, h1_structure=context),
    )
    return parent, CandleSeries(m5), h1, ContextTimeline([context])


def outcome(parent, series, h1, timeline, **kwargs):
    return h1_motion.evaluate(parent, series, h1, timeline, SPEC, h1_motion.MotionRule(**kwargs))


@pytest.mark.parametrize("short", [False, True])
@pytest.mark.parametrize("metric", ["body", "displacement3"])
def test_closed_impulse_qualifies_both_directions_and_opposed_is_distinct(short, metric):
    p, s, h, t = fixture(short)
    out = outcome(p, s, h, t, metric=metric, alignment="aligned")
    assert out["allowed"]
    ev = out["evidence"]["h1_motion"]
    assert ev["signed_motion"] == (1 if metric == "body" else 3)
    assert ev["last_close"] == p.inversion_time
    assert ev["bar_count"] == (1 if metric == "body" else 4)
    assert not outcome(p, s, h, t, metric=metric, alignment="opposed")["allowed"]


@pytest.mark.parametrize("short", [False, True])
def test_retracement_keeps_original_structure_and_trade_direction(short):
    p, s, h, t = fixture(short)
    h[-1] = replace(h[-1], open=95 if short else 105)
    out = outcome(p, s, h, t, alignment="opposed")
    assert out["allowed"]
    assert out["evidence"]["h1_motion"]["signed_motion"] == -1
    assert p.direction == ("short" if short else "long")


@pytest.mark.parametrize("metric", ["body", "displacement3"])
def test_exact_zero_does_not_qualify_either_sign(metric):
    p, s, h, t = fixture()
    if metric == "body":
        h[-1] = replace(h[-1], open=h[-1].close)
    else:
        h[0] = replace(h[0], high=105, close=h[-1].close)
    for sign in ["aligned", "opposed"]:
        assert (
            outcome(p, s, h, t, metric=metric, alignment=sign)["reason"]
            == "h1_motion_sign_mismatch"
        )


def test_forming_future_h1_cannot_change_known_decision():
    p, s, h, t = fixture()
    before = outcome(p, s, h, t, metric="displacement3")
    future = replace(h[-1], open_time=h[-1].close_time, open=150, high=200, low=50, close=60)
    assert outcome(p, s, h + [future], t, metric="displacement3") == before


def test_missing_previous_or_noncontiguous_three_hour_context_rejected():
    p, s, h, t = fixture()
    assert outcome(p, s, h[1:], t, metric="displacement3")["reason"] == "insufficient_completed_h1"
    broken = h.copy()
    broken[1] = replace(broken[1], open_time=broken[1].open_time + timedelta(minutes=1))
    assert outcome(p, s, broken, t, metric="displacement3")["reason"] == "noncontiguous_h1_motion"
    assert outcome(p, s, broken, t, metric="body")["allowed"]


def test_snapshot_must_match_latest_actual_completed_h1():
    p, s, h, t = fixture()
    assert outcome(p, s, h[:-1], t)["reason"] == "missing_current_h1_motion_observation"
    stale = t.events[0] | dict(structure_known_at=START - timedelta(days=2))
    p = replace(p, details=p.details | dict(h1_structure=stale))
    assert outcome(p, s, h, ContextTimeline([stale]))["reason"] == "missing_aligned_current_h1"


def test_missing_next_m5_open_rejected():
    p, s, h, t = fixture()
    s.bars = s.bars[:1]
    assert outcome(p, s, h, t)["reason"] == "no_contiguous_next_open"


def test_control_preserves_old_decision_without_new_h1_requirements():
    p, s, h, t = fixture()
    assert outcome(p, s, [], t, control=True) == baseline(
        p, s, t, SPEC, SweepRule(control=True, minimum_body_atr=0.5)
    )


def test_source_selection_keeps_original_objects_ids_and_order():
    p, s, h, t = fixture()
    other = replace(p, setup_id="zz")
    out = h1_motion.filter_source([other, p], s, h, t, SPEC, h1_motion.MotionRule())
    assert out["setups"] == sorted([p, other], key=lambda x: (x.inversion_time, x.setup_id))
    assert out["setups"][0] is p


def test_unknown_rule_rejected():
    with pytest.raises(ValueError):
        h1_motion.MotionRule(metric="future_close")
