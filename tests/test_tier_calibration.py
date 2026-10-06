from dataclasses import replace

from test_research import bars, setup
from test_research_search import SPEC

from indicators import tier_calibration
from indicators.research import Costs
from indicators.research_search import ExitRule, build_episode


def test_lower_tier_open_position_cannot_hide_overlapping_high_tier_opportunity():
    data = bars([(100, 101, 99, 100), (100, 101, 99, 100), (100, 107, 99, 106)])
    first = setup(data, take_profit=106, tier="C")
    second = replace(first, setup_id="second", tier="S", inversion_time=data[1].close_time)
    episodes = [build_episode(s, data, SPEC, Costs(), ExitRule(hours=1)) for s in [first, second]]
    rows = tier_calibration.opportunity_rows(
        episodes, SPEC, data[0].open_time, data[-1].close_time.replace(hour=3)
    )
    assert len(rows) == 2
    assert {r["setup_id"] for r in rows} == {first.setup_id, second.setup_id}
    assert {r["tier"] for r in rows} == {"C", "S"}
    assert all(r["net_r"] == 3 for r in rows)
