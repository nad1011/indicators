# ROUND20 Item 6 — INDEPENDENT REVIEW (cold review, not the implementer)

**Verdict: PASS WITH LIMITATIONS**

Scope: this review covers ONLY the Item 6 fixture-arithmetic correction in
local tree `~/workspace/az03/d4f497c/`. The reviewer did not implement this
work, did not edit any source or test file (this review file only), and did
not touch older trees. No push, no Live, no EA attach, no migration commit,
no Telegram send was performed or authorised here.

**Plain statement of limits: all native cases are NOT RUN here and
compilation is unproven — this is a code-level review only, not Windows/MT5
proof.** In particular `raw_v2_final_path_limit` and
`raw_v2_utf16_path_limit` are NOT marked passed by this review: the
corrected arithmetic predicts they will accept on Windows, but only a
Windows MT5 re-run can confirm it. MQL `StringLen` UTF16-unit semantics are
taken from the production code comment and reproduced with UTF-16-LE
counting, not from executing MQL.

Finding counts: **Critical 0, Important 0, Minor 1** (see §7; the single
Minor item requires no source change by the fix worker).

## 1. What was reviewed, and what the implementer claimed

Implementer report reviewed:
`docs/handoffs/2026-10-28-az03-native/continuation/round20-item6-report.md`.

Claimed change, verified in the file itself (not taken on trust):
`mt5/Tests/AZ03/RawProofCodecCases.mqh` ONLY — line 54
`StringInit(fill,169,97)` → `168`, line 57 `StringInit(fill,167,97)` →
`166`. Current file confirms lines 54 and 57 read `168` and `166`
respectively. No Items 1–5 files were examined for content change beyond
the checks in §3/§5; no Item 6 marker exists anywhere checked (see §3).

## 2. Arithmetic — RECOMPUTED FROM THE CODE (all four cases confirmed)

Production bound, read from `mt5/Include/AZ03/OperatingClock.mqh:35-60`
(`AZOperatingProofPathCapacity`): refusal iff
`n+83>258 || n+86>258 || n+20>258`, where `n = StringLen(home)`.
Suffix lengths recomputed independently and confirmed against the
production comment and the code that builds the destinations
(`mt5/Include/AZ03/OperatingClock.mqh:2047,2057,2161`):

- `clock-proof/` = 12 units + 71-char batch name (`v2-` + 64 hex + `.bin`
  = 71, confirmed in `RawProofCodecCases.mqh:21-22`) = **83**.
- `clock-proof/artifacts/` = 22 units + 64-hex artifact name = **86 —
  the binding suffix**.
- `clock-proof-head.bin` = **20 units**.

Largest acceptable home is therefore 172 units (172 + 86 = 258); 173 units
(173 + 86 = 259) must refuse. At the corrected home of 172 the other legs
are 172 + 83 = 255 and 172 + 20 = 192 (both accept), confirming the
artifact leg is the binding constraint, exactly as the report states.

### 2a. Plain positive — `raw_v2_final_path_limit` (RawProofCodecCases.mqh:55)

- After (fill 168): `C:/` (3) + 168 `a` + `/` (1) = **172 units**;
  172 + 86 = **258 — exactly at the boundary, accepts. CONFIRMED.**
- Before (fill 169): 3 + 169 + 1 = **173**; 173 + 86 = **259 — must
  refuse, so the positive could not pass. CONFIRMED** as the defect.

### 2b. Supplementary positive — `raw_v2_utf16_path_limit` (RawProofCodecCases.mqh:58)

The fixture character was verified byte-by-byte from the file, not from
the report's glyph: the character on line 58 (and line 59) is **U+1F600**,
code point > U+FFFF, encoding to 2 UTF16 units in UTF-16-LE. It is
genuinely an astral character (surrogate pair), not a BMP character.

- After (fill 166): `C:/` (3) + 166 `a` + U+1F600 (2 units) + `/` (1) =
  **172 units (171 characters)**; 172 + 86 = **258 — accepts. CONFIRMED.**
- Before (fill 167): 3 + 167 + 2 + 1 = **173 units (172 characters)**;
  173 + 86 = **259 — must refuse. CONFIRMED.** Character count alone
  would mislead here (172 chars ≠ 172 units before the fix); the review
  used unit counts throughout.

### 2c. Both negatives — exact next-unit tests, `_plus_one` names literally accurate

- Plain negative (`raw_v2_final_path_limit_plus_one`, line 56): fill is
  still 168 at that point (reassignment happens on line 57), so
  3 + 168 + 1 (`a`) + 1 (`/`) = **173**; 173 + 86 = **259 — CONFIRMED**
  exact next unit (before the fix it was 174 + 86 = 260).
- Supplementary negative (`raw_v2_utf16_path_limit_plus_one`, line 59):
  fill is 166, so 3 + 166 + 1 (`a`) + 2 (U+1F600) + 1 = **173**;
  173 + 86 = **259 — CONFIRMED** exact next unit (before: 174 + 86 = 260).
- Both negatives also check `error.code == "operating_path_capacity"`,
  matching the production failure code at `OperatingClock.mqh:60`.

The −1 correction on each fill is exactly the overage (259 − 258 = 1) in
both cases, and because each negative appends exactly one `a`, the same
edit moves both negatives from 260 to the exact next-unit 259. No other
edit is needed or was made to these five lines (54–60, including the
`relative/` refusal on line 60, which is unaffected: `relative/` is not
absolute, so it refuses on the drive/UNC leg, not on the bound).

## 3. Production limit untouched — CONFIRMED (with stated evidence limit)

- `mt5/Include/AZ03/OperatingClock.mqh:59` reads, verbatim in substance,
  `if((!drive && !unc) || !trailing || n+83>258 || n+86>258 || n+20>258)`.
  The 258 bound is unchanged and no 259 bound appears anywhere in the
  capacity condition.
- A grep for `Item 6` over `OperatingClock.mqh` and `suites.json`
  returns **no hit**. (The file does contain ROUND20 Item 2 and Item 3
  markers at lines 1862, 1880, 1963, 2483 — those belong to other ROUND20
  items, not Item 6, and are not a finding here.)
- Mtime evidence is consistent with untouched, but is not proof on its
  own: `OperatingClock.mqh` is dated 2026-10-31 19:52, `suites.json`
  20:40, and `RawProofCodecCases.mqh` 20:47 — i.e. the production file and
  the suites file both predate the Item 6 fixture edit. The content
  check above (bound intact, no marker) is the substantive evidence.
- Other 258 mentions in production includes are comments or the same
  bound restated (`ClockProvisioning.mqh:323`, `OperatingClock.mqh:110,
  2032, 2202`, `Ownership.mqh:23-29`); no second, divergent capacity
  enforcement was found. **Changing the production 258 limit to 259 would
  itself be a Critical defect; it was not done and must not be done as a
  "fix" for this item.**

## 4. Sibling search — COMPLETE, no missed hit

The implementer's search pattern was re-run by this reviewer, broadened
with three further patterns, over `mt5/Tests/AZ03/*.mqh`: `C:/`, `C:\`,
`StringInit(fill,…)`, `AZPathPadAbsolute` / `AZPathPadRelative` /
`AZProvPadRelative`, `path_limit` / `path_bound`, `+86`, `==172` / `==173`,
plus all `172`/`173` literals, all `258`/`259` occurrences, and all
`AZOperatingProofPathCapacity` call sites. Result: **no missed hit and no
fixed absolute-path assertion totalling 259 that the implementer failed
to list.** The only `StringInit(fill,…)` hits in the whole test tree are
the two corrected lines (54, 57). The only `C:/` capacity assertions are
the RawProofCodecCases lines 55–59. The complete capacity call-site list
is ClockProducerCases 558–559, 563–564, ControllerCases 888, and
RawProofCodecCases 55–56, 58–60.

Spot-checks recomputed by this reviewer (more than the three required):

| Site | Recomputed arithmetic | Verdict |
|---|---|---|
| `ClockProducerCases.mqh:556-559` absolute (`AZPathPadAbsolute(172/173)`; helper at :117-122 builds `C:\` + (total−4) pad + `\` = exactly `total`) | 172 + 86 = 258 accept; 173 + 86 = 259 refuse; asserts also pin `StringLen == 172/173` | Correct |
| `ClockProducerCases.mqh:561-564` unicode (astral pair `0xD83D,0xDE00` = U+1F600, asserted `StringLen == 2`; 166/167 `a`) | 3+166+2+1 = 172 + 86 = 258 accept; 3+167+2+1 = 173 + 86 = 259 refuse | Correct |
| `ClockProducerCases.mqh:565-569` relative (`AZPathPadRelative` grows the pad until the *resolved* home is exactly 172/173) | 172 + 86 = 258 accept; 173 + 86 = 259 refuse, machine-relative by construction | Correct |
| `ClockProvisioningCases.mqh:520,524,525,531` ROUND18 2(d) | Resolved 173 + 86 = 259 refuses before publication; resolved 172 + 86 = 258 publishes with full 64-hex digest + read-back (report's "524,531" are the assert lines; setup lines are 520/525) | Correct |
| `ClockIntegrationCases.mqh:591,599,607` Timer | Machine-relative inequalities `resolved + 86 <= 258` and consistency `Configure == (resolved + 86 <= 258)`; overlimit case pins resolved == 173 → 259 refuse | Correct |
| `ClockIntegrationCases.mqh:1392` panel | Resolved == 173 → 259 refuse, publish latch set; negative-only | Correct |
| `ServiceRuntimeCases.mqh:478,496` short/long root | Same machine-relative inequality/consistency pattern as Timer; long root = short + 3 | Correct |
| `ControllerCases.mqh:888` recovery | Machine-relative capacity call on the resolved short-root home; no fixed absolute arithmetic | Correct |
| `MigrationCases.mqh:135` | `C:\Users\Trader\AZ03` is a JSON-parse fixture value (`migration_json_windows_path_unescaped`), never passed to a capacity check | Not a sibling, no change |

Note the pattern the report identifies holds up under re-check: every
other boundary fixture either constructs its home to an explicit 172/173
total or states the bound as a machine-relative inequality, while
RawProofCodecCases hand-counted `C:/` + fill + `/` and landed on 173 for
its positives. That is why only this pair was wrong.

## 5. Assert integrity — CONFIRMED as far as a git-less tree allows

- `RawProofCodecCases.mqh` contains 39 `AZAssert(` lines. All five
  path-bound assert names exist exactly once each with unchanged names:
  `raw_v2_final_path_limit` (:55), `raw_v2_final_path_limit_plus_one`
  (:56), `raw_v2_utf16_path_limit` (:58),
  `raw_v2_utf16_path_limit_plus_one` (:59), `raw_v2_relative_path_refused`
  (:60). No assert was added, removed, or renamed in the current file,
  and no other assert name in the file duplicates or shadows these.
- Caveat (see Minor finding §7): because this tree has no `.git`
  metadata, the report's "lines 55, 56, 58, 59 are byte-identical to
  before" cannot be independently diffed here. What *is* verified is
  the current state: the five assert lines are internally consistent
  with the corrected fills (each negative reuses the positive's fill
  variable plus one `a`), and the assert names/counts match the
  report's account. The residual pre/post-diff check belongs to the
  push-time remote diff, not to a further Item 6 source edit.

## 6. suites.json and Python mirror — both CONFIRMED

### 6a. suites.json genuinely unchanged in value

Recomputed by summing `mt5/Tests/AZ03/suites.json` in this review:
**total 3719**; contracts **135**, broker_sessions 134, strategy 588,
controller 338, clock_integration 96, services 372, clock_producer 85 —
every value the report lists matches, and the full sum reconciles
(1 + 1 + 135 + 72 + 118 + 253 + 588 + 431 + 103 + 112 + 13 + 234 + 64 +
338 + 403 + 372 + 33 + 52 + 134 + 81 + 85 + 96 = 3719). No suite value
moved, which is correct: only fixture integer literals changed, no
assert added/removed/renamed.

### 6b. Python mirror already correct — native was the outlier, no mirror change needed

- `src/az03_native/service_contracts.py:2111-2122`
  (`proof_path_capacity`): `units = len(home.encode("utf-16-le")) // 2`,
  `all(units + suffix <= 258 for suffix in (83, 86, 20))` — the same
  258 bound and the same three suffixes as production. This is the only
  258 enforcement in the mirror file.
- `tests/test_az03_raw_v2_codec.py:65-75`
  (`test_direct_proof_path_utf16_budget`): accepts `C:/` + 168 `a` +
  `/` and `C:/` + 166 `a` + U+1F600 + `/`; refuses the 169-`a` and
  167-`a`+U+1F600 variants and `relative/`. The totals align exactly
  with the corrected native fixture (native plain negative = 168 `a`
  + one `a` = 169 `a`s; native supplementary negative = 166 `a` + one
  `a` + U+1F600 = 167 `a`s + U+1F600). No disagreement anywhere, so no
  Python change was needed or made — consistent with the Python files'
  mtimes all predating the Item 6 edit (mirror 20:10, test files
  07:50 / 08:45 / 15:16 on 2026-10-31, vs. the fixture edit at 20:47).

## 7. Findings

### Critical — none

### Important — none

### Minor

- **M1 — Pre/post byte-identity of the assert lines is unverifiable in
  this git-less tree.** Evidence: the tree has no `.git` metadata, so
  the report's claim that lines 55, 56, 58, 59 are byte-identical to
  before the edit (and, strictly, that *only* lines 54 and 57 changed)
  cannot be reproduced by diff here; this review verified the current
  state (names, counts, internal consistency, mtimes) instead.
  Required action: **none for the Item 6 fix worker — do not edit
  further.** Close it at push time with the remote diff against the
  pre-Item 6 head, and on Windows by re-running the contracts suite.
  This does not block the PASS WITH LIMITATIONS verdict, but it is one
  reason the verdict is not an unqualified PASS.

## 8. Focused re-run (re-run by this reviewer, PYTHONPATH=src, from the tree root)

| Test file | Passed | Failed | Skipped |
|---|---|---|---|
| `tests/test_az03_raw_v2_codec.py` | 27 | 0 | 0 |
| `tests/test_az03_native_path_bound_p1p3.py` | 19 | 0 | 0 |
| `tests/test_az03_native_round18_item2.py` | 14 | 0 | 0 |
| **Combined** | **60** | **0** | **0** |

Counts reproduce the implementer's claim exactly (60 passed / 0 failed /
0 skipped; per-file 27 / 19 / 14). Scoped Ruff (`python3 -m ruff check`
on the three test files plus the untouched mirror
`src/az03_native/service_contracts.py`): **All checks passed.**
No Python file was touched by Item 6, so the Ruff scope is a
corroboration check, not a changed-file check — verified by the mtimes
in §6b.

## 9. What remains open (not findings against Item 6)

- Windows MT5 re-run of the contracts suite (135 cases), specifically
  confirming `raw_v2_final_path_limit` and `raw_v2_utf16_path_limit`
  now accept and their `_plus_one` negatives still refuse, and that the
  two ROUND19 failures are gone with no new failure.
- Native compilation of the edited file (unproven here; the edit changes
  two integer literals in existing `StringInit` calls, so no new syntax
  is introduced, but that is not a compile result).
- Push-time remote diff confirming only the two fill literals changed
  in `RawProofCodecCases.mqh` (closes Minor M1).
- All other ROUND20 items are out of scope for this review.

## 10. Reviewer statement

This review recomputed the arithmetic from the production capacity code
and the fixture code, re-read every claimed-correct sibling site,
re-ran the implementer's search pattern plus broader patterns, summed
`suites.json`, checked the Python mirror, and re-ran the focused Python
tests and scoped Ruff. Every material claim in the implementer report
that *can* be checked on this machine checked out. The verdict is
**PASS WITH LIMITATIONS** solely because native execution and
compilation require Windows/MT5 (not available here) and because the
git-less tree cannot support a pre/post byte diff — not because any
defect was found in the Item 6 correction itself.
