from datetime import UTC, datetime, timedelta

import pytest
from test_research import bars, setup
from test_research_search import SPEC

from indicators.account_guard import AccountGuard, GuardRule
from indicators.research import Costs
from indicators.research_search import ExitRule, build_episode, simulate_episodes

NOW = datetime(2024, 1, 8, 15, tzinfo=UTC)


def test_month_release_keeps_all_time_drawdown_and_full_one_percent_risk():
    data = bars([(100, 101, 99, 100), (100, 101, 97, 98)])
    base = build_episode(setup(data, take_profit=120), data, SPEC, Costs(), ExitRule(hours=1))
    episodes = []
    for n, stamp in enumerate([NOW, NOW + timedelta(days=1), NOW + timedelta(days=24)]):
        episodes.append(
            base
            | dict(
                setup=setup(data, setup_id=str(n)),
                entry_time=stamp,
                exit_time=stamp + timedelta(minutes=5),
                deadline=stamp + timedelta(hours=1),
            )
        )
    result = simulate_episodes(
        episodes, SPEC, account_guard=AccountGuard(GuardRule(monthly_loss_pct=1))
    )
    assert result["trade_count"] == 2
    assert result["skipped_guard"] == 1
    assert result["guard_rejections"][0]["setup_id"] == "1"
    assert result["trades"][0]["risk_money"] == 100
    assert result["trades"][1]["risk_money"] == 99
    assert result["return_pct"] == pytest.approx(-1.99)
    assert result["max_equity_drawdown_pct_upper"] > 1.99


def test_cooldown_uses_completed_losses_and_rearms_only_after_new_full_streak():
    guard = AccountGuard(GuardRule(losing_streak=2, cooldown_hours=24))
    assert guard.allow(NOW, 10000)["allowed"]
    guard.record(NOW + timedelta(minutes=5), -100, 9900)
    assert guard.allow(NOW + timedelta(minutes=10), 9900)["allowed"]
    guard.record(NOW + timedelta(minutes=15), -99, 9801)
    decision = guard.allow(NOW + timedelta(hours=1), 9801)
    assert not decision["allowed"] and decision["reasons"] == ["losing_streak_cooldown"]
    assert guard.allow(NOW + timedelta(hours=25), 9801)["allowed"]
    guard.record(NOW + timedelta(hours=26), -98, 9703)
    assert guard.allow(NOW + timedelta(hours=27), 9703)["allowed"]


def test_ny_date_boundaries_are_used_instead_of_utc_midnight():
    guard = AccountGuard(GuardRule(daily_loss_pct=1))
    t = datetime(2024, 1, 9, 2, tzinfo=UTC)  # still January8 NY
    assert guard.allow(NOW, 10000)["allowed"]
    guard.record(NOW + timedelta(minutes=5), -100, 9900)
    assert not guard.allow(t, 9900)["allowed"]
    assert guard.allow(t + timedelta(hours=4), 9900)["allowed"]


def test_new_week_resets_weekly_anchor_without_resetting_monthly_anchor():
    guard = AccountGuard(GuardRule(weekly_loss_pct=1, monthly_loss_pct=1))
    assert guard.allow(NOW, 10000)["allowed"]
    guard.record(NOW + timedelta(minutes=5), -100, 9900)
    decision = guard.allow(NOW + timedelta(days=7), 9900)
    assert decision["reasons"] == ["monthly_loss"]


def test_entry_guard_never_receives_future_episode_values():
    data = bars([(100, 101, 99, 100), (100, 101, 97, 98)])
    ep = build_episode(setup(data, take_profit=120), data, SPEC, Costs(), ExitRule(hours=1))

    class Gate:
        def allow(self, entry_time, balance):
            assert entry_time == ep["entry_time"] and balance == 10000
            return dict(allowed=False, reasons=["probe"])

        def record(self, *args):
            pytest.fail("no executed exit can be recorded")

    result = simulate_episodes([ep], SPEC, account_guard=Gate())
    assert result["trade_count"] == 0 and result["skipped_guard"] == 1


def test_nonnegative_result_resets_loss_streak():
    guard = AccountGuard(GuardRule(losing_streak=2, cooldown_hours=24))
    guard.allow(NOW, 10000)
    guard.record(NOW + timedelta(minutes=5), -100, 9900)
    guard.record(NOW + timedelta(minutes=10), 0, 9900)
    guard.record(NOW + timedelta(minutes=15), -100, 9800)
    assert guard.allow(NOW + timedelta(minutes=20), 9800)["allowed"]


@pytest.mark.parametrize(
    "args",
    [
        dict(monthly_loss_pct=0),
        dict(daily_loss_pct=float("nan")),
        dict(losing_streak=0, cooldown_hours=24),
        dict(losing_streak=2, cooldown_hours=0),
    ],
)
def test_invalid_guard_rules_fail(args):
    with pytest.raises(ValueError):
        GuardRule(**args)
