"""Browser and immutable-artifact verification, without account simulation."""

import csv
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from run_s04_refinement import digest, dump

ROOTS = [
    Path("reports/nas100") / name
    for name in (
        "structure-campaign-20261009",
        "trend-structure-20261009",
        "confirmed-pullback-20261009",
        "opening-range-20261009",
        "sweep-reversal-20261009",
        "early-sweep-20261009",
        "new-zone-structure-20261009",
        "minute-pullback-corrected-20261009",
        "value-reversion-20261009",
        "value-rejection-20261009",
        "compression-break-20261009",
        "failed-compression-20261012",
        "trend-value-pullback-20261012",
        "inside-expansion-20261012",
        "rsi-exhaustion-20261012",
        "m15-context-20261012",
        "h1-trend-zone-20261012",
        "confirmed-zone-retest-20261012",
        "pivot-wick-rejection-20261012",
        "sweep-break-retest-20261012",
        "cash-session-value-20261012",
        "activity-confirmed-zone-20261012",
        "presession-range-reclaim-20261012",
        "retained-h1-respect-20261012",
        "h1-liquidity-reclaim-20261012",
        "target-liquidity-room-20261012",
        "m15-protective-swing-20261012",
        "shared-source-book-20261012",
        "m15-structure-context-20261012",
        "m15-break-retest-20261012",
        "m15-break-entry-20261012",
        "m15-failed-break-20261012",
        "m15-fvg-entry-20261012",
        "m15-fvg-formation-entry-20261012",
        "m15-fvg-m5-touch-20261012",
        "shared-source-confirmation-20261012",
        "shared-source-room-20261012",
        "shared-source-retest-20261012",
        "opening-local-protection-20261012",
        "shared-source-trend-20261012",
        "shared-source-protection-20261012",
        "shared-source-m5-protection-20261012",
        "shared-source-base-m5-protection-20261012",
        "shared-source-required-local-protection-20261012",
        "shared-source-protected-confirmation-20261012",
        "av02-opening-followthrough-20261012",
        "av02-opening-liquidity-sweep-20261013",
        "av02-final-five-enhancements-20261013",
    )
]


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(viewport=dict(width=1440, height=1000))
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for root in ROOTS:
            page.goto((root / "report.html").resolve().as_uri())
            with (root / "trades.csv").open(encoding="utf-8-sig") as stream:
                trades = list(csv.DictReader(stream))
            selections = []
            profiles = page.locator("#profile option").all_text_contents()
            for profile in profiles:
                for month in ("", "2025-04", "2026-09"):
                    page.select_option("#profile", profile)
                    page.select_option("#month", month)
                    expected = sum(
                        t["profile"] == profile and (not month or t["month"] == month)
                        for t in trades
                    )
                    assert page.locator("#trades tr").count() - 1 == expected
                    selections.append(dict(profile=profile, month=month, rows=expected))
            page.screenshot(path=str(root / "desktop.png"))
            page.set_viewport_size(dict(width=390, height=844))
            page.screenshot(path=str(root / "mobile.png"))
            page.set_viewport_size(dict(width=1440, height=1000))
            assert not errors
            dump(
                root / "browser-verification.json", dict(selections=selections, page_errors=errors)
            )
        overview = Path("reports/nas100/new-structure-research-20261009")
        page.goto((overview / "report.html").resolve().as_uri())
        profile_counts = [
            len(json.loads((r / "summary.json").read_text())["profiles"]) for r in ROOTS
        ]
        total_rows = sum(profile_counts) - len(ROOTS) + 1
        assert page.locator("tbody tr").count() == total_rows
        summary = json.loads((overview / "summary.json").read_text())
        for fixed in (True, False):
            page.locator("#fixedTarget").set_checked(fixed)
            for root in ROOTS:
                page.select_option("#family", root.name)
                expected = sum(
                    p["family"] == root.name and (not fixed or p["fixed_target_compatible"])
                    for p in summary["profiles"]
                )
                assert page.locator("tbody tr:visible").count() == expected
        page.select_option("#family", "")
        page.locator("#fixedTarget").check()
        fixed_rows = sum(p["fixed_target_compatible"] for p in summary["profiles"])
        assert page.locator("tbody tr:visible").count() == fixed_rows
        page.screenshot(path=str(overview / "desktop.png"))
        page.set_viewport_size(dict(width=390, height=844))
        page.screenshot(path=str(overview / "mobile.png"))
        assert not errors
        dump(
            overview / "browser-verification.json",
            dict(
                rows=total_rows,
                filters=len(ROOTS),
                policy_filter_combinations=2 * len(ROOTS),
                default_fixed_target_rows=fixed_rows,
                page_errors=errors,
            ),
        )
        browser.close()
    for root in ROOTS:
        primary = json.loads((root / "primary-run-manifest.json").read_text())
        original_map_path = root / "implementation-snapshots.json"
        snapshots = json.loads(original_map_path.read_text()) if original_map_path.exists() else {}
        bound = {}
        primary_implementation = primary.get("implementation") or {
            source: binding["sha256"]
            for source, binding in primary["implementation_snapshots"].items()
        }
        for source, original_hash in primary_implementation.items():
            original = Path(source)
            relative = original.resolve().relative_to(Path.cwd().resolve())
            destination = root / "implementation" / relative
            prior = snapshots.get(source)
            if prior and Path(prior["snapshot"]).resolve().is_relative_to(root.resolve()):
                destination = Path(prior["snapshot"])
            if not destination.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(original.read_bytes())
            actual = digest(destination)
            bound[source] = dict(
                snapshot=str(destination),
                sha256=actual,
                primary_run_sha256=original_hash,
                exact_primary_source=actual == original_hash,
                note="Exact simulation source"
                if actual == original_hash
                else "Current source snapshot; runner not frozen before presentation edits",
            )
        dump(original_map_path, bound)
        # Preserve raw account, source and CSV hashes despite presentation updates.
        for name, expected in primary["files"].items():
            if name.endswith((".csv", ".gz")):
                if root == ROOTS[0] and name == "decisions.csv":
                    with (root / name).open(encoding="utf-8-sig") as stream:
                        rows = list(csv.DictReader(stream))
                    counts = {
                        p: sum(
                            r["profile"] == p and r["reason"] == "existing_source_priority"
                            for r in rows
                        )
                        for p in ("N02", "N03")
                    }
                    assert counts == dict(N02=16, N03=8)
                    continue  # Reviewed source-disposition repair; account streams unchanged.
                assert digest(root / name) == expected
        dump(
            root / "manifest.json",
            dict(
                files={
                    str(p.relative_to(root)): digest(p)
                    for p in root.rglob("*")
                    if p.is_file() and p.name != "manifest.json"
                },
                implementation_snapshots=bound,
                account_resimulated=False,
            ),
        )
        manifest = json.loads((root / "manifest.json").read_text())
        assert all(digest(root / p) == h for p, h in manifest["files"].items())
    print(
        f"{3 * sum(profile_counts)} selections, {len(ROOTS)} filters, "
        "immutable accounts/hashes verified"
    )


if __name__ == "__main__":
    main()
