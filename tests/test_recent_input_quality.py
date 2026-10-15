from datetime import UTC, datetime, timedelta

from test_protected_additions_account import fixture

from indicators.recent_input_quality import QualityIndex, physical_priority


def test_quality_holding_boundaries_and_open_end_are_visible():
    setup, series = fixture()
    clock = setup.inversion_time
    rows = [
        dict(timeframe="M5", time=int((clock + timedelta(minutes=i)).timestamp()))
        for i in (-5, 0, 5, 10)
    ]
    q = QualityIndex(rows, series.bars[0].open_time)
    closed = q.exposure(setup, clock, clock + timedelta(minutes=5))
    assert closed["holding_m5_flags"] == 1
    assert closed["holding_flag_ids"] == [f"M5:{int(clock.timestamp())}"]
    opened = q.exposure(setup, clock, clock + timedelta(minutes=10))
    assert opened["holding_m5_flags"] == 2
    assert closed["setup_m5_flags"] == 1


def test_recursive_h1_context_uncertainty_is_conservative_and_separate():
    setup, _ = fixture()
    clock = setup.inversion_time
    old = datetime(2025, 12, 1, tzinfo=UTC)
    q = QualityIndex(
        [
            dict(timeframe="H1", time=int(old.timestamp())),
            dict(timeframe="H1", time=int(clock.timestamp())),
        ],
        old,
    )
    result = q.exposure(setup, clock, clock + timedelta(minutes=5))
    assert result["h1_lineage_flags"] == 1
    assert result["holding_m5_flags"] == 0


def test_physical_priority_does_not_depend_on_rule_or_parent_ids():
    from dataclasses import replace

    setup, _ = fixture()
    changed = replace(
        setup, setup_id="different", details=setup.details | dict(parent_setup_id="other")
    )
    assert physical_priority(setup, "ifvg") == physical_priority(changed, "ifvg")
    assert physical_priority(setup, "ifvg") != physical_priority(setup, "continuation")
