from datetime import UTC, datetime, timedelta

import pytest
from test_h1_m5_account import SPEC
from test_shared_source_m5_protection import fixture

from indicators.domain import canonical_json
from indicators.shared_source_m5_protection import timeline


@pytest.mark.parametrize("short", [False, True])
def test_exact_reviewed_az03_enhancement_parity(short):
    from run_av02_final_enhancements import EnhancementRule, apply_enhancement

    from az03_mt5.strategy import enhance

    bars, source = fixture(short)
    protection = timeline(bars, SPEC)["context_events"]
    contexts = []
    expected = apply_enhancement(
        [source], bars, protection, contexts, SPEC, EnhancementRule("opening_trend")
    )["setups"]
    assert canonical_json(enhance([source], bars, protection, contexts, SPEC)["setups"]) == (
        canonical_json(expected)
    )


def test_current_clock_rejects_stale_or_ambiguous_tick():
    from az03_mt5.feed import infer_offset

    now = datetime(2026, 10, 14, 8, 0, tzinfo=UTC)
    assert infer_offset(now.timestamp() + 10800 - 2, now) == 3
    for epoch in (now.timestamp() + 10800 - 60, now.timestamp() + 5400):
        with pytest.raises(ValueError):
            infer_offset(epoch, now)


def test_bootstrap_mapping_requires_agreement_and_current_offset():
    from az03_mt5.feed import normalize_epoch

    native = datetime(2026, 10, 14, 11, tzinfo=UTC)
    assert normalize_epoch(native.timestamp(), 3) == native - timedelta(hours=3)
    for date, offset in ((datetime(2026, 3, 15, 11, tzinfo=UTC), 3), (native, 2)):
        with pytest.raises(ValueError):
            normalize_epoch(date.timestamp(), offset)


def test_feed_archive_preserves_anchor_and_refuses_revised_completed_prices(tmp_path):
    from dataclasses import replace

    from az03_mt5.feed import Archive

    bars, _ = fixture()
    archive = Archive(tmp_path / "feed.sqlite")
    archive.append(bars)
    archive.append(bars)
    assert archive.bars("M5") == bars
    restarted = Archive(tmp_path / "feed.sqlite")
    assert restarted.bars("M5")[0].open_time == bars[0].open_time
    with pytest.raises(ValueError, match="revision"):
        restarted.append([replace(bars[0], high=106)])
