# ROUND4 Stage 2 — broker_trading_days implementation report

Date: 2026-10-29. Stage: implement the broker_trading_days gate (Task 15's
main open code gap) on top of the Stage 1 verified tree at
`bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`. Work is local only: no push,
PR, merge, Live enablement, MT5 migration commit, cutover, Telegram send,
evaluation order, or deletion of halt/ledger records. No
`.superpowers/` content, private binding, credential, account journal,
or terminal file was copied into the tree or tests. All test evidence
in this stage is explicitly labelled TEST FIXTURE, never real Observe.

## Status (plain statements)

- broker_trading_days is **complete in code**: a native bounded
  symbol/session evidence producer, a Python verification adapter that
  recomputes (never trusts) the evidence, and real gate wiring in
  `certificate.py` so a certificate cannot pass on calendar coverage
  alone. All 18 new tests pass on Linux; scoped Ruff is clean.
- broker_trading_days is **not verified end-to-end**: the native
  producer was written on Linux with no PowerShell, no MT5, and no
  MetaEditor available (verified: `which powershell pwsh metaeditor`
  found none), so it is **not compiled and not run**, and **no native
  test is marked PASS from Linux**. The Windows lane below is still
  required before any native claim.
- Release certification is **still pending**. Live stays **disabled**.
- `live_activation_allowed` is still exactly `status == "passed"`.
  The Controller Tester-only EffectiveLive guard and the production
  `release_producer_unavailable` refusal were not touched, loosened,
  or removed in this round.

## Why this gate exists

A calendar-day heartbeat does NOT prove a trading day. The gate
therefore refuses, by construction: Mon-Fri/weekend guesses, caller
Booleans (`{"verified": true, ...}`), caller-supplied day lists,
machine UTC as broker time, and any evidence that is oversize, stale,
unbounded, sparse, gapped, or tampered. The existing regression test
`test_two_calendar_days_never_certify_broker_trading_days_from_flags`
still passes unchanged (its caller-flag bundle leaves the gate
pending), and no existing assertion was deleted or weakened.

## Design

### Broker-time source (no machine UTC, no invented API)

All epochs come from broker-observed values already available in the
native closure:

- `TimeTradeServer()` for the broker server clock (capture time and
  the day's server epoch input).
- `TimeToStruct` / `StructToTime` on a server epoch for the day's
  broker-local midnight (`day_start_server`), broker-local weekday
  (MQL5 `day_of_week`, 0 = Sunday), and broker-local date string.
- `SymbolInfoSessionTrade` / `SymbolInfoSessionQuote` for the bound
  symbol and that weekday — the broker's own session schedule.
- `SymbolInfoTick` for the day's first/last tick server epochs and
  tick count.
- The same S3 clock proof/map/expiry fields Observe records carry
  (expiry within 600 s after capture). No trading API and no
  WebRequest are used in the producer.

### Evidence format (native writer → Python adapter byte contract)

Directory `broker_sessions/`:

- `manifest.json` — schema `az03-broker-sessions-v1`, producer
  version `az03-broker-sessions-producer-v1`, binding
  (server/login/symbol/magic), build hash, config id/version,
  reference hash, migration commit identity (receipt SHA-256, commit
  sequence/generation — the same identity the Observe bundle carries).
- `manifest.commit.json` — `{"schema": 1, "sha256": <sha256 of
  manifest.json>}`.
- `records.jsonl` — one canonical JSON record per completed server
  day, chained like Observe records: `sha256` is SHA-256 of the
  canonical JSON of the record without `sha256`, `prev_sha256` is the
  previous record's hash (`"0" * 64` first). Canonical JSON means
  sorted keys, `,`/`:` separators, ASCII escaping — the native writer
  reuses Observe's `AZObserveString` escaper, and a committed test
  (`test_native_record_template_matches_python_canonical`) pins the
  native concatenation order and escaping against Python's canonical
  form, including a non-ASCII/newline config id.

One day record carries: `day_start_server`, `weekday`, `date`,
binding/build/config/reference/migration, `captured_server`,
`trade_sessions`, `quote_sessions`, `tick_first_server`,
`tick_last_server`, `tick_count`, clock proof/map/expiry,
`prev_sha256`, `sha256`. Each session is
`{index, raw_from, raw_to, start_server, end_server}` where the raw
values are the datetimes exactly as returned by the broker API and
the canonical epochs are the time-of-day of each raw value applied
to `day_start_server`, plus 86400 s on the end when the end would
otherwise not exceed the start (overnight session). Array position
IS the session index. `tick_first/last` are `null` with count `0`
when the writer saw no tick that day.

### Bounds (fail closed; enforced natively and re-enforced on read)

- At most 31 day records, at most 8 sessions per kind per day, at
  most 32×86400 s from first to last day start, at most 256 KiB of
  session records, at most 64 KiB of manifest, sessions at most
  86400 s long, day starts strictly increasing, sequences contiguous.
- A day record may only be finalized after its sessions end and at
  least 82800 s past its start (shortest broker-local day under a
  DST shift).
- Clock expiry within 600 s after capture, as with Observe records.
- Evidence must not be captured after the certification server epoch
  and must be certified within 90 days of its newest capture; older
  evidence is stale for certification.

### Verification algorithm (`evaluate_broker_sessions`)

1. Re-verify the session manifest/marker/chain (hashes, sequence,
   identity against `expected` and against the Observe manifest).
2. Re-verify the Observe chain itself and take its coverage points
   (`start`/`heartbeat`/`stop` epochs) and gap intervals (same gap
   extension as calendar-day coverage).
3. A day counts as a verified broker trading day only when ALL hold:
   at least one trade session; every trade session covered by the
   union of that day's quote sessions; every trade session covered
   by Observe points (first point within 1800 s of session start,
   last point within 1800 s of session end, no internal coverage gap
   larger than `2 * heartbeat_interval + 60` s, no Observe gap
   overlapping the session); broker ticks span the day's trade
   sessions (first tick within 1800 s of the first session start,
   last tick within 1800 s of the last session end, capped at the
   day boundary for an overnight session tail).
4. The gate passes only with at least 2 verified trading days AND
   at least 1 accepted setup whose server epoch lies inside a
   verified trading day's trade session window.
5. Tamper handling: session canonical epochs are recomputed from the
   raw broker values, and record hashes/chains are recomputed, so a
   record whose window, ticks, or clock was altered — even with a
   freshly recomputed hash chain — fails instead of being accepted.

### Certificate wiring (`certificate.py`)

- `broker_trading_days` was removed from `UNIMPLEMENTED` and given an
  explicit pending entry ("missing bound native broker/symbol
  trading-day/session evidence; calendar-day heartbeats do not prove
  trading days").
- The observation bundle accepts a new key, `broker_sessions_root`
  (a path, not a flag). The old caller-flag key `broker_trading_days`
  is ignored and leaves the gate pending.
- When `broker_sessions_root` is present, the adapter runs against
  the same expected identity and the same integer `now_server` as
  the clock gate; a non-integer `now_server` fails the broker gate.
  Its result is stored in
  `artifact_bindings["observation"]["adapters"]["broker_trading_days"]`.
- Observation gate semantics, preserving every existing test:
  observe passed + broker passed → observation **passed**;
  observe passed + broker absent → observation **pending** (calendar
  coverage alone can never pass it);
  observe passed + broker failed → observation **failed** with the
  broker reasons; observe failed → observation **failed** as before.
- `live_activation_allowed` remains `status == "passed"`, so a full
  certificate still needs every other gate (sources, reference,
  native suites, parity, migration, monitor, review, and now broker
  session evidence) to pass.

## Files changed (5; nothing else in the tree was modified)

- `src/az03_native/broker_sessions.py` (new) — the verification
  adapter described above; no Python producer is shipped, so no
  Python-built bundle can be mistaken for native evidence.
- `src/az03_native/certificate.py` — gate wiring above; docstring,
  import, `UNIMPLEMENTED`, coverage entry, observation-branch logic.
  The `live_activation_allowed` rule is untouched.
- `src/az03_native/observe.py` — docstrings only: the old "adapter
  is unavailable" text now points at `broker_sessions` and states
  that certification additionally requires it. No logic changed.
- `mt5/Include/AZ03/BrokerSessions.mqh` (new) — the native producer:
  `AZBrokerSessionCanonical`, `AZBrokerServerDay`,
  `AZBrokerSessionCollect`/`AZBrokerSessionQuery`,
  `AZBrokerSessionsParse`, and `CAZBrokerSessionsWriter`
  (`Configure`/`BeginDay`/`NoteTick`/`AppendDay`/`Recover`), mirroring
  the Observe writer's discipline (canonical bytes, chained hashes,
  immutable manifest, recover-never-repair, no trading API, no
  WebRequest). It joins the native closure automatically via the
  existing `mt5/Include/AZ03/*.mqh` enumeration, so the closure
  build hash changes and must be re-frozen (see Limits).
- `tests/test_az03_native_broker_sessions.py` (new) — 18 tests, all
  explicitly labelled TEST FIXTURE (see Tests).
- NOT changed: the 4 oversize Stage 1 vector files
  (`H1ExpectedVectors.mqh`, `IfvgExpectedVectors.mqh`,
  `OrderBlockExpectedVectors.mqh`, `StrategyExpectedVectors.mqh`)
  remain unverified-by-size-rule in this tree exactly as Stage 1 left
  them; `~/workspace/az03/d769dc3/` and `~/workspace/az03/HEAD/`
  were not touched; O1 was not moved (still informational only);
  fixed parameters (TP 2.25R, structural SL buffer
  max(tick, 0.25 original ATR), price risk near/not over planned
  100 USD at entry quote with fees/swap/slippage separate, regional
  one-fill/new-structure locks, liquidity BE only after a separate
  earlier close >1R then sweep/rejection over 6 contiguous candles
  with body >= 0.25 original ATR, manual orders explicit consent and
  SLTP only preserving TP/volume) are unchanged.

## Tests actually run (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between
runs (512 MiB tmpfs). `cryptography` was missing from this VM's venv
(as Stage 1 reported); version 50.0.2 was installed into that venv
only (outside the tree) so the Observe tests could import at all.
No PowerShell/MT5/MetaEditor exists on this VM, so no native suite
was run and no native result is claimed.

New tests — `tests/test_az03_native_broker_sessions.py`:
**18 passed, 0 failed.** Positive (2 trading days + setup in a
trading day pass); weekend with no sessions fails (0 trading days);
holiday with sessions but no ticks fails; sparse heartbeat hole
inside a session fails (1 of 2 days verified); Observe gap
overlapping a session fails; trade session outside quote sessions
fails; tampered session window fails even with a recomputed hash
chain (canonical-epoch mismatch); tampered tick span fails; stale
(91 days), future-capture, 32-day, 9-session, 40-day-span, and
300 KiB oversize evidence all fail; clock expiry at capture+601 s
fails; wrong-binding identity fails; Sunday weekday labels on real
session days still pass (labels never decide); overnight
22:00–02:00 session canonicalization passes; calendar-only (no
sessions root) and caller-flag bundles fail at the adapter;
certificate wiring: valid session evidence passes the broker gate
independently while overall status stays failed without a release
manifest (Live disabled), a caller flag leaves the broker gate
pending, tampered sessions fail the broker gate, and calendar
coverage alone cannot pass observation.

Regression — observe/certificate/writer/broker files together:
**110 passed, 19 failed, 1 skipped.** Baseline before this stage
for the same three pre-existing files was 92 passed / 19 failed /
1 skipped; the 18 new tests account for the +18, and the 19
failures are byte-identical pre-existing environmental failures
(missing `.tmp/az03-native-reference-final/manifest.json` and
missing `contracts/az03-native-v1.schema.json`, both outside Stage
1's fetch scope — not code defects, not caused by this stage).
No assertion was deleted or weakened.

Broader sweep — all 36 non-browser `test_az03_native_*.py` files
(send_exclusion excluded: it cannot even be collected here because
`test_h1_m5_structure` is outside the fetch scope):
**252 passed, 223 failed, 29 skipped, 17 errors.** Triage: failure
causes sampled across files are the same environmental gaps
(`contracts/` schema 278 mentions, `.tmp/` reference 53,
`powershell` 16, missing out-of-scope sibling modules); no failure
mentions `BrokerSessions` or `broker_sessions`, and only the four
files listed under Files changed import `certificate`/`observe`.
These failures are therefore pre-existing fetch-scope gaps, not
regressions from this stage — but they were NOT re-run against a
pristine tree (no pristine copy exists in this workspace), so that
attribution rests on cause sampling, stated here honestly.

Scoped Ruff on every Python file changed:
`ruff check src/az03_native/broker_sessions.py
src/az03_native/certificate.py src/az03_native/observe.py
tests/test_az03_native_broker_sessions.py` — **all checks passed**
(line-length 100, rules E/F/I/UP/B).

## Limits — what this gate cannot prove, and what remains

- Authenticity: the adapter verifies integrity, internal
  consistency, Observe coverage, and tick span of the supplied
  bundle. It cannot prove the bundle came from the real broker,
  because no verifier can distinguish faithfully recorded broker
  sessions from fabricated ones without an independent broker feed.
  Authenticity rests on the native lane running against the real
  bound broker account, with session identity equal to the
  Observe/migration/monitor identity.
- Holidays: a closure that removes sessions, removes ticks, or
  interrupts coverage fails here. A one-off holiday that the broker
  still reports as a normal weekly session AND that still shows
  ticks and heartbeats is indistinguishable from a trading day by
  this data alone — the adapter does not consult any hardcoded
  calendar, so it cannot detect that case, and it must not claim to.
- Weekday/date labels are not evidence (see Design): they are
  checked only for parseability and range. The trading-day verdict
  never uses them.
- Overnight sessions: the post-midnight tail of an overnight session
  is Observe-coverage verified and quote-coverage verified, but its
  tick span is only checked up to the day boundary (post-midnight
  ticks belong to the next day's accumulation by design).
- Restart: `Recover` restores chain position, not the in-progress
  day's tick accumulation; a day interrupted mid-accumulation is
  re-accumulated from the restart and may fail the tick-span check
  rather than inheriting pre-restart ticks (fail closed).
- Native side still required on Windows (no PASS claimed from
  Linux): compile the temporary harness below (0 errors /
  0 warnings); confirm the `SymbolInfoSession*` end-of-list
  convention used by `Collect` (first false return ends the list);
  drive `Configure`/`BeginDay`/`Collect`/`NoteTick`/`AppendDay`
  against the bound symbol in the Observe lane and run the Python
  adapter over the produced directory; then add a permanent
  committed native suite case for this writer (follow-up item —
  deliberately not done here, since suite wiring cannot be
  compile-checked on Linux).
- Re-freeze: the new `.mqh` changes the native closure, so the
  ROUND3 `source_hashes` / build hash no longer describe the current
  closure. Existing files' ROUND3 hashes are untouched (no existing
  native file was edited), but the closure as a whole must be
  re-frozen and re-verified before any release claim.
- Still pending after this stage (unchanged): genuine same-broker
  two full trading days + rollover + accepted setup from a real
  MT5 lane, production monitor/installation evidence, operator
  `committed_native` (user action in MT5 only), trusted final review
  and whole-branch independent review, and a real Telegram test only
  with separate permission.

## Windows compile/run invocation (exact, for the next lane)

1. Copy the native closure, including new
   `mt5/Include/AZ03/BrokerSessions.mqh`, into the terminal's
   `MQL5\Include\AZ03\` directory.
2. Create a TEMPORARY, UNCOMMITTED harness script on the Windows
   machine only, e.g.
   `MQL5\Scripts\AZ03BrokerSessionsCheck.mq5`, following the sketch
   in the `.mqh` header: it calls `AZBrokerServerDay` on
   `TimeTradeServer()`, `AZBrokerSessionCollect` for the bound
   symbol and weekday, configures `CAZBrokerSessionsWriter` with
   the bound binding/build/reference/config/migration identity,
   and drives `BeginDay` / `NoteTick` / `AppendDay` (AppendDay only
   after the day's sessions have ended, with the live service clock
   proof/map/expiry).
3. Compile with:
   `MetaEditor64.exe /portable /compile:"<terminal data>\MQL5\Scripts\AZ03BrokerSessionsCheck.mq5" /log:"<log path>"`
   (same flag style as `scripts/test_az03_mql5.ps1`).
4. Run the produced script in the bound terminal, then run
   `az03_native.broker_sessions.evaluate_broker_sessions` over the
   produced `broker_sessions/` directory together with the Observe
   root, and retain both directories as the certification bundle.

## Stage status (plain statements)

- This stage wrote code and tests locally only. No push, PR, merge,
  Live enablement, MT5 migration commit, cutover, Telegram send, or
  evaluation order was performed or authorized by this stage.
- Release certification is still pending.
- Live stays disabled.

---

# ROUND4 Stage 2 fix round — response to the independent review (verdict FAIL)

Date: 2026-10-29. This section is APPENDED only. The original report
above and the reviewer's file
(`round4-stage2-broker-trading-days-review.md`) are not rewritten and
the original claims below are not erased; where a claim is narrowed,
it is superseded explicitly here. Work is local only: no push, PR,
merge, Live enablement, MT5 migration commit, cutover, Telegram send,
evaluation order, or deletion of halt/ledger records. No
`.superpowers/` content, private binding, credential, account journal,
or terminal file was added. All test evidence remains explicitly
labelled TEST FIXTURE, never real Observe.

## Verification of the review before fixing

The reviewer's B1 arithmetic was re-derived from the shipped bytes,
not taken on trust, and it is correct. In
`mt5/Include/AZ03/BrokerSessions.mqh`, `AZBrokerSessionsParse`
(lines 140–148) searches for `"key":[`; the opening quote is at `at`,
the key occupies `at+1..at+len`, the closing quote is at
`at+len+1`, `:` at `at+len+2`, and `[` at `at+len+3`. The old
`pos = at + StringLen(key) + 3` therefore pointed AT `[`, not after
it, and the line-145 `]` check was dead code. A Python simulation of
the same offset logic confirms the failure mode: with `+3`, a
trailing empty array fails outright ("session object missing"), and
a leading empty array misdirects the search to the next `{` in the
line (the following array's object), which then fails at Recover's
canonical-byte reconstruction — fail-closed, but never a successful
recovery. No finding in the review was contradicted; one refinement
is recorded under I3(a) below.

## B1 (BLOCKING) — FIXED in code, Windows check still owed

- Fix: `mt5/Include/AZ03/BrokerSessions.mqh`, line 144, now
  `int pos=at+StringLen(key)+4;` with an inline comment stating the
  character positions. With `+4`, `pos` points after `[`: for
  `"key":[]` the character at `pos` is `]`, so the empty-array check
  returns an empty session list, and for a non-empty array `pos`
  points at the first `{`, so the loop is unchanged.
- Same-path check: `AZBrokerSessionsParse` is the ONLY array parser
  in this file, and it is called from `Recover` at lines 330–331 for
  BOTH `trade_sessions` and `quote_sessions`, so the single fix
  covers both arrays. A grep for other `+3` array offsets in the file
  found none, and the record carries no other array field. The
  writer's output is NOT changed: `SessionsJson` (line 188) still
  emits `"[]"` for session-less days, and `AppendDay` still accepts
  them (only the >8 bound is checked). `SessionsValid` over an empty
  array loops zero times and returns true, so a recovered
  session-less day is consistent end to end in code.
- Windows check still owed (this VM has no PowerShell, MT5, or
  MetaEditor, verified again by the Stage 2 environment, so no
  native code was compiled or run here and NO native test is marked
  PASS): on the Windows lane, compile the temporary harness and
  drive `AppendDay` for a session-less day, restart, and call
  `Recover` over the collection containing it; only that run can
  confirm the fix in the native runtime. Until then B1 is fixed by
  code reading plus the offset simulation above, not by a native
  run, and Stage 2 acceptance still depends on that lane plus the
  previously listed Windows items (end-of-list convention,
  permanent native suite case, closure re-freeze).

## I1 (wording, non-blocking) — NARROWED, original claim superseded

- SUPERSEDED original claim (report section "Verification
  algorithm", step 5, and the test summary): "a record whose window,
  ticks, or clock was altered — even with a freshly recomputed hash
  chain — fails instead of being accepted." That sentence is too
  broad and is superseded by the following, which is the claim that
  now stands: a record whose canonical epochs are INCONSISTENT with
  its raw broker values fails even with a freshly recomputed hash
  chain (this is what the shipped tamper test proves); a FULLY
  CONSISTENT re-write — raw values and canonical epochs moved
  together, hash chain recomputed — within the coverage tolerances
  is indistinguishable from genuine evidence. A consistent +900 s
  window shift passes; a +3600 s shift fails only on tick span, not
  on window authentication.
- This is inherent to the documented authenticity limit, not a new
  bypass: any fully consistent fabrication already passes by that
  limit, and a 900 s shift is a special case of it.
- Code wording changed to match: `src/az03_native/broker_sessions.py`
  module docstring (the session-canonicalization paragraph and the
  "What this gate cannot prove" paragraph) now states the narrowed
  claim and the +900 s / +3600 s distinction. No gate logic changed.
  The shipped tamper test name and assertion are accurate as they
  stand (they cover the canonical-inconsistent case) and were not
  altered. `certificate.py` and `observe.py` docstrings were checked
  and contain no equivalent overstatement, so they were not edited
  in this round.

## I3 (tests, non-blocking) — BOTH ADDED AND PASSING

- (a) `test_certify_observe_passed_broker_absent_is_pending_with_valid_manifest`
  (in `tests/test_az03_native_broker_sessions.py`): builds a valid
  release manifest and a full matching bundle (valid sources, frozen
  reference, Observe/migration/monitor identity agreement) and
  supplies NO `broker_sessions_root` and no caller flag. It asserts
  the observation adapter itself is `passed`, observation coverage is
  `pending`, the broker gate is `pending`, the broker adapter is
  absent from the bindings, and `live_activation_allowed` is false.
  Refinement to the review's phrasing, verified against
  `certificate.py` lines 862–890 and the common-identity block:
  a "valid manifest" alone is not sufficient for this branch — the
  branch is reached only when common identity does NOT refuse, which
  additionally requires Observe, migration, AND monitor all passed
  plus the frozen reference; the test therefore builds all of that,
  and its assertions distinguish the pending branch from the
  common-identity failure that the empty-manifest tests produce.
  Fetch-scope note (honest limitation, confined to this test): the
  bd34aee tree itself lacks `contracts/az03-native-v1.schema.json`
  and the `.tmp/az03-native-reference-final/` directory, without
  which the migration/monitor adapters cannot pass here. The test
  reads those two files read-only from the older snapshot tree next
  to this tree (it never modifies that tree) and monkeypatches only
  the contracts schema path for this test; if those snapshot files
  are absent it fails with an explicit fetch-scope message. This
  does NOT fix the fetch-scope gap in the tree, which is still
  recorded with the pre-existing environmental failures below.
- (b) `test_accepted_setup_outside_both_sessions_fails`: a TEST
  FIXTURE Observe bundle with two complete days whose only accepted
  setup falls at BASE + 80100 s — after day 1's session end
  (BASE + 79200) and before day 2's session start (BASE + 90000) —
  so it is inside neither session. It asserts the gate fails with
  exactly "accepted setup is not inside a verified broker trading
  day", while both days still verify (`trading_day_count == 2`) and
  `accepted_setup_in_trading_day_count == 0`.
- No assertion was deleted or weakened to get green.

## I2 (document, do NOT guess) — DISPOSITION: NO CODE CHANGE

- The equal-endpoint promotion is deliberately UNCHANGED on both
  sides: `AZBrokerSessionCanonical` in `BrokerSessions.mqh` and
  `_canonical_session` in `broker_sessions.py` both still apply
  "end <= start ⇒ end += 86400", so a session with
  `raw_from == raw_to` still becomes a 86400 s session instead of
  being rejected. No promotion, rejection, or canonicalization rule
  was edited on a guess.
- Semantics documented here: the promotion exists to carry genuine
  overnight sessions (end time-of-day earlier than start), and a
  zero-length window is indistinguishable from one by this rule
  alone. It is fail-closed in practice per the reviewer's probe,
  which this round accepts as stated (not re-probed natively, since
  no native runtime exists here): a promoted 24 h window still needs
  full quote coverage and Observe coverage over the whole window
  plus tick span, and its end past the day boundary cannot be
  covered by a quote session starting at or after the day start.
- Windows confirmation still needed before any tightening: the
  Windows lane must confirm whether the broker ever returns equal
  endpoints for a genuine 24 h session. If it confirms the broker
  never does, both sides should reject `raw_from == raw_to`
  outright rather than promoting it; that change is a follow-up for
  the Windows lane, not made here.

## Re-verification after the fixes (unchanged unless stated)

- The gate is still a real gate, not a flag: `certificate.py`
  line 773 still triggers the broker adapter only on a
  `broker_sessions_root` path; no caller Boolean or day list is
  read; `broker_sessions.py` still recomputes manifest/marker/chain,
  canonical epochs, coverage, and tick span from the files.
- Guards untouched (no file containing them was edited in this
  round): `live_activation_allowed` is still exactly
  `status == "passed"` (`certificate.py:935`); the Controller
  Tester-only `EffectiveLive` guard (requires `MQL_TESTER`,
  `AZ03-Test/` root, verified activation, and the other conditions)
  and the production `release_producer_unavailable` refusal
  (`Controller.mqh:389`, in `InstallActivationEvidence`) are intact.
- Fixed parameters unchanged: no strategy/risk file was edited;
  spot-confirmed present in the untouched code (TP `2.25` × risk
  distance, price risk capped at 100 USD, fees/swap/slippage handled
  separately).
- No private binding, credential, account journal, terminal file,
  or `.superpowers` content in any file changed in this round
  (grep for `superpowers`/`password`/`api_key`/`secret` over the
  changed files returned nothing; the test binding remains the
  synthetic fixture-broker / login 123 / NAS100 / magic 9713).
- Test fixtures remain explicitly labelled fixtures only: the broker
  test file's module docstring and every builder docstring carry
  TEST FIXTURE labelling, including the two new tests.

## Tests actually run (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned
between runs. No PowerShell/MT5/MetaEditor exists on this VM, so no
native suite was run and no native result is claimed.

- New broker file alone
  (`tests/test_az03_native_broker_sessions.py`):
  **20 passed, 0 failed** (18 Stage 2 tests + 2 new I3 tests).
- Regression — observe + certificate + observe_writer + broker:
  **112 passed, 19 failed, 1 skipped.** The 19 failures are the
  byte-identical pre-existing environmental set from the Stage 2
  baseline (110 passed / 19 failed / 1 skipped): missing
  `.tmp/az03-native-reference-final/manifest.json` and missing
  `contracts/az03-native-v1.schema.json`, both outside Stage 1's
  fetch scope. The +2 passes are exactly the two new tests; no new
  failure appeared and no failure mentions `BrokerSessions` or
  `broker_sessions`.
- Scoped Ruff on every Python file changed in this round
  (`ruff check src/az03_native/broker_sessions.py
  tests/test_az03_native_broker_sessions.py`): **all checks passed**.

## Files changed in this fix round (3 code/test files, plus this appended section)

- `mt5/Include/AZ03/BrokerSessions.mqh` — B1 only: line 144 offset
  `+3` → `+4` plus an explanatory comment. Writer output, bounds,
  and all other logic untouched.
- `src/az03_native/broker_sessions.py` — I1 only: module docstring
  wording narrowed (two paragraphs). No logic changed.
- `tests/test_az03_native_broker_sessions.py` — I3 only: two new
  tests plus `hashlib`/`Path` imports. No existing test altered.
- NOT changed in this round: `certificate.py`, `observe.py`,
  `Controller.mqh`, any strategy/risk file, the reviewer's review
  file, or the original report body above; `~/workspace/az03/d769dc3/`
  and `~/workspace/az03/HEAD/` were not modified (the HEAD snapshot
  files were only read by the new I3(a) test, as documented there).

## Fix-round status (plain statements)

- B1 is fixed in code; the Windows-lane Recover check over a
  session-less day is still owed before Stage 2 can be accepted.
- I1 wording is narrowed in the report (superseded above) and in the
  adapter docstring; I3 tests are added and passing; I2 is
  documented without a guessed code change.
- Release certification is still pending.
- Live stays disabled.
