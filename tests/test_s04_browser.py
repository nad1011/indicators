"""Browser regressions against the verified local S04 replay (optional on CI)."""

from pathlib import Path
from threading import Thread

import pytest

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def page():
    from indicators.s04_replay import ReplayStore
    from indicators.s04_server import make_server

    root = Path("reports/nas100/s04-offline-replay")
    if not (root / "manifest.json").exists():
        pytest.skip("verified local replay export required")
    server = make_server(root, port=0)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(channel="msedge", headless=True)
            except playwright.Error as exc:
                pytest.skip(f"local Edge unavailable: {exc}")
            view = browser.new_page()
            view.goto(f"http://127.0.0.1:{server.server_port}")
            view.wait_for_function("snapshot!==null")
            yield view, ReplayStore(root)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_month_responses_cannot_replace_newer_metadata(page):
    view, store = page
    result = view.evaluate(
        """async ({a,b}) => {
        const originalApi=api,pending={};
        api=(path,args)=>path==='month'?
            new Promise(resolve=>pending[args.month]=resolve):originalApi(path,args);
        $('month').value=a.window.month;const first=loadMonth();
        $('month').value=b.window.month;const second=loadMonth();
        pending[b.window.month](b);await second;
        pending[a.window.month](a);await first;
        return {selected:$('month').value,metadata:meta.window.month,
            found:meta.trades.some(t=>t.id===$('trade').options[1].value)};
        }""",
        dict(a=store.metadata("2025-02"), b=store.metadata("2025-03")),
    )
    assert result == dict(selected="2025-03", metadata="2025-03", found=True)


def test_old_trade_review_cannot_overwrite_new_selection(page):
    view, _ = page
    result = view.evaluate(
        """async () => {
        const oldApi=api,requests={};
        api=(path,args)=>path==='review'?
            new Promise(resolve=>requests[args.id]=resolve):oldApi(path,args);
        const a=meta.trades[0],b=meta.trades[1];
        $('trade').value=a.id;const first=$('trade').onchange();
        while(!requests[a.id])await new Promise(r=>setTimeout(r,0));
        $('trade').value=b.id;const second=$('trade').onchange();
        while(!requests[b.id])await new Promise(r=>setTimeout(r,0));
        requests[b.id]({outcome:'win',profit_money:222,outcome_reason:'TRADE_B'});
        await second;
        requests[a.id]({outcome:'loss',profit_money:-111,outcome_reason:'TRADE_A'});
        await first;
        return $('review').textContent;
        }"""
    )
    assert "TRADE_B" in result and "TRADE_A" not in result


def test_union_overlay_and_stop_reason_explain_first_trade(page):
    view, _ = page
    view.select_option("#trade", index=1)
    view.wait_for_function("snapshot.positions.some(p=>p.id===$('trade').value)")
    view.get_by_text("Vì sao đặt SL ở đây?").click()
    assert view.locator("#sl-reason").inner_text() == view.evaluate(
        "snapshot.positions[0].sl_reason"
    )
    bands = view.evaluate("chartBands('M5',focus())")
    assert any(band["label"] == "Union SL" and band["low"] == 21512.84 for band in bands)
