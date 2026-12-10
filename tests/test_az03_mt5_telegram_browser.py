"""Telegram onboarding in real Edge with a fake Telegram transport and no MT5."""

from threading import Thread

import pytest
from test_az03_mt5_telegram import TOKEN, service, terminal
from test_az03_mt5_web_service import prepare


def test_telegram_local_token_discovery_enable_test_and_disable(tmp_path, monkeypatch):
    from az03_mt5.web import make_server
    from az03_mt5.web_service import DashboardService

    pw = pytest.importorskip("playwright.sync_api")
    prepare(tmp_path)
    notifications, calls = service(tmp_path, monkeypatch)
    notifications.command(dict(action="disable"))
    svc = DashboardService(tmp_path, collector=lambda days: terminal())
    svc.telegram = notifications
    server = make_server(svc, 0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with pw.sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport=dict(width=1366, height=900))
            page.set_default_timeout(3000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.locator("#tg-token").fill(TOKEN)
            page.locator("#tg-save").click()
            page.wait_for_function("() => snapshot.telegram?.configured===true")
            assert page.locator("#tg-token").input_value() == ""
            page.locator("#tg-discover").click()
            page.wait_for_function("() => document.querySelector('#tg-chat option[value=\"123\"]')")
            page.reload()
            page.wait_for_function("() => document.querySelector('#tg-chat option[value=\"123\"]')")
            assert page.locator("#tg-chat").input_value() == "123"
            original = notifications.request
            notifications.request = lambda token, method, payload: (
                [] if method == "getUpdates" else original(token, method, payload)
            )
            page.locator("#tg-discover").click()
            page.locator("#tg-chat").select_option("123")
            page.locator("#tg-enable").click()
            page.wait_for_function("() => snapshot.telegram?.enabled===true")
            page.locator("#tg-test").click()
            page.wait_for_function(
                "() => document.getElementById('tg-result').textContent.includes('Test sent')"
            )
            assert len([p for method, p in calls if method == "sendMessage"]) == 1
            page.locator("#tg-disable").click()
            page.wait_for_function("() => snapshot.telegram?.enabled===false")
            assert TOKEN not in page.locator("body").inner_text()
            page.set_viewport_size(dict(width=390, height=844))
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            assert not errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
