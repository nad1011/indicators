from dataclasses import replace
from datetime import timedelta

from test_protected_additions_account import ARGS, SPEC, fixture

from indicators.recent_ict_capacity import simulate as unchanged
from indicators.research import Costs
from indicators.session_liquidity_account import simulate


def test_room_unchecked_preserves_all_account_fields():
    setup, series = fixture()
    assert simulate([setup], series, SPEC, Costs(), None, **ARGS) == unchanged(
        [setup], series, SPEC, Costs(), None, **ARGS
    )


def test_room_at_executable_quote_accepts_boundary_and_costs_can_reject():
    setup, series = fixture()
    base = unchanged([setup], series, SPEC, Costs(), None, **ARGS)
    target = base["trades"][0]["initial_target"]
    limited = replace(
        setup,
        details=setup.details
        | dict(
            session_target_boundary=target, session_target_boundary_known_at=setup.inversion_time
        ),
    )
    accepted = simulate([limited], series, SPEC, Costs(), None, **ARGS)
    assert accepted["trade_count"] == 1
    assert accepted["entry_decisions"][0]["allowed"]
    rejected = simulate([limited], series, SPEC, Costs(slippage_points=1), None, **ARGS)
    assert rejected["trade_count"] == 0
    assert (
        rejected["entry_decisions"][0]["reason"]
        == "insufficient_room_to_opposing_session_liquidity"
    )


def test_room_cannot_use_future_level_or_future_intrabar_extremes():
    setup, series = fixture()
    limited = replace(
        setup,
        details=setup.details
        | dict(session_target_boundary=103, session_target_boundary_known_at=setup.inversion_time),
    )
    first = simulate([limited], series, SPEC, Costs(), None, **ARGS)
    series.bars[1] = replace(series.bars[1], high=900, low=1)
    second = simulate([limited], series, SPEC, Costs(), None, **ARGS)
    assert first["entry_decisions"] == second["entry_decisions"]
    future = replace(
        limited,
        details=limited.details
        | dict(session_target_boundary_known_at=limited.inversion_time + timedelta(minutes=5)),
    )
    rejected = simulate([future], series, SPEC, Costs(), None, **ARGS)
    assert rejected["entry_decisions"][0]["reason"] == "future_session_target_boundary"


def test_short_room_uses_executable_ask_at_opposite_bid_boundary():
    setup, series = fixture()
    short = replace(
        setup,
        direction="short",
        details=setup.details
        | dict(
            session_target_boundary=95.5,
            session_target_boundary_known_at=setup.inversion_time,
            stop_regions=setup.details["stop_regions"]
            | dict(ifvg=dict(id="short-zone", low=101, high=101.9, known_at=setup.inversion_time)),
        ),
    )
    # With no spread, entry100/stop102/TP95.5 touches the lower boundary.
    assert simulate([short], series, SPEC, Costs(), None, **ARGS)["trade_count"] == 1
    # Ask at the same bid boundary is96.5 with spread1; TP95.5 needs a lower bid.
    rejected = simulate([short], series, SPEC, Costs(spread_points=1), None, **ARGS)
    assert rejected["trade_count"] == 0
    assert (
        rejected["entry_decisions"][0]["reason"]
        == "insufficient_room_to_opposing_session_liquidity"
    )
