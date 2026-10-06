import json
from dataclasses import replace

import pytest
from test_strategy_core import sequence

from indicators import research_reporting as reports
from indicators.domain import SymbolSpec
from indicators.research import Costs, run_research


def result():
    data = sequence()
    data.append(
        replace(data[-1], open_time=data[-1].close_time, open=107, high=140, low=106, close=130)
    )
    return data, run_research(
        data,
        [],
        [],
        [],
        spec=SymbolSpec(),
        costs=[Costs(), Costs("stress", 0.1, 0.1)],
        start=data[0].open_time,
        end=data[-1].close_time,
    )


def test_report_analyzes_exact_trade_id_set_in_all_scenarios(tmp_path):
    data, run = result()
    manifest = reports.write_report(run, tmp_path, {"NAS100_M5": data}, source="fixture")
    analyses = json.loads((tmp_path / "trade_analysis.json").read_text(encoding="utf-8"))
    assert {a["trade_id"] for a in analyses} == {t["trade_id"] for t in run.trades}
    assert len(analyses) == len(run.trades)
    assert manifest["analysis_coverage"]["exact_id_set"] is True
    assert manifest["source"] == "fixture"
    assert manifest["performance_status"] == "fixture_only"
    assert manifest["data_hashes"]["NAS100_M5"]
    assert "stress" in {a["cost_scenario"] for a in analyses}
    for name in (
        "manifest.json",
        "data_quality.json",
        "setups.csv",
        "trades.csv",
        "trades.json",
        "stats.csv",
        "stats.json",
        "skipped.csv",
        "skipped.json",
        "trade_analysis.csv",
        "trade_journal.md",
        "summary.md",
        "report.html",
    ):
        assert (tmp_path / name).exists()
    text = (tmp_path / "trade_journal.md").read_text(encoding="utf-8")
    assert all(t["trade_id"] in text for t in run.trades)


def test_analysis_refuses_wrong_or_missing_setup_identity():
    data, run = result()
    lookup = {s.setup_id: s for values in run.setups.values() for s in values}
    trade = dict(run.trades[0], setup_id="missing")
    with pytest.raises(ValueError, match="setup"):
        reports.analyze_trade(trade, lookup)


def test_report_html_escapes_untrusted_metadata_and_has_filters(tmp_path):
    data, run = result()
    run.warnings.append("</script><script>alert(1)</script>")
    reports.write_report(run, tmp_path, {"NAS100_M5": data}, source="fixture")
    html = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "</script><script>alert(1)</script>" not in html
    assert "trade-search" in html
    assert "variant-filter" in html
    assert "chart" in html
    assert "NaN" not in (tmp_path / "stats.json").read_text(encoding="utf-8")


def test_legacy_analysis_has_no_invented_sweep_or_tier():
    data, run = result()
    trade = next(t for t in run.trades if t["variant"] == "ifvg_control_all_session")
    lookup = {s.setup_id: s for values in run.setups.values() for s in values}
    analysis = reports.analyze_trade(trade, lookup)
    assert analysis["sweep_time"] is None
    assert analysis["tier"] is None
    assert "không áp dụng" in analysis["commentary_vi"]


def test_run_identity_includes_range_and_contract_metadata(tmp_path):
    data, run = result()
    first = reports.write_report(run, tmp_path / "first", {"NAS100_M5": data}, source="fixture")
    run.start = run.start.replace(minute=1)
    second = reports.write_report(run, tmp_path / "second", {"NAS100_M5": data}, source="fixture")
    assert first["run_id"] != second["run_id"]
    run.spec = replace(run.spec, account_currency="EUR")
    third = reports.write_report(run, tmp_path / "third", {"NAS100_M5": data}, source="fixture")
    assert third["run_id"] != second["run_id"]


def test_lifecycle_rejection_ledger_is_exported(tmp_path):
    data, run = result()
    reports.write_report(run, tmp_path, {"NAS100_M5": data}, source="fixture")
    ledger = json.loads((tmp_path / "lifecycle_events.json").read_text(encoding="utf-8"))
    assert "new_ungated" in ledger
    assert all("reason" in item for rows in ledger.values() for item in rows)


def test_uncertain_outcome_and_financing_limitations_are_visible(tmp_path):
    data, run = result()
    lookup = {(v, s.setup_id): s for v, rows in run.setups.items() for s in rows}
    trade = dict(run.trades[0], outcome_uncertain=True)
    review = reports.analyze_trade(trade, lookup)
    assert "loại khỏi thống kê hiệu suất" in review["commentary_vi"]
    manifest = reports.write_report(run, tmp_path, {"NAS100_M5": data}, source="fixture")
    assert manifest["assumptions"]["financing"] == "swap/overnight financing not modeled"
    summary = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "chưa trừ swap" in summary
    assert "không bảo đảm H1" in summary
