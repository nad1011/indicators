"""Real browser flow against fake broker snapshot; no native MT5 or trading."""

from threading import Thread

import pytest


def test_manual_be_optin_original_stop_release_and_status():
    pw = pytest.importorskip("playwright.sync_api")
    from az03_mt5.web import make_server

    class Service:
        calls = []
        records = {}

        def snapshot(self, days):
            return dict(
                at="2026-10-16T10:00:00+00:00",
                bot=dict(
                    running=True,
                    stale=False,
                    status=dict(mode="live", action="waiting_for_close"),
                    halt=None,
                ),
                config=dict(live_authorized=True),
                state={},
                events=dict(rows=[], invalid_lines=0),
                command=dict(busy=False),
                terminal=dict(
                    available=True,
                    positions=[
                        dict(
                            ticket=50,
                            identifier=500,
                            symbol="NAS100",
                            magic=0,
                            type=0,
                            volume=0.44,
                            price_open=100.0,
                            price_current=110.0,
                            sl=90.0,
                            tp=140.0,
                            owner="manual/other",
                        )
                    ],
                    orders=[],
                    deals=[],
                ),
                manual_be=dict(records=self.records, commands=[], events=[]),
            )

        def manual_be(self, payload):
            self.calls.append(payload)
            if payload["action"] == "adopt":
                self.records = {
                    "50:500": dict(
                        status="watching", reason="Chờ sweep", initial_sl=payload["initial_sl"]
                    )
                }
            else:
                self.records["50:500"]["status"] = "released"
            return dict(queued=True)

    service = Service()
    server = make_server(service, 0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with pw.sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport=dict(width=1366, height=900))
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.get_by_role("button", name="Nhận quản lý BE", exact=True).click()
            page.locator("#be-initial-sl").fill("89")
            page.locator("#be-ack").check()
            page.locator("#be-submit").click()
            page.wait_for_function(
                "() => snapshot.manual_be.records['50:500']?.status==='watching'"
            )
            assert (
                service.calls[0]["initial_sl"] == 89 and service.calls[0]["expected"]["tp"] == 140
            )
            assert service.calls[0]["confirmed"] is True
            page.get_by_role("button", name="Ngừng BE", exact=True).click()
            page.locator("#be-submit").click()
            page.wait_for_function(
                "() => snapshot.manual_be.records['50:500']?.status==='released'"
            )
            assert service.calls[-1] == dict(action="release", key="50:500")
            page.set_viewport_size(dict(width=390, height=844))
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
            assert not errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
