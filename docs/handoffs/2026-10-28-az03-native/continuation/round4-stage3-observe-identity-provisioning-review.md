# ROUND4 Stage 3 — INDEPENDENT REVIEW of native Observe integration + common-identity certificate + operator provisioning

Date: 2026-10-29. Reviewer role: independent review only. No source
file was edited by this review (the only file it adds is this review
itself). No push, PR, merge, Live enablement, AlgoTrading, production
EA install/attach, MT5 migration commit, cutover, Telegram send,
evaluation order, demo/evaluation ownership mixing, or deletion of
halt/ledger records was performed. No native suite was run and no
skipped native test is marked PASS. The implementer report, the Stage 2
reports and re-review, and `CONTINUE-HERE-ROUND3.md` were read, but
none of their claims were trusted; every check below was re-derived
from the code, from tests and probes run by this reviewer, or both.

Report under review:
`docs/handoffs/2026-10-28-az03-native/continuation/round4-stage3-observe-identity-provisioning-report.md`
Base: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`, working tree
`~/workspace/az03/bd34aee/`. The other trees
(`~/workspace/az03/d769dc3/`, `~/workspace/az03/HEAD/`) were not
touched. The implementer report and earlier reports were not edited.

## Verdict: PASS — code-review scope only

F1 and F2 are both real defects/gaps and both fixes are correct,
including the across-reopen case for F1 and the no-target fallback
for F2. The provisioning documentation is correct, complete in
substance (one minor command-block gap, I6), and safe: no step
instructs a script to auto-commit migration, cut over, delete
halt/ledger, close orders, or enable Live. Guards and fixed
parameters are untouched. The implementer's test counts reproduce
exactly on re-run, including the failure-cause attribution.

**Scope of this PASS, stated plainly:** this is a code-review PASS,
not Stage 3 acceptance end-to-end and not release certification.
No native code was compiled or run on this VM (no PowerShell, MT5,
or MetaEditor), so the native side of every contract point below is
a code-reading argument, exactly as the implementer states. The
Windows lane in §7 still gates any release claim. The important
findings I1–I5 are documentation-precision issues in the
implementer's contract table, not code defects in the Stage 3
changes: no real native chain is misjudged by any of them, and none
lets a certificate gate pass on real evidence that should fail.
They must be corrected in the record (or explicitly carried as
disclosed verifier leniencies) before the table is quoted as the
contract, but they do not block this PASS.

Release certification is still pending. Live stays disabled.

## 1. F1 — duplicate accepted-setup identity: REAL, FIXED correctly

### The mismatch was real

- Native writer: `mt5/Include/AZ03/Observe.mqh:282`
  `AcceptedSetup()` returns the existing annotation for a seen id
  (`Seen(id) || Append(...)`, with `Seen()` at `:171`); it never
  emits a second record for the same setup.
- Native recovery: `Observe.mqh:211-212` refuses an
  `accepted_setup` record whose id is empty or already seen
  (`observe_session: accepted setup identity missing or duplicate`).
- Python before this stage: `_verify_chain()` tracked no setup ids
  and `ObserveProducer` tracked none, so a Python-built chain with
  a recomputed hash chain and a duplicated `setup_id` passed Python
  verification and would then be refused by the native lane. That
  is a genuine cross-language mismatch, as claimed.

### The fix is correct, including across reopen

- `src/az03_native/observe.py:407-411` (`_verify_chain`): setup
  ids are tracked across the whole chain and a duplicate raises
  `observe accepted setup identity is duplicated`, before the
  session-machine branch — so a hostile hand-built duplicate fails
  verification regardless of session state.
- `src/az03_native/observe.py:1069-1070` (`_append`): a duplicate
  raises before any write (the record is built and
  `_record_fields`-checked only after this check, and the file
  write happens after that), so a refused duplicate leaves no
  partial record.
- `src/az03_native/observe.py:994-996` (`open()`): setup ids are
  reloaded from every `accepted_setup` record in the preserved
  chain, so a duplicate from before a restart is refused after
  reopen. `resume()` (line 1141) does not clear or reload the set,
  which is correct: `open()` already loaded the full history and
  `resume()` only appends.
- `src/az03_native/observe.py:922,1095`: `create()` starts with an
  empty set and each appended setup is added, so the in-session
  case is covered too.
- Tests are genuine, not tautological: the hand-built-duplicate
  test recomputes the hash chain and still fails with a
  `duplicated` reason, proving the verifier rule (not just the
  producer rule) does the work; the reopen test stops, reopens,
  resumes, and then hits the refusal. All 3 F1 tests pass in my
  re-run (§6).
- One precision note (not a defect): native duplicate handling is
  silent idempotent success (after a `Pump()` that may itself
  append heartbeat/rollover/gap records), while the Python
  producer raises. That is an API-behaviour difference, not a
  chain-format mismatch: the native writer never emits a duplicate
  record, and the Python verifier now refuses one. No chain the
  native writer can emit is affected.

## 2. F2 — broker leg anchored to the release target: REAL, FIXED correctly

### The gap was real

Before this stage, `certify()` anchored Observe, migration, and
monitor actuals to the retained release target but never touched
`broker_result` in the common-identity block, so a bundle whose
Observe/sessions agreed with caller `expected` but differed from
the target failed overall through the other legs while
`broker_trading_days` still reported "passed". The overall outcome
was already safe (`live_activation_allowed` false), but the gate's
own status was misleading, as claimed.

### The fix is correct

- `src/az03_native/certificate.py:795`: `target` is initialized
  to `None` before the common-identity block, so the post-block
  check cannot read a stale target from an earlier path.
- `src/az03_native/certificate.py:801`: `target` is assigned only
  after sources/reference pass and the target artifact parses; if
  `_observation_identity()` raises, `target` stays `None` (no
  partial assignment), and the broker check below is correctly
  skipped.
- `src/az03_native/certificate.py:852-860`: a passing
  `broker_result` whose binding/build/config/reference differs
  from an available target is failed with
  `common identity refused: broker session identity differs from
  retained release target`. The check runs after the
  common-identity try/except and before gate assignment, so the
  failed broker status propagates to both the adapter record and
  the `broker_trading_days` coverage gate (verified in the test:
  adapter status `failed`, coverage status `failed`, coverage
  reason contains `common identity refused`, overall `failed`,
  Live not allowed).
- No false positive for a matching broker leg: if the broker
  identity equals the target on all target fields, the projection
  comparison is equal and the check is a no-op. If
  Observe/migration/monitor all pass, their own check already
  forces `expected == target`, so a passing broker result matches
  by construction — the check bites only in the refusal path, as
  the implementer states.
- Fail-closed on malformed details: a passed broker result with a
  missing/empty `details.identity` projects to all-`None` and
  therefore differs from any real target and fails, rather than
  passing by default.
- The no-target fallback preserves Stage 2 semantics, as claimed:
  when no valid release manifest/target exists at all, `target`
  stays `None`, the broker adapter result stands on its own, and
  the overall certificate still fails/pends on the missing/invalid
  release evidence. I verified this branch by code reading (the
  Stage 2 test
  `test_certify_broker_gate_passes_independently_but_overall_still_fails`
  still passes in my regression re-run — it is inside the 117
  passes, and no failure in the run mentions broker identity).
- The F2 test genuinely exercises the anchoring: the
  `common identity refused` reason in the cfg-2 case can only be
  appended by the post-block check, which only runs when the
  broker result was `passed` at that point — so the test proves
  the adapter passed internally and the gate failed only on
  target anchoring, not on some unrelated adapter failure.
- Disclosure carried forward (I5, not blocking): the target
  artifact schema (`certificate.py:269-271`) carries only
  binding/build/reference/config — no migration field — so the
  F2 projection covers those five fields only. Broker migration
  identity remains bound to caller `expected` by the adapter
  itself (`broker_sessions.py:397-405`), not to the target.
  There is no target migration value to contradict, so this is a
  schema limit to disclose, not a bypass: a broker bundle that
  disagrees with `expected` on migration still fails at the
  adapter level.

## 3. Observe integration contract — point-by-point re-check

"Match" below means the native bytes satisfy the Python verifier
as written; §5 lists where the implementer's table overstates
that as full native/Python equivalence.

- Canonical JSON: MATCH for the tested alphabet. Native
  `AZObserveString` (`Observe.mqh:7`) and Python `_canonical`
  (`observe.py:154`, `json.dumps` with `sort_keys`,
  `separators=(",", ":")`, `ensure_ascii=True`) agree on short
  escapes, `\uXXXX` for controls/other non-ASCII, and UTF-16
  surrogate pairs (MQL iterates UTF-16 code units; Python
  `ensure_ascii` emits surrogate pairs for astral characters,
  and escapes DEL as `\u007f` exactly as the native `c>126`
  branch does). Field order is alphabetical on every native
  object (`Manifest` `:78`, `Record` `:84`, binding `:74`,
  migration `:77`).
- Manifest/marker publication order: MATCH. Native `Open()`
  (`:232`) writes manifest, then marker, then appends `start`;
  Python `_write_manifest` writes manifest, marker, then creates
  the records file before the first append. A crash between
  manifest and marker fails closed on both sides (marker
  mismatch), not silently accepted.
- Record SHA chain: MATCH. Native `Append()` (`:174`) digests
  the body then appends the record carrying the digest;
  `m_sequence`/`m_previous` advance only on durable append.
  Python `_verify_chain` (`:314`) checks contiguity from 1,
  `prev_sha256` linkage, and digest over the canonical body.
- Generation restart: MATCH. Native `Open()` appends a
  `restart_unclosed` gap unless the last kind is `stop` or `gap`,
  then a restarted `start`; Python `resume()` (`:1141`) applies
  the same rule. Clean restart appends only the restarted start
  on both sides.
- Trailing-gap recovery: MATCH (native side via `Open()`).
  Native `Open()` appends the restarted `start` directly after a
  trailing gap; Python `_requires_resume` + `_complete_days`
  (`:1001`) extends the outage through the first following
  coverage record. The native instance has no separate `Resume`
  entry point — restart goes through `Open()` after
  `Configure()`, which is the Controller's restart path — and
  the implementer correctly notes this rather than claiming a
  `Resume` method exists.
- Gap shape/anchoring: MATCH on the audited paths. Native
  `Recover()` (`:185`) enforces anchoring to the previous epoch,
  `gap_to == epoch`, non-empty reason, and the session machine;
  Python `_record_fields` additionally enforces
  `gap_from < gap_to`. Native `Append()` enforces the same
  inequality indirectly (`gap_from >= epoch` refused).
- Rollover: EMISSION stricter on the native side, VERIFIER
  count-only on both sides (see I2). Native `Pump()` (`:262`)
  computes `rollover = !gap && now/86400 == prior/86400+1`, so a
  gap-crossed boundary yields no rollover and that window must
  wait for a later clean boundary. That emission claim is
  correct. But native `Recover()` does not check that a
  `rollover` record sits on a day boundary or follows an
  adjacent day — it checks session, clock window, and canonical
  bytes only — and Python `evaluate_observe` only counts
  rollovers. So "native stricter, fail-closed" must not be read
  as verifier strictness (I2).
- Heartbeat cadence vs coverage tolerance: MATCH only at the
  native interval (see I1). Native manifest hardcodes 60 s
  (`Observe.mqh:81`) and gaps after >180 s silence
  (`Pump()` `:262`); Python's max-gap formula
  `2*interval+60` gives 180 s at interval 60, so a 180 s spacing
  passes on both sides and 181 s gaps on both sides — at
  interval 60.
- Accepted setup: MATCH on idempotency (F1); Controller gates
  are not producer rules (see I3). Native `AcceptedSetup()`
  (`:282`) requires the committed event with
  `server_msc == account.server_epoch*1000`; the fresh-close
  window (15 s) and startup cutoff live in the Controller caller
  (`Controller.mqh:260-266`: `eligible` requires
  `bar.server_close > startup_server` and
  `utc - close <= 15`), not in `AcceptedSetup()` itself.
  `Controller.mqh:266` is the only caller.
- Stop: MATCH on the chain, with the documented G6 difference.
  Native `Stop()` goes through `Pump()` (so a late stop is
  preceded by gap+heartbeat); Python `stop()` appends the stop
  directly. Native `Recover()` accepts both shapes and Python's
  coverage point-gap check still fails a day whose stop follows
  an over-tolerance silence, so this emission difference has no
  coverage safety impact (see also I4 note on freeze).
- Archived migration receipt: MATCH as claimed. Native
  `Identity()` (`:113`) creates the archive once from the
  current receipt, then requires archive/current static identity
  agreement and marker match on every later run; a changed
  archive refuses. Python `evaluate_migration()` applies the
  archived/current static-identity and retained-journal checks.
- Config/build/reference/provenance BEFORE file creation:
  MATCH with one nuance the implementer states correctly:
  `Gate()` (`:142`) runs before `Open()` creates anything, and
  `Gate()` calls `Identity()` (archive) before `Open()` writes
  the manifest. So the archive files themselves are created by
  `Identity()` after all Gate checks pass, not before them;
  `Gate()` itself only creates the directory
  (`FolderCreate`). No evidence file is created before the
  Gate checks pass.
- Immutable receipt identity on restart: MATCH. `Identity()`
  refuses once set (`identity != m_identity`), and `Recover()`
  requires manifest bytes to equal `Manifest(m_started)` built
  from the current Gate identity, so a changed config/build/
  reference/migration archive refuses recovery.
- Clock evidence per record: MATCH with the shared G3
  limitation. Native `Recover()` refuses `expires <= epoch` or
  `expires > epoch + 600`, exactly like Python `_check_clock()`;
  native `Gate()` binds the live snapshot strongly
  (`AZServiceClock`: exact map bytes, trusted source
  `cloudflare_trace+google_generate_204`/`az03-clock-v1`, 600 s
  TTL).
- No machine UTC inference: MATCH. Native `Gate()` fails
  without a bound service clock and broker snapshot; Python uses
  server epochs throughout.
- Uncertain-append freeze: MATCH on the native side and on the
  verifier side, overstated for the Python producer (see I4).
  Native `Append()` sets `m_failed` on any uncertain write,
  `Pump()` refuses while failed, and `Recover()` refuses any
  canonical/chain mismatch without repair.

## 4. Documented-but-not-patched native items — assessment

- G1 — `Append()` has no session-state check: ACCEPTABLE as
  documented, audit verified. `Append()` is private
  (`Observe.mqh:174`); its only callers are `Open()` (gap+start
  at `:239-240`, initial start at `:246`), `Pump()` (gap at
  `:272`, heartbeat/rollover at `:277-278`), `AcceptedSetup()`
  (`:289`, after a successful `Pump()`), and `Stop()` (`:295`,
  after a successful `Pump()`). `Pump()` refuses once stopped
  (`m_kind == "stop"`), refuses backwards epochs, and fails
  without appending a gap when a suspended pump has no positive
  interval; `Open()` only appends the session transitions its
  own restart rule requires. I found no reachable violation
  through the current callers. This remains defence-in-depth
  debt and a discipline constraint for any future caller — the
  implementer is right not to patch uncompiled native code
  blindly on Linux — but it is not a live mismatch.
- G2 — broker writer `Configure()` trusts caller identity
  strings: ACCEPTABLE as documented. `BrokerSessions.mqh`
  `Configure()` length-checks binding/migration but does not
  validate shape, unlike the Observe writer whose binding comes
  from validated owned state. The Python adapter refuses
  malformed binding/migration, so certification stays
  fail-closed; the native fix belongs with the production
  driver, with a compile check (see §7).
- G3 — proof/map ids are unverified references on both sides:
  ACCEPTABLE as a disclosed shared limitation, not a
  native/Python mismatch. Closing it needs a per-record proof
  binding design (Stage 4 scope), not a unilateral patch.
- G4 — Stage 2 I2 equal-endpoint promotion carried over:
  ACCEPTABLE pending Windows confirmation, as the Stage 2
  re-review already ruled. `AZBrokerSessionCanonical`
  (`BrokerSessions.mqh`, `end <= start ⇒ end += 86400`) and
  Python `_canonical_session` still agree. Only the Windows
  lane against the real broker API can resolve whether equal
  endpoints ever denote a genuine 24 h session.
- G5 — no direct Observe age gate: ACCEPTABLE for Stage 3
  scope, with an approximation to carry forward. The
  implementer's rationale — broker 90-day capture window plus
  session overlap bounds Observe points to roughly the same
  window — is approximate, not proven: the broker adapter
  bounds `captured_server` age (`now_server - max(captured)`,
  90 days), but `AppendDay` bounds capture only from below
  (`captured >= day_start + 82800`), not the age of `day_start`
  itself, so an old session day finalized recently is not
  excluded by that argument alone. The residual safety is that
  a stale-but-valid Observe chain still cannot pass
  certification without fresh monitor/clock/calendar/review
  legs, and without broker evidence the observation gate stays
  pending. Stage 3 did not change this design, so it does not
  block Stage 3, but the Windows/certification lane should not
  quote the G5 rationale as a proof of Observe freshness.
- G6 — native `Stop()` on an unstarted writer is a silent
  no-op: ACCEPTABLE, verified against the caller. `Observe.mqh:291`
  (`if (!m_ready) return true;`) differs from the Python
  producer, which refuses a stop before start. The only caller
  is `Controller.mqh:555` `Shutdown()`, which guards on
  `m_initialized`, ownership held, and not poisoned, ignores
  the `Stop()` result, and is documented to leave an unclosed
  session when fresh evidence is absent. "No collection ever
  started, nothing to close" is the correct shutdown outcome;
  changing it would risk the shutdown path for no safety gain.

## 5. Important findings (documentation precision, not blocking)

- I1 — Heartbeat interval: the table's "MATCH" is true only at
  interval 60. Native `Manifest()` hardcodes
  `heartbeat_interval_seconds: 60` (`Observe.mqh:81`), while
  Python `_verify_chain` accepts 60..3600 (`observe.py:359-361`)
  and `ObserveProducer.create` defaults to 300 (`:939`).
  Probing confirms the direction: a Python chain built with
  interval 900 verifies in Python (my probe: start, off-boundary
  rollover, heartbeat, stop all verify), yet native `Recover()`
  would refuse its manifest because `Manifest(m_started)`
  reconstructs interval 60 exactly. Existing broker fixtures
  deliberately use 900 (`test_az03_native_broker_sessions.py:47,62,79,541`),
  so pinning the verifier to 60 would be a contract change
  with test fallout, not a Stage 3 fix — but the table must not
  present the range as native parity. Correct statement: real
  native chains (always 60) pass both sides; Python accepts a
  wider interval family that native `Recover()` would refuse.
  This is the same class of direction as F1 (Python-lenient),
  lower severity because it cannot misjudge a real native chain.
- I2 — Rollover: "native stricter, fail-closed" describes
  emission only. Native `Recover()` accepts a rollover record at
  any epoch (session + clock + canonical checks only), and
  Python `evaluate_observe` counts rollovers without requiring
  one at a day boundary, inside a covered day, or adjacent to
  the previous day. My probe confirms a rollover at
  `BASE+100` (not a boundary) verifies in Python. A spurious
  rollover therefore satisfies the "at least 1 rollover" gate
  on both verifier sides for a recomputed chain — within the
  already-disclosed authenticity limit for fully consistent
  rewrites, but the table should say the rollover gate is
  count-only on both sides rather than implying verifier
  strictness from emission strictness.
- I3 — Accepted-setup row bundles Controller gates into a
  producer "MATCH". The Python producer enforces neither the
  committed `setup_selected` event nor the Controller's 15 s
  fresh-close window nor the startup cutoff; those live in
  `Controller.mqh:260-266` and in native `AcceptedSetup()`'s
  event check, and no chain byte can prove them. The row is
  correct about idempotency (F1) but should attribute the
  event/window/startup conditions to the Controller lane, not
  to the Python producer.
- I4 — Uncertain-append freeze: the Python producer has no
  `m_failed` equivalent. Native `Append()` freezes the writer;
  the Python producer's `_append` propagates a write exception
  but could be retried on the next call, while the Python
  verifier (not the producer) refuses a tampered chain. The
  table row should say "native freeze + verifier refusal" rather
  than implying the Python producer freezes too. The producer
  is fixture-only, so this is wording, not a safety defect.
- I5 — F2 scope (see §2): broker migration identity is
  adapter-bound to caller `expected`, not target-bound, because
  the target schema carries no migration field. Disclose it
  alongside F2; it is not a bypass.
- I6 — Provisioning Step 3 lacks its own `-Apply` command
  block. The section states in prose that `-Apply`
  additionally requires `-OwnershipHome` and matching
  committed-native evidence, but the only command block under
  Step 3 is the no-install monitor inspection command; the
  operator must combine the earlier dashboard section's
  preview command with the prose `-Apply` requirement. Minor
  completeness gap: add the explicit Step 3 `-Apply` command
  (with `-TelemetryRoot`, `-BindingConfig`, `-OwnershipHome`)
  in a follow-up doc edit. Also minor: Step 0's verification
  quote is truncated — the script actually prints
  `Preview only: no files changed. Observe; ownership and
  AlgoTrading unchanged.` (`install_az03_native.ps1:150`) —
  substance identical, quote inexact.

## 6. Common identity — all legs re-verified

- Sources leg: `_sources()` (`certificate.py:210`) requires the
  manifest file set to equal the complete current native closure
  (`native_sources(root)`), re-hashes every file, and binds
  `build_hash` to the sorted closure digest; binding is typed
  (server/login/symbol/currency, digit login).
- Frozen reference: `_reference()` pins
  `REFERENCE_HASH = 84796537...` (`certificate.py:39`) for both
  the manifest hash and the artifact hash.
- Declared target: `_observation_identity()` (`:266`) requires
  the strict `az03-certification-identity-v1` artifact, checks
  its binding against the release binding and its
  build/reference against the release manifest, and requires
  non-empty config id/version. The target is a declared target;
  the actuals below must corroborate it.
- Observe leg: `evaluate_observe()` checks the whole chain
  against caller `expected`; the common-identity block then
  requires the actual Observe identity to equal the retained
  target on all target fields (`:809`).
- Migration leg: `evaluate_migration()` verifies the current
  commit, requires the archived receipt digest to equal the
  expected migration receipt hash, requires archived/current
  static identity equality, and requires the archive's original
  publication to match a retained journal row; the block then
  requires the current receipt's binding/build/reference to
  equal the target (`:812-814`). Current owner generation/
  journal sequence may advance; the archived digest does not.
- Monitor leg: `evaluate_monitor()` requires a fresh valid
  snapshot and service status (stale/invalid/error-tailed
  evidence refuses; last-good data is never presented as
  fresh); the block then requires monitor identity equal to
  target, monitor binding equal to target binding, monitor root
  equal to migration root, monitor owner generation equal to
  the current receipt's, monitor sequence at or after the
  receipt's journal sequence, and monitor currency equal to
  the release currency (`:817-827`).
- Review leg: `evaluate_review()` requires Ed25519 over the
  full strict review envelope with a key pinned in verifier
  source (`TRUSTED_REVIEW_KEYS`, still empty in production —
  every production review still refuses, and no test key or
  caller key is accepted), source hashes equal to the current
  closure, and `observation_identity_sha256` equal to the
  retained target artifact hash.
- Clock/calendar legs: `certify()` refuses a non-integer bundle
  `now_server` for the clock gate (`:727`) and for the broker
  gate (`:774`); a caller `now_utc` differing from actual
  certification UTC fails the calendar gate (`:738-743`, round 3
  P1 fix). `evaluate_clock()` with `now_server=None` still
  skips expiry by signature design (documented warning in its
  docstring) and must never be relied on standalone — only the
  two gated call sites enforce it.
- No leg is satisfiable by a caller Boolean or caller-supplied
  list: the old caller-flag key `broker_trading_days` is ignored
  and leaves the gate pending; every adapter re-reads
  files/values and recomputes its checks; `certify()` copies
  (not references) the bundle's `expected` into the bindings.
- I found no identity leg that can still be bypassed, ignored,
  defaulted, or satisfied by stale/last-good data, beyond the
  disclosed limits already carried: proof/map ids as unverified
  references (G3), the fully-consistent-rewrite authenticity
  limit for broker/Observe evidence (Stage 2 I1, unchanged),
  and the target schema's lack of a migration field (I5).

## 7. Operator provisioning — Steps 0–9 checked against the scripts

Each step was checked against the script it names, not just
against the prose:

- Step 0 (preview install): accurate. `install_az03_native.ps1`
  lists one `Planned:` line per file with SHA256 (`:148`),
  refuses on terminal/data origin mismatch (`:86-90`), on
  build-provenance failure, and on service/EA closure mismatch
  (`:134-141`), and prints the preview-only line (`:150`).
- Step 1 (apply): accurate. Same command with `-Apply` stages
  every byte, backs up replaced originals under
  `.az03-native-backups\<guid>\original\`, re-checks each
  installed hash (`:157-191`), and states no chart/service
  attachment and no AlgoTrading change. Installing files is
  not attaching the EA, as the doc states.
- Step 2 (service credentials): accurate and enforced, not
  merely advised. `configure_az03_native_services.ps1` derives
  the expected home from the binding SHA under
  `%APPDATA%\MetaQuotes\Terminal\Common\Files\AZ03-Native\`
  and refuses any other `-ServiceHome`, requires decimal
  login/magic, prompts the token with
  `Read-Host -AsSecureString` (`:77`, never a CLI argument),
  and applies an owner-only ACL. The WebRequest allow-list
  confirmation is correctly left as a separate operator check
  in MT5 (the script edits no terminal settings).
- Step 3 (monitor): accurate in substance, minor gap I6.
  `install_az03_native_monitor.ps1` previews by default,
  requires `-OwnershipHome` plus committed-native evidence
  (owner `native`, handoff `committed_native`, matching
  artifact hash and marker) on `-Apply`, refuses an occupied
  port, and stops no process. Default port 8780 confirmed
  (`:24`).
- Step 4 (input proposal): accurate. `prepare_az03_native_input.py`
  previews by default, writes only with `--write`, and reports
  refusals as a single `refused: ...` line with nonzero exit.
- Step 5 (migrate Observe-only): accurate. `migrate_az03_native.py`
  offers only `inspect`/`prepare`/`apply-observe`/`finalize-observe`
  — there is no apply-live command. `apply-observe` verifies
  the broker envelope, fences Python with `handoff_pending`,
  and writes the staged handoff only. The stated stop
  conditions (halt/unknown execution, open position/pending
  order/amendment, wrong account, expired daily evidence,
  changed artifact hash) match the Task 14 ruling and the
  script's refusal paths; no halt/ledger file is deleted and
  no order is closed to force migration.
- Step 6 (user-only MT5 commit + mirroring finalize-observe):
  accurate. No script performs the `committed_native` commit;
  `finalize-observe` only mirrors an existing MT5 commit and
  stays fail-closed without journal-bound native proof.
- Step 7 (Observe collection + evidence checks): accurate.
  Controller Timer 60 s heartbeats, shutdown `stop` requiring a
  fresh snapshot and clock proof or an unclosed session
  (`Controller.mqh:551-556`), manifest/marker SHA check,
  newline-terminated chained records, and unchanged archived
  receipt digest all match the native writer's behaviour.
- Step 8 (broker evidence lane): accurate and honestly owed.
  The broker writer has no production driver in the Controller
  (temporary harness sketch in the `.mqh` header only), so the
  doc correctly forbids presenting harness output as
  production-lane evidence and expects `broker_trading_days`
  to stay pending until the Windows lane wires a driver with
  Gate discipline or documents a harness-only path.
- Step 9 (read-only release verification): accurate.
  `verify_az03_native_release.py` maps certificate status to
  exit 0 passed / 2 pending / 1 failed and never activates Live.
- Whole-sequence stop conditions: complete against the task's
  list (halt; unclear/unreconciled execution; open
  position/pending order/amendment at migration time; wrong
  account; expired evidence; changed hash; any identity
  mismatch in any leg; anything requiring chart attach,
  AlgoTrading/Live, real Telegram send, evaluation/demo
  orders, or demo/evaluation ownership mixing → refuse,
  preserve everything, stay in Observe). I found no step that
  instructs a script to auto-commit migration, cut over,
  delete halt/ledger, close orders, or enable Live.
- Round 2 correction note: correct and non-revisionist.
  `docs/az03-mql5-ea.md` exists in the `bd34aee` tree (477
  lines after this stage) and `CONTINUE-HERE-ROUND3.md` itself
  already states the round 2 non-existence claim was wrong, so
  the correction is corroborated outside the Stage 3 report.
  The old round 2 reports were not edited by this review (and
  the Stage 3 report states they were left untouched; I did
  not edit them either). I could not independently verify the
  report's "259 lines before this stage" figure from this tree
  (no pristine pre-Stage 3 copy exists here) — that one number
  is taken on the report's word, but it is immaterial to the
  correction's truth.
- Task 15 paragraph correction: correct. The paragraph now
  says the broker/session producer and verifier exist in code
  (Stage 2) and are pending Windows verification, instead of
  saying they are absent. That matches the files present.
- `.ps1` files: no evidence of any Stage 3 edit. No `.ps1`
  file contains Stage 3 content, and the `.ps1` mtimes cluster
  at 2026-10-29 14:14–14:16, before all Stage 3 files
  (14:52–14:57). Limitation, stated honestly: this tree is not
  a git checkout, so I could not byte-diff the `.ps1` files
  against the `bd34aee` blob; the mtime clustering plus
  content check is supporting evidence, not a cryptographic
  proof of non-edit. The same limitation applies to the
  "no native file changed" claim, which I checked by the
  Stage 3 report's file list and by the absence of Stage 3
  markers in the native files, not by a blob diff.
- Placeholders and private content: the new EA doc section
  uses only clearly-marked `<...>`/`EXAMPLE-` placeholders and
  contains no token, password, private binding, credential,
  journal, or `.superpowers` content. (The one `.superpowers`
  path string in the doc predates Stage 3 — it is a report
  citation in the Task 13 paragraph, not copied content.)
  All Stage 3 test evidence is explicitly labelled TEST FIXTURE.

## 8. Guards and fixed parameters — re-verified unchanged

- Controller Tester-only `EffectiveLive` guard:
  `mt5/Include/AZ03/Controller.mqh:126` still requires
  `MQL_TESTER`, `AZ03-Test/` root, verified activation, and
  the other conditions. Untouched in this stage.
- Production `release_producer_unavailable` refusal:
  `Controller.mqh:389` in `InstallActivationEvidence` still
  refuses non-Tester/non-test-root production. Untouched.
- `live_activation_allowed` is still exactly
  `status == "passed"` (`certificate.py:971`). Untouched.
- Fixed parameters: no strategy/risk file was changed in this
  stage (Stage 3 changed only `observe.py`, `certificate.py`,
  the new Stage 3 test, the EA doc, and the report). The
  recorded fixed parameters stand: TP 2.25R; structural SL
  buffer `max(tick, 0.25 original ATR)`; price risk near/not
  over planned 100 USD at entry quote with fees/swap/slippage
  separate; regional one-fill/new-structure locks; liquidity
  BE only after a separate earlier close >1R then
  sweep/rejection over 6 contiguous candles with body
  >= 0.25 original ATR; manual orders explicit consent and
  SLTP only preserving TP/volume.

## 9. Tests actually run by this reviewer (Linux; exact counts)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned
between runs (512 MiB tmpfs, 403 MiB free at run time).

- New Stage 3 file alone
  (`tests/test_az03_native_stage3_identity.py`):
  **5 passed, 0 failed** — matches the implementer's claim.
- Regression — observe + observe_writer + certificate + broker
  + stage3 (same file set as the implementer):
  **117 passed, 19 failed, 1 skipped** — matches the
  implementer's claim exactly.
- Regression without the new file (to test the "+5" claim):
  **112 passed, 19 failed, 1 skipped** — so the +5 passes are
  exactly the new tests and the 19 failures are unchanged by
  Stage 3.
- Failure causes verified by this reviewer, not assumed: 17
  fail with `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json` (missing
  from this tree's fetch scope), and the remaining 2
  (migration/monitor adapter tests) fail with
  `[Errno 2] No such file or directory:
  '.../contracts/az03-native-v1.schema.json'` — I reproduced
  both reasons directly with a probe script, not just by
  counting. No failure mentions `BrokerSessions`,
  `broker_sessions`, `duplicated`, or any Stage 3 change, and
  no failure is in the new test file. These 19 are
  pre-existing environmental/fetch-scope failures, not Stage 3
  regressions; as the implementer honestly states, they were
  not re-run against a pristine tree (none exists here).
- Scoped Ruff on every Python file changed in Stage 3:
  `ruff check src/az03_native/observe.py
  src/az03_native/certificate.py
  tests/test_az03_native_stage3_identity.py` —
  **all checks passed** (this reviewer's venv `ruff`; no
  auto-fix was needed on re-run).
- No native suite was run (no PowerShell/MT5/MetaEditor on
  this VM) and no skipped native test is marked PASS.

## 10. Windows work still owed (nothing here substitutes for it)

- Compile and run the native Observe writer in the real MT5
  lane and confirm its bytes pass the Python `_verify_chain`
  verifier (literal-byte cross-language proof for the current
  closure — the closure changed with Stage 2's new `.mqh`,
  so round 3 closure proof does not cover it). This run must
  use interval 60 (the native value) and must exercise the
  F1-equivalent native behaviour (repeated setup call yields
  one annotation; a hand-built duplicate chain is refused by
  `Recover()`).
- From Stage 2, still owed: the B1 Recover check over a
  session-less day; confirmation of the `SymbolInfoSession*`
  end-of-list convention used by `Collect`; a permanent
  committed native suite case for the broker writer; closure
  re-freeze (the new `.mqh` changed the native closure, so
  round 3 `source_hashes`/build hash no longer describe it).
- Production driver for the broker writer: either wire
  `CAZBrokerSessionsWriter` into the Controller/service with
  the same Gate/ownership discipline as the Observe writer, or
  document a harness-only production path and its authenticity
  limit. Until one of these exists, broker session output from
  the temporary harness must not be presented as
  production-lane evidence.
- I2 decision: confirm whether the broker ever returns equal
  session endpoints for a genuine 24 h session; if it never
  does, reject `raw_from == raw_to` outright on both sides
  instead of promoting it to 24 h.
- G1/G2 native hardening (session enforcement inside
  `Append()`, identity-shape validation in broker
  `Configure()`), if the Windows lane chooses to make them —
  with a compile check, which Linux cannot provide.
- Contract-table corrections I1–I4 (interval family,
  rollover count-only gate, accepted-setup attribution,
  producer freeze wording) and the I6 Step 3 `-Apply` command
  block, as follow-up doc edits.
- Genuine same-broker evidence still missing entirely: at
  least 2 full server trading days, 1 rollover, 1 accepted
  setup, real monitor run, real PowerShell installer run, and
  a real Telegram send only with separate permission; the
  user-only MT5 `committed_native` confirmation after Observe
  import.
- Independent whole-branch final review after ROUND3 + Stage 2
  + Stage 3, and the trusted final-review key provisioning
  through independently reviewed verifier source (production
  `TRUSTED_REVIEW_KEYS` is still empty, so every production
  review still refuses by design).
- The fetch-scope gap in this tree (`contracts/` schema and
  `.tmp/` frozen reference) still needs closing for a full
  local run; it is not a code defect, but it blocks 19
  regression tests here.

## Stage status (plain statements)

- This review wrote only this review file. No push, PR, merge,
  Live enablement, MT5 migration commit, cutover, Telegram
  send, or evaluation order was performed or authorized by
  this review.
- Blocking findings: none.
- Release certification is still pending.
- Live stays disabled.
