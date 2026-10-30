# AZ03 ROUND13 — Task 5 RECORD AS PENDING (not attempted, not faked)

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
  `eac8318d39cae8e48db615b713a469f94d6caa31`, local tree
  `~/workspace/az03/eac8318/` (no `.git` metadata in that tree).
- Task: Task 5 of
  `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`
  (cross-device completion plan), corresponding to Tasks 3, 4, 7, 8
  of `docs/superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md`
  (Milestone A Tasks 3–4 and Milestone C Tasks 7–8).
- Date: 2026-10-30. Author role: Task 5/6 implementer (this record only).
- Status, stated plainly: **Task 5 is PENDING. Nothing in this file
  is Task 5 evidence.** No Windows lane ran, no installer ran, no
  EA/service was attached, no migration was committed, no monitor
  was installed or run, no real Observe was collected, no
  certificate was produced, and no Telegram message was sent by
  this task. This file lists exactly what is owed, with the
  commands and the evidence each step must return, so the Windows
  lane / operator / reviewer can execute it without re-deriving
  it — and so no reader can mistake this list for completion.

## 0. Why Task 5 cannot run from this machine

Task 1 established this, and nothing since has changed it
(`continuation/round13-task1-baseline-runner-report.md` §2–§5):

- This machine: Linux Ubuntu 24.04.5 LTS, Python 3.12.3, no MT5
  terminal, no MetaEditor, no PowerShell, no Wine.
- No approved Windows runner endpoint, no operator command
  channel, and no private state (migration/ledger/artifact) has
  been provided via any allowed channel.
- Missing Windows is a HARD GATE, not a passed skip. Linux code
  review or Python testing must never be reported as native
  acceptance, real Observe evidence, or release certification.

Task 5 therefore remains pending in full. The sections below are
the owed-work specification, not a report of work done. Every
item names its owner. "Pending" means owed and not yet executed;
"blocked" means execution cannot even start until the named
prerequisite exists (see §9 for the two blocked sub-gates).

## 1. Approvals and fixed parameters in force (unchanged)

User approvals in chat, 2026-10-30, recorded in the Task 1 ledger
(A1–A4). A chat permission creates no Windows runner, MT5
terminal, private state, reviewer identity, or key — none has
been provided, and that absence is a pending gate, never a pass.

- A1: do everything possible on this receiving machine.
- A2: clock option2 / subplan approved for execution, including
  same-offset refresh WITH exposure and strict gap recovery.
- A3: dormant activation DESIGN/SECURITY approved — design/
  security only; no Live, key, Telegram, or account mutation
  authority; a plan document itself grants none of these.
- A4: risk budget USD 100000 × 1% = USD 1000 per order, NOT 1%
  of equity; fees/swap/slippage separate; lot floor/broker
  limits may still reduce what is achieved. This supersedes
  the earlier USD 100 figure for this plan.
- Fixed parameters otherwise unchanged: TP 2.25R, structural SL,
  sweep/rejection BE, regional locks, multiple positions,
  daily 3%, floor 90000, buffer 200, aggregate risk/margin.
  Archive, ledger, attempts, consumed regions/watermark and
  single execution owner are kept; never reset to create a
  fresh install.

## 2. Final closure that Task 5 must run (not an earlier closure)

Task 5 runs ONLY on the final closure below. Earlier closures do
NOT certify it, and their evidence must not be borrowed:

- Base `eac8318d39cae8e48db615b713a469f94d6caa31` + Task 2
  operating clock (implemented, fixed, re-reviewed in code) +
  Task 3 signal/BE/session follow-ups (reviewed PASS WITH
  LIMITATIONS in code) + Task 4 dormant activation reader
  (reviewed PASS WITH LIMITATIONS in code). Local only,
  unpushed; the pushing agent must still run its own
  `git diff` against `eac8318` before any push, because this
  tree has no `.git` metadata and changed-file lists here
  rest on marker/count evidence, not on a git diff.
- ROUND11 closure evidence (8 suites / 1452 assertions /
  0 failures, 84 source hashes, 50/50 install files, runtime
  6230, full Python 2673 passed / 22 skipped; installed source
  build `4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`,
  reference `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`,
  runtime terminal 6230 hash
  `b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`)
  is ROUND11-closure evidence only. It does NOT certify the
  Task 2/3/4 closure.
- Task2 at `1fc2e3f` COMPLETE (native 324/0, Python 67 passed /
  3 skipped native opt-in, 86/86 source hashes, independent
  review approved) is likewise closure-limited: delivery stays
  disabled by default (`InpDeliveryMode=AZ_DELIVERY_DISABLED`),
  and no real Telegram send permission exists for this rollout.

### 2.1 Exact suite counts Task 5 must reproduce (registry)

From `mt5/Tests/AZ03/suites.json` in this tree (total 3354;
smoke-red carries 1 expected failure, all other suites 0):

| Suite | Required count |
|---|---|
| controller | 329 — or 333 if the Task 4 F1 native asserts are added first (see §8, item F1) |
| execution | 234 |
| broker_sessions | 133 |
| management | 403 |
| state | 86 |
| services | 348 |
| contracts / feed / h1 / ifvg / strategy / order_block / risk / replay / execution_tester / migration / observe / smoke / smoke-red | 93 / 72 / 118 / 253 / 578 / 431 / 112 / 13 / 64 / 33 / 52 / 1 / 1 |

Count provenance (do not re-derive loosely): controller
209 (remote `eac8318`) + 57 + 14 + 9 (Task 2) + 40 (Task 4) =
329; execution 197 + 17 (ROUND6 TP) + 6 (ROUND11 mode-13) +
14 (Task 3) = 234; broker_sessions 34 writer + 75 driver +
1 harness (ROUND7: 110) + 2 (ROUND11 clock-append) + 21
(Task 3 H/I) = 133; state 75 + 9 + 2 = 86; services 324 +
4 + 5 + 15 = 348. If any count differs on the Windows run,
the run does not cover this closure — record the mismatch,
do not adjust the registry to fit.

## 3. Owed step 1 — Final-closure native suites, replay, full Python, lint, diff

Owner: Windows lane. Prerequisite: approved Windows runner with
MT5/MetaEditor/PowerShell on the existing Windows target
(see §9); a different target is a real migration, not a
change of venue (see §9, item M).

Commands (from the Windows workspace root, fresh unique run
root each time; exact flags per the lane's approved runner
invocation — the command shapes below are the owed gates,
not runs performed here):

1. `scripts/test_az03_mql5.ps1` — full native lane on the
   final closure. Evidence owed: genuine 0 errors /
   0 warnings from MetaEditor, exact assertion counts per
   §2.1 for every suite, plus replay, with 0 unexplained
   failures. The smoke-red suite's 1 expected failure is
   the only permitted failure, and it must be the expected
   one. No native approval may be inferred from Python or
   static tests.
2. `scripts/export_az03_native_reference.py verify` against
   the actual checkout. Evidence owed: proof revalidation
   output on the changed closure (ROUND7/ROUND11 proofs do
   not carry over). Record the verified build/reference
   hashes produced by this run — do not reuse the ROUND11
   build/reference hashes in §2 as the final-closure hashes.
3. `python -m pytest -q` on the final frozen source.
   Evidence owed: full pass/skip/failure counts and exit
   code. The Linux baselines below are the starting point
   for comparison, NOT the result: six-file baseline
   206 passed / 1 skipped / 21 failed, all 21 environmental
   (18 missing `.tmp/az03-native-reference-final/manifest.json`
   — 17 observe + 1 broker_sessions — + 3 missing
   `powershell`); Task 4 wide affected scope 396 passed /
   2 skipped / 27 failed over 425, all 27 environmental
   (24 missing `.tmp/` manifest + 3 missing `powershell`),
   none naming a Task 4 line. On Windows the manifest and
   PowerShell must be present; every failure must resolve
   or be explicitly dispositioned with a reason — an
   environmental failure is not a pass.
4. Scoped Ruff over the changed Python files, and
   `git diff --check`. Evidence owed: Ruff output and exit
   code (Task 2 12-file scope and Task 4 2-file scope were
   clean on Linux; the Windows lane re-runs Ruff on the
   frozen source and records its own result), plus a clean
   `git diff --check`.
5. Do NOT regenerate the `.tmp/` reference manifest on the
   changed closure to make Linux failures disappear: the
   manifest was deliberately NOT regenerated, because a
   manifest frozen on the changed closure would not match
   the migration module's pinned reference. The Windows
   lane resolves the manifest failures legitimately (real
   reference present on the Windows checkout) or
   dispositions them explicitly — never by regenerating a
   manifest to fit the new closure.

## 4. Owed step 2 — Installer preview/apply, account config, startup

Owner: Windows lane + operator. Prerequisite: current
controller/services proofs and the exact runtime from §3
(the installer must use the §3 proofs, not ROUND11 proofs),
plus independently hashed installed files.

1. Installer preview, then apply, per EA guide P0–P2
   (`docs/az03-mql5-ea.md`, Operator provisioning Steps 0–1;
   `scripts/install_az03_native.ps1`):
   - Step 0 preview changes nothing: one `Planned:` line per
     file with its SHA256, ending
     `Preview only: no files changed. Observe; ownership and
     AlgoTrading unchanged.`
   - Step 1 apply (same command with `-Apply`): every
     installed file's hash re-checked after replacement;
     replaced originals kept under
     `<data>\.az03-native-backups\`; output states no
     chart/service attachment and no AlgoTrading change.
   - Evidence owed: Step 0 preview output, Step 1 apply
     output with post-replacement hashes, backup location,
     and an independent hash check of every installed file
     (a second, independent hashing pass, not the
     installer's own output alone).
2. Usable immutable account config: prepare a new immutable
   proposal from a fresh snapshot — never overwrite or
   extend the expired ROUND11 proposal (expired
   2026-10-30T06:55:08Z, `ready_to_apply=false`,
   unconfirmed). The proposal must carry approved operating
   clock coverage (see §9, dated-evidence gate), fresh
   economics, fresh ledger anchor, BE reserve, and the
   exact build/reference from §3. Evidence owed: proposal
   bytes, independent bytes decode, checksum and binding
   verification, and confirmation that clock, economics,
   and Confirm time all lie inside their validity windows.
3. Minimum completed history the native side must supply:
   at least 200 completed M5 rows and 100 completed H1
   rows, including supplied successors. Evidence owed: the
   completed-row counts, successor verification, and the
   independent bytes decode from item 2 above.
4. Operator attaches the EA/service with delivery disabled
   (`InpDeliveryMode=AZ_DELIVERY_DISABLED`) and performs
   Review/Confirm, per EA guide P4–P5 (self-attach procedure).
   Before any attestation, the operator must verify actual
   progressing startup: Experts/Journal show startup
   success with no `INIT_FAILED`; Panel/health shows
   effective Observe (never Live, never an entry request);
   the EA owner is held for the bound directory; the
   account snapshot is connected and complete with binding
   equal to the artifact binding; no open position, pending
   order, or amendment, and no halt or unclear execution.
   Evidence owed: the P5 check log excerpts showing each
   check passing. The ROUND7 fence demo
   (`continuation/round7-windows-fence-demo.json`) is a
   synthetic CLI demo (`synthetic_fixture: true`,
   `real_mt5_liveness_proven: false`) and is NOT startup
   evidence; an attestation file alone does not prove MT5
   liveness.
5. Clock/economics renewal during this step obeys lineage:
   renewal extends coverage forward; it never edits
   collection history, never remaps consumed timestamps,
   and never fills a gap retrospectively.

## 5. Owed step 3 — Migration fence, operator Import/Commit, finalize

Owner: operator (MT5 actions) + Windows lane (CLI steps).
Prerequisite: §4 startup verified, legacy state preserved,
single execution owner.

1. Preserve legacy state and single owner: archive, ledger,
   attempts, consumed regions/watermark, halt files, and
   locks are preserved. No halt/ledger deletion, no order
   closing to force migration, no history/halt/lock reset,
   no fresh-install substitution for the legacy home.
2. Fence with actual startup: run migration `inspect` and
   `prepare` (EA guide P3, `scripts/migrate_az03_native.py`),
   then `apply-observe` ONLY with a fresh startup
   attestation (EA guide P6: schema
   `az03-observe-startup-v1`, mode Observe,
   `observe_running=true`, binding equal to the artifact
   binding, `confirmed_utc` within 1 hour at apply time,
   `startup_kind` `fresh_install_self_attach` for a fresh
   install or `running_ea_migration` for an already-running
   EA). A missing, stale (>1 hour), ambiguous, or
   differently-bound attestation must refuse — that refusal
   is the fence working, not an error to work around.
   If the home is already fenced, resume only via
   `running_ea_migration` with a fresh attestation; never
   delete the handoff or halt/ledger files.
3. Operator native Import/Commit in MT5 ONLY (EA guide P7,
   Step 6): the operator imports the staged handoff in
   Observe mode and explicitly confirms `committed_native`.
   No script performs this commit, and no agent constructs
   a receipt in Python. Evidence owed: the EA's own
   `migration.commit.json` pair (expected commit
   sequence/generation), the native Observe writer's Gate
   accepting the state (its `observe_collection` telemetry
   leaves `waiting` otherwise), and the original
   receipt/checkpoint/journal excerpts.
4. Validate unchanged regions/attempts/watermark, then
   finalize: after the real receipt, verify the 2 consumed
   regions / 2 attempts / original close watermark
   (ROUND12 record: projection digest
   `98914bba459f4a39ce5d7e773109223640e979666cdb68fd69dd490fffeedc6a`,
   watermark 2026-10-22T15:20Z — re-verify against the
   live artifact, do not copy this digest as proof) are
   unchanged, then run `finalize-observe` ONLY after the
   valid receipt. Pending or unknown execution refuses
   migration: if there are orders or unknown execution,
   migration stays pending — do not bypass the full-flat
   gate, and do not cancel the pending order seen in the
   2026-10-30T08:35:46Z diagnostic snapshot (0 positions /
   1 pending order), which is not current state or a
   startup attestation.
5. Full-flat gate: the initial full-flat
   configuration/maintenance gate is not bypassed by any
   snapshot, attestation, or diagnostic read.

## 6. Owed step 4 — Real monitor install and browser checks

Owner: Windows lane + operator. Prerequisite: valid
`committed_native` receipt from §5 (monitor apply requires
it).

1. Actual monitor installer preview/apply
   (`scripts/install_az03_native_monitor.ps1`) with
   `-OwnershipHome` and the valid receipt. Evidence owed:
   preview output, apply output, new shortcut, launcher,
   and port verification — actual shortcut/runtime checks,
   not mocked installer tests.
2. Browser read-only checks on the running monitor (the
   dashboard is read-only; closing a tab or stopping the
   monitor must not stop the EA/companion): heartbeat,
   mode (Observe), clock/calendar, setup/rejection display,
   positions, SL/TP/BE, aggregate risk/headroom, events,
   and stale/disconnected behaviour. Evidence owed:
   browser check log with endpoints visited, IDs shown as
   strings, snapshot/marker validity, and a recorded safe
   restart (journal/locks preserved, gap marked as a gap).
3. Route checks: monitor routes are read-only; IDs are
   strings; no monitor action attaches, trades, or changes
   AlgoTrading.

## 7. Owed step 5 — Task 3 real diagnosis + final Observe collection

Owner: Windows lane + operator. Prerequisite: §§3–6 complete
on the SAME final closure/config identity. This step is the
one that closes Task 3's plan Done criterion, which its code
review explicitly left open.

1. Complete Task 3's real diagnosis (implementer report §4,
   document-only until now): pre-declare ONE intact real
   Observe window (final build, final config identity).
   Inspect EVERY setup in that window against H1/sweep/
   protection/source/merge/SL/TP, and record the admission
   reason for every setup: Observe, clock/calendar,
   risk/margin, region lock, or startup cutoff. A missing
   entry needs an explanation from that inspection, not
   from a fixture.
2. If port doubt exists, run the common-input differential
   from rollout Task 5 exactly:
   `python scripts/compare_az03_native.py --pack <pack> --native <native> --report <report>`
   with hashed common-input packs and quality flags. Gate:
   ZERO unexplained discrepancy — NOT equal TradingView
   entry count (feeds differ; equal counts prove nothing
   and unequal counts prove nothing by themselves).
3. Collect at least 2 complete broker trading days +
   rollover + 1 real `accepted_setup` on the SAME FINAL
   closure/config identity, via the production driver /
   real Observe (EA guide P7, Steps 7–8). Rules:
   - Gaps and partial days are retained as gaps/partial
     days; they are never filled, backfilled, or edited.
   - Weekend days and machine-calendar days do not count.
   - If no accepted setup occurs, extend the window; do
     not manufacture, edit, or re-label a record to reach
     the gate. The `accepted_setup` must come from the real
     Observe pipeline; no fill is required and no record
     may be altered to satisfy the gate.
   - Clock/economics renewal during collection obeys
     lineage (see §4, item 5); a source/config change
     during collection invalidates the affected collection
     evidence and requires recollection assessment — old
     collections do not certify a new build.
4. The Task 2 operating end-to-end run belongs here as
   well (it is part of proving the final closure in
   production, not a separate optional extra): service
   operating Step producing genuine v2 frames; EA Timer
   acceptance; coverage commit before feed/strategy
   watermark advance; M5/H1 full-span, internal-gap,
   developing-H1, repeated-wall-time, frozen-frame
   (3000 ms / 600000 ms), EA-only and service-only restart,
   marker-race, old-challenge, machine-clock-jump,
   missing/corrupt proof preimage, coalescing-over-
   3-renewals, and crash-after-batch/head/publication/
   controller-commit cases on the native runner.
   Linux-written cases cover the library forms only.
5. Also owed in this step, from the Task 2 reviews:
   - Windows fence demo (real fence behaviour, not the
     ROUND7 synthetic demo).
   - Real Observe-first driver run.
   - Proof revalidation (§3, item 2) — listed here again
     because it must be re-run if anything changes
     between §3 and this collection.
   - Tick-plumbing design decision + Windows demo (§9,
     R4/R5) — the collection cannot prove operating-clock
     coverage end-to-end until production tick plumbing
     exists.

## 8. Owed step 6 — Evaluators, independent final review, signed certificate

Owner: independent final reviewer + operator/reviewer/key
owner. Prerequisite: §§3–7 complete; C1–C8 (§8) complete
before any activation claim.

1. Run the actual evaluators on the real evidence (not on
   fixtures): `evaluate_observe`, `evaluate_broker_sessions`,
   `evaluate_clock`, `evaluate_calendar`, `evaluate_migration`,
   `evaluate_monitor` (`src/az03_native/observe.py`,
   `src/az03_native/broker_sessions.py`). Evidence owed:
   each evaluator's output with its expected status —
   `passed` or genuinely `pending` with a real reason.
   A `pending` with a fabricated or vague reason is a
   failed gate, not a disposition.
2. Independent final review covering, at minimum: parity,
   risk USD 1000/order + cost reserve, SL/TP/BE,
   owner/migration, installer/monitor actually run, clock/
   DST, observations, rollback, and the Telegram
   permission/result disposition. No unresolved
   Important/Critical finding may remain. The reviewer
   must be a real reviewer, not an invented identity and
   not the implementer self-approving.
3. Signed review / trust / certificate CLI with approved
   trust options ONLY:
   `scripts/verify_az03_native_release.py --manifest ... --results ... --observation ...`
   with `--trust-record ...`, `--verifier-root` resolving
   to the executing checkout,
   `--approved-verifier-source-sha256` matching the C5
   record, `--dependency-lock` for `cryptography ==50.0.2`,
   and `--revoked-review-key-id` as applicable.
   Required outcome: exit 0, certificate `passed`,
   `activation_trust: passed`, and
   `live_activation_allowed: true`. Exit 2 remains
   pending; exit 1 is failed. Without a trust record the
   script says `activation_trust: not_checked` — exit 0
   then does NOT establish verifier-source trust, and
   omitting the trust options to turn exit 0 into a
   release claim is prohibited.
4. Out-of-band requirements still matter after exit 0:
   installer actually run (§4), monitor actually run (§6),
   trust ceremony complete (§8), Telegram disposition
   (§10). `certify()` exit 0 proves none of these, and
   `certificate.py` has no Telegram/installer gate.
5. Task 4 F1 note (registry consequence): if the Windows
   lane adds the four Python-only refusal sub-cases as
   native asserts (config-version mismatch, missing id,
   missing evidence_id, empty review-key — Task 4 review
   F1), the controller count becomes 333, the count test
   must be re-pinned, and §2.1 must be read as 333. If it
   does not add them, the final reviewer must explicitly
   accept branch-level coverage. Do not claim native
   sub-case parity until one of those happens. The
   whitespace-only input divergence (Task 4 review F2:
   Python → missing, native → version) is likewise carried
   as a noted parity exception, not a pass.

## 9. Blocked sub-gates inside Task 5 (not merely queued)

These two items are BLOCKED, not just pending execution.
They must be resolved before the steps that depend on them
can succeed, and they must not be worked around.

- **B1 — Dated broker operating intervals (blocks §4
  proposal and §7 collection).** The5ers FAQ gives only
  GMT+2 winter / GMT+3 summer, with no dated transition.
  Do NOT select an EU/NY DST rule, do NOT derive +3h from
  profit/correlation, and do NOT extend the expired ROUND11
  proposal's TTL or claim quote+1-second usability. If
  legitimate dated evidence cannot be obtained, milestone A
  stops at this blocker: no proposal may be presented as
  usable, and no clock coverage may be claimed. Owner:
  operator (to obtain a legitimate dated source) /
  Windows lane (to record the blocker if absent).
- **B2 — Production tick plumbing + bracketing decision
  (blocks operating-clock end-to-end proof).** Task 2
  re-review residuals R4/R5: `mt5/Services/AZ03Network.mq5`
  never calls `SetBoundQuote` (verified again in this
  tree: no `SetBoundQuote` call site in that file), so no
  production run can acquire an operating lease today.
  What is owed, in order: (a) an MT5 tick-plumbing design
  decision — how the service program obtains a fresh bound
  quote per Step; (b) a bracketing decision — amend the
  design to pair-level Step bracketing (with the Step
  interval stated) or require per-request tick plumbing;
  until that decision is recorded, NO per-request
  bracketing claim may be made (the wired Step uses
  Step-level quotes for both HTTP proofs, satisfying
  acquire's pair-level check but not the design's
  per-request standard); (c) a service-program change
  implementing the decision; (d) a Windows demo of a real
  service Step acquiring a lease and publishing a v2
  frame, plus an EA rejection of a mismatched service
  policy (residual R6: Loop cannot check policy
  build/reference — operator provisioning owns it, EA-side
  policy/lease checks mitigate by rejecting mismatched
  frames). Owner: coordinator (design decisions) /
  Windows lane (implementation + demo). This is a
  Windows-lane item, not a Linux edit, because it needs
  an MT5 terminal decision and a service-program change.

Other Task 2 residuals carried into Task 5 (coordinator
acceptances R1–R3 recorded in `RETURN-HANDOFF.md`; not
re-litigated here):

- R1 — the stale-quote reading of "Confirm-expired"
  satisfies the substance (no code round needed).
- R2 — F-C4 gate limits accepted as a limitation for now
  (native append + replay cover values; hardening to
  64-hex + strictly increasing records is a named future
  small fix, not a Task 3/4 blocker).
- R3 — collection-identity condition for Windows
  byte-equality proof (the Windows fixture's Python
  `collection_id` must equal its configuration id).
- R7 — Python F-C5 check skips string-only regions
  (documented fixture limitation; Python recovery is a
  mirror, not production authority).
- R8 — hygiene: `__pycache__` / `.pytest_cache` /
  `.ruff_cache` must be excluded at push time; the pushing
  agent runs its own `git diff` vs `eac8318`.
- F-A1 — Python trailer decode weaker than native
  (documented residual; no production caller uses the
  Python decode).
- F-B1 — `MathRand` seeding gives per-process freshness,
  not cryptographic unpredictability; acceptable only
  because the challenge is published in the clear and the
  binding guarantee is the equality checks, never secrecy.

## 10. Telegram, Live, and prohibitions for Task 5

- Telegram real test ONLY with separate user permission.
  Otherwise Telegram stays disabled
  (`InpDeliveryMode=AZ_DELIVERY_DISABLED`, status
  `delivery_mode=disabled` / `outbox=disabled`) with an
  explicit disabled/not-tested disposition accepted by the
  final reviewer. No real Telegram send is authorised by
  this record, by the cross-device plan, or by any earlier
  approval. The companion must still collect clock/calendar
  with delivery disabled; it must not send HTTP to Telegram
  or claim an outbox when disabled.
- Leave production in Observe. NO account order may be
  placed to "prove" readiness. NO test trade on the
  evaluation The5ers account even if MT5 reports DEMO —
  an evaluation account is not an ordinary test account.
  No demo/evaluation ownership mixing.
- Hard prohibitions (unchanged): no Live, no AlgoTrading
  change, no installing/attaching a production EA beyond
  the operator's approved Observe attach in §4, no MT5
  migration commit except the operator's §5 Import/Commit,
  no cutover, no halt/ledger deletion, no history/halt/lock
  reset, no guard weakened, no fake/synthetic Observe
  evidence, no fabricated receipt/key/reviewer identity, no
  self-approved trust, no changing proof/hash/nonce to
  legitimise a new source, no native approval inferred from
  Python/static tests, no optimisation, no financial rerun,
  no Pine/frozen-data edits, no private binding/credential/
  ledger/binaries in Git or reports, no `gpt-6-astra`.

## 11. Task 5 completion criterion (what "done" would require)

Task 5 is done ONLY when §§3–8 are all executed on the final
closure with the evidence listed in each section, the two
blocked sub-gates in §9 are resolved (not worked around),
the final reviewer has accepted the Telegram disposition,
and production remains in Observe with Live disabled. Until
then, Task 5 is PENDING, Task 15 / release certification is
NOT complete, and no return may claim otherwise. The
recipient acceptance runbook and the return status are in
`RETURN-HANDOFF.md` and `continuation/return-status.json`
respectively; neither converts this pending record into
completion.

## 12. Sources this record relies on (all exist in the tree)

- Cross-device plan: `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`
  (Task 5, Task 6, Global Constraints, Review Focus).
- Rollout plan: `docs/superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md`
  (Tasks 1–8; Milestone A Tasks 3–4, Milestone B Tasks 5–6,
  Milestone C Tasks 7–8).
- ROUND12 handoff: `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND12.md`.
- EA guide P0–P9/C1–C8: `docs/az03-mql5-ea.md`.
- Task 1: `continuation/round13-task1-baseline-runner-report.md`,
  `continuation/receiving-progress.md`.
- Task 2: `continuation/round13-task2-clock-report.md`,
  `continuation/round13-task2-clock-review.md`,
  `continuation/round13-task2-clock-fix-report.md`,
  `continuation/round13-task2-clock-rereview.md`.
- Task 3: `continuation/round13-task3-signal-report.md`,
  `continuation/round13-task3-signal-review.md`.
- Task 4: `continuation/round13-task4-activation-report.md`,
  `continuation/round13-task4-activation-review.md`.
- Registry: `mt5/Tests/AZ03/suites.json` (total 3354).
- Scripts cited: `scripts/test_az03_mql5.ps1`,
  `scripts/export_az03_native_reference.py`,
  `scripts/install_az03_native.ps1`,
  `scripts/install_az03_native_monitor.ps1`,
  `scripts/migrate_az03_native.py`,
  `scripts/prepare_az03_native_input.py`,
  `scripts/compare_az03_native.py`,
  `scripts/verify_az03_native_release.py`.
- Evaluators cited: `src/az03_native/observe.py`
  (`evaluate_observe`, `evaluate_clock`, `evaluate_calendar`,
  `evaluate_migration`, `evaluate_monitor`),
  `src/az03_native/broker_sessions.py`
  (`evaluate_broker_sessions`).

## 13. Secret scan over this file

Method: grep for private-looking patterns (private values,
binding/credential/ledger content, keys, fingerprints) and
manual review of every match. Result: PASS — no private
content. The only hash-like values are intentional public
ledger names/hashes: the ROUND11 build/reference/runtime
hashes, the migration projection digest and watermark date,
and the expired proposal timestamp — all already present in
the ROUND12 handoff and Task 1 ledger as names/hashes only.
No binding content, credential, account number, key,
fingerprint, ledger content, or binary is present. Generic
denial wording only ("no private key was transmitted" is a
ceremony stop condition quoted from the guide, not a value).
