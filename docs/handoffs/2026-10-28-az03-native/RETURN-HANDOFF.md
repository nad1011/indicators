# AZ03 RETURN HANDOFF — verified return draft (NOT return-ready)

- Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`.
- Base commit: `eac8318d39cae8e48db615b713a469f94d6caa31`
  ("docs: hand off remaining AZ03 rollout with strict return
  acceptance gates", 2026-10-30, verified remotely by Task 1).
- Local tree: `~/workspace/az03/eac8318/` (no `.git` metadata).
  Local changes on top of `eac8318` are the ROUND13 Tasks 2–4
  code + reports/reviews plus this Task 5/6 record set.
  UNPUSHED. The pushing agent must run its own `git diff`
  against `eac8318` before any push; changed-file lists in
  this handoff rest on marker/count evidence, not on a git
  diff, and no pushed SHA is claimed here.
- Return status: **CODE_COMPLETE_EXTERNAL_GATES_PENDING**
  (see `continuation/return-status.json` for the machine-
  readable record and the full justification). This is NOT
  `RETURN_READY_FOR_LOCAL_ACCEPTANCE`. Do not present it as
  ready, and do not present it as release certification.
- Production state on return: **Observe only. Live disabled.
  `live_enabled: false`.** Migration is Observe-only; no
  cutover; no halt/ledger deletion; no order closed to force
  migration. Task 15 / release certification is NOT complete.

## How to read this document

- "DONE (code)" means implemented and independently reviewed
  in code on Linux. It never means native acceptance, real
  Observe evidence, or release certification.
- "DONE (evidence, closure-limited)" means evidence exists
  but only for the closure named; it does not certify any
  later closure.
- "PENDING" means owed and not yet executed, with its owner.
- "BLOCKED" means execution cannot even start until the
  named prerequisite exists.
- "NOT AUTHORISED" means no approval exists for that action
  in this rollout; a separate approval is required.
- Every artifact path cited below was checked to exist in
  this tree, except items explicitly marked
  "remote-at-eac8318" (verified by Task 1 blob SHA at that
  commit) or "OWED — no file yet" (pending evidence that
  does not exist and must not be invented).
- Fixed parameters for this plan: risk USD 100000 × 1% =
  USD 1000 per order (NOT 1% of equity; fees/swap/slippage
  separate); TP 2.25R; structural SL; sweep/rejection BE;
  regional locks; multiple positions; daily 3%; floor 90000;
  buffer 200; aggregate risk/margin. The USD 1000 budget
  supersedes the earlier USD 100 figure for this plan only.

## 1. Milestone A — real Observe and monitor (rollout Tasks 1–4)

### Rollout Task 1 — Baseline and operating-clock mechanism

| # | Checkbox (rollout plan) | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 1.1 | Read git diff and ROUND11 ledger; reconcile binding/build/runtime, 50 install files, migration hash and projection; keep backup; secret check pass; narrow commit `740935c`, no push | DONE (evidence, closure-limited) | `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND12.md`; `continuation/round12-evidence/`. Owner: Windows lane (ROUND11). Date: 2026-10-30 (ROUND12 record). This is retained-proof/hash checking, NOT a rerun of the 1452 assertions. |
| 1.2 | Read-only diagnostic snapshot on MT5 at 08:35:46 UTC: 0 positions / 1 order, 2 UTC sources, M5/H1, economics/history | DONE (evidence, stale) | Recorded in the ROUND12 handoff and rollout plan. Owner: Windows lane. Date: 2026-10-30T08:35:46Z. NOT current state, NOT a startup attestation. The full-flat gate is NOT bypassed by it; do NOT cancel the pending order on its strength. |
| 1.3 | Check official broker source, keep raw evidence; dated operating intervals | BLOCKED | The5ers FAQ gives only GMT+2 winter / GMT+3 summer, no dated transition. No EU/NY DST rule selected; no +3h derived from profit/correlation. Owner: operator (legitimate dated source) / Windows lane (record blocker if absent). See §6, B1. If no legitimate dated evidence exists, milestone A stops here. |
| 1.4 | If dated evidence exists: design finite intervals covering warmup, Confirm time, and operating window; renewal before expiry, prefix preserved, consumed timestamps unchanged | PENDING (depends on 1.3) | Owner: Windows lane / operator. No interval design may be claimed until 1.3 is resolved. |
| 1.5 | If no dated evidence: record blocker and design a separate immutable-historical-mapping vs operational-clock-lease design (bar open/close, restart, lost samples, offset change, lease expiry, cost, open-position state, renewal; not just TTL increase or `verified=true`); design reviewed before implementation | DONE (design) / PENDING (implementation coverage) | Design: `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md` (blob SHA at `eac8318`: `11dabbdf593db3df0fdbc19214c1b3295cba1ab4` — remote-at-eac8318, Task 1 spot-check). Implementation: ROUND13 Task 2 (see Milestone B, Task 2 below) — code done, Windows/operator coverage still pending. Owner: Task 2 implementer/reviewer (code, 2026-10-30); Windows lane (coverage). |
| 1.6 | Design tests: proposal valid at Confirm; expired lease blocks; offset change does not remap history; gap/repeated wall time refused; restart keeps watermark; renewal with exposure does not secretly drop the full-flat guard | DONE (code) / PENDING (native run) | Task 2 native cases + Python tests (see Milestone B). Native run pending on the Windows lane. |
| 1.7 | Implement the approved design per a subplan with exact API/wire; stop milestone A at this blocker if operating coverage cannot be proven | DONE (code) / PENDING (native + coverage proof) | Subplan: `docs/superpowers/plans/2026-10-30-az03-operating-clock-implementation.md` (blob SHA at `eac8318`: `b12f59bc8d293d3fcd74af7112aafecb850b8bde` — remote-at-eac8318). Code: Task 2. Coverage proof: pending (see §6, B1/B2). |

### Rollout Task 2 — Companion clock/calendar with Telegram disabled

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 2.1 | Short design approved: default disabled, no credentials needed for clock/calendar, no Telegram configure/claim/ack when disabled; enabled keeps guards | DONE | Commit `1fc2e3f` (Task2, per ROUND12 handoff). Owner: user (approval 2026-10-30); Windows lane (implementation). |
| 2.2 | Native cases: missing/wrong token, pending outbox, zero HTTP/claim/ack, restart/reload, invalid mode, enabled binding | DONE (evidence, closure-limited) | Native final 324 assertions / 0 failures, runtime 6230, 3 compile logs 0 errors / 0 warnings, nonce `dda24d3077e74e11b069992d15f24b30`. Owner: Windows lane (at `1fc2e3f`). Does NOT certify the Task 2/3/4 closure. |
| 2.3 | Implement explicit mode in entry point/loop/callers, shared startup helper, native counters; commit `1fc2e3f`, no real Telegram | DONE | `InpDeliveryMode=AZ_DELIVERY_DISABLED`; `mt5/Services/AZ03Network.mq5:27`. Owner: Windows lane. |
| 2.4 | Native final 324/0, provenance 86 current sources; Python 67 passed / 3 skipped; scoped Ruff/diff pass; bound requests, sequence, publication recovery preserved; independent final review Approved (spec + quality) | DONE (evidence, closure-limited) | Per ROUND12 handoff §Task2. Python skips are native opt-in, NOT passes. Owner: Windows lane + independent reviewer (at `1fc2e3f`). |
| 2.5 | Attach/start companion in production | PENDING | Belongs to rollout Task 3 (below), with usable clock coverage. Owner: operator. |

Task 2 overall (rollout): code/test/review COMPLETE at
`1fc2e3f`; NOT installed into production; Telegram still
disabled; no separate real-send permission exists.

### Rollout Task 3 — Configuration and real startup check

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 3.1 | Run native gates of the changed closure, validator, suitable Python tests; if native bytes changed, installer preview/apply with accepted controller/services proofs and same runtime; independently check every file hash; only ask for production MT5 close if a guarded lane needs it; never close it by agent action | PENDING | Full specification in `continuation/round13-task5-pending.md` §§3–4. Owner: Windows lane. No run has occurred on the final closure. |
| 3.2 | Create a new immutable proposal from a fresh snapshot, approved operating coverage, economics with validity, ledger anchor, BE reserve, exact build/reference; do NOT overwrite the expired ROUND11 proposal | PENDING | ROUND11 proposal expired 2026-10-30T06:55:08Z, `ready_to_apply=false`, unconfirmed, untouched. Owner: Windows lane / operator. |
| 3.3 | Check all completed M5/H1 and native-supplied successors; minimum 200/100 rows; independently decode bytes, check checksum and binding; clock, economics, and Confirm time all inside validity | PENDING | Owner: Windows lane. |
| 3.4 | Prepare all input files / service config / clock map and commands per binding; run encoder preview before explicit write; do NOT confirm by agent action | PENDING | Owner: Windows lane / operator. |
| 3.5 | Operator attaches EA NAS100 with the exact preset, confirms config by Review/Confirm, starts companion with Telegram disabled; URLs and terminal permissions instructed in advance | PENDING | Owner: operator (MT5-only action). |
| 3.6 | Read startup/Experts/Journal and new publications: init success, requested/effective Observe, Timer/server epochs advancing, clock/calendar matching config/map, no order/SLTP request; only then write an attestation of the correct type and timestamp | PENDING | Owner: operator. Attestation is an operator declaration with evidence, not a substitute for liveness. EA guide P5 checks apply in full. |

### Rollout Task 4 — MT5 migration commit and read-only monitor install

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 4.1 | Re-verify artifact/hash/binding and projection integrity immediately before the fence; native Observe running; legacy runner stopped per procedure; locks no longer held by the old owner; orders/unknown execution → migration pending | PENDING | Owner: Windows lane / operator. Legacy state preserved; single owner kept. |
| 4.2 | Run `apply-observe` with broker envelope and fresh startup attestation; if already fenced, resume per `running_ea_migration`; do not delete handoff or fake a fresh install | PENDING | Owner: Windows lane (CLI) + operator (attestation). Attestation rules: EA guide P6 (strict schema, Observe mode, binding match, confirmed within 1 hour). |
| 4.3 | Operator performs Import then Commit in MT5; read original receipt/checkpoint/journal; verify phase `committed_native`, owner generation, artifact/build/reference, and 2 consumed / 2 attempts / watermark integrity; do NOT construct a receipt in Python | PENDING | Owner: operator (MT5-only). No receipt exists yet. |
| 4.4 | Run `finalize-observe` only after a valid receipt; verify legacy entry/amend paths blocked by native ownership | PENDING | Owner: Windows lane. |
| 4.5 | Monitor installer preview/apply with `-OwnershipHome` and the correct receipt; verify new shortcut, launcher, port; dashboard shows heartbeat, mode, clock/calendar, setup/rejection, positions, SL/TP/BE, aggregate risk/headroom, events, stale/disconnected | PENDING | Owner: Windows lane / operator. Actual shortcut/runtime checks owed, not mocked installer tests. |
| 4.6 | Check read-only routes, string IDs, valid snapshot/marker; closing a tab / stopping the monitor must not stop EA/companion; record one real safe restart; preserve journal/locks; mark the gap as a gap | PENDING | Owner: Windows lane. |

Milestone A verdict: NOT DONE. Tasks 1 (dated coverage),
3, and 4 are pending/blocked. No real Observe EA is running,
no migration is `committed_native`, no monitor is installed
or run for real.

## 2. Milestone B — remaining code before release freeze (rollout Tasks 5–6)

### Rollout Task 5 — Real signal diagnosis and technical follow-ups
(= cross-device Task 3, code part)

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 5.1 | Collect a real signal journal over a pre-declared intact window; for each setup, reconcile H1/sweep/protection/source/merge/SL/TP and the admission reason: Observe, clock/calendar, risk/margin, region lock, or startup cutoff; do not demand TradingView entry-count equality | PENDING (document-only plan) | Plan: `continuation/round13-task3-signal-report.md` §4. Owner: Windows lane / operator, after Task 5 (cross-device) provisions Observe. Real diagnosis cannot be replaced by fixtures and cannot be done on Linux. |
| 5.2 | If port doubt exists: hashed common-input pack + quality flags; compare native/Python journals over the whole window via `python scripts/compare_az03_native.py --pack <pack> --native <native> --report <report>`; gate: ZERO unexplained discrepancy, NOT equal TradingView count; no financial optimisation | PENDING | Command shape from rollout Task 5; `<pack>`/`<native>`/`<report>` are private window artifacts (OWED — no file yet). Owner: Windows lane. |
| 5.3 | Add direct native O1 assertion for `be_position_changed` after a journal error in TP correction; verify receipt/state unchanged wrongly, no extra SLTP send, restart/reconcile correct; test must be RED if the guard is removed; if torn-write remains open, reproduce separately or record the exact disposition; refused write does not prove torn-write recovery | DONE (code) / PENDING (native run) | `mt5/Tests/AZ03/ExecutionCases.mqh`: `AZExecutionO1ManagerGuardCases()` (14 asserts, magic 9701), called from `AZExecutionCases()`. Report: `continuation/round13-task3-signal-report.md` §1. Review: `continuation/round13-task3-signal-review.md` — PASS WITH LIMITATIONS (L1: would-send counterfactual not established; L1b: runner geometry unproven, false-fail risk). RED by sole-producer + mutation logic only, NOT an executed native RED run. Disposition (exact, carried): refused-write handling ONLY — NOT torn-write recovery evidence. Owner: Task 3 implementer/reviewer, 2026-10-30; Windows lane (GREEN confirmation). Mechanism (verified): protection is commit-before-amend + journal poison + management exact-target guard, NOT "manual_receipt is false". |
| 5.4 | Add G3 native boundaries: quote 15 s exact vs over, active-day boundary, rollover `quote_ready=false`; update exact case count and summary validator | DONE (code) / PENDING (native run) | `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`: Fixture H (12 asserts, magic 9787) + Fixture I (9 asserts, magic 9788). Report §2; review §4 — PASS WITH LIMITATIONS (L2: individual Pump asserts do not isolate counting; proof is in final-record asserts. L3 minor: Fixture H Wednesday assert not substring-isolated). No production code changed; ROUND6 real-quote-only counting untouched. Owner: Task 3 implementer/reviewer, 2026-10-30; Windows lane (boundary confirmation in the 133 run). |
| 5.5 | Fix only reproduced defects, run related tests, record reason/scope per change; close follow-ups by evidence or clear review disposition, not by calling informational "fixed" | DONE (code) | No defect reproduced in Task 3; no production source changed; no clock file touched. Report §5. Owner: Task 3 implementer, 2026-10-30. |

Counts (Task 3): execution 234 (197 + 17 + 6 + 14),
broker_sessions 133 (34 + 98 + 1 harness; driver 77 + 21).
Python pins pass on Linux: touched files 71 passed /
1 skipped / 1 failed (pre-existing powershell-environmental);
six-file set 206 / 1 / 21 (same 21 environmental failures).
Scoped Ruff clean on the two changed Python files.
Task 3 plan Done criterion is UNMET (real diagnosis pending,
§5.1) even though code preparation passes review.

### Rollout Task 6 — Native activation and trust
(= cross-device Task 4)

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 6.1 | Write/review a dedicated design and implementation plan for production activation: `InstallActivationEvidence` returns `release_producer_unavailable`, `EffectiveLive()` Tester-only; certificate passed alone cannot enable EA trading | DONE (design/security, code part) | Design: EA guide DESIGN-ONLY section (`docs/az03-mql5-ea.md`, "Native activation reader/integration: DESIGN-ONLY status"). Dormant reader: `mt5/Include/AZ03/Activation.mqh` (format `az03-activation-v1`, 17 fields, 23 refusal codes) + Python mirror `src/az03_native/activation.py`. Reports: `continuation/round13-task4-activation-report.md`, `continuation/round13-task4-activation-review.md` (PASS WITH LIMITATIONS). Owner: Task 4 implementer/reviewer, 2026-10-30. User approval A3 covers design/security only. |
| 6.2 | Design must bind certificate/trust/signed review to binding/build/config/reference, source closure, generation, expiry; resist replay/substitution/revoked key/None review age; any missing gate keeps Observe; choose native signature verification/transport and trust boundary before code, never a Python boolean as native authority | DONE (design) / PENDING (native signature mechanism) | Two-layer boundary (report §1.2): Layer 1 = Python verifier (signed Ed25519 final review `az03-final-review-v1` + current approved trust record + passed certificate); Layer 2 = issuance-only-after-Layer-1 + private-channel transport + native binding re-checks. The reader verifies NO Ed25519 signature. Honest limitation (carried): a forged file matching expected values would pass the reader alone — that is why it stays dormant. The future wiring step must design native signature verification (or a verified trusted local channel) first; the unsigned text format must never be wired as-is. Owner: future wiring step + independent design/security reviewer (real reviewer). |
| 6.3 | Resolve the certificate/build cycle: dormant reader in the final build BEFORE final Observe; capability/certification issued afterwards, outside source; old-build certificate grants nothing to a new build | DONE (ordering) / PENDING (execution) | Ordering in report §1.5. Reader landed in source before final Observe (this closure); capability issuance, final Observe, final review, and signing are all pending. Owner: Windows lane / operator / reviewer. |
| 6.4 | Implement the dormant/default-off path, independent review, Windows behavioural tests; no production trading test; preserve intended account/SL/TP/BE/risk controls | DONE (code) / PENDING (Windows behavioural tests) | Native cases: `AZActivationDormantCases()` (40 asserts) in `mt5/Tests/AZ03/ControllerCases.mqh`; Python mirror tests 25/25 pass on Linux (RED 25/25 before implementation, GREEN 25/25 after). Native cases UNCOMPILED on Linux — never native PASS. `Controller.mqh` untouched; `InstallActivationEvidence` still refuses `release_producer_unavailable`; `EffectiveLive` still Tester-only; reader not included by `Controller.mqh`. Reviewer limitations carried: F1 (4 refusal sub-cases Python-only — Windows lane must add native asserts, 329 → 333, or explicitly accept branch-level coverage); F2 (whitespace-only input diverges: Python → missing, native → version); F6 (harness is a single compilation unit including all case files, so every suite binary compiles the new definitions). Owner: Task 4 implementer/reviewer, 2026-10-30; Windows lane (329/333 run). |
| 6.5 | Perform C1–C8 with the correct roles: real operator/reviewer/key owner, fingerprint via an independent channel, private key outside repo, production pin never a fixture key, dependency/import audit, revocation/stale-copy refusal; do not invent a signed review or approved trust record | PENDING (all eight) | EA guide C1–C8 (see §5 below). Production pin EMPTY (`src/az03_native/observe.py:155`, `TRUSTED_REVIEW_KEYS = MappingProxyType({})`). No identity, fingerprint, or key invented; fixture key `fixture-key-1` is test-only and must never be pinned. Owners per step in §5. |
| 6.6 | Freeze source after code/pin stability; record exact source tree/build/reference/binaries; signed final review signs only the final closure/target; any later change requires revalidation/re-sign/recollection assessment | PENDING | Freeze rule stated in Task 4 report §7; freeze itself pending because the Windows final closure has not run, no C5 record exists, and no final Observe exists on this closure. No new build/reference hash exists to record (no Windows compile ran on Linux). The frozen tree for C5/C7 must include `activation.py`, `Activation.mqh`, the new controller cases, and updated `suites.json`. Owner: Windows lane + reviewer + key owner. |

Counts (Task 4): controller 289 → 329 (+40); total
3314 → 3354; all other suites unchanged. Wide Python scope:
396 passed / 2 skipped / 27 failed over 425, all 27
environmental (24 missing `.tmp/` manifest + 3 missing
`powershell`), none naming a Task 4 line. Scoped Ruff clean.

Milestone B verdict: code preparation DONE with the
limitations above; Milestone B as a plan milestone is NOT
DONE (real diagnosis, C1–C8, freeze, and Windows
behavioural tests are all pending).

## 3. Milestone C — release evidence on the exact final build (rollout Tasks 7–8)

### Rollout Task 7 — Final Windows gates and qualifying forward Observe

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 7.1 | Coverage matrix for the whole main spec; keep accepted proofs that still match source/runtime; re-run invalidated lanes fresh; new release closure needs native core/services/replay + full Python/monitor/browser as applicable, not just the eight ROUND11 suites | PENDING | Full specification in `continuation/round13-task5-pending.md` §3. Owner: Windows lane. |
| 7.2 | Run `python -m pytest -q`, scoped Ruff, `git diff --check`; save exit codes, pass/skip/failure, zero compiler errors/warnings; no rejected provenance, no edited nonces/source hashes | PENDING | Owner: Windows lane. Linux baselines for comparison only: six-file 206/1/21; wide 396/2/27 over 425 (all environmental, see §2). The `.tmp/` manifest must NOT be regenerated on the changed closure. |
| 7.3 | Install final binaries with current proofs, rebind config, re-verify migration/Observe identity per procedure; if identity/build changes, do not join an old collection as if it were the same build | PENDING | Owner: Windows lane / operator. |
| 7.4 | Collect at least two full server trading days + rollover + one accepted_setup from a real driver/Observe on the same broker; keep gaps/partial days; no machine-calendar weekend counting, no backfill, no freshness relaxation; no setup → extend | PENDING | Owner: Windows lane / operator. Friday 2026-10-30 (Asia/Bangkok) does not by itself count as a full Observe day; broker DST must still be proven independently. |
| 7.5 | Verify the `accepted_setup` source is the real Observe pipeline; no fill required; do not edit a record to reach the gate; attach canonical journal inputs for setup verification | PENDING | Owner: Windows lane. |
| 7.6 | Run evaluators `evaluate_observe`, `evaluate_broker_sessions`, `evaluate_clock`, `evaluate_calendar`, `evaluate_migration`, `evaluate_monitor`; expected status per gate: passed or pending with a real reason | PENDING | Owner: Windows lane + final reviewer. Evaluator functions exist (`src/az03_native/observe.py`, `src/az03_native/broker_sessions.py`) but have not been run on real final evidence. |

### Rollout Task 8 — Certification, handoff, separate Live permission

| # | Checkbox | Status | Artifact / command / result, owner, date |
|---|---|---|---|
| 8.1 | Final reviewer checks parity, risk USD 1000 + cost reserve, SL/TP/BE, owner/migration, installer/monitor actually run, clock/DST, observations, rollback, Telegram permission/result disposition; no unresolved Important/Critical | PENDING | Owner: independent final reviewer (real reviewer). Open items that would block this check are listed in §6. |
| 8.2 | Run verify CLI with `--manifest`, `--results`, `--observation` and trust options pointing at the approved record via an independent channel; expected: exit 0, certificate passed, `live_activation_allowed=true`, `activation_trust` passed; exit 2 = pending, exit 1 = failed; do not omit trust options to turn exit 0 into a release | PENDING | Command shape: `scripts/verify_az03_native_release.py --trust-record ... --verifier-root <executing checkout> --approved-verifier-source-sha256 <C5 record> --revoked-review-key-id ...` (exact record paths supplied by the ceremony, not invented here). Owner: reviewer + operator. Without a trust record the script says `activation_trust: not_checked` — exit 0 then does NOT establish trust. |
| 8.3 | Telegram real test only with separate permission: provision locally, one connectivity test with receipt, then outbox/dedup check when enabled; without permission record not-tested/disabled and have the reviewer confirm the disposition; do not claim a send | NOT AUTHORISED (pending separate permission) | Owner: user (separate permission only). Default disposition: disabled/not-tested, to be accepted by the final reviewer. |
| 8.4 | Write ready/pending/failed report and enable/stop/rollback runbook for the exact build; keep backup; rollback to Python must reconcile native locks/fills first, never run two execution owners | PARTLY DONE (this document + `return-status.json` + `round13-task5-pending.md` are the pending report and runbook draft) / PENDING (final ready/failed report) | Rollback (exact, §7 below) is defined here. The final ready/failed report cannot be written until §§1–3 gates close. Owner: coordinator (this draft) / final reviewer (final report). |
| 8.5 | Only when every gate passes, present the capability and the specific MT5 actions to the user; enabling Live is the user's own separate confirmation in MT5; this plan never enables Live or places an order itself | PENDING (and NOT AUTHORISED as an agent action) | Owner: user (separate Live decision, in MT5 only). See the acceptance runbook in §7. |

Milestone C verdict: NOT DONE. No final Windows gate, no
qualifying Observe collection, no certificate, and no final
review have occurred on the final closure.

## 4. Cross-device completion plan — Tasks 1–6

| Task | Status | Evidence / owner |
|---|---|---|
| Task 1 — Baseline, Windows runner, private continuity | RECORDED (baseline only, NOT return-ready) | `continuation/round13-task1-baseline-runner-report.md`, `continuation/receiving-progress.md`. Remote head verified at `eac8318` (blob SHAs: ROUND12 handoff `599a4b5da510f2fd8dd1370f20729d8e73380098`, cross-device plan `d22b93eccdf2503e39a3d06238183d63fe225413`, rollout plan `a08ec67576bd79ec982c23f59780e79454b7e1cc`, clock design `11dabbdf593db3df0fdbc19214c1b3295cba1ab4`, clock subplan `b12f59bc8d293d3fcd74af7112aafecb850b8bde`, EA guide `78acbed986e42323ce422bb4a3db6c315bad87ab`). This machine: Linux Ubuntu 24.04.5 LTS, Python 3.12.3, no MT5/MetaEditor/PowerShell/Wine, no approved Windows runner, no operator channel, no private state. Final runtime target: prefer the existing Windows target; no extra migration on return. Approvals ledger A1–A4 (§8.4 of the Task 1 report). Owner: Task 1 implementer, 2026-10-30. |
| Task 2 — Operating clock (subplan Tasks A/B/C/E; Task D already done) | DONE (code, fixed + re-reviewed) / NOT DONE (plan Done criterion) | Implementer: `continuation/round13-task2-clock-report.md`. First review: `continuation/round13-task2-clock-review.md` (A PASS WITH LIMITATIONS, B PASS WITH LIMITATIONS, C FAIL on F-C1–F-C4, E PASS WITH LIMITATIONS, overall NOT DONE). Fix: `continuation/round13-task2-clock-fix-report.md` (F-C1–F-C4 fixed, Ruff 12-file scope clean, Loop operating Step wired in code). Re-review: `continuation/round13-task2-clock-rereview.md` (fix round CLOSED in code; Task 2 overall NOT DONE — no native-runner proof, no production tick plumbing, no usable approved input coverage, no real Observe). Code counts: controller 289, state 86, services 348 (Windows-pending). Six-file Python: 205/1/21 after the fix round. Owner: Task 2 implementer/reviewers, 2026-10-30; Windows lane (native + coverage). |
| Task 3 — Signal/BE/session follow-ups before final freeze | DONE (code) / NOT DONE (plan Done criterion) | See §2, rollout Task 5. Owner: Task 3 implementer/reviewer, 2026-10-30; Windows lane (native + real diagnosis). |
| Task 4 — Dormant activation, independent trust, final freeze | DONE (code/design) / NOT DONE (as a whole) | See §2, rollout Task 6. Owner: Task 4 implementer/reviewer, 2026-10-30; operator/reviewer/key owner (C1–C8); Windows lane (native + freeze). |
| Task 5 — Windows target run, native migration/monitor, sufficient real Observe, certificate | PENDING (record only) | `continuation/round13-task5-pending.md` (this round's Task 5 record — a specification of owed work, NOT evidence). Owner: Windows lane / operator / final reviewer. |
| Task 6 — Verified return, no technical debt | THIS DOCUMENT + `continuation/return-status.json` (draft, pending/blocked — not a ready claim) | Owner: Task 6 implementer (this round, 2026-10-30). Push of these files is NOT authorised by this document; the pushing agent runs its own `git diff` vs `eac8318` and verifies remotely before any push. |

## 5. C1–C8 trust ceremony — all PENDING (owners and evidence owed)

Source: EA guide "ROUND8 Stage 5 — Trust ceremony checklist
(PREPARE, do NOT perform)" (`docs/az03-mql5-ea.md`). No step
was performed, no identity/reviewer name/fingerprint/key was
invented, no fixture key was pinned, no private key was
created, received, or transmitted. Production pin stays EMPTY.

| Step | Owner | Evidence owed on completion |
|---|---|---|
| C1. Reviewer identity, verified via an independent channel | Operator + reviewer | Independent channel used, date/time, reviewer identity exactly as confirmed — recorded outside the bundle. Stop if identity cannot be confirmed independently. |
| C2. Second-channel fingerprint verification | Reviewer + operator | Reviewer's Ed25519 public key (raw 32 bytes, as agreed) and fingerprint via a channel independent of the bundle and, where possible, of C1. Both channels, fingerprint as received on each, confirmation no private key was transmitted. Stop on any mismatch or any private key offered/received. |
| C3. Recorded trust decision OUTSIDE the bundle | Operator | Decision record (location/reference, date, reviewer, key id, fingerprint, verifier source) + its separate review record. Stop if it names a test-fixture key (in particular `fixture-key-1`), a key whose private half is known to anyone other than the reviewer, or a reused key id. |
| C4. Pin into reviewed verifier source | Operator + reviewer (reviewed change) | Reviewed change reference, diff confined to the pin in `observe.py` `TRUSTED_REVIEW_KEYS`, fingerprint recomputed from landed source matching C2. Stop if the change touches any guard, pins anything other than the C2 key, or the pinned key mismatches C2. |
| C5. Second-channel pin verification + fresh trust record over the FINAL FROZEN tree only | Second party / operator via second independent channel | Frozen-tree identifier/hash, second-channel fingerprint comparison result, fresh `verifier_source_sha256`, full file map, independent channel by which the approved record was obtained. Scope: every `.py` under `src/az03_native/`, `scripts/verify_az03_native_release.py`, `contracts/az03-native-v1.schema.json`, `contracts/az03-verifier-dependencies.json`, `pyproject.toml`. Any source change after the record — including `activation.py` — invalidates it. A bundle-supplied record is not approval. |
| C6. Dependency pin and lock-vs-import audit before approval | Windows lane / operator | Install exactly `cryptography ==50.0.2` before an activation trust check; run `trust_record.audit_verifier_dependencies()` / the audit test on the real final frozen tree; confirm the AST scan finds exactly `["cryptography"]` and the lock audit passes. This audit is a process control deliberately not wired into `check_activation_inputs()` — approving a record without running it would not be caught by the gate. Stop on version mismatch, imported-but-unlocked or locked-but-unimported packages, or an audit not run on the final frozen tree. |
| C7. Fresh certification only, with the current approved record | Reviewer + operator | Only after C1–C6: fresh certificate signed by the newly pinned key (`az03-final-review-v1`), dated within 90 days (`REVIEW_MAX_AGE_DAYS = 90`), checked with the current approved record (`verify_az03_native_release.py --trust-record ...`, `--verifier-root` resolving to the executing checkout, `--approved-verifier-source-sha256` matching C5, `--revoked-review-key-id` as applicable). A pre-ceremony certificate does not become valid retroactively. Without a trust record, exit 0 does NOT establish trust. Passing this gate still does NOT activate Live. Out-of-band installer/Telegram dispositions are checked separately. |
| C8. Revocation procedure, including demonstrated stale-copy refusal | Operator + reviewer | Immediate refusal via `--revoked-review-key-id` / `revoked_key_ids` (collection of non-empty strings; a bare string refuses on type). Durable revocation: remove the pin, issue a new approved trust record, re-certify. Mandatory demonstrated stale-copy refusal: run the OLD verifier tree (still containing the removed pin) against the NEW record and confirm refusal, before relying on revocation. Stop if stale-copy refusal cannot be demonstrated or any step proceeds on a revoked-key certificate. |

Private keys stay outside Git, always. No C-step may be
performed by an agent in chat; each needs the named real party.

## 6. Skips, refusals, open reviews, and carried limitations

### Skips and refusals (all deliberate, all recorded — none is a pass)

- Native/Windows runs skipped on Linux: no MetaEditor/MT5/
  PowerShell exists here. Every native case from Tasks 2–4 is
  UNCOMPILED on Linux and is NOT marked PASS. No skipped
  native/Windows test is reported as passed anywhere in this
  handoff.
- Python test skips: six-file baseline 1 skip; wide scope
  2 skips — native opt-in / environmental skips, not passes.
- `.tmp/` reference manifest deliberately NOT regenerated
  on the changed closure (see §3, rollout Task 7, item 7.2).
- ROUND11 proposal NOT extended, NOT reused, NOT overwritten;
  its TTL is NOT extended and no quote+1-second usability is
  claimed.
- Pending order in the 2026-10-30T08:35:46Z snapshot NOT
  cancelled; the snapshot is NOT treated as current state or
  as a startup attestation.
- Telegram real send NOT performed (no separate permission);
  disposition is disabled/not-tested, pending final-reviewer
  acceptance.
- No evaluation test trade, no account order to "prove"
  readiness, no demo/evaluation ownership mixing.
- No push, PR, or merge by any ROUND13 task; no push is
  authorised by this document.

### Open reviews and carried limitations (must stay visible)

- **Task 2 coordinator acceptances R1–R3** (from the
  re-review; no further code round needed for these):
  - R1 — the stale-quote reading of "Confirm-expired"
    satisfies the substance: a Stage-valid proposal whose
    candidate lease observation sits 700 s before the
    current bound quote is refused at Confirm with
    `operating_quote_stale`, state unchanged. The literal
    `operating_lease_expired` path through `Now` is
    unreachable (pair-age freshness fires first); the
    Controller post-`Now` recheck is defense-in-depth.
    No code round needed; the coordinator records this
    acceptance (this handoff is that record).
  - R2 — F-C4 gate limits accepted as a limitation for now:
    the Python coverage gate enforces length + non-empty/
    format only (no 64-hex requirement, no strict-increase
    check, no value-matching — impossible at that gate's
    interface, which carries only the head). Native append
    + replay cover values. Hardening to 64-hex + strictly
    increasing records is a NAMED FUTURE SMALL FIX, not a
    Task 3/4 blocker.
  - R3 — collection-identity condition for Windows
    byte-equality proof: the Windows fixture's Python
    `collection_id` must equal its configuration id (native
    has no separate collection-id field in `AZState`, so
    native collection IS the configuration id).
- **Task 2 residuals still owed (Windows/operator lane):**
  - R4 — production tick plumbing: `mt5/Services/AZ03Network.mq5`
    never calls `SetBoundQuote`; no production run can
    acquire an operating lease today. Needs an MT5
    tick-plumbing design decision + service-program change
    + Windows demo. (Blocked sub-gate B2.)
  - R5 — pair-level vs per-request bracketing: the wired
    Step uses Step-level quotes for both HTTP proofs,
    satisfying acquire's pair-level check but not the
    design's per-request standard. The design must be
    amended to pair-level (with the Step interval stated)
    or per-request plumbing required; NO per-request claim
    may be made meanwhile. (Blocked sub-gate B2.)
  - R6 — service-side build/reference binding stays
    operator-provisioning (Loop has no constants to
    compare); mitigated EA-side by policy/lease checks
    rejecting mismatched frames. Operator procedure +
    Windows demonstration owed (EA rejection of a
    mismatched service policy, or matching-policy
    acceptance).
  - R7 — Python F-C5 check skips string-only regions
    (documented fixture limitation).
  - R8 — hygiene: `__pycache__` / `.pytest_cache` /
    `.ruff_cache` excluded at push; pushing agent runs its
    own `git diff` vs `eac8318`.
  - F-A1 — Python trailer decode weaker than native
    (documented residual; no production caller uses the
    Python decode).
  - F-B1 — `MathRand` seeding gives per-process freshness,
    not cryptographic unpredictability; acceptable only
    because the challenge is published in the clear and the
    binding guarantee is the equality checks.
- **Task 3 limitations:** L1 (would-send counterfactual not
  established — the case proves exact-code refusal, not a
  would-be send); L1b (runner geometry unproven — false-fail
  risk); L2 (individual G3 Pump asserts do not isolate
  counting — fixture-as-a-whole proves the boundary); L3
  minor (Fixture H Wednesday assert not substring-isolated);
  L4 minor (the "-k o1" 4-passed figure is a selection count,
  not 4 new tests; genuinely new Python tests are the
  misstatement pins test and the G3 count test, plus the
  updated O1 count test).
- **Task 4 limitations:** F1 (4 refusal sub-cases Python-only
  — see §2, rollout Task 6, item 6.4); F2 (whitespace-only
  input diverges: Python → missing, native → version);
  F3 (trailing-newline handling depends on MetaEditor
  `StringSplit` behaviour — Windows 40-case run must
  confirm; false-fail risk, not false-pass); F4 (future
  native-signature mechanism only sketched); F5 (reader
  binds `evidence_id` / `review_key_id` by presence only,
  not equality to certified values — the wiring step must
  add equality per the guide's replacement condition step 2
  and demonstrate forged-file refusal); F6 (harness is a
  single compilation unit — every suite binary compiles
  the new definitions); F7 informational (count-pin test
  call-site assert is looser than a body scan; property
  verified by brace scan).
- **Task 4 future wiring step (separately-reviewed, NOT
  authorised here):** (a) native signature verification (or
  verified trusted local channel) design + signed capability
  format — the unsigned `az03-activation-v1` text format
  must never be wired as-is; (b) `evidence_id` /
  `review_key_id` equality to certified values; (c) wiring
  into `InstallActivationEvidence` / `EffectiveLive` only
  after bundle + verify exit 0 + out-of-band checks + a
  passing pure `request_activation()` check, with the
  Tester-only guard replaced/qualified deliberately, never
  silently deleted; (d) demonstrations (valid capability
  still does not open Live before wiring; forged file
  refuses after wiring); (e) Windows/MT5 verification;
  (f) its own independent design/security review by a real
  reviewer. Until (a)–(f) are done, a capability file must
  never be placed where a production EA could read it as
  authority.
- **Docs-only (f) passage corrections (carried from ROUND8,
  open docs item — NOT silently fixed here):** the ROUND8
  handoff (item 10) lists docs-only corrections to two
  stale Stage 5 passages about item (f) (non-dict startup
  wording) — the EA guide passage (cited there as
  `:1418-1428` in the then-current guide) and the Stage 5
  checklist P6 row — to read CLOSED, superseding the
  deferred wording in the historical Stage 5 report. In
  this tree the EA guide P6 passage already reads CLOSED
  ("CLI wording item (f) is CLOSED: ROUND8 wired
  `--observe-startup` through `migration.parse_observe_startup()`",
  with the correction note following it). The owed docs
  check is therefore: confirm BOTH passages (guide P6 and
  checklist P6 row) read CLOSED against the ROUND8 handoff
  before any release claim, and correct any passage that
  still reads deferred — as a docs-only change, without
  touching source, guards, or counts. This handoff does not
  make that edit (its deliverables are exactly the three
  Task 5/6 files), and the item stays open until that
  confirmation is recorded.
- **ROUND12 blockers still standing (unchanged):**
  - B1 (above): The5ers FAQ gives only GMT+2 winter /
    GMT+3 summer, no dated transition — do not select EU/NY
    DST or derive +3h from profit/correlation.
  - ROUND11 proposal expired 2026-10-30T06:55:08Z,
    unconfirmed — do not extend TTL or claim quote+1-second
    usability.
  - Snapshot diagnostic 2026-10-30T08:35:46Z (0 positions /
    1 pending order) is not current state or startup
    attestation — full-flat gate not bypassed, do not cancel
    the order.
  - Economics/daily baseline/ledger must be fresh and
    account-correct; do not infer past-midnight equity from
    current balance; do not fabricate dashboard evidence.
  - Native activation still refuses
    `release_producer_unavailable`; EffectiveLive still
    Tester-only; certificate exit 0 alone does not enable
    production trading.
- **O1 informational (unchanged):** publication unmoved;
  the O1 regression asserts (17, ROUND6) remain intact;
  Task 3's direct manager assertion is refused-write only
  (see §2, rollout Task 5, item 5.3).
- **Task 2 review residuals R1–R8 as recorded in the
  re-review are NOT dropped by this handoff** — R1–R3 are
  accepted above, R4–R8 are carried as owed items above.
  No Task 2 review residual is closed by code review alone;
  each closes only on its Windows/operator evidence.

## 7. Recipient acceptance runbook + rollback

### Who the recipient is

The recipient is the Windows reviewer/operator on the
EXISTING Windows target — the machine that produced the
ROUND11/Task2 Windows evidence — with access to the MT5
terminal, MetaEditor, PowerShell, the operator channel, and
the private state via a permitted secure channel. If the
recipient is on a DIFFERENT device, this runbook does NOT
suffice (see "If the target differs" below); the status
would remain pending/blocked, not ready.

### Acceptance runbook (exactly three steps — and their limits)

The runbook contains exactly: (1) the hash/proof/trust
check, (2) the read-only runtime Observe/health/owner check,
and (3) the separate user Live decision. These three steps
can suffice ONLY after §§1–3 gates are closed and the
status is re-issued as `RETURN_READY_FOR_LOCAL_ACCEPTANCE`
by a later handoff. They do NOT suffice today — today the
status is `CODE_COMPLETE_EXTERNAL_GATES_PENDING`, and the
real prerequisites are the pending/blocked gates in §6 and
in `return-status.json` (`remaining_operator_actions`).
Do not run this runbook as an acceptance today and call the
result a pass; running it today is a gap-finding exercise.

**Step 1 — Hash/proof/trust check (read-only, no MT5 action).**

1. Confirm the branch head and the pushed tree: the pushed
   commit (once a pushing agent has pushed this round —
   no push has happened yet), the final source tree hash
   (recompute per `return-status.json`'s stated method on
   the pushed tree; the hash in that file is labelled
   not-final until the Windows closure runs), and the
   build/reference hashes produced by the Windows
   `export_az03_native_reference.py verify` run (§3 of the
   Task 5 record). Any mismatch stops acceptance.
2. Confirm the native lane: `scripts/test_az03_mql5.ps1`
   output with 0 errors / 0 warnings and the exact §2.1
   registry counts (controller 329, or 333 with F1 asserts;
   execution 234; broker_sessions 133; management 403;
   state 86; services 348; all others per registry),
   plus replay, on the same closure.
3. Confirm the Python lane: full `python -m pytest -q`
   output on the frozen source, scoped Ruff, and a clean
   `git diff --check`, with every environmental failure
   resolved or explicitly dispositioned.
4. Confirm trust: C1–C8 evidence (§5), the fresh C5 trust
   record over the final frozen tree, the fresh C7
   certificate, and the verify-CLI result — exit 0,
   certificate passed, `activation_trust: passed`,
   `live_activation_allowed: true` — with the approved
   trust options actually supplied. Exit 2 is pending;
   exit 1 is failed; `activation_trust: not_checked` is
   NOT trust. Confirm the production pin is the C2 key
   (never `fixture-key-1`) and the dependency audit
   (`cryptography ==50.0.2`, AST scan exactly
   `["cryptography"]`) ran on the final frozen tree.
5. Confirm the Task 5 record's evidence inventory:
   installer preview/apply outputs with independently
   hashed files, the immutable proposal with independent
   bytes decode, the real `committed_native` receipt, the
   monitor installer outputs, the ≥2-day + rollover +
   accepted_setup collection on the same final closure/
   config identity, the Task 3 real diagnosis with zero
   unexplained discrepancy (if the differential ran), and
   the evaluator outputs (passed or genuinely pending).

**Step 2 — Read-only runtime Observe/health/owner check
(no trading action, no AlgoTrading change, no Live change).**

1. On the prepared Windows target only: EA attached in
   Observe, Panel/health shows effective Observe (never
   Live, never an entry request), Timer/server epochs
   advancing, clock/calendar matching config/map, owner
   held for the bound directory, account snapshot connected
   and complete with binding equal to the artifact binding.
2. Monitor (read-only): heartbeat, mode Observe,
   clock/calendar, setup/rejection display, positions,
   SL/TP/BE, aggregate risk/headroom, events, stale/
   disconnected behaviour — all as actually observed, not
   as mocked or fixture values.
3. Migration/ownership: `committed_native` receipt present
   and verified; 2 consumed regions / 2 attempts / watermark
   unchanged; legacy entry/amend paths blocked by native
   ownership; single execution owner (no second owner, no
   parallel Python owner).
4. Stops: any halt, unclear/unreconciled execution, open
   position / pending order / amendment that was not
   already dispositioned, wrong account/server/symbol/magic,
   expired evidence, changed artifact/installed-file hash,
   binding/build/config/reference/migration identity
   mismatch, `INIT_FAILED` or non-Observe Panel state, or
   any need for an AlgoTrading/Live/Telegram change — any
   of these stops acceptance and returns the handoff to
   pending. Resolve the condition; never delete, close, or
   relabel anything to make it pass.

**Step 3 — Separate user Live decision (user only, in MT5 only).**

1. Enabling Live is a separate, explicit user confirmation
   in MT5, AFTER Steps 1–2 pass and AFTER the status is
   re-issued as return-ready. No agent, plan, certificate,
   or handoff enables Live.
2. Even after a Live decision, the separately-reviewed
   activation wiring step (§6, Task 4 future wiring) must
   have landed first: the dormant reader alone never
   authorises Live, and the unsigned `az03-activation-v1`
   text format must never be wired as-is.
3. If the user declines or defers Live, production stays in
   Observe. That is a complete and acceptable outcome for
   this handoff; it is not a failure of the return.

### If the target differs (a different return device)

A different return device needing migration, rebuild/rebind/
recollection, or clock recovery is STILL PENDING — it is
not a "simple check". The explicitly owed tasks are:

1. **Private-state transfer:** deliver the §5 private items
   from the Task 1 report (binding, migration-prepared
   artifact, projection, legacy home state/ledger/locks/
   ownership origin) via a permitted secure channel, with
   checksums verified before and after transfer. Until
   then, real cutover is refused; never start empty or
   reset history/halt/locks.
2. **Runtime/provenance re-validation:** terminal binary and
   data-directory origin check, terminal binary hash vs
   the validated controller build provenance, service and
   EA source closures from the same terminal runtime.
3. **Rebuild/rebind:** reinstall from the final closure with
   current proofs (§3 of the Task 5 record), rebind the
   config to the new target, and re-verify migration/
   Observe identity per procedure. Prior evidence does not
   automatically carry over.
4. **Recollection:** any Observe collection tied to the old
   target/identity does not certify the new target. The
   ≥2 full broker trading days + rollover + accepted_setup
   must be recollected on the new target's final closure/
   config identity, with gaps retained.
5. **Clock recovery:** if the move creates a clock gap,
   handle it under the approved operating-clock recovery
   path (Stage/Confirm with the trailer checkpoint, strict
   gap recovery, same-offset refresh with exposure) —
   never by editing collection history, remapping consumed
   timestamps, or backfilling. A gap that cannot be
   recovered under that path stays a gap and keeps the
   affected gates pending.
6. **Trust re-issue:** a target change invalidates the
   frozen-tree/trust-record binding; C5/C7 must be redone
   over the new frozen tree/target before any activation
   claim.

### Rollback (exact)

If any acceptance step fails, or if the user declines to
proceed, roll back to exactly this state — no further action
is authorised by this handoff:

- Return to the `eac8318` tree state plus the ROUND13
  Tasks 2–4 code as recorded here (local, unpushed, until
  a pushing agent pushes and verifies remotely). No Live.
- No cutover: production stays in Observe; the legacy state
  (archive, ledger, attempts, consumed regions/watermark,
  halt files, locks) is preserved exactly as before; no
  halt/ledger file is deleted; no order is closed to force
  anything; no history/halt/lock is reset.
- No migration commit is undone by deleting evidence: if a
  fence was staged but no operator Import/Commit occurred,
  the home stays unfenced-or-resumable per EA guide P4
  (resume only via `running_ea_migration` with a fresh
  attestation); if a commit occurred, it stands as native
  evidence and any return to Python must reconcile native
  locks/fills first — never run two execution owners.
- No AlgoTrading change, no Telegram send, no evaluation
  test trade, no guard weakened, no proof/hash/nonce changed
  to legitimise a new source.
- `live_enabled: false` throughout rollback and after it.

## 8. Honest closing statement

Task 5 is PENDING (record only). Task 6's return draft is
written, but the return is NOT ready: **Task 15 / release is
NOT complete, Live stays disabled, production stays in
Observe, and Windows gates remain pending until a real
Windows runner / operator execution provides them.**
Code review — however thorough, and however many Python
tests pass on Linux — is not native acceptance, not real
Observe evidence, and not release certification. The next
honest status change requires, at minimum: a Windows lane
run on the final closure with the exact registry counts and
0/0 compile; operator Import/Commit producing a real
`committed_native` receipt; a real monitor run; ≥2 full
broker trading days + rollover + 1 real accepted_setup on
the same final closure/config identity; the Task 3 real
diagnosis; C1–C8 with a real reviewer/key and an independent
fingerprint channel; a fresh trust record and certificate
with verify exit 0, `activation_trust: passed`, and
`live_activation_allowed: true`; and the tick-plumbing and
dated-evidence blockers resolved — not worked around.
Until then, this handoff's job is to make the remaining
work precise, owned, and checkable — not to call it done.

## 9. Secret scan over this file

Method: grep for private-looking patterns (private values,
binding/credential/ledger content, keys, fingerprints) and
manual review of every match. Result: PASS — no private
content. The only hash-like values are intentional public
ledger names/hashes already present in the ROUND12 handoff
and Task 1 ledger (ROUND11 build/reference/runtime hashes,
migration projection digest, expired-proposal timestamp,
Task 1 blob SHAs, fixture values `fixture-key-1` /
`fixture-server` as forbidden/test-only examples). No binding
content, credential, account number, key, fingerprint,
ledger content, or binary is present. Generic denial wording
only ("no private key was transmitted" is a ceremony stop
condition, not a value).
