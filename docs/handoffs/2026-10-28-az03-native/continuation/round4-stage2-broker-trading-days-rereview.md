# ROUND4 Stage 2 fix round — INDEPENDENT RE-REVIEW of broker_trading_days

Date: 2026-10-29. Reviewer role: independent re-review only. No source
file was edited by this re-review (the only file it adds is this
re-review itself). No push, PR, merge, Live enablement, MT5 migration
commit, cutover, Telegram send, evaluation order, or deletion of
halt/ledger records was performed. No native suite was run and no
skipped native test is marked PASS. The implementer report (including
its appended fix-round section) and the original review were read, but
none of their claims were trusted; every check below was re-derived
from the code, from tests and probes run by this reviewer, or both.

Report under review:
`docs/handoffs/2026-10-28-az03-native/continuation/round4-stage2-broker-trading-days-report.md`
(including its appended "fix round" section)

Original review under re-review:
`docs/handoffs/2026-10-28-az03-native/continuation/round4-stage2-broker-trading-days-review.md`
(verdict FAIL, blocking B1, plus I1/I2/I3)

Files re-reviewed (fix-round changes only):

- `mt5/Include/AZ03/BrokerSessions.mqh` — B1 only (line 144)
- `src/az03_native/broker_sessions.py` — I1 only (module docstring)
- `tests/test_az03_native_broker_sessions.py` — I3 only (two new tests
  plus `hashlib`/`Path` imports)

## Verdict: PASS — code-review scope only

All three original-review findings are resolved at code-review level:
B1 is fixed by correct arithmetic (verified independently, below);
I1 wording is narrowed in both the report and the adapter docstring
with no equivalent overstatement left in `certificate.py` or
`observe.py`; I3's two tests are present, passing, and genuinely
exercising the claimed branches (probed, not just run); I2's
deliberate no-change is acceptable pending Windows confirmation (see
§I2). Guards and fixed parameters re-verified unchanged.

**Scope of this PASS, stated plainly:** this is a code-review PASS,
not Stage 2 acceptance and not release certification. The Windows
lane for B1 is still owed — this VM has no PowerShell, MT5, or
MetaEditor, so no native code was compiled or run here and no native
result is claimed from Linux. Until the Windows lane drives
`AppendDay` for a session-less day, restarts, and calls `Recover`
over the collection containing it (see "Windows work still owed"),
Stage 2 must not be described as accepted end-to-end. That gate is
outstanding, but it is no longer a code defect: there is no remaining
blocking finding in the code or tests reviewed here.

Release certification is still pending. Live stays disabled.

## B1 — FIXED in code (verified independently); Windows Recover run still owed

File: `mt5/Include/AZ03/BrokerSessions.mqh`, `AZBrokerSessionsParse`,
line 144 (called from `Recover` at lines 330–331).

### Arithmetic, re-derived from the shipped bytes

`AZBrokerSessionsParse` searches for `"key":[` with
`StringFind(line, "\"" + key + "\":[")`. For a key of length L, with
`at` the index of the opening quote:

| Position | Character |
|---|---|
| `at` | `"` (opening quote) |
| `at+1 .. at+L` | the key |
| `at+L+1` | `"` (closing quote) |
| `at+L+2` | `:` |
| `at+L+3` | `[` |
| `at+L+4` | first character after `[` (`]` for an empty array, `{` otherwise) |

The shipped line is now `int pos=at+StringLen(key)+4;` with an inline
comment stating these positions. `+4` is correct: for `"key":[]` the
character at `pos` is `]`, so the line-145 empty-array check fires
and the function returns an empty list; for a non-empty array `pos`
points at the first `{`, so the existing loop is unchanged. The old
`+3` pointed AT `[`, making the `]` check dead code — the original
review's arithmetic was correct, and the fix corrects exactly that.

### Simulation (faithful transcription of the parse loop, `/tmp` only)

Run against both an empty first array and an empty second array:

- Offset `+3`: empty first array misdirects to the next array's object
  (it would then fail at `Recover`'s canonical-byte reconstruction —
  fail-closed, but never a successful recovery); empty second array
  fails outright with "session object missing". This matches the
  fix report's failure-mode description.
- Offset `+4`: empty first array → `[]`; non-empty array → its object;
  empty second array → `[]`. Correct in all three cases.

### Same-path check (both arrays, no other array field)

- `AZBrokerSessionsParse` is the ONLY array parser in this file
  (grep for other `+3` array offsets: none; grep for `":[` patterns:
  only the line-143 search string).
- It is called from `Recover` at lines 330–331 for BOTH
  `trade_sessions` and `quote_sessions`, so the single fix covers
  both arrays.
- The record carries no other array field: the only array-valued
  record fields are `trade_sessions` and `quote_sessions`
  (writer `Record`, lines ~215/221; adapter `_check_sessions`).
- No writer workaround was introduced: `SessionsJson` (line 188)
  still emits `"[]"` for session-less days, and `AppendDay` still
  accepts them (only the >8 bound is checked, lines 274–275);
  `SessionsValid` over an empty array loops zero times and returns
  true. End-to-end code argument for `Recover`: a session-less day
  written as `"trade_sessions":[]` now parses back to an empty list,
  and `Record` re-emits `"[]"` from it, so the canonical-byte
  reconstruction comparison in `Recover` can match — the loop that
  was previously unreachable for empty arrays is now reachable.
  This is a code-reading plus simulation argument, not a native run.

### Why this is enough for a code-review PASS, and what it is not

The defect was a single-character arithmetic error with a
fully determined correct value, the fix is exactly that value, and
the surrounding paths (both call sites, writer output, bounds,
canonical reconstruction) are unchanged and consistent with it.
Nothing about the fix depends on runtime behaviour that could
plausibly differ between the reading and the native runtime — except
the one thing that genuinely can only be confirmed natively: that
the shipped `.mqh` compiles and that `Recover` actually restores
chain position over a real session-less record in MT5. That
confirmation is owed (see below) and gates Stage 2 acceptance, but
it does not make the code fix itself doubtful. Marking this FAIL
until a Windows machine is available would conflate "unconfirmed in
the native runtime" with "defective in code"; the original review
itself drew that distinction (B1 as the defect, the Windows lane as
a separate acceptance condition).

## I1 — NARROWED, original claim superseded (verified)

- The superseding statement is present in the appended fix-round
  section of the report: only canonical-inconsistent tampering fails
  with a recomputed chain; a fully consistent re-write within
  tolerances is indistinguishable from genuine evidence under the
  documented authenticity limit.
- The narrowing is present in `src/az03_native/broker_sessions.py`:
  the session-canonicalization paragraph (module docstring, ~line 48)
  now states that a fully consistent re-write "within the coverage
  tolerances is indistinguishable from genuine evidence", and the
  "What this gate cannot prove" paragraph (~line 108) states the
  +900 s passes / +3600 s fails-only-on-tick-span distinction and
  that the shipped tamper test covers only the canonical-inconsistent
  case. No gate logic changed in this file (only the docstring).
- `certificate.py` and `observe.py` contain no equivalent
  overstatement: `certificate.py`'s broker passages describe the gate
  as pending when evidence is missing and failing when invalid, with
  no tamper-window claim; `observe.py`'s broker passages (module
  docstring ~lines 104–107, docstrings ~lines 441 and 487–489) state
  only that observation passes when calendar coverage AND broker
  session evidence both pass. `observe.py` line 113's generic
  "tampered" wording is general certify-input refusal language for
  all adapters, not the superseded broker-window claim, and was
  correctly left alone. The shipped tamper test was correctly not
  altered: it covers the canonical-inconsistent case and its name
  and assertion remain accurate for that case.

## I3 — BOTH TESTS ADDED, PASSING, AND NON-TRIVIAL (probed)

### (b) `test_accepted_setup_outside_both_sessions_fails` — genuine

- Fixture arithmetic checks out: day 1's trade window is
  BASE+3600 .. BASE+79200, day 2's is BASE+90000 .. BASE+165600
  (`two_trading_days`, trade `(3600, 79200)` on day starts BASE and
  BASE+86400). The setup at BASE+80100 is strictly between them:
  after day 1's end, before day 2's start, inside neither session.
- Assertions: gate `failed`, `trading_day_count == 2`,
  `accepted_setup_in_trading_day_count == 0`, and the reason
  "accepted setup is not inside a verified broker trading day" present
  in reasons.
- Sensitivity probe by this reviewer (test module's own builders,
  `/tmp` script, no source edits): the same two days with
  `complete_observe` (setup inside a session) → `passed`, 2 trading
  days, 1 setup in a trading day, no reasons; with the outside-setup
  builder → `failed`, 2 trading days, 0 setups in a trading day, and
  the reasons list is exactly
  `['accepted setup is not inside a verified broker trading day']`.
  The test therefore cannot pass trivially: it distinguishes the
  setup-position branch from a days-verification failure.
- Minor wording nit (not blocking): the fix report says the test
  asserts the gate "fails with exactly" that message; the test itself
  uses substring containment (`in reason for reason in reasons`).
  Substance holds — my probe shows the reasons list is exactly that
  single string for this case — but "exactly" describes the probe
  result, not the assertion form.

### (a) `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest` — genuine

- The test builds a full matching bundle (valid release manifest,
  frozen reference, Observe/migration/monitor identity agreement)
  and supplies NO `broker_sessions_root` and no caller flag, and
  asserts all five discriminating values: observation adapter
  `passed`, observation coverage `pending`, broker gate `pending`,
  broker adapter absent from bindings, `live_activation_allowed`
  false.
- The fixer's refinement is correct and important: a valid manifest
  alone does not reach this branch. `certificate.py` lines ~825–828
  show that a common-identity refusal overwrites the Observe (and
  migration/monitor) adapter status to `failed`; the branch at lines
  867–875 yields coverage `pending` only when the Observe adapter
  itself is `passed` and no broker result exists. Asserting the
  adapter `passed` therefore discriminates this branch from the
  empty-manifest tests' common-identity failure — the test cannot
  pass trivially on a refused bundle.
- The monkeypatch mechanism is sound for this test: `contracts.py`
  line 10 defines `SCHEMA` as the tree path and its functions read
  `SCHEMA` at call time (`SCHEMA.read_text()`), so patching the
  module attribute redirects the monitor path
  (`certificate` → `observe.evaluate_monitor` → `telemetry` →
  `contracts.read_committed_snapshot`) for the duration of this test
  only (pytest `monkeypatch` reverts it afterwards).

### (a) fetch-scope caveat — acceptable as a test-only read, recorded as outstanding

- The test reads `contracts/az03-native-v1.schema.json` and
  `.tmp/az03-native-reference-final/manifest.json` read-only from the
  sibling `HEAD` snapshot tree (`Path(__file__).resolve().parents[2]
  / "HEAD"`), monkeypatches only the schema path, and fails with an
  explicit fetch-scope message if those files are absent. It does not
  modify the `HEAD` tree: `find` over `~/workspace/az03/HEAD` and
  `~/workspace/az03/d769dc3` for files modified since 2026-10-29
  00:00 returned nothing, and the test performs only reads plus an
  in-memory patch.
- Assessment: acceptable as a test-only read for this review round,
  and it does NOT mask the tree fetch-scope gap — the gap is still
  visible in the same regression run (the 19 environmental failures,
  below) and is documented in the test's own docstring. But it is
  NOT acceptable as a permanent suite design: in a clean checkout
  (or after push, where no sibling `HEAD` tree exists) this test
  fails with a fetch-scope message even though the code is correct.
  Outstanding follow-up (non-blocking for code review, blocking for
  clean-tree reliance): bring the schema and frozen reference into
  this tree's proper fetch scope, or replace the sibling-tree read
  with a committed fixture. The gap itself remains outstanding, as
  the fixer honestly states.

## I2 — NO CODE CHANGE: acceptable pending Windows confirmation, not blocking

- Verified unchanged on both sides: `AZBrokerSessionCanonical`
  (`BrokerSessions.mqh` line 104) and `_canonical_session`
  (`broker_sessions.py` lines 161–162) both still apply
  "end <= start ⇒ end += 86400".
- The fix report documents the semantics and the fail-closed
  rationale (promotion exists for genuine overnight sessions; a
  zero-length window is indistinguishable from one by this rule
  alone; a promoted 24 h window still needs full quote coverage,
  Observe coverage, and tick span, and its end past the day boundary
  cannot be covered by a quote session starting at or after the day
  start). This matches the original review's probe P8 conclusion,
  which this re-review accepts as stated rather than re-probing a
  Python behaviour that was already established and is untouched by
  this round.
- Assessment: leaving it unchanged is the right call for a Linux
  code-review round. Tightening to "reject `raw_from == raw_to`
  outright" on a guess risks breaking genuine 24 h broker sessions
  if the broker does return equal endpoints; only the Windows lane
  against the real broker API can resolve that ambiguity. I2
  therefore does not block this PASS, but it remains an open
  Windows-lane follow-up: if the Windows lane confirms the broker
  never returns equal endpoints for a genuine 24 h session, both
  sides should reject `raw_from == raw_to` outright rather than
  promoting it.

## Guards and fixed parameters — re-verified

- `live_activation_allowed` is still exactly `status == "passed"`
  (`certificate.py:935`); the broker trigger is still only
  `"broker_sessions_root" in bundle` (`certificate.py:773`); no
  caller Boolean or day list is read.
- Controller Tester-only `EffectiveLive` guard untouched
  (`Controller.mqh`, requires `MQL_TESTER` and an `AZ03-Test/` root
  among its conditions); production `release_producer_unavailable`
  refusal intact (`Controller.mqh:389`, in
  `InstallActivationEvidence`).
- Fixed parameters spot-confirmed present and untouched by this
  round (which edits no strategy/risk file): TP `2.25` × risk distance
  (`Risk.mqh:50`, `Strategy.mqh:16`); structural buffer factor `.25`
  original ATR (`Strategy.mqh:16`); price risk capped at 100 USD
  (`Risk.mqh:38,43,80`); fees/swap/slippage handled separately from
  price risk by the existing risk code; manual orders require explicit
  bound confirmation (`ManualBE.mqh`, `Adopt`/`AZManualConsent`).
  Cross-check: the guard line numbers cited in the original review
  (`certificate.py:773/935`, `Controller.mqh:389`) still match this
  tree exactly, consistent with those files being untouched in the
  fix round. Per the task scope, Tasks 1–12 strategy logic (regional
  one-fill/new-structure locks, liquidity BE sequence, manual
  SLTP-only preserving TP/volume) was not re-audited here; nothing in
  the fix round touches those files.
- No private binding, credential, journal, or `.superpowers` content
  in any fix-round file (grep for `superpowers`/`password`/`api_key`/
  `secret` over the three changed files returned nothing; the test
  binding remains the synthetic fixture-broker / login 123 / NAS100 /
  magic 9713). Fixtures remain explicitly labelled TEST FIXTURE,
  including both new tests.

## Tests re-run by this reviewer (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between
runs (`/tmp` tmpfs 21% used — no false failures from a full tmpfs).

- New broker file alone
  (`tests/test_az03_native_broker_sessions.py`):
  **20 passed, 0 failed, 0 skipped.** Matches the fixer's claim
  (18 Stage 2 + 2 new I3 tests). The two new tests also pass in
  isolation (`-k` selection: 2 passed, 18 deselected).
- Regression — observe + certificate + observe_writer + broker:
  **112 passed, 19 failed, 1 skipped.** Matches the fixer's claim
  exactly. The +2 passes over the Stage 2 baseline (110) are exactly
  the two new tests; no new failure appeared.
- The 19 failures are all in `tests/test_az03_native_observe.py`
  (none in the broker, certificate, or observe_writer files). The
  sampled cause is the pre-existing environmental gap: e.g.
  `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json`, with the missing
  `contracts/` schema as the companion gap — both outside Stage 1's
  fetch scope, not code defects and not caused by this round. (One
  of the 19 is the pre-existing flag test
  `test_two_calendar_days_never_certify_broker_trading_days_from_flags`,
  which fails on the missing reference manifest before reaching the
  flag logic, as the original review already noted; it is not a
  Stage 2 regression.) This re-review did not byte-compare the
  failure list against the Stage 2 baseline, but counts, file
  distribution, and sampled cause all match the fixer's account.
- Scoped Ruff on the Python files changed in the fix round
  (`~/workspace/az03/.venv/bin/ruff check
  src/az03_native/broker_sessions.py
  tests/test_az03_native_broker_sessions.py`, ruff 0.17.3):
  **all checks passed.** (`certificate.py`/`observe.py` were not
  changed in this round, so they are out of the fix-round Ruff scope;
  the original review already ran all four files clean.)
- No native suite was run (no PowerShell/MT5/MetaEditor on this VM);
  no native result is claimed from Linux by this re-review.

## Remaining blockers: none in code or tests

No remaining blocking finding was found in the fix round. The items
below are outstanding gates/follow-ups, not new defects, and they
block Stage 2 acceptance or release claims — not this code-review
PASS.

## Windows work still owed for B1 (and Stage 2 generally)

1. Compile the temporary harness (`AZ03BrokerSessionsCheck.mq5`
   sketch in the `.mqh` header) with MetaEditor: 0 errors /
   0 warnings.
2. Drive `Configure`/`BeginDay`/`NoteTick`/`AppendDay` for a
   session-less day (weekend/holiday) against the bound symbol, then
   restart and call `Recover` over the collection containing it, and
   confirm chain position is restored and appending can continue.
   This is the specific B1 confirmation still owed.
3. Confirm the `SymbolInfoSession*` end-of-list convention used by
   `Collect` (first `false` return ends the list) against the real
   broker API.
4. Confirm whether the broker ever returns equal endpoints for a
   genuine 24 h session (I2 follow-up); if never, reject
   `raw_from == raw_to` outright on both sides instead of promoting.
5. Add a permanent committed native suite case for this writer, and
   re-freeze the native closure (the new `.mqh` changes the closure
   build hash) before any release claim.
6. Resolve the tree fetch-scope gap (schema + frozen reference) so
   the I3(a) test and the 19 environmental failures no longer depend
   on a sibling snapshot tree.

## Stage status (plain statements)

- This re-review wrote no source code, pushed nothing, and changed
  no guard, parameter, or gate. The only new file is this re-review.
- Stage 2 fix round: **PASS at code-review level** — B1 fixed, I1
  narrowed, I3 tests added and genuine, I2 acceptably deferred.
  Stage 2 is **not yet accepted end-to-end**: the Windows B1 Recover
  run and the other Windows items above are still owed.
- Release certification is still pending.
- Live stays disabled.
