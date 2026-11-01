# ROUND20 Item 6 report — confirmed fixture arithmetic defect (contracts)

Status: fixture corrected in code; **native cases NOT RUN here, compilation
unproven here**. This report is not Windows/MT5 proof and not release
certification. Live stays disabled; no push, no EA attach, no migration
commit, no real Telegram send, no trust-key action. Production limit
unchanged. No Items 1–5 files were touched.

## 1. Source of the defect (Windows ROUND19, quoted not re-verified here)

From `continuation/round19-windows-results.json`, contracts entry
(`round19-matrix-contracts01`): registry 135, observed 135, failed 2 —
`raw_v2_final_path_limit` and `raw_v2_utf16_path_limit`. The ROUND20
handoff item 6 and the ROUND20 baseline note record these as a confirmed
fixture arithmetic defect, not a product defect. The arithmetic below was
recomputed independently from the fixture code and the production capacity
code, not copied from the handoff.

## 2. Production bound (unchanged — verified, not modified)

`mt5/Include/AZ03/OperatingClock.mqh`, `AZOperatingProofPathCapacity`
(ROUND16 P1 bound definition):

- MQL `StringLen` counts UTF16 units; a supplementary character counts twice.
- The input is the resolved physical home, which must end with a separator.
- Longest final destinations from a home of `n` units:
  home + `clock-proof/` (12) + 71-char batch name = `n + 83`;
  home + `clock-proof/artifacts/` (22) + 64-hex artifact name = `n + 86`;
  home + `clock-proof-head.bin` (20) = `n + 20`.
- Refusal condition: `n+83>258 || n+86>258 || n+20>258`.
- The binding suffix is therefore **86**, so the largest acceptable home is
  **172 units** (172 + 86 = 258) and 173 units (173 + 86 = 259) must refuse.
- The production 258 limit was **NOT changed** (changing it to 259 to make
  the fixture pass would be forbidden). `mt5/Include/AZ03/OperatingClock.mqh`
  was not edited in this item.

## 3. Recomputed arithmetic — both positives, before and after

UTF16 units recomputed as `len(s.encode('utf-16-le')) // 2`, i.e. the same
counting MQL `StringLen` uses. `StringInit(fill, N, 97)` fills `N` copies
of `'a'` (one unit each). The supplementary character is U+1F600 (😀),
one character but a surrogate pair = **2 UTF16 units**.

### 3a. Plain final-path positive — `raw_v2_final_path_limit`

| | Fill `N` | Home string | Home units | + artifact suffix 86 | Verdict vs 258 |
|---|---|---|---|---|---|
| Before | 169 | `C:/` (3) + 169 `a` + `/` (1) | **173** | **259** | Must refuse — positive assertion could not pass |
| After | 168 | `C:/` (3) + 168 `a` + `/` (1) | **172** | **258** | Exactly at boundary — accepts |

Negative (`raw_v2_final_path_limit_plus_one`, same fill + one `a`):
before home 174 + 86 = 260 (refused, but not the exact next unit); after
home 173 + 86 = **259** (refused, now the exact next-unit test). The
`_plus_one` name is now literally accurate: positive home + 1 unit.

### 3b. Supplementary-character positive — `raw_v2_utf16_path_limit`

| | Fill `N` | Home string | Home units (chars) | + artifact suffix 86 | Verdict vs 258 |
|---|---|---|---|---|---|
| Before | 167 | `C:/` (3) + 167 `a` + 😀 (2 units) + `/` (1) | **173** (172 chars) | **259** | Must refuse — positive assertion could not pass |
| After | 166 | `C:/` (3) + 166 `a` + 😀 (2 units) + `/` (1) | **172** (171 chars) | **258** | Exactly at boundary — accepts |

Character count alone would mislead here: before, 172 characters are
173 units; after, 171 characters are 172 units. The correction was verified
in UTF16 units, not character count.

Negative (`raw_v2_utf16_path_limit_plus_one`, same fill + `a` + 😀):
before home 174 + 86 = 260 (refused); after home 173 + 86 = **259**
(refused, now the exact next-unit test).

### 3c. Why the fix is exactly −1 on each fill

Overage = 259 − 258 = 1 unit for both positives. Shortening the
variable-length fill segment by exactly 1 in each case moves the positive
to 258 and, because both negatives append exactly one `a`, simultaneously
moves each negative from 260 to the exact next-unit 259. No assertion name,
no assertion count, and no production code changed.

### 3d. Cross-check against the other suffixes

At the corrected home of 172: batch destination 172 + 83 = 255 (accepts),
head destination 172 + 20 = 192 (accepts). At the old home of 173: batch
256, head 193 — both would still accept, confirming the artifact suffix
(86) is the binding constraint and the failure was in the artifact leg.
Common path length is not the cause: these are fixed absolute-path
assertions (`C:/...`), independent of any machine's Common path.

## 4. Files changed

Only one source file changed, plus this report. No Items 1–5 files touched.

### 4a. `mt5/Tests/AZ03/RawProofCodecCases.mqh` (lines 54 and 57)

| Line | Before | After |
|---|---|---|
| 54 | `string fill; StringInit(fill,169,97);` | `string fill; StringInit(fill,168,97);` |
| 57 | `StringInit(fill,167,97);` | `StringInit(fill,166,97);` |

Lines 55, 56, 58, 59 (the four assertions themselves, including both
negatives and the `relative/` refusal) are byte-identical; only the fill
lengths they consume changed. No assert was added, removed, or renamed.

### 4b. This report

`docs/handoffs/2026-10-28-az03-native/continuation/round20-item6-report.md`
(new file). No previous report or old evidence was modified or erased.

### 4c. Deliberately NOT changed

- `mt5/Include/AZ03/OperatingClock.mqh` — production 258 limit retained.
- `mt5/Tests/AZ03/suites.json` — see §6; counts unchanged, so no edit.
- Any Python file — see §5; the mirror already encodes the corrected
  boundary, so no Python change was needed or made.

## 5. Python mirror alignment

- Mirror: `src/az03_native/service_contracts.py`,
  `proof_path_capacity` — `units + suffix <= 258` for suffixes
  (83, 86, 20), with `utf16_units` counting via UTF-16-LE. Unchanged:
  it already implements the approved 258 bound correctly.
- Existing mirror test `tests/test_az03_raw_v2_codec.py`,
  `test_direct_proof_path_utf16_budget`, already uses the corrected
  values: accepts `C:/` + 168 `a` + `/` and `C:/` + 166 `a` + 😀 + `/`,
  refuses the 169-`a` and 167-`a`+😀 variants, and refuses `relative/`.
  The native fixture was the outlier; this fix aligns native to the
  mirror. No Python change was needed because changing the mirror would
  have broken already-correct tests. (This is evidence the corrected
  boundary is the intended one, not proof the native cases now pass —
  see §7.)

## 6. Sibling search (fixed absolute-path assertions built the same way)

Search method: grepped `mt5/Tests/AZ03/*.mqh` for `C:/`, `C:\`,
`AZPathPadAbsolute` / `AZPathPadRelative`, `StringInit(fill,…)`,
`path_limit` / `path_bound`, `+86`, and `==172` / `==173`. Every hit that
states a 258/259 boundary was recomputed. Result: **no sibling defect
found**; the RawProofCodecCases pair was the only off-by-one. Verified
correct (no change):

| Location | Construction | Arithmetic | Result |
|---|---|---|---|
| `ClockProducerCases.mqh:556-559` absolute | `AZPathPadAbsolute(172)` / `(173)`; helper builds `C:\` + padding + `\` to exactly `total` units | 172 + 86 = 258 accept; 173 + 86 = 259 refuse | Correct |
| `ClockProducerCases.mqh:561-564` unicode | `C:\` + 166 `a` + astral pair (2 units) + `\`; bad variant 167 `a` | 3+166+2+1 = 172, +86 = 258 accept; 3+167+2+1 = 173, +86 = 259 refuse | Correct |
| `ClockProducerCases.mqh:565-569` relative | `AZPathPadRelative` grows a pad until the *resolved* home is exactly 172 / 173 | 172 + 86 = 258 accept; 173 + 86 = 259 refuse | Correct (machine-relative by construction) |
| `ClockProvisioningCases.mqh:524,531` ROUND18 2(d) | `AZProvPadRelative` to resolved 173 (overlimit) / 172 (at-limit) | 173 + 86 = 259 refuse before publication; 172 + 86 = 258 accept with full 64-hex digest + read-back | Correct |
| `ClockIntegrationCases.mqh:591,599,607` Timer | Short-root home asserted as `resolved + 86 <= 258`; long-root home = short + 3 with `Configure == (resolved + 86 <= 258)`; overlimit home padded to resolved 173 refused | Machine-relative inequality/consistency, not a fixed absolute claim; overlimit 173 + 86 = 259 refuse | Correct |
| `ClockIntegrationCases.mqh:1392` panel | Overlimit home padded to resolved 173 | 173 + 86 = 259 refuse, publish latch set | Correct (negative-only) |
| `ServiceRuntimeCases.mqh:478,496` services short/long root | Short-root `resolved + 86 <= 258` + Configure; long-root = short + 3 with `Configure == (resolved + 86 <= 258)` | Machine-relative inequality/consistency, not a fixed absolute claim | Correct |
| `ControllerCases.mqh:888` recovery | Short-root home passed to `AZOperatingProofPathCapacity(resolved)` | Machine-relative capacity call, no fixed absolute arithmetic | Correct |
| `MigrationCases.mqh:135` | `C:\Users\Trader\AZ03` as a JSON-parse fixture value | Not a capacity assertion at all | Not a sibling, no change |

Note the pattern that explains why only RawProofCodecCases was wrong:
every other boundary fixture either constructs its home to an explicit
172/173 total or states the bound as a machine-relative inequality, while
RawProofCodecCases hand-counted `C:/` + fill + `/` and arrived at 173 for
its positives.

## 7. suites.json — before and after (unchanged)

Verified by summing `mt5/Tests/AZ03/suites.json` before and after the
edit (file itself untouched):

- Before: total **3719**; contracts **135**, broker_sessions 134,
  strategy 588, controller 338, clock_integration 96, services 372,
  clock_producer 85.
- After: total **3719**; contracts **135**, broker_sessions 134,
  strategy 588, controller 338, clock_integration 96, services 372,
  clock_producer 85.
- No count change is correct: only fixture values changed, no assert
  added, removed, or renamed.

## 8. Focused Python tests + Ruff

No Python file was touched, so the focused set is the Python mirror of
the changed native file plus the two bound test files that corroborate
the 258/259 boundary (run from the tree root):

| Test file | Passed | Failed | Skipped |
|---|---|---|---|
| `tests/test_az03_raw_v2_codec.py` (raw-v2 codec mirror, incl. `test_direct_proof_path_utf16_budget`) | 27 | 0 | 0 |
| `tests/test_az03_native_path_bound_p1p3.py` (258/259 bound) | 19 | 0 | 0 |
| `tests/test_az03_native_round18_item2.py` (candidate publish 258/259) | 14 | 0 | 0 |
| **Combined** | **60** | **0** | **0** |

Ruff (scoped to those test files plus the untouched mirror
`src/az03_native/service_contracts.py`): **All checks passed.**

## 9. Secret scan

The changed file was scanned for credential/key/secret patterns. The
only pattern hits are the pre-existing dummy fixture bindings on lines
14 and 72 (`server="s"`, `login="l"`, `symbol="x"`, `magic="m"` — test
placeholders, not credentials). The changed lines (54, 57) contain only
fill-length integers. No private bindings, journal/ledger, account,
credential, key, binary, or `.tmp` content was added to any file written
here.

## 10. Explicit limitations

- **All native cases are NOT RUN on this machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state). In particular
  `raw_v2_final_path_limit` and `raw_v2_utf16_path_limit` are **not**
  marked passed: the corrected arithmetic predicts they will accept on
  Windows, but only a Windows MT5 re-run can confirm it.
- **Compilation is unproven here.** The edit changes two integer
  literals in existing `StringInit` calls, so no new syntax is
  introduced, but that is not a compile result.
- Python mirror tests prove the mirror's 258/259 logic, not the native
  MQL execution; MQL `StringLen` UTF16-unit semantics are taken from
  the production code comment and reproduced with UTF-16-LE counting,
  not from executing MQL.
- The Windows ROUND19 failure attribution (fixture defect, not product
  defect) is the handoff's recorded assessment plus the recomputation
  in §3; the two Windows failures themselves were not locally re-run.
- The remaining ROUND20 items (1–5, 7) are out of scope for this item
  and are not addressed by this report.
