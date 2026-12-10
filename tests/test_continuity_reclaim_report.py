import json
import threading
from pathlib import Path

import pytest

from indicators.dashboard import make_server

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright


def test_distribution_cards_work_through_dashboard_without_external_script_route(
    tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from run_continuity_reclaim_monthly import report_html

    run = tmp_path / "sample"
    run.mkdir()
    summary = dict(
        financing_reserve_days=0,
        full_months=59,
        entered_trades=0,
        average_monthly_trades=0,
        average_monthly_profit=25,
        average_monthly_r=0.25,
        average_monthly_realized_profit=25,
        average_ending_equity=10025,
        floor_breach_months=0,
        losses_exceeding_budget=0,
        median_monthly_r=-4,
        positive_full_months=20,
        full_months_above_six_r=10,
    )
    account = dict(
        file="account.json", monthly_csv="months.csv", trade_csv="trades.csv", summary=summary
    )
    index = dict(
        account_mode="monthly_reset",
        strategies=[
            dict(
                id="sample",
                code="C01",
                name="Fixture",
                rules="Fixture",
                accounts={
                    "the5ers_historical_spread": account,
                    "the5ers_stress": account,
                },
            )
        ],
    )
    (run / "index.json").write_text(json.dumps(index), encoding="utf-8")
    data = dict(summary=summary, account_mode="monthly_reset", months=[], trades=[])
    (run / "account.json").write_text(json.dumps(data), encoding="utf-8")
    (run / "report.html").write_text(report_html(), encoding="utf-8")
    server = make_server(tmp_path, port=0, account_provider=lambda: {"status": "unavailable"})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/runs/sample/report.html")
            page.wait_for_function("document.querySelectorAll('#cards .distribution').length===3")
            assert page.locator("#cards .distribution b").all_text_contents() == [
                "-4.00",
                "20/59",
                "10/59",
            ]
            page.select_option("#cost", "the5ers_stress")
            page.wait_for_function("document.querySelectorAll('#cards .distribution').length===3")
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
