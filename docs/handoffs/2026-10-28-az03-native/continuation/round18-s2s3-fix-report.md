# ROUND18 S2/S3 fix note — stale Python service-suite expectations (fix-only, before push)

## Problem (ROUND18 Task D review, §2.3)

Three Python tests failed on the ROUND18 closure itself (not environmental):
`test_az03_native_service_s3.py` asserted `160 == 151` and `12 == 11`;
`test_az03_native_service_s2.py` asserted `(145 + 160) == 296`.
Task D stated the native side is correct (160 literals verified in its §4)
and the Python expectations were never updated for ROUND18's +9
ServiceRuntime asserts. This note fixes only those expectations.

## Verified native counts (from source, before any edit)

- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`: `AZAssert(` count = **160**
  by all three methods — raw occurrences, non-comment lines, and
  comment/string-stripped lines. (Task D's §4 decomposition of the other
  services files differs from a raw recount — ServiceCases 29, Delivery 69 —
  but that decomposition is not used by any assertion changed here; the
  s2 base recomputation below uses the test's own formula and matches.)
- s2 base recomputation (test's own formula): 1 + ServiceCases 29 +
  ServiceDeliveryCases 69 + (3 + 7 + 27 + 4 + 5) = **145**. Optional-delivery
  count = **52**. `suites.json` services `case_count` = **357** =
  145 + 160 + 52. Native counts are unchanged by this fix; `suites.json`
  was not touched.
- Caller total: the test regex `\b(loop\d*)\.Configure\(([^,]+),`
  matches **12** call sites in ServiceRuntimeCases.mqh = 9 legacy
  (loop..loop9, TELEGRAM) + 2 operating (loop, loop2, DISABLED) + 1
  extra: line 181, `loop2.Configure(AZ_DELIVERY_DISABLED, …)` inside
  `AZRound18RestartHome` (the ROUND18 Item 2(b) helper, marked
  "no asserts inside"), which sits before the
  `string AZServiceRuntimeCases()` partition point (line 303) and outside
  the `AZOperatingLoopCases()` operating group. The partitioned legacy-9
  and operating-2 assertions still pass unchanged; only the total moves
  11 → 12. (`r18_loop.Configure` at line 238 does not match the regex:
  no word boundary between `_` and `loop`.)

## Changes (only these two test files; no production code, no native test,
## no guard/limit, no suites.json value, no other test file)

- `tests/test_az03_native_service_s2.py`
  - line 154: `base_count + runtime.count("AZAssert(") == 296` → **305**
    (145 + 160).
  - line 156: `suites["services"]["case_count"] == 296 + optional.count(...)`
    → **305 + optional** (= 357, matching suites.json).
  - header comment: "(348 assertions: 145 base, 151 runtime and 52
    optional-delivery…)" → **"(357 assertions: 145 base, 160 runtime
    and 52 optional-delivery…)"**.
- `tests/test_az03_native_service_s3.py`
  - line 299: `runtime.count("AZAssert(") == 151` → **160**.
  - line 301 comment: "145 base + 151 runtime (131 legacy + 5 operating
    service + 15 operating loop)" → **"145 base + 160 runtime (131 legacy
    + 5 operating service + 15 operating loop + 9 ROUND18 Items 2+3)"**
    (131 + 5 + 15 + 9 = 160; the 6 + 3 split is Task D §4's).
  - line 347: `len(re.findall(caller, runtime)) == 11` → **12**
    (evidence above).

## Verification (PYTHONPATH=src, -p no:cacheprovider)

- `tests/test_az03_native_service_s2.py` +
  `tests/test_az03_native_service_s3.py`: **19 passed, 0 failed**
  (includes the 3 previously failing tests, now passing).
- Focused regression set (`test_az03_native_round18_item2.py`,
  `test_az03_native_round18_item3.py`,
  `test_az03_native_path_bound_p1p3.py`,
  `test_az03_native_sectionC.py`,
  `test_az03_native_clock_adoption.py`): **111 passed, 0 failed**
  (14 + 10 + 19 + 28 + 40 — matches the Task D ROUND18-focused breakdown).
- `tests/test_az03_native_controller_p4_diag.py`: **6 passed, 0 failed**.
- Combined focused total: **136 passed, 0 failed, 0 skipped**.
- Scoped Ruff on both touched files (`python3 -m ruff check`, bare `ruff`
  is not on PATH): **all checks passed**.
- No new failure was introduced; no revert was needed. No full pytest was
  run (per the brief — the known environmental failures would only add
  noise). All native cases remain NOT RUN.

## Re-freeze

- Old tree hash: `b0c8afe05b769ea26a8a3519f4c894f0ddb5f5009498baa97484738865977556`
  (1468 files, in `round18-final-tree-hash.txt`).
- New tree hash: recorded in
  `docs/handoffs/2026-10-28-az03-native/continuation/round18-final-tree-hash.txt`,
  recomputed with exactly the documented method (SHA-256 over sorted
  per-file SHA-256 lines `"<hex>  <relative path>"`, excluding
  `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.tmp/`, `*.pyc`,
  and the hash file itself). The TREE_SHA256 construction was validated
  by reproducing the old hash from the old per-file lines block before
  recomputing.
- Grep for the old hash across the tree found no other document quoting
  it (only the hash file itself), so no other reference needed updating.
- Why the new value is not quoted here: a document inside the hashed set
  cannot truthfully contain the hash of the tree that contains it (the
  hash file itself is excluded from its own hash for exactly this reason);
  the hash file is the authoritative record, and the exact new value is
  reported to the parent alongside this note.

## Files touched (complete)

- `tests/test_az03_native_service_s2.py` (expectations + header comment only)
- `tests/test_az03_native_service_s3.py` (expectations + comment only)
- `docs/handoffs/2026-10-28-az03-native/continuation/round18-final-tree-hash.txt`
  (recomputed: new TREE_SHA256 + file count + regenerated per-file lines)
- `docs/handoffs/2026-10-28-az03-native/continuation/round18-s2s3-fix-report.md`
  (this note, new file)

Nothing else was touched. No push was made; pushing is the parent's
separate step after independent verification.
