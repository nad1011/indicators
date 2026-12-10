"""Archived S04 source-contract checks; AZ03 runtime fixtures live in az03_pine_runtime.cjs.

These legacy checks cannot compile or execute Pine.
"""

from pathlib import Path


def test_short_h1_gap_and_daily_level_publication_are_causal():
    text = Path("tradingview/archive/s04_entry_planner_v1.pine").read_text(encoding="utf-8")
    assert "low[2]-high >= tick" in text
    assert text.index("Sweep hitLong = na") < text.index("if time_close >= dailyEnd")


def test_candidates_are_merged_before_alerts_and_share_display_and_entry_identity():
    text = Path("tradingview/archive/s04_entry_planner_v1.pine").read_text(encoding="utf-8")
    assert "candidates := f_merge_candidates(candidates)" in text
    assert text.index("candidates := f_merge_candidates(candidates)") < text.index(
        "array.push(waiting, c)"
    )
    assert "latest := array.first(candidates)" in text
    assert 'f_candidate_id(c, "setup")' in text
    assert 'f_candidate_id(c, "entry")' in text
    assert "str.tostring(c.formed)" in text and "str.tostring(c.sweepKnown)" in text


def test_pine_has_fixed_profile_causal_htf_and_batched_realtime_alerts():
    text = Path("tradingview/archive/s04_entry_planner_v1.pine").read_text(encoding="utf-8")
    assert "//@version=6" in text
    assert "barstate.isnew" in text and "barstate.isrealtime" in text
    assert "barmerge.lookahead_on" in text and "direction[1]" in text
    assert "alert.freq_all" in text
    assert "2.25" in text and "0.25" in text and "0.01" in text
    assert "EMA" not in text and "strategy.entry" not in text
    assert "source_utc" in text and "generated_utc" in text
    assert "showLiquidity" in text and "showH1" in text
    assert "varip array<Position>" in text


def test_mirrored_be_fixture_needs_earlier_closed_one_r_and_liquidity_only():
    from indicators.s04 import be_proposal

    bars = [dict(open=100, high=102, low=99, close=101)] * 6
    reject = dict(open=103, high=103, low=100, close=101)
    assert be_proposal(bars + [reject], 1, 100, 98, 2, False, 0.01, 0) is None
    assert be_proposal(bars + [reject], 1, 100, 98, 2, True, 0.01, 0) == 100
    strong = dict(open=100, high=104, low=99, close=103)
    assert be_proposal(bars + [strong], 1, 100, 98, 2, True, 0.01, 0) is None


def test_setup_inspection_has_bounded_history_table_and_timestamp_selection():
    text = Path("tradingview/archive/s04_entry_planner_v1.pine").read_text(encoding="utf-8")
    assert "type SetupView" in text
    assert "varip array<SetupView> setupHistory" in text
    assert "selectedSetupTime = input.time" in text
    assert "f_trim_records(setupHistory, historyLimit)" in text
    assert "array.shift(history)" in text and "array.remove(history, removable)" in text
    assert "label.style_circle" not in text
    assert "tooltip=f_details(record)" not in text
    assert "label.style_triangleup" in text and "label.style_triangledown" in text
    assert "f_selected_setup(setupHistory, selectedSetupTime)" in text
    assert '"Không có entry tại nến đã chọn"' in text
    assert "record.entry := entry" in text and "record.denied := denied" in text
    assert 'record.state := "Kết thúc chu kỳ tháng"' in text


def test_last_setup_levels_survive_closed_positions_and_explain_sl_and_outcome():
    text = Path("tradingview/archive/s04_entry_planner_v1.pine").read_text(encoding="utf-8")
    assert "f_record_exit(setupHistory, p" in text
    assert "record.pnl := pnl" in text
    assert "record.pendingStop := proposed" in text
    assert "record.activeStop := p.activeStop" in text
    assert "f_draw_price" in text
    assert '"Entry"' in text and '"SL"' in text and '"TP"' in text
    assert "inspect.initialStop" in text and "inspect.tp" in text
    assert "Không có vị thế mở" in text
    for phrase in ("H1 đã respect", "Sweep", "Union SL", "0,25 ATR", "2,25R", "Lãi/lỗ mô phỏng"):
        assert phrase in text
