from threading import Thread

import pytest

pw = pytest.importorskip("playwright.sync_api")


def test_web_console_orders_logs_controls_and_mobile_without_real_mt5():
    from az03_mt5.web import make_server

    class Service:
        running = True
        calls = []
        result = dict(busy=False)

        def snapshot(self, days):
            return dict(
                at="2026-10-14T13:00:00+00:00",
                bot=dict(
                    running=self.running,
                    stale=False,
                    age_seconds=1,
                    halt=None,
                    status=dict(
                        mode="live",
                        action="waiting_for_close",
                        pid=99,
                        blockers=[],
                        m5_bars=4000,
                        h1_bars=300,
                    ),
                ),
                config=dict(
                    daily_baseline=100000,
                    daily_loss_limit=3000,
                    buffer_usd=200,
                    total_floor=90000,
                    reserve_per_lot=42,
                    clock_confirmed=True,
                    costs_confirmed=True,
                    rules_confirmed=True,
                    live_authorized=True,
                    readiness_expires="2026-10-14T21:00:00+00:00",
                    daily_start="2026-10-13T21:00:00+00:00",
                    daily_end="2026-10-14T21:00:00+00:00",
                ),
                state=dict(consumed_regions=1, last_close=None),
                limits=dict(risk_cap=100, target_r=2.25),
                terminal=dict(
                    available=True,
                    checked_utc="2026-10-14T13:00:00+00:00",
                    account=dict(equity=98000, balance=98000),
                    positions=[
                        dict(
                            ticket=42,
                            owner="bot",
                            symbol="NAS100",
                            type=0,
                            volume=1,
                            price_open=30000,
                            sl=29950,
                            tp=30112.5,
                            profit=50,
                        )
                    ],
                    orders=[
                        dict(
                            ticket=50,
                            owner="manual/other",
                            symbol="XAUUSD",
                            type=2,
                            volume_current=0.1,
                        )
                    ],
                    deals=[
                        dict(
                            ticket=60,
                            owner="bot",
                            symbol="NAS100",
                            type=1,
                            entry=1,
                            volume=1,
                            price=29950,
                            net=-93,
                            profit=-90,
                            swap=-3,
                            utc="2026-10-14T12:00:00+00:00",
                        )
                    ],
                    deal_count=1,
                ),
                events=dict(
                    rows=[
                        dict(
                            at="2026-10-14T13:00:00+00:00",
                            action="blocked",
                            reason="<img src=x onerror=alert(1)>",
                        )
                    ],
                    invalid_lines=0,
                    window="150events",
                ),
                errors="",
                command=self.result,
            )

        def command(self, action):
            self.calls.append(action)
            if action == "stop":
                self.running = False
            if action == "live":
                self.running = True
            if action == "preflight":
                self.result = dict(
                    busy=False,
                    action=action,
                    ok=False,
                    blockers=["fixture_gate"],
                    report=dict(blockers=["fixture_gate"]),
                )
            return dict(busy=False, ok=True)

    service = Service()
    server = make_server(service, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with pw.sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport=dict(width=1366, height=900))
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.wait_for_function("() => snapshot!==null")
            assert page.locator("#table-container").inner_text().find("NAS100") >= 0
            assert page.locator("#daily").inner_text() == "1.000,00"
            assert "97.000,00" in page.locator("#daily-floor").inner_text()
            assert "Đã gồm dự phòng" in page.locator("#reserve").inner_text()
            page.evaluate("() => {snapshot.config.risk_basis='price_to_stop';render();}")
            assert "100 USD tới SL; dự phòng tính thêm" in page.locator("#reserve").inner_text()
            for change in (
                "snapshot.config.readiness_expires='2026-10-13T21:00:00+00:00'",
                "snapshot.config.readiness_expires='invalid'",
                "delete snapshot.config.readiness_expires",
                "snapshot.config.daily_end='2026-10-14T12:00:00+00:00'",
                "delete snapshot.config.daily_start",
            ):
                page.evaluate(
                    "() => {window.savedConfig={...snapshot.config};" + change + ";render();}"
                )
                assert page.locator("#daily").inner_text() == "—"
                assert "Chưa xác minh" in page.locator("#daily-floor").inner_text()
                assert "97.000,00" not in page.locator("#daily-floor").inner_text()
                assert "Đã xác minh" not in page.locator("#gates").inner_text()
                page.evaluate("() => {snapshot.config=window.savedConfig;render();}")
            page.locator("[data-tab=deals]").click()
            assert "93,00" in page.locator("#table-container").inner_text()
            page.locator("[data-tab=orders]").click()
            assert "XAUUSD" in page.locator("#table-container").inner_text()
            page.locator("#owner").select_option("bot")
            assert "XAUUSD" not in page.locator("#table-container").inner_text()
            page.locator("[data-tab=signals]").click()
            assert "<img" in page.locator("#log-container").inner_text()
            assert page.locator("img").count() == 0
            page.locator("[data-action=stop]").click()
            page.locator("#confirm-button").click()
            page.wait_for_function("() => snapshot.bot.running===false")
            assert "PID lần chạy cuối" in page.locator("#operation").inner_text()
            page.evaluate("() => {snapshot.config.risk_basis='price_to_stop';render();}")
            page.locator("[data-action=live]").click()
            assert "tổng lỗ có thể vượt 100 USD" in page.locator("#confirm-text").inner_text()
            page.locator("#confirm-button").click()
            page.wait_for_function("() => snapshot.bot.running===true")
            assert service.calls == ["stop", "live"]
            page.locator("[data-action=preflight]").click()
            page.wait_for_function("() => snapshot.command.action==='preflight' && !commandLocal")
            assert "fixture_gate" in page.locator("#command-result").inner_text()
            page.locator("#command-detail summary").click()
            assert "fixture_gate" in page.locator("#command-output").inner_text()
            page.route(
                "**/api/snapshot?*",
                lambda route: route.fulfill(
                    status=503, content_type="application/json", body='{"error":"fixture outage"}'
                ),
            )
            page.evaluate("() => load()")
            page.wait_for_function("() => !connected")
            page.evaluate("() => render()")
            assert page.locator("[data-action=stop]").is_disabled()
            page.set_viewport_size(dict(width=390, height=844))
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            assert not errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
