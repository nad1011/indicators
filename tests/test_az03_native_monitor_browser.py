"""Browser exercises the real served page, including its CSP."""

import threading

import pytest

from az03_native.monitor_web import make_server

playwright = pytest.importorskip("playwright.sync_api")


class BrowserService:
    def __init__(self):
        self.calls = []
        self.stale = False
        self.missing_stop = False

    def snapshot(self, days=7):
        self.calls.append(days)
        return {
            "valid": True, "stale": self.stale, "errors": ["<script>window.injected=1</script>"],
            "days": days, "events": [{"name": "entry_denied", "reason": "calendar_stale"}],
            "events_truncated": True,
            "deals": [{"ticket": "9007199254740999", "commission": -1.5, "profit": 225}],
            "data": {
                "effective_mode": "Observe", "requested_mode": "Live", "release_ready": False,
                "account": {"equity": 98000, "balance": 98100, "currency": "USD"},
                "account_risk": {"daily_headroom_usd": 2400},
                "components": [{"name": "calendar", "status": "blocked",
                                "reason": "calendar_stale"}],
                "positions": [{"ticket": "9007199254740993", "sl": 100, "tp": 225,
                               "original_sl": 100, "earned": True, "be_signal_close_server": 0},
                              {"ticket": "9007199254740994",
                               "sl": None if self.missing_stop else 110, "tp": 235,
                               "original_sl": 90, "earned": True,
                               "be_signal_close_server": 1793145600,
                               "managed_close_server": 1793145900, "be_policy_id": "be-policy-1"}],
                "account_positions": [{"ticket": "77", "symbol": "NAS100", "sl": None}],
                "manual": [{"ticket": "77", "status": "released"}],
                "orders": [{"ticket": "88"}],
            },
        }


@pytest.mark.parametrize("width", [1280, 390])
def test_real_browser_readonly_monitor_csp_positions_filters_and_blockers(width):
    service = BrowserService()
    server = make_server(service, port=0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with playwright.sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport={"width": width, "height": 900})
            errors, methods = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda request: methods.append(request.method))
            page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
            playwright.expect(page.locator("#positions")).to_contain_text("77", timeout=3000)
            assert service.calls
            assert page.locator("#mode").inner_text() == "Observe"
            assert page.locator("#positions [data-ticket]").evaluate_all(
                "rows => rows.map(row => row.dataset.ticket)"
            ) == ["9007199254740993", "9007199254740994", "77"]
            assert "100" in page.locator("#positions").inner_text()
            assert "225" in page.locator("#positions").inner_text()
            assert "released" in page.locator("#positions").inner_text()
            assert "chờ sweep/rejection" in page.locator("#positions").inner_text()
            assert "SL đã thay đổi sau tín hiệu BE" in page.locator("#positions").inner_text()
            assert "1793145600 · broker" in page.locator("#positions").inner_text()
            assert "150" in page.locator("#event-coverage").inner_text()
            assert "calendar_stale" in page.locator("#readiness").inner_text()
            assert "9007199254740999" in page.locator("#deals").inner_text()
            assert "88" in page.locator("#orders").inner_text()
            assert page.evaluate("window.injected") is None
            service.missing_stop = True
            page.locator("#refresh").click()
            playwright.expect(page.locator("#positions")).to_contain_text("SL hiện tại/gốc chưa rõ")
            page.locator("#days").select_option("30")
            playwright.expect(page.locator("#snapshot")).to_contain_text("30")
            assert 30 in service.calls
            service.stale = True
            page.locator("#refresh").click()
            playwright.expect(page.locator("#blockers")).to_contain_text("quá hạn")
            assert set(methods) == {"GET"}
            assert errors == []
            assert page.locator("form").count() == 0
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)
