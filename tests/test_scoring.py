import pytest

from indicators import scoring


@pytest.mark.parametrize("body,expected", [(1, 15), (0.6, 10), (0.3, 5), (0.299, 0)])
def test_mss_body_boundaries(body, expected):
    assert scoring.mss_score(body, 1, 0.1)["body"] == expected


def test_missing_smt_is_zero_without_rescaling():
    result = scoring.score_setup(
        sweep={"source": 15, "penetration": 5, "reclaim": 5},
        mss={"body": 15, "body_range": 5, "break_distance": 5},
        smt=False,
        h1="neutral",
        rr=2,
        risk_atr=1,
    )
    assert result["total"] == 70
    assert result["tier"] == "A"
    assert result["smt"] == 0


@pytest.mark.parametrize("rr,risk,expected", [(2, 0.5, 15), (1.5, 2.5, 12), (1.2, 3, 4)])
def test_plan_score_boundaries(rr, risk, expected):
    assert sum(scoring.plan_score(rr, risk).values()) == expected


def test_tick_plan_rounds_outward_and_keeps_near_obstacle_warning():
    plan = scoring.price_plan("long", 100, 99.04, 99.8, 99.07, None, [100.5, 110], 1, 0.1)
    assert plan["stop_loss"] == pytest.approx(98.9)
    assert plan["take_profit"] == pytest.approx(102.2)
    assert plan["actual_rr"] == pytest.approx(2)
    assert "near_obstacle_fallback" in plan["warnings"]
