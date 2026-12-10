"""Read-only browser verification of transferred strategy comparison."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    report = Path("reports/cross-asset/all-strategies-20261013/report.html").resolve()
    errors, checks = [], 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(report.as_uri())
        page.wait_for_selector("#body tr")
        # Avoid transferring the entire embedded monthly/provenance payload over CDP.
        payload = page.evaluate("""() => {
            const compact = r => ({asset:r.asset, books:r.books,
                lower_mean_monthly_r:r.lower_mean_monthly_r,
                lower_positive_months:r.lower_positive_months,
                no_observed_breaches:r.no_observed_breaches, origins:[r.origins[0]]});
            return {paired_clocks:D.paired_clocks.map(compact),
                    paired_shortlist:D.paired_shortlist.map(compact)};
        }""")
        from render_cross_asset_all_strategies import paired_shortlist

        shortlist = paired_shortlist(payload["paired_clocks"])
        assert payload["paired_shortlist"] == shortlist
        assert page.locator("#paired tr").count() == len(shortlist)
        paired_text = page.locator("#paired").inner_text()
        assert all(r["origins"][0] in paired_text for r in shortlist)
        for asset in ("xauusd", "btcusd"):
            page.select_option("#asset", asset)
            modes = page.locator("#mode option").evaluate_all("xs => xs.map(x => x.value)")
            for mode in modes:
                page.select_option("#mode", mode)
                fields = page.locator("#sort option").evaluate_all("xs => xs.map(x => x.value)")
                for field in fields:
                    page.select_option("#sort", field)
                    assert page.locator("#body tr").count() > 0
                    checks += 1
                for field in ("pareto", "risk"):
                    page.check("#" + field)
                    assert page.locator("#body tr").count() > 0
                    page.uncheck("#" + field)
                    checks += 1
                page.locator("#body tr").first.click()
                assert page.locator("#monthly tbody tr").count() == 22
                assert page.locator("#monthly tbody tr").first.locator("td").first.inner_text() == "2025-01"
                assert "undefined" not in page.locator("#monthly").inner_text()
                links = page.locator("#detail a").evaluate_all("xs => xs.map(x => x.href)")
                from urllib.parse import unquote, urlsplit

                assert all(
                    Path(unquote(urlsplit(link).path).lstrip("/")).is_file() for link in links
                )
                checks += 1
        page.fill("#search", "NO_SUCH_STRATEGY")
        assert page.locator("#body tr").count() == 0
        page.fill("#search", "")
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.locator("#body tr").count() > 0
        assert not errors, errors
        browser.close()
    result = dict(
        status="PASS",
        filter_and_detail_checks=checks,
        desktop_and_mobile=True,
        javascript_errors=errors,
    )
    destination = report.parent / "browser-check.json"
    destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
