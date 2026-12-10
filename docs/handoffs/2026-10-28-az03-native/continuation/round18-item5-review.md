# ROUND18 Item 5 — INDEPENDENT REVIEW: path arithmetic correction

**VERDICT: PASS — the no-correction finding is confirmed.**

I reviewed this item fresh; I did not implement it. I tried to break the
implementer's claim (no genuine double-subtraction of the 7-unit
`\Files\`, no treatment of 65 (Common Files) as a failure against the
≤60 Common-data threshold, no wrong stated bases, and no capacity-check
arithmetic diverging from the resolved-home store boundary) and found
no genuine error in any category. Nothing in this review changes code,
tests, or existing documentation. The only file created by this review
is this review itself.

Scope: local tree only, `~/workspace/az03/5e67416/` (base
`5e67416250fd8e42281a8410da4912f6b2930775`). No older tree was touched.
No push, no Live, no production EA attach or AlgoTrading change, no
migration commit, no real Telegram send, no real trade/SLTP, no
trust-key action, no private data in this review.

**Native compilation cannot be proven here — stated explicitly.**
No MT5/MetaEditor exists on this machine. PASS means code-level correct
with Windows native observation still owed; it never means "paths
proven on Windows". No runtime path-bound result was obtained after
the ROUND17 compile rejection, and none is claimed here. All native
cases remain NOT RUN.

Sources read in full first, as tasked:

- `docs/handoffs/2026-10-28-az03-native/continuation/round18-item5-report.md`
  (the implementer report under review).
- "Path arithmetic" section of
  `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND18.md`
  (lines 141–162).
- "Path measurement and corrected terminology" section of
  `docs/handoffs/2026-10-28-az03-native/continuation/round17-windows-validation.md`
  (lines 115–131).

## 1. Hand re-derivations (mine, not copied from the report)

Bases: Common data 58, `\Files\` = `\` + `Files` (5) + `\` = 7,
Common Files = 58 + 7 = 65. Short root `AZ03-T/<32hex>/` = 7 + 32 + 1
= 40; long root `AZ03-Test/<32hex>/` = 10 + 32 + 1 = 43. Owner home
relative = root + 64-hex binding hash + separator: short
40 + 64 + 1 = **105**, long 43 + 64 + 1 = **108**. Suffixes, counted
by hand: batch `clock-proof/` (12) + `v2-` + 64 hex + `.bin`
(3 + 64 + 4 = 71) = **83**; artifact `clock-proof/artifacts/` (22)
+ 64 = **86**; head `clock-proof-head.bin` (11 + 9) = **20**.
86 is the largest, so it dominates.

- Short destination: 65 + 105 + 86 = **256** (fits 258, margin 2).
  Via resolved home: 58 + 7 + 105 = 170; 170 + 86 = 256. Agrees.
- Long destination: 65 + 108 + 86 = **259** (must refuse under 258).
  Via resolved home: 58 + 7 + 108 = 173; 173 + 86 = 259. Agrees.
- Difference: 259 − 256 = 3 = 43 − 40 (the root saving). Agrees.
- Accept/refuse boundary: 172 + 86 = 258 accepts; 173 + 86 = 259
  refuses. So a resolved home accepts at **172** and refuses at
  **173**. Agrees with the report.
- Fit ceilings (Common **data**, not Common Files): short
  Common + 7 + 105 + 86 ≤ 258 ⟹ Common ≤ 258 − 198 = **60**;
  long Common + 7 + 108 + 86 ≤ 258 ⟹ Common ≤ 258 − 201 = **57**.
  On the reporting machine (Common data 58): short fits (58 ≤ 60),
  long refuses (58 > 57). Agrees.
- Staging cross-check: long destination 259 + `.tmp` (4) = **263**;
  equivalently directory 173 + 22 = 195, + 64 = 259, + 4 = 263.
  Agrees with the report's N2 arithmetic.
- Report's intermediate identities check out: 112 = 7 + 105;
  198 = 7 + 105 + 86; 201 = 7 + 108 + 86.

**No derivation in the report is wrong.** Every figure above was
re-derived independently and matches.

## 2. Code agreement (read from source, not from the report's summary)

### Native resolver — `mt5/Include/AZ03/OperatingClock.mqh:76–108`

`AZOperatingResolvedProofHome`: drive/UNC homes return unchanged
(normalized to backslashes); rooted or drive-qualified relative
homes refuse; `..` segments refuse; duplicate interior separators
collapse; Common data has trailing separators stripped in a loop
(lines 103–104), then exactly one `"\Files\"` is appended plus the
cleaned segments (line 106: `resolved=common+"\\Files\\"+cleaned`).
**Single addition confirmed; no double-addition path exists** —
a resolved home passed back in is drive/UNC-classified and returned
unchanged, never re-prefixed.

### Python resolver — `src/az03_native/service_contracts.py:2130–2159`

`resolve_proof_home`: absolute homes (via `PureWindowsPath`
`is_absolute`) return unchanged; rooted/`:`-bearing relative homes
refuse; `..` refuses; `common.rstrip("\\") + "\\Files\\" +
"\\".join(segments) + "\\"` (line 2159). **Single addition
confirmed, structurally identical to native.**

### Capacity predicates — native `:35–62`, Python `:2111–2126`

- Native `AZOperatingProofPathCapacity`: refuses unless drive/UNC
  and trailing separator, and `n+83>258 || n+86>258 || n+20>258`
  (i.e. refuses when any suffix sum exceeds 258). `n` is
  `StringLen`, i.e. UTF16 units.
- Python `proof_path_capacity`: refuses unless non-empty, trailing
  separator, and absolute; returns `all(units + suffix <= 258 for
  suffix in (83, 86, 20))` with `units` from UTF-16-LE byte length
  / 2 (supplementary characters count twice, matching MQL).
- **Exact agreement** on bound (258), suffix set (83/86/20),
  refuse-before-write semantics, and UTF16-unit counting. The one
  known divergence (Python accepts non-letter drive prefixes such
  as `1:\` that native refuses — verified here with
  `PureWindowsPath('1:\\x\\').is_absolute() == True` and
  `proof_path_capacity('1:\\' + 'a'*10 + '\\') == True`) is the
  pre-recorded ROUND16 P1P3 review M1 item, unrelated to any
  `\Files\` arithmetic; see Limitations.

### Store-boundary preflight (refuse before any write)

- Native `AZOperatingProofHomeCapacity` (`:113–117`):
  resolve-then-check. Called by `CAZFileProofStore.Configure`
  (`:2007–2012`, clears home on failure before any directory
  creation), writer `Configure` (`:2181`), writer `BeginStep`
  (`:2203`), and commit (`:2291`). Ordering verified at each site:
  check precedes assignment/publication.
- Python `proof_home_capacity` (`:2162–2171`): resolve-then-check;
  `ProofWriter.__init__` (`src/az03_native/clock_producer.py:409–425`)
  refuses (raises) before the writer object escapes, for absolute
  and relative homes alike. **Agrees with native.**

### Candidate-publish route (the ROUND18 handoff's item 4 concern)

- Native `AZPublishCandidateRequest`
  (`mt5/Include/AZ03/ClockProvisioning.mqh:333–356`): calls
  `AZOperatingProofHomeCapacity(home)` **before** any publication
  (before `AZPublishCommittedFile` and before the raw-artifact
  `AZPublishRawArtifact` call). The retained artifact path is
  home + `clock-proof/artifacts/` + 64-hex digest = the 86 suffix,
  so the 86 check dominates it; the request file
  (`clock-candidate-request.bin`, 27 units) is covered a fortiori.
- Python `publish_candidate_request_checked`
  (`src/az03_native/clock_adoption.py:573–598`): calls
  `proof_home_capacity(home, common_data_path)` before any write
  to the in-memory home, then read-back-verifies. A resolved
  absolute home passes through `resolve_proof_home` unchanged, so
  **no second `\Files\` is gained**; a relative home is resolved
  exactly once. **Agrees with native, including ordering.**

### Loop direct check — `mt5/Include/AZ03/Services/Loop.mqh:410`

`TerminalInfoString(TERMINAL_COMMONDATA_PATH)+"\Files\"+m_home`
followed immediately by `AZOperatingProofPathCapacity`, before the
`FolderCreate` calls. Single addition confirmed. See N4 below for
the trailing-separator analysis, which I verified independently.

## 3. Near-misses — each re-verified, none becomes a finding

- **N1 — `AZStorageRootFromHome`'s 65 is a different 65. CONFIRMED.**
  `mt5/Include/AZ03/Ownership.mqh:67–83`: the comment states the
  root is "everything before the final 65 characters" and the code
  checks the 64 characters at `n-65..n-2` are hex and returns
  `StringSubstr(home,0,n-65)`. 64-hex + 1 separator = 65, and it
  has nothing to do with Common Files 65. Coincidence confirmed
  by reading the code, not by the shared number.
- **N2 — the 263 staging case is correct staging arithmetic.
  CONFIRMED.** `OperatingClock.mqh:2043` comment and
  `ServiceInputs.mqh:83` comment both describe final-name +
  `.tmp` staging reaching 263; my §1 re-derivation gives
  259 + 4 = 263. The code avoids it with short same-directory
  staging basenames (`a.tmp`, `b.tmp`, `h.tmp`, `stg.tmp`).
  It is not a claim that any destination is 263.
- **N3 — pre-ROUND16 "259 bound" text is superseded history.
  CONFIRMED.** The "permits 259" / "conservative 259 maximum"
  text lives in ROUND14/ROUND15-era documents (e.g.
  `round15-path-coalesce-review.md:11`, which describes the
  pre-ROUND16 state, and the ROUND14 clock-integration plan),
  while the ROUND16 P1P3 report records the change explicitly
  ("259 → 258 bound") and all current code, current tests, and
  ROUND16+ handoffs use 258. Leaving historical records unedited
  is correct; editing them would rewrite history. No action.
- **N4 — Loop over-counts only fail-closed. CONFIRMED, with one
  wording nit (not a finding).** The resolver strips *all*
  trailing separators from Common data; Loop does not strip.
  If Common data carried trailing separators, Loop's string
  would be longer than the resolved home by exactly the number
  of trailing separators, so Loop can only refuse earlier, never
  accept a path the store refuses. On the reporting machine
  (58 units, no trailing separator) it is exact. The report says
  "by a separator" (singular); strictly it is "by the number of
  trailing separators". The fail-closed direction — the only
  thing the verdict depends on — holds in either case, so this
  does not disturb the no-correction finding. Owner for any
  future alignment remains the Windows lane, only if a
  trailing-separator Common path is ever observed.
- **N5 — "Common 58" without the word "data" is unambiguous in
  context. CONFIRMED.** Spot-checked `ControllerCases.mqh:800`,
  `ServiceDeliveryCases.mqh:19`, `ClockIntegrationCases.mqh:132`,
  and the P1P3 Python tests: in each case the surrounding
  arithmetic uses 58 as Common data (58 + 7 + 108 = 173;
  58 + 7 + 105 = 170). No edit needed.
- **N6 — migration staged root adds `Files` but has no capacity
  arithmetic. CONFIRMED.** `src/az03_native/migration.py:667–690`
  builds `%ProgramData%\MetaQuotes\Terminal\Common\Files\AZ03-Native\<digest>`
  purely as a namespace identity check (leaf = digest, parent =
  `AZ03-Native`); it states no 258/256/259 figure and applies no
  capacity predicate. Not a hit.
- **N7 — Python/native drive-letter divergence. CONFIRMED as
  pre-existing and out of scope.** Verified above (`1:\` accepted
  by Python, refused by native's letter-drive requirement). It
  does not affect any `\Files\` arithmetic (real
  `TERMINAL_COMMONDATA_PATH` values are never such drives) and
  was already recorded with owner "next Python mirror worker".
  Not fixed here, correctly.
- **N8 — Python candidate-publish input convention is not a
  double prefix. CONFIRMED.** Traced the code path in §2:
  `proof_home_capacity` → `resolve_proof_home` returns absolute
  homes unchanged and resolves relative homes once. A caller
  passing an already-resolved absolute home gains no second
  `\Files\`.

### The ROUND17 65-vs-60 comparison — survival check

The only surviving statement of that comparison is
`round17-windows-validation.md:124–125`, which itself states the
initial progress message "was incorrect and corrected before
handoff". I searched the tree for the original progress message:
`receiving-progress.md` contains no 65/60/Common line at all, and
`round18-baseline-note.md` contains no 65-vs-60 comparison (its
only 65/60-adjacent hits are unrelated: a blob-prefix line and
the 3650 registry total). No other file states a Common-Files-65
vs threshold-60 comparison (my grep for `Common Files` lines
carrying a number, across `mt5/`, `src/`, `tests/`, `docs/`,
returned only definitional uses, the ROUND17 ledger's own
correction note, and this item's report/review). **The original
incorrect progress message is truly absent from the tree, and
the ledger's correction note must not be "corrected" again.**
The implementer's reasoning stands.

### Every ≤60/≤57 statement is a Common-data ceiling — CONFIRMED

Each statement I found is attached to a short-root (or, where
stated, long-root) fit in Common-data terms with the reporting
machine at 58: `ControllerCases.mqh:810` (short-root recovery,
"fits while Common is at most 60 units"),
`ClockIntegrationCases.mqh:401` (Timer short root, same ceiling),
`ServiceRuntimeCases.mqh:255` (services short root, same),
ROUND16 P1P3/P2P4/Task D documents ("Common + 198 ≤ 258, so the
short root fits while Common ≤ 60"; "short ≤ 60; long ≤ 57"),
ROUND17 handoff ("Timer positive fits only while Common ≤ 60;
services 43-root publication only while Common ≤ 57"), and the
ROUND18 Item 3 report. None compares 65 against 60.

## 4. My own targeted searches (search breadth)

Beyond reading the cited functions, I ran independent greps:

- **Double `\Files\` handling:** every `Files\\` addition in
  native/Python code is exactly three sites — resolver
  (`OperatingClock.mqh:106`), Loop (`Loop.mqh:410`), and the
  Python resolver (`service_contracts.py:2159`) — plus test
  expectations constructing a resolved path
  (`test_az03_native_path_bound_p1p3.py:117`) and the
  migration namespace path (N6). No site adds `\Files\` to an
  already-resolved home. Every `TERMINAL_COMMONDATA_PATH` use in
  native code is only `OperatingClock.mqh` (comments + resolver)
  and `Loop.mqh:410`, as the report claims.
- **`-7` / subtraction arithmetic:** no `StringLen(...) − 7` or
  `len(...) − 7` path-capacity subtraction exists anywhere in
  `mt5/` or `src/`/`tests/`; the only path-adjacent strip is the
  resolver's trailing-separator strip, which removes separator
  characters, not a `\Files\` deduction. The only `Files/`
  literal hits in tests are `tmp_path` fixture directories, not
  arithmetic.
- **`65` comparisons:** covered in §3 above; no missed hit.
- **Destination-length assertions in tests:** the machine-relative
  asserts are exactly as reported —
  `ClockIntegrationCases.mqh:406` (`StringLen(resolved)+86<=258`,
  short home 105), `:414` (long home 108, resolved = short + 3,
  `long_conf == (resolved+86<=258)`),
  `ServiceRuntimeCases.mqh:262,280` (same pattern for services),
  P1P3 Python tests (`:75–76` 172/258 accept vs 173/259 refuse;
  `:125–126`, `:290–291` reporting-machine 256/259 asserts).
  No assertion hard-codes a wrong destination or compares a
  Common-Files length against a Common-data ceiling.
- **Pad helpers:** `AZPathPadRelative`
  (`ClockProducerCases.mqh:123–135`) and Python `_pad_relative`
  grow a segment until the *resolver's own output* hits the
  target length; neither adds `\Files\` itself. Confirmed.
- **Scope plausibility:** my own scoped count (`.mqh`/`.mq5`/
  `.py`/`.md`/`.json`, excluding `.git`, `__pycache__`, `data/`,
  `.tmp/`) is **1,417** files versus the report's 1,416 — the
  difference of exactly one is the Item 5 report itself, which
  did not exist when the implementer counted. This corroborates,
  rather than undermines, the claimed search breadth. I did not
  reproduce the report's raw occurrence counts exactly (my
  line-based 258 count is 170 lines vs their 227 occurrences;
  occurrences exceed lines whenever a line carries the number
  twice), but my targeted, context-read greps above cover every
  category (a)–(d) and found no hit the implementer missed.

**No genuine hit missed by the implementer was found.** Had one
existed, the no-correction verdict would have failed; none did.

## 5. Scope: suites.json and file modifications

- `mt5/Tests/AZ03/suites.json` re-summed from the file: **22
  suites, total 3677** — clock_provisioning **81**,
  clock_integration **84**, services **357**, controller **334**,
  matching the tasked baseline exactly. Its mtime
  (2026-10-31 15:35 UTC) predates the Item 5 window, so Item 5
  did not touch it. No literal+1 update was required or made.
- **No code, test, or existing-doc edit by Item 5:** the only
  non-cache file created in the Item 5 window is the Item 5
  report itself (2026-10-31 16:16 UTC). The other files with
  mtimes in that window are `__pycache__` / `.pytest_cache` /
  `.ruff_cache` regeneration from the implementer's test runs —
  incidental build artifacts, not source, test, or document
  edits. The scope claim ("no file modified except the Item 5
  report") holds for all tracked content.

## 6. Independent re-runs (exact counts)

Run on this Linux machine (Python mirrors only, never native
evidence):

| File | Result |
| --- | ---: |
| `tests/test_az03_native_path_bound_p1p3.py` | 19 passed |
| `tests/test_az03_native_controller_recovery_p2p4.py` | 3 passed |
| `tests/test_az03_native_round18_item3.py` | 10 passed |
| `tests/test_az03_native_round18_item2.py` | 14 passed |
| **Total (combined run)** | **46 passed, 0 failed, 0 skipped** |

Per-file counts were verified by running each file separately
(19 / 3 / 10 / 14) and match the implementer's claim exactly;
the combined run also gives 46 passed in 0.35 s (the
implementer's 0.64 s is wall-clock only and immaterial).

Ruff on the path-relevant Python files
(`src/az03_native/service_contracts.py`,
`src/az03_native/clock_producer.py`,
`src/az03_native/clock_adoption.py`, plus the four test files):
**all checks passed**.

## 7. Findings

**None.** No Critical, Important, or Minor finding. The single
wording nit in N4 (Loop over-count is by the *number* of trailing
separators, not necessarily one) does not change any conclusion
and is recorded in §3 as an observation, not a finding. Because
there is no genuine arithmetic error, Item 5's "no correction"
conclusion does **not** block Item 6 — Item 6 may record Item 5
as complete with no correction owed.

## 8. Limitations and owners

1. **Native proof still missing (owner: Windows lane).** All
   path-bound native asserts (integration, services, controller,
   producer, provisioning) remain NOT RUN on this closure, and
   compilation is unproven here. Windows must compile, run the
   guarded serial native matrix, and record its Common data path
   length with every integration/services result.
2. **Machine-dependent ceilings (owner: Windows lane).** Short-root
   positives fit only while Common data ≤ 60 (long root ≤ 57);
   on a longer-Common machine they refuse fail-closed, which is
   reviewed behaviour, not a regression — but the Windows report
   must state the machine's Common length so a refusal is not
   misread as a defect.
3. **Loop separator over-count (owner: Windows lane, only if
   observed).** If a future machine ever reports
   `TERMINAL_COMMONDATA_PATH` with a trailing separator, Loop's
   direct check is stricter than the store boundary by that many
   units. No action unless observed; do not "fix" it blind to a
   native run.
4. **Known Python drive-letter divergence (owner: next Python
   mirror worker, per ROUND16 P1P3 review M1).** Not a
   path-arithmetic error and not fixed here.
5. **Historical 259-bound text (no owner, no action).**
   ROUND14/15 documents stating the old 259 bound are superseded
   history and were intentionally left unedited.

## 9. Handoff for the coordinator

- **Outcome:** Item 5 review is complete with verdict PASS.
  The implementer's no-correction finding is confirmed by
  independent re-derivation, source reading in both languages,
  targeted re-grepping, and re-running the focused Python set
  (46/0) plus Ruff (pass).
- **Nothing is blocked on Item 5.** Item 6 may treat Item 5 as
  complete with no correction owed. The next Windows checklist is
  unchanged: compile; guarded serial native matrix; observed
  counts/proof revalidation; P4 diagnostics; full Python; then
  any authorized installer/monitor work after the gates pass.
