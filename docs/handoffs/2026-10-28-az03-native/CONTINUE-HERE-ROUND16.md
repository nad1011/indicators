# ROUND16 — source completion after actual Windows validation

Start here, then read `continuation/round15-windows-validation.md` and
`continuation/round15-clock-authority-review.md`. The older original handoff
does not need to be reread. Repository branch: `feature/az03-native-mql5`.
Received base: `dcab4df71618034636cf2aff70a6bdca5b96b43a`.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.** No release certificate,
no actual Observe acceptance, no migration commit, no Live or Telegram enable.
This file is a local continuation record; its presence is not a push claim.

**User scope correction, 2026-10-31:** this Windows machine does review and
Windows/MT5 tests only. All further bug fixes and implementation belong to the
other machine. Existing code changes made before this correction are preserved
and identified below; no pending path/coalesce/namespace patch was applied.

## First priorities from actual Windows failures

Read `continuation/round15-path-coalesce-review.md` before implementation.

1. **Canonical artifact publication fails at259UTF16 units.** Five files in
   integration04 were actually renamed to63hex characters instead of64, at
   physical length258. Each truncated name equals the first63characters of
   the actual content SHA256. FileMove reported success; Timer replay correctly
   refused `operating_artifact_missing`. Relative native homes skip Writer's
   absolute-home preflight. Enforce a reviewed resolved physical-path bound at
   the store boundary, preserve full hash names, refuse before writes, invalidate
   failed configuration and verify canonical publication. Keep FILE_COMMON I/O
   relative. Add real258acceptance/259refusal, Unicode, no-publication and
   failed-reconfigure cases.
2. **Coalesce publishes a reconstructed digest instead of its committed one.**
   Producer Poll calls BuildRecords again AFTER CommitBatch advanced sequence
   and previous digest. Its300-step view maps all seconds correctly, but its
   proof digests differ from replay. In the three-record coalesce branch use
   the actual committed writer digest, captured before any further mutation.
   Preserve precommit coalesce sequence and failure behavior. The existing
   producer/replay exact-equality assertion is a real RED case.
3. **Positive Timer fixture cannot merely shorten its root.** Ownership only
   accepts the exact43character `AZ03-Test/<32hex>/` tester root. A different
   shorter root needs a reviewed tester-only namespace/retention change, keeping
   the complete nonce, strict isolation and unchanged production roots. Do not
   shorten the nonce or bypass path checks. Pair this positive-case decision
   with an explicit rejection of the original overlimit physical home.
4. **Controller runtime still fails7of332assertions.** Six failures affect
   rejection/management phase progress in two variants; another affects
   `clock_recovery_timer_accepts_operating_frame`. See the validation ledger.
   There was also an observed logging gap of about299seconds after
   `local_input_bound_directory`; execution later resumed and completed. The
   exact slow operation is unresolved, not a demonstrated infinite loop.
   Read `continuation/round15-controller-latency-review.md`; collect boundary
   diagnostics and compare standalone local-input versus full preceding-case
   order before proposing a fix. Do not infer a new Load algorithm bug: its
   source is unchanged across1fee133/dcab4df/current.

### Explicit WIP state of the path change

Before the scope correction, Python's pure proof_path_capacity helper and
PATH_CAPACITY_UNITS were changed from259to258, with a real RED then63focused
tests PASS. Native path/store code is still259and unchanged for this repair.
This is a partially implemented cross-language fix, NOT a completed contract
or final verified closure. Complete and review it on the other machine; do
not inherit the prior full-Python pass as validation of a later closure.

## What the Windows lane actually did

See the verification ledger for nonces, failures, repairs and accepted runs.
Initial native compile failed101errors/13warnings. The compiler/API/scope
repairs, runner selectors, native count accounting, strict evidence selector
checks, and unconfigured producer crash guard have been implemented. The
full local Python checkout passed2880tests/22skips on the final working source
(final03,151.82s); skipped native/Observe checks are not passes. All7selected
native suites describe the same final native source map:1088assertions,
12failures. Five suites passed707/0; integration49/5 and controller332/7 failed.
This is selected Windows regression evidence, not complete release acceptance.

Actual native execution exposed invalid test data that source review missed:
wrong clock binding, missing NY rows, future produced uptime, wrong coalesced
row count, an invalid marker-race setup, a half-open successor endpoint, and
an orphan mistakenly treated as committed recovery. These are corrected using
synthetic fixture evidence, not changed production guards. The real-time wait
must use bounded GetTickCount64 polling in this fixture: Strategy Tester Sleep
advances virtual time and caused a retained failed invocation.

There are still real implementation gaps. A native helper PASS cannot replace
the missing candidate/authority/production lifecycle code below.

## Work for the other machine: source, tests and independent review

The other machine has no Windows or MT5. Do all feasible implementation there;
label native assertions NOT RUN until this machine executes them. Use a full
Git checkout, including project config, schemas, legacy tests and vectors.
Do not describe a partial-fetch collection failure or an ignored test set as
a full Python pass. Do not return with the following items silently moved into
an "external gates only" category.

Follow the existing approved plan
`docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`
and its operating-clock specification. These are requirements to finish that
plan, not a different architecture or a permission to loosen authority.

### A. Resolve wire and lease contracts first

- [ ] Resolve absent optional-text native/Python sidecar compatibility with
  independent contract review. Native generated StateCodec and frozen reference
  bytes stay unchanged. Explicitly preserve/version old Python formats as
  necessary; add absent/present/nested/trailing-byte bidirectional vectors.
- [ ] Restore exact same-head committed lease equality, or obtain an explicit
  reviewed equivalent-lease contract. A genuine renewal grows the proof head;
  it does not justify a different lease against the same committed head.
  Test changed ID and changed proof fields, plus valid same-head reuse and
  actual renewal. Keep Controller post-commit checks strict.
- [ ] Correct the wrapped-head768 capacity decision and48h retained-byte
  estimate. Reported values are350unwrapped/817wrapped and983184128total;
  verify calculations from actual encodings. Test limits without deleting or
  pruning retained evidence. Do not change1GiB/record/batch limits to hide it.

### B. Finish bounded replay and restart

- [ ] Controller retains pending replay/cursor state across Timer calls. At
  most256new records, including uncached dependencies, may be verified in one
  Timer. Remove production full-prefix ResetAndVerify loops; PENDING blocks
  capability without installing state. Recheck quote/account/marker freshness
  at the eventual journal commit and mark accepted only after commit.
- [ ] Restore producer coverage/proof/coalescing view from its verified retained
  head at restart, in native and Python mirrors. Runtime anchors remain
  invalid until a fresh process/challenge pair. Preserve old mappings and the
  uncovered outage; never backfill it or revive an old pair.
- [ ] Add measured work-count, multi-batch, restart, skipped-head, coalescing,
  marker-change and failed-commit regression cases. Restart tests must publish
  a genuine producer frame and drive Timer, not only compare dictionaries.

### C. Finish native ceremony/export and the Python mirror

- [ ] Implement Panel candidate-request publication and native candidate
  validation using the real producer, immutable file store and replay cursor.
- [ ] Initial/recovery Confirm independently rechecks current binding, quote,
  full-flat positions AND orders, Observe/resolved state, unique offset,
  candidate expiry, challenge, historical/consumed mapping content and actual
  proof records. Do not accept caller summary digests as proof.
- [ ] Commit policy/trailer once, then export the already committed authority
  with its descriptor. Repair an interrupted export from committed journal
  state without another Confirm or a fabricated record.
- [ ] Service policy loading verifies that committed authority and exact
  descriptor/journal/binding/generation/policy/config/history links. An
  operator file with confirmed=true is insufficient. Absent, torn, foreign,
  stale and revoked exports must refuse before acquisition.
- [ ] Python Confirm requires complete bound account state, explicit lease,
  nonfuture monotonic time, runtime/source quote and real store replay. Missing
  positions/orders/resolved fields cannot default to safe. Recompute consumed
  mapping partitions. Keep native and Python refusal semantics aligned.
- [ ] Test real request/store/Confirm/export/load paths, crashes before/after
  commit/export, and replayed or forged candidates. The current synthetic
  caller-retained successor fixture only tests a replay refusal branch; it is
  not a genuine journal-authorized recovery test.

### D. Return requirements

- [ ] Independent reviews with every Important/Critical finding resolved or
  explicitly returned OPEN. No blanket PASS WITH LIMITATIONS may hide an
  unimplemented authorization path.
- [ ] Full Python and scoped project Ruff results with exact commands. Report
  all skips and failures. Preserve previous failed evidence and old reports.
- [ ] Native selectors/counts match actual code, including the single common
  runtime-build assertion. Add fixtures for real mechanisms; do not replace
  integration assertions with hand-built summaries or weaker expectations.
- [ ] Provide a cohesive commit/diff and a source-freeze inventory. No private
  bindings, journal/ledger contents, account data, credentials, keys, binaries
  or local .tmp output in a source handoff.
- [ ] If source work is complete and reviewed, report
  IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING. Otherwise retain
  CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING with a specific remaining list.
  Neither status means release-ready.

## What necessarily remains on this Windows machine

After the final source return, this machine only reviews and executes fresh
guarded Windows/MT5 tests, including actual EA/service compilation and evidence
validation. It does not implement or repair the returned source. Old accepted
runs describe their exact source snapshots, not arbitrary later closures.

Only after implementation is complete can the actual installer/monitor,
operator configuration/candidate Confirm, migration Import/Commit producing
`committed_native`, and real Observe begin. Real Observe requires at least two
complete broker trading days, a rollover and an accepted setup on the final
identity. Then independent trust C1-C8, final review/freeze/certification and
the user's separate Live decision remain. No source-only machine can satisfy
those gates. Telegram stays disabled without separate authorization.

Risk remains USD1000 price loss, 1% of original USD100000, costs additional.
Preserve TP2.25R, structural SL, liquidity sweep/rejection BE, regional locks,
multiple positions, daily3%, floor90000, buffer200 and aggregate guards.
Never use an Astra model. No new financial research, Pine edit, guessed DST,
deleted private continuity, pruning, production attach or trade is authorized
by this handoff.
