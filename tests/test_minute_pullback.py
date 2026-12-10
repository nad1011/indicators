from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_protected_additions_account import fixture
from test_structure_campaign import tagged
from test_trend_structure import contexts


def gap_sample(short=False):
    rows = [(100, 101, 99, 100)] * 14
    rows += [(100, 101, 99, 100), (100, 105, 99.5, 104), (104, 106, 103, 105)]
    bars = candles(rows, "M5")
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    return bars


def test_region_consumption_uses_actual_delayed_fill_not_source_confirmation():
    from indicators.structure_campaign import StructureCampaignLedger

    setup, _ = fixture()
    first = tagged(setup, setup.inversion_time)
    filled = first.inversion_time + timedelta(minutes=20)
    ledger = StructureCampaignLedger()
    ledger.consume(first, entered_at=filled)
    source_clock = filled + timedelta(minutes=10)
    event = dict(
        id="new",
        known_at=source_clock,
        protected=dict(formed_at=filled - timedelta(minutes=1)),
        broken=dict(formed_at=filled + timedelta(minutes=1)),
    )
    second = tagged(setup, source_clock, key="second", event=event)
    assert ledger.check(second) == "consumed_region"
    with pytest.raises(ValueError):
        StructureCampaignLedger().consume(
            first, entered_at=first.inversion_time - timedelta(minutes=1)
        )


@pytest.mark.parametrize("short", [False, True])
def test_ordinary_gap_has_frozen_prior_middle_atr_full_stop_and_real_bound_clocks(short):
    from indicators.minute_pullback import GapRule, gap_sources

    bars = gap_sample(short)
    result = gap_sources(bars, contexts(short), SPEC, GapRule())
    assert len(result["setups"]) == 1
    s = result["setups"][0]
    assert s.inversion_time == bars[-1].close_time
    assert s.details["atr_inversion"] == 2
    assert s.details["pullback_price"] == 98 if short else s.details["pullback_price"] == 102
    region = s.details["stop_regions"]["regional"]
    assert (region["low"], region["high"]) == ((94, 101) if short else (99, 106))
    event = s.details["m5_structure"]
    assert {event["protected"]["formed_at"], event["broken"]["formed_at"]} == {
        bars[-3].close_time,
        bars[-1].close_time,
    }
    future = candles([(100, 110, 90, 100)], "M5", start=bars[-1].close_time)
    full = gap_sources(bars + future, contexts(short), SPEC, GapRule())
    assert result["setups"] == full["setups"]


def test_gap_requires_prior_atr_known_middle_body_and_completed_aligned_context():
    from indicators.minute_pullback import GapRule, gap_sources

    bars = gap_sample()
    weak = bars[:-2] + [replace(bars[-2], open=103.9)] + bars[-1:]
    assert not gap_sources(weak, contexts(), SPEC, GapRule())["setups"]
    wrong = [c | dict(slope_direction="short") for c in contexts()]
    assert not gap_sources(bars, wrong, SPEC, GapRule())["setups"]
    assert gap_sources(bars, [], SPEC, GapRule("none"))["setups"]
    assert not gap_sources(gap_sample(True), contexts(True), SPEC, GapRule("slope", True))["setups"]


def test_minute_validation_is_strict_and_close_time_is_one_minute():
    from indicators.minute_pullback import Minute

    _, bars = fixture()
    clock = bars.bars[0].open_time
    minute = Minute("NAS100", clock, 100, 101, 99, 100, 10)
    assert minute.close_time == clock + timedelta(minutes=1)
    for args in ((100, 99, 98, 100), (100, 101, -1, 100)):
        with pytest.raises(ValueError):
            Minute("NAS100", clock, *args, 10)
