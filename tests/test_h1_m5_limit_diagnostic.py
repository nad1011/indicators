from datetime import timedelta

from test_h1_m5_account import START

from indicators.h1_m5_limit_diagnostic import select, summarize


def filled(ident, placed, *, at_open=False, pnl=2.25):
    return dict(
        setup_id=ident,
        placed_at=placed,
        status="filled",
        entry_time=START,
        entry_at_open=at_open,
        entry_interval_end=START + timedelta(minutes=5),
        exit_time=START + timedelta(minutes=10),
        pnl_points=pnl,
        budget_points=1,
        uncertain=False,
        entry_target_order_ambiguous=False,
        financing_points=0,
        financing_reserve_points=0,
    )


def test_clock_priority_never_uses_future_profit_and_open_fill_precedes_intrabar():
    early = filled("z", START - timedelta(minutes=10))
    late = filled("a", START - timedelta(minutes=5), pnl=200)
    chosen, suppressed = select([late, early])
    assert [e["setup_id"] for e in chosen] == ["z"]
    assert suppressed == {"a"}
    changed, _ = select([late | dict(pnl_points=-1000), early])
    assert chosen == changed
    opened, _ = select([early, late | dict(entry_at_open=True)])
    assert opened[0]["setup_id"] == "a"


def test_zero_days_unresolved_and_uncertainty_remain_in_diagnostic():
    dates = [START.date().isoformat(), (START + timedelta(days=1)).date().isoformat()]
    closed = filled("c", START - timedelta(minutes=10))
    unresolved = filled("u", START) | dict(
        entry_time=START + timedelta(minutes=5),
        exit_time=None,
        uncertain=True,
        entry_target_order_ambiguous=True,
    )
    row = summarize([closed, unresolved], dates)
    assert row["closed_episodes"] == 1
    assert row["unresolved_open_episodes"] == 1
    assert row["uncertain_episodes"] == row["entry_target_ambiguous_episodes"] == 1
    assert row["mean_net_r"] == 2.25
    assert list(row["daily_opportunity_counts"].values()) == [2, 0]
    assert row["fraction_days_at_least_three"] == 0
    assert row["funded_result_claim"] is False
