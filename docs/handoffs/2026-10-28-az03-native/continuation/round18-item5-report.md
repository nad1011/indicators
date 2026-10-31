# ROUND18 Item 5 — Path arithmetic correction: implementer report

**Finding: NO GENUINE ERROR FOUND — no correction made to code, tests, or
existing documentation.** This is an explicit no-correction finding, backed
by the search evidence below. The only file created by this item is this
report. No guard was loosened, no test was weakened, and no counted native
assertion was added, removed, or changed.

Scope: local tree only, `~/workspace/az03/5e67416/` (base
`5e67416250fd8e42281a8410da4912f6b2930775`). No older tree was touched.
No push, no Live, no production EA attach or AlgoTrading change, no
migration commit (Observe-only), no real Telegram send, no real trade/SLTP,
no trust-key action, no private binding/journal/ledger/account/credential/
key/binary/`.tmp` content in this report. No runtime path-bound result was
obtained after the compile rejection: **all native cases remain NOT RUN and
compilation is unproven on this machine** (no MT5/MetaEditor here).

Sources read in full first, as tasked:

- "Path arithmetic" section of
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND18.md`
  (lines 141–162).
- "Path measurement and corrected terminology" section of
  `docs/handoffs/2026-10-28-az03-native/continuation/round17-windows-validation.md`
  (lines 115–131).

## 1. Ground truth and hand re-derivation

Measured on the reporting Windows machine (ROUND18 handoff, ROUND17 ledger):

| Quantity | Value |
| --- | ---: |
| `TERMINAL_COMMONDATA_PATH` equivalent, without trailing separator (Common data) | 58 UTF16 units |
| `\Files\` | 7 units (`\` + `Files` (5) + `\`) |
| Common Files (Common data + `\Files\`) | 58 + 7 = **65** |
| Short Timer owner home, relative | **105** (40-char short root + 64-hex binding hash + separator: 40 + 64 + 1) |
| Original long-root owner home, relative | **108** (43 + 64 + 1) |
| Longest artifact suffix | **86** (`clock-proof/artifacts/` (22) + 64-hex name) |

Re-derived destinations, by hand, from the 58/65 bases (both routes shown,
so a double-count of `\Files\` would be visible as +7):

- Short: 65 + 105 + 86 = **256**. Equivalently, resolved home
  58 + 7 + 105 = 170, and 170 + 86 = 256. Fits the 258 bound with 2 units
  of margin.
- Long: 65 + 108 + 86 = **259**. Equivalently, resolved home
  58 + 7 + 108 = 173, and 173 + 86 = 259. Must refuse under the 258 bound.
- Difference: 259 − 256 = 3, exactly the root saving (43 − 40).

Bound and suffixes, re-derived:

- Bound is **258** resolved UTF16 units (ROUND16 P1 change, 259 → 258;
  never loosened here). The binding suffix is the artifact suffix, 86,
  so a resolved home accepts at most 258 − 86 = **172** and refuses at
  **173** (172 + 86 = 258 accepts; 173 + 86 = 259 refuses).
- Other suffixes, both languages: batch `clock-proof/` (12) + 71-char
  batch name (`v2-` + 64 hex + `.bin`) = **83**; head
  `clock-proof-head.bin` = **20**. Since 86 is the largest, the 86
  check dominates; all three are checked anyway.
- Fit ceilings, derived from Common **data** (not Common Files):
  short: Common + 7 + 105 + 86 ≤ 258 ⟹ Common ≤ 258 − 198 = **60**;
  long: Common + 7 + 108 + 86 ≤ 258 ⟹ Common ≤ 258 − 201 = **57**.
  On the reporting machine Common data = 58, so the short root fits
  (58 ≤ 60) and the long root refuses (58 > 57). These ceilings are
  the correct reading of ROUND17's "Common ≤ 60" threshold: it is a
  Common-data ceiling, and 65 (Common Files) must never be compared
  against it — 65 > 60 would be a category error, not a failure.

## 2. Search evidence (patterns and hit counts)

Method: two passes. Pass 1 scanned 1,416 scoped files
(`.mqh`, `.mq5`, `.py`, `.md`, `.json`, excluding `.git`, `.tmp`,
`__pycache__`, and `data/`) for raw numeric/name patterns. Raw counts
include unrelated numeric noise (years, line numbers, unrelated counts),
so every raw hit in a path context was then read in full and classified
in §3. Pass 2 scanned `mt5/`, `src/`, `tests/` code only for the
path-relevant numbers (256/259/263/252/266/251/172/173/170): 367 lines,
all read or filtered by path context; the path-relevant subset is
listed in §3.

Pass 1 raw counts (scoped files above):

| Pattern | Raw hits |
| --- | ---: |
| `258` | 227 |
| `\b259\b` | 150 |
| `\b256\b` | 330 |
| `\b263\b` | 29 |
| `\b252\b` | 29 |
| `\b266\b` | 42 |
| Common + 65 / 65 + Common / threshold ≤ 60 | 11 |
| 58 within 30 chars of 65 (either order) | 0 |
| `\b105\b` or `\b108\b` | 1,343 (mostly unrelated; path subset classified below) |
| `\b86\b` | 196 (mostly unrelated; path subset classified below) |
| `-7` / `minus 7` / `seven-unit` / `7-unit` / `Files…7` | 101 |
| `proof_path_capacity` | 23 |
| `PATH_CAPACITY` | 9 |
| `AZStorageRootFromHome` | 16 |
| `AZPath` / `PathBound` / `path_bound` / `PathCapacity` | 90 |
| `destination…length` / `length…destination` | 1 |
| `Common Files` / `Common data` / `COMMONDATA` / `CommonData` | 41 |

Pass 2 targeted greps (all read):

- Every `TERMINAL_COMMONDATA_PATH` use in native code: only
  `OperatingClock.mqh` (comments + the resolver, which strips trailing
  separators) and `Services/Loop.mqh:410` (see near-miss N4).
- Every `+83` / `+86` / `+20` / `≤258` / `>258` in `mt5/Include` and
  `src/`: only the P1 helpers and their comments.
- Every `StringLen(…) − <number>` in `mt5/Include` and `mt5/Tests`:
  no path-capacity subtraction of 7 anywhere; the only
  path-adjacent strip is the resolver's trailing-separator strip
  (`OperatingClock.mqh:103–104`), which removes separator characters,
  not a `\Files\` deduction.
- Every `252` / `266` line with a path word in docs/code: none is a
  destination figure (252/266 hits are file-count/line-range noise;
  the `clock_producer.py:257–266` hit is a line range in a review).
- Every `Common Files` line also carrying 58/60/65/105/108/256/259:
  zero lines conflate a Common-Files length with a Common-data
  threshold.

## 3. Findings by task category — zero genuine hits

### (a) Double subtraction of the seven-unit `\Files\`

**Zero hits.** No computation in either language deducts 7 from both a
Common-data base and a Common-Files base, or applies a −7 correction to
a value that already includes `\Files\`. The only places `\Files\` is
added are single, guarded constructions:

- Native resolver `AZOperatingResolvedProofHome`
  (`mt5/Include/AZ03/OperatingClock.mqh:76–108`): strips trailing
  separators from Common data, then appends `"\Files\"` once plus the
  cleaned relative segments. Absolute homes return unchanged (no
  re-prefixing), so a resolved home can never gain `\Files\` twice.
- Python mirror `resolve_proof_home`
  (`src/az03_native/service_contracts.py:2130–2159`): identical
  structure — `common.rstrip("\\") + "\\Files\\" + segments`. Absolute
  homes return unchanged.
- Native Loop direct check (`Services/Loop.mqh:410`): see near-miss N4
  (single addition, fail-closed only).
- Test pad helpers (`ClockProducerCases.mqh: AZPathPadRelative`,
  Python `_pad_relative`): grow a segment until the *resolver's own
  output* hits the target length; they never add `\Files\` themselves.

### (b) Treating 65 (Common Files) as a failure against the ≤ 60 Common-data threshold

**Zero surviving hits.** The only place this comparison appears is
`round17-windows-validation.md:124–125`, which states it was an
*initial progress message*, that it *was incorrect*, and that it was
*corrected before handoff* — i.e. the surviving text already carries
the correction, with the correct bases at lines 117–119. The incorrect
progress message itself is not in the tree, so there is no ROUND17-era
progress text left to correct, and no correction was made (correcting
the ledger's own correction note would rewrite history). The same
applies to `receiving-progress.md` and `round18-baseline-note.md`:
no 65-vs-60 comparison in either.

Every other ≤ 60 / ≤ 57 statement found is a correct Common-data
ceiling (derivation in §1), not a 65 comparison:

- `ControllerCases.mqh` (P4 comment + `clock_recovery_short_root_home_fits_bound`):
  "fits while Common is at most 60 units" — Common data, 58 on the
  reporting machine, destination 256.
- `ClockIntegrationCases.mqh` (`timer_short_root_home_fits_bound` comment):
  same ceiling, machine-relative assert
  `StringLen(resolved) + 86 <= 258`.
- `ServiceRuntimeCases.mqh` (Item 3(d) bound-consistency case): "fits
  only while the machine's Common path is at most 60 units
  (reporting machine: 58)"; long-root case is machine-relative
  (`long Configure == (resolved + 86 <= 258)`), not hard-coded.
- ROUND16 P1P3 report/review, P2P4 review §4.2
  ("resolved = Common + 112, destination = Common + 198 ≤ 258, so the
  short root fits while Common ≤ 60"), ROUND16 Task D review
  ("short ≤ 60; long ≤ 57"), ROUND17 handoff ("Timer positive fits
  only while Common ≤ 60; services 43-root publication only while
  Common ≤ 57"), ROUND18 Item 3 report §(d). All use Common data;
  112 = 7 + 105 and 198 = 7 + 105 + 86 check out.

### (c) Wrong stated bases

**Zero hits.** No file states Common data = 65, Common Files = 58,
short destination = 263/252, long destination = 252/266, or any other
figure inconsistent with 58/65/105/108/86/256/259. Every stated
destination figure found matches §1, including:

- `Ownership.mqh` P3 decision comment: long owner directory 108,
  "259 -> 256 on the reporting machine, 2 units of margin".
- `ServiceDeliveryCases.mqh` (Item 3(d) services migration comment):
  43-char root → owner directory 108 → destination 259 (must refuse);
  40-char short root → 105 → 256, "bound itself unchanged".
- `ClockIntegrationCases.mqh` P3 comment: 108 → 259 on Common 58;
  short root saves exactly 3 units (259 -> 256).
- `ControllerCases.mqh` P4 comment, `ServiceRuntimeCases.mqh`,
  Python `test_az03_native_path_bound_p1p3.py`
  (`test_reporting_machine_arithmetic_long_refuses_short_accepts`:
  resolved 173/170, destinations 259/256),
  `test_az03_native_controller_recovery_p2p4.py`
  (resolved 173/170, destinations 259/256),
  `test_az03_native_round18_item3.py` §(d) (105 → 256, 108 → 259).
- `ClockProducerCases.mqh` / Python P1 tests: absolute and relative
  172/258 accept vs 173/259 refuse, including supplementary-character
  (2-unit) cases.

### (d) Capacity-check arithmetic vs the resolved-home computation at the store boundary

**Zero genuine mismatches.** Native and Python agree exactly, and
both agree with the store boundary:

| Check | Native | Python mirror | Agreement |
| --- | --- | --- | --- |
| Resolved-home construction | `AZOperatingResolvedProofHome`: strip Common trailing separators, add `\Files\` once, collapse duplicate interior separators, refuse `..`/rooted/drive-qualified, keep surrogate halves unit-counted | `resolve_proof_home`: `rstrip("\\")`, add `\Files\` once, segment-join, refuse `..`/rooted/drive-qualified, UTF16-unit counting | Exact, except the known drive-letter divergence N7 (not a Files issue) |
| Capacity predicate | `AZOperatingProofPathCapacity`: `n+83>258 \|\| n+86>258 \|\| n+20>258` refuses, where `n` = UTF16 units of the resolved home | `proof_path_capacity`: `units + suffix <= 258` for suffixes (83, 86, 20) | Exact (same three suffixes, same bound, same refuse-before-write semantics) |
| Store-boundary preflight | `CAZFileProofStore.Configure` (`OperatingClock.mqh:2007–2012`) and writer `Configure` call `AZOperatingProofHomeCapacity` (resolve-then-check) for absolute AND relative homes, before any directory creation or publication; failed Configure clears the home | `ProofWriter.__init__` (`clock_producer.py:409–425`) and `proof_home_capacity` (`service_contracts.py:2162–2171`) resolve-then-check; refusal raises before the writer escapes | Exact |
| Candidate-publish route | `AZPublishCandidateRequest` (`ClockProvisioning.mqh:333–356`) calls `AZOperatingProofHomeCapacity(home)` before any publication | `publish_candidate_request_checked` (`clock_adoption.py:575–598`) calls `proof_home_capacity(home, common_data_path)` before any write | Exact in order; see N8 for the resolved/relative input convention |

### Near-misses examined and NOT changed (with reasoning)

- **N1 — `AZStorageRootFromHome`'s "65" is a different 65.**
  `Ownership.mqh:67–83`: "the root is everything before the final 65
  characters" = 64-hex binding hash + 1 separator. It has nothing to
  do with Common Files (also 65, by coincidence). The function parses
  by segments, not fixed offsets, which is exactly what makes the
  40-char short root safe in `Loop.Configure` and `Credentials.Load`
  (Item 3(d)). Changing it would break both roots. Python mirror
  (`test_az03_native_round18_item3.py`: `home[:-65]`) matches.
- **N2 — the 263-unit staging case is not a destination error.**
  `OperatingClock.mqh:2043`, `ServiceInputs.mqh:83`, ROUND14 Task B
  report: a final artifact name plus `.tmp` staging would reach 263
  units (directory 195 + 64 + 4, equivalently destination 259 + 4).
  That is correct staging arithmetic, and the code avoids it with
  bounded short same-directory staging basenames (`a.tmp`, `b.tmp`,
  `h.tmp`). It is not a claim that the destination is 263.
- **N3 — pre-ROUND16 "259 bound" text is history, not a current error.**
  ROUND14 implementation docs and the ROUND15 path-coalesce review
  ("permits 259", "conservative 259 maximum") describe the bound
  *before* ROUND16 changed it to 258; the ROUND16 P1P3 report records
  the change explicitly ("259 → 258 bound"). These documents are
  historical records of their rounds and were not edited, per the
  do-not-rewrite-history instruction. Current code, current tests,
  and the ROUND16+ handoffs all use 258.
- **N4 — Loop direct check can over-count by a separator, never under-count `\Files\`.**
  `Services/Loop.mqh:410` builds
  `TerminalInfoString(TERMINAL_COMMONDATA_PATH) + "\Files\" + m_home`
  without stripping a trailing separator, while the resolver strips
  it. If Common data ever carried a trailing separator, Loop's string
  would be 1 unit longer than the resolved home and could refuse a
  258-exact destination the store accepts. It can never *accept* a
  path the store refuses, and on the reporting machine (58 units,
  no trailing separator, per the ROUND18 handoff) it is exact. The
  ROUND16 P1P3 review already examined this and cleared it as
  fail-closed ("only make the Loop string longer … i.e. Loop refuses
  earlier"). Aligning it to the resolver would change reviewed
  fail-closed behaviour for an edge case outside this item's
  (a)–(d) remit, with no native run available to prove the change,
  so it was deliberately left alone. Owner for any future alignment:
  Windows lane, only if a trailing-separator Common path is ever
  observed.
- **N5 — "Common 58" without the word "data" is unambiguous in context.**
  Several comments/tests say "Common 58 units" or "58-unit Common
  path" (e.g. `ControllerCases.mqh:800`, `ServiceDeliveryCases.mqh:19`,
  `ClockIntegrationCases.mqh:132`, Python P1/P3 tests). In each case
  the surrounding arithmetic uses 58 as Common data (58 + 7 + 108 =
  173; 58 + 7 + 105 = 170), so the figure is correct; only the word
  "data" is elided. No edit needed.
- **N6 — migration staged root adds `Files` but has no capacity arithmetic.**
  `src/az03_native/migration.py:667–690` builds
  `%ProgramData%\MetaQuotes\Terminal\Common\Files\AZ03-Native\<digest>`
  as a namespace identity check (leaf = digest, parent =
  `AZ03-Native`), with no 258/256/259 claim and no capacity predicate.
  Not a hit.
- **N7 — known Python/native drive-letter divergence (not a Files issue).**
  ROUND16 P1P3 review M1: Python accepts non-letter drive prefixes
  that native refuses. It does not affect any `\Files\` arithmetic
  (real `TERMINAL_COMMONDATA_PATH` values are never such drives) and
  was already recorded as non-blocking with a named owner ("next
  Python mirror worker"). Out of this item's scope; not fixed here.
- **N8 — Python candidate-publish input convention is not a double prefix.**
  `publish_candidate_request_checked` documents `home` as "the
  resolved-home string … (an absolute home, or a relative home
  resolved against `common_data_path`)" and passes it through
  `proof_home_capacity`, which resolves relative homes once and
  returns absolute homes unchanged. A caller passing an already
  resolved absolute home therefore does not gain a second `\Files\`.
  Verified by reading the code path, not just the docstring.

## 4. Files changed

**None, except this report.** No native file, Python file, test file,
or existing document was edited, because no genuine error was found
to correct. In particular:

- `mt5/Tests/AZ03/suites.json` — **unchanged** (see §5).
- No guard changed: 258 bound, 600/300/3000 limits, 2000 ms agreement,
  `release_producer_unavailable`, Tester-only EffectiveLive, 1 GiB /
  record / batch limits, USD1000/order, TP 2.25R, structural SL,
  liquidity BE, regional locks, daily 3%, floor 90000, buffer 200 —
  all untouched.
- No test weakened: no expectation, bound, root, or nonce changed.

## 5. Test evidence

### Python (run on this Linux machine; Python mirrors only, never native evidence)

Focused files only (no scope expansion; no Python file was touched,
so the Ruff scope below is a verification read, not a touched-file run):

| File | Result |
| --- | ---: |
| `tests/test_az03_native_path_bound_p1p3.py` | 19 passed |
| `tests/test_az03_native_controller_recovery_p2p4.py` | 3 passed |
| `tests/test_az03_native_round18_item3.py` | 10 passed |
| `tests/test_az03_native_round18_item2.py` | 14 passed |
| **Total** | **46 passed, 0 failed, 0 skipped** (0.64 s combined run) |

Ruff on the path-relevant Python files
(`src/az03_native/service_contracts.py`, `src/az03_native/clock_producer.py`,
`src/az03_native/clock_adoption.py`, and the four test files above):
**all checks passed**. No failures to classify, because nothing failed
and nothing was changed.

### Native (NOT RUN)

No MT5/MetaEditor on this machine; compilation is unproven here and
no native case is claimed passed. All native assertions cited in §3
(integration, services, controller, producer, provisioning suites)
remain WINDOWS-PENDING on this closure.

### Suites registry (literal + 1 convention: no change, so no update)

Re-verified from `mt5/Tests/AZ03/suites.json` before and after this
item (file untouched):

| Suite | Before | After |
| --- | --- | ---: |
| clock_provisioning | 81 | 81 |
| clock_integration | 84 | 84 |
| services | 357 | 357 |
| controller | 334 | 334 |
| **Total (22 suites)** | **3677** | **3677** |

Matches the tasked baseline exactly (provisioning 81, integration 84,
services 357, controller 334, total 3677). No literal+1 update was
required because no native assert was added or removed.

## 6. Limitations and owners

1. **Native proof still missing (owner: Windows lane).** The
   arithmetic in §1 is verified in Python mirrors and by code reading
   in both languages, but native runtime acceptance (compile 0/0,
   serial native matrix, observed registry counts) has not happened
   on this closure — the ROUND17 compile rejection (2 harness errors,
   fixed by Items 1–2) means no runtime path-bound result exists yet
   for any closure. Windows must run the suites and record its Common
   path length with every integration/services result.
2. **Machine-dependent ceilings (owner: Windows lane).** The short-root
   positive cases fit only while Common data ≤ 60 (long root ≤ 57).
   On a Common-data > 60 machine they refuse fail-closed, which is
   the reviewed behaviour, not a regression — but the Windows report
   must state the machine's Common length so a refusal is not
   misread as a defect.
3. **Loop separator over-count (owner: Windows lane, only if observed).**
   Near-miss N4: if a future machine ever reports
   `TERMINAL_COMMONDATA_PATH` with a trailing separator, Loop's
   direct check would be 1 unit stricter than the store boundary.
   No action unless that is observed; do not "fix" it blind to a
   native run.
4. **Known Python drive-letter divergence (owner: next Python mirror
   worker, per ROUND16 P1P3 review M1).** Not a path-arithmetic
   error and not fixed here.
5. **Historical 259-bound text (no owner, no action).** ROUND14/15
   documents stating the old 259 bound are superseded history
   (ROUND16 changed the bound to 258) and were intentionally left
   unedited.

## 7. Handoff for the coordinator / reviewer

- **Outcome:** Item 5 is complete with an explicit no-correction
  finding. There is nothing for a reviewer to re-review as a code
  change, because there is no code change; the reviewable artefact
  is this report and its search evidence.
- **What the reviewer should check:** (i) that the §2 patterns cover
  categories (a)–(d) — in particular, re-grep `Files` additions and
  `Common ≤ 60` statements; (ii) that near-misses N1–N8 are indeed
  not errors (N4 is the only judgement call, and its fail-closed
  direction is the reason it stands); (iii) that `suites.json`
  still sums to 3677.
- **Nothing is blocked on Item 5.** The next Windows checklist is
  unchanged: compile; guarded serial native matrix; observed
  counts/proof revalidation; P4 diagnostics; full Python; then any
  authorized installer/monitor work after the gates pass.
