from indicators import account


def deal(
    ticket,
    entry,
    type_,
    volume,
    price,
    profit=0,
    commission=0,
    swap=0,
    magic=0,
    position=10,
    time=1,
):
    return dict(
        ticket=ticket,
        entry=entry,
        type=type_,
        volume=volume,
        price=price,
        profit=profit,
        commission=commission,
        swap=swap,
        fee=0,
        magic=magic,
        position_id=position,
        symbol="NAS100",
        time=time,
        time_msc=time * 1000,
    )


def test_manual_partial_close_fees_swap_and_multiple_magics_are_preserved():
    deals = [
        deal(1, 0, 0, 2, 100, commission=-2),
        deal(2, 1, 1, 1, 105, profit=5, commission=-1, swap=-0.5, time=2),
        deal(3, 1, 1, 1, 110, profit=10, commission=-1, magic=77, time=3),
    ]
    result = account.reconcile_deals(list(reversed(deals)), "EUR")
    trade = result["trades"][0]
    assert trade["status"] == "closed"
    assert trade["entry_price"] == 100
    assert trade["exit_price"] == 107.5
    assert trade["net_pnl"] == 10.5
    assert trade["commission"] == -4
    assert trade["swap"] == -0.5
    assert trade["magics"] == [0, 77]
    assert trade["setup_id"] is None
    assert trade["currency"] == "EUR"
    assert set(trade["deal_ids"]) == {1, 2, 3}


def test_partial_close_retains_open_volume_and_incomplete_history_label():
    result = account.reconcile_deals(
        [deal(1, 0, 0, 2, 100), deal(2, 1, 1, 1, 105, profit=5, time=2)], "USD"
    )
    assert result["trades"][0]["remaining_volume"] == 1
    assert result["trades"][0]["status"] == "partially_closed"
    incomplete = account.reconcile_deals([deal(2, 1, 1, 1, 105, profit=5, time=2)], "USD")
    assert incomplete["trades"][0]["status"] == "incomplete_history"
    assert incomplete["trades"][0]["entry_price"] is None


def test_reversal_splits_episodes_without_double_counting_profit_or_costs():
    result = account.reconcile_deals(
        [
            deal(1, 0, 0, 1, 100, commission=-1),
            deal(2, 2, 1, 2, 105, profit=5, commission=-2, time=2),
            deal(3, 1, 0, 1, 102, profit=3, commission=-1, time=3),
        ],
        "USD",
    )
    assert len(result["trades"]) == 2
    assert [t["direction"] for t in result["trades"]] == ["long", "short"]
    assert sum(t["net_pnl"] for t in result["trades"]) == 4
    assert all(t["status"] == "closed" for t in result["trades"])


def test_cash_operations_and_duplicate_deals_do_not_become_trades():
    cash = dict(deal(4, 0, 2, 0, 0), profit=10000, position_id=0)
    opening = deal(1, 0, 0, 1, 100)
    result = account.reconcile_deals([cash, opening, opening], "USD")
    assert len(result["trades"]) == 1
    assert len(result["cash_operations"]) == 1
    assert result["duplicate_deals"] == 1


def test_out_volume_exceeding_known_position_is_incomplete():
    result = account.reconcile_deals(
        [deal(1, 0, 0, 1, 100), deal(2, 1, 1, 2, 110, profit=20, time=2)], "USD"
    )
    trade = result["trades"][0]
    assert trade["status"] == "incomplete_history"
    assert trade["closed_volume"] == 2
    assert trade["profit"] == 20
    assert result["statistics"]["incomplete_trades"] == 1


def test_exit_in_same_direction_is_incomplete_not_a_valid_closed_trade():
    result = account.reconcile_deals(
        [deal(1, 0, 0, 1, 100), deal(2, 1, 0, 1, 110, profit=10, time=2)], "USD"
    )
    assert result["trades"][0]["status"] == "incomplete_history"
    assert "exit_direction_matches_entry" in result["trades"][0]["warnings"]
    assert result["statistics"]["closed_trades"] == 0
