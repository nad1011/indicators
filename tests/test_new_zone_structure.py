from dataclasses import replace
from datetime import timedelta

import pytest
from test_h1_m5_account import SPEC, candles
from test_protected_additions_account import fixture
from test_structure_campaign import tagged


def ifvg_sample(short=False):
    rows = [(103, 104, 102, 103), (103, 103.5, 99, 99.5), (99, 100, 98, 99), (99, 104, 98, 103)]
    bars = candles(rows, "M5")
    setup, _ = fixture()
    if short:
        bars = [
            replace(b, open=200 - b.open, high=200 - b.low, low=200 - b.high, close=200 - b.close)
            for b in bars
        ]
    low, high = (100, 102) if not short else (98, 100)
    setup = replace(
        setup,
        direction="short" if short else "long",
        inversion_time=bars[-1].close_time,
        fvg_time=bars[2].close_time,
        zone_low=low,
        zone_high=high,
        details=setup.details
        | dict(
            stop_regions=dict(
                regional=dict(low=98, high=104, known_at=bars[-1].close_time),
                ifvg=dict(id="gap", low=low, high=high, known_at=bars[2].close_time),
            )
        ),
    )
    return setup, bars


@pytest.mark.parametrize("short", [False, True])
def test_ifvg_annotation_uses_true_gap_bound_formation_clocks(short):
    from indicators.new_zone_structure import annotate

    setup, bars = ifvg_sample(short)
    result = annotate(setup, bars, SPEC)
    event = result.details["m5_structure"]
    clocks = {event["broken"]["formed_at"], event["protected"]["formed_at"]}
    assert clocks == {bars[0].close_time, bars[2].close_time}
    assert event["known_at"] == setup.inversion_time
    assert result.details["campaign_evidence"]["known_at"] == setup.fvg_time
    assert result.details["campaign_region"] == setup.details["stop_regions"]["regional"]
    assert result.details["stop_regions"] == setup.details["stop_regions"]


def test_geometry_future_formation_and_gap_cannot_supply_tokens():
    from indicators.new_zone_structure import annotate

    setup, bars = ifvg_sample()
    with pytest.raises(ValueError):
        annotate(replace(setup, zone_low=100.1), bars, SPEC)
    with pytest.raises(ValueError):
        annotate(replace(setup, inversion_time=bars[1].close_time), bars, SPEC)
    shifted = [
        replace(b, open_time=b.open_time + timedelta(minutes=5)) if i >= 1 else b
        for i, b in enumerate(bars)
    ]
    with pytest.raises(ValueError):
        annotate(
            replace(setup, fvg_time=shifted[2].close_time, inversion_time=shifted[-1].close_time),
            shifted,
            SPEC,
        )


def test_new_fvg_not_a_new_sweep_alone_resets_overlap_after_exit():
    from indicators.new_zone_structure import annotate
    from indicators.structure_campaign import StructureCampaignLedger

    setup, bars = ifvg_sample()
    first = tagged(setup, bars[0].open_time - timedelta(minutes=5))
    ledger = StructureCampaignLedger()
    ledger.consume(first)
    fresh = annotate(setup, bars, SPEC)
    assert ledger.check(fresh) is None
    assert ledger.check_live(fresh, [dict(setup=first)]) == "live_region_overlap"
    ledger.consume(fresh)
    assert ledger.check(fresh) == "consumed_evidence"
    stale_first = tagged(setup, bars[1].close_time)
    stale_ledger = StructureCampaignLedger()
    stale_ledger.consume(stale_first)
    assert stale_ledger.check(fresh) == "consumed_region"


def test_order_block_extrema_are_actual_source_candle_not_displacement_or_retest():
    from indicators.new_zone_structure import annotate

    setup, bars = ifvg_sample()
    block = dict(
        id="block",
        low=bars[0].low,
        high=bars[0].high,
        candle_time=bars[0].close_time,
        known_at=bars[1].close_time,
    )
    setup = replace(
        setup,
        fvg_time=None,
        zone_low=block["low"],
        zone_high=block["high"],
        details=setup.details
        | dict(
            source_kind="order_block",
            order_block=dict(id="ob", block=block, formation_known_at=bars[1].close_time),
        ),
    )
    result = annotate(setup, bars, SPEC)
    event = result.details["m5_structure"]
    assert event["known_at"] == bars[1].close_time
    assert event["broken"]["formed_at"] == event["protected"]["formed_at"] == bars[0].close_time
    assert result.details["campaign_evidence"]["id"] == "block"
    broken = setup.details["order_block"] | dict(block=block | dict(low=101))
    with pytest.raises(ValueError):
        annotate(replace(setup, details=setup.details | dict(order_block=broken)), bars, SPEC)
