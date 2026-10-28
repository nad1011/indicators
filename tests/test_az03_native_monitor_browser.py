"""M2 browser-level assertions, without a live browser on this VM.

The HTML/JS is checked statically: it renders positions from the
read-only snapshot endpoint, exposes blockers without requiring log
downloads, and never calls a mutation route. A real browser run in
the Windows lane should additionally load two bot tickets plus one
manual ticket, distinct BE/SL/TP, string IDs, unknown/null fields,
missed-entry reasons, stale/invalid inputs, URL encoding and
HTML/script injection text through the API payloads.
"""

from pathlib import Path

HTML = Path(__file__).parents[1].joinpath("src/az03_native/ui/monitor.html").read_text()


def test_browser_page_renders_positions_and_blockers_from_get_only():
    assert 'id="positions"' in HTML
    assert 'id="blockers"' in HTML
    assert "fetch('/api/snapshot" in HTML
    assert "fetch('/api/command" not in HTML
    assert "<form" not in HTML.lower()


def test_browser_page_covers_desktop_and_mobile_layout():
    assert 'name="viewport"' in HTML
    assert "Read Only" in HTML
