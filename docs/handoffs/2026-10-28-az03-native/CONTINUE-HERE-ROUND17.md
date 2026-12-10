# ROUND17 — Windows acceptance after ROUND16 Linux source completion

Start here, then read
`continuation/round16-taskD-return-review.md` (the whole-return
review: resolution audit, full-Python classification, native count
reconciliation, inventories, status decision). The ROUND16 handoff
(`CONTINUE-HERE-ROUND16.md`) and its §A/§B/§C checklists are the work
specification this return closes at code level; do not re-read older
handoff generations for work content. Repository branch:
`feature/az03-native-mql5`. Received base for ROUND16:
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`.

**Status: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.** No release
certificate, no actual Observe acceptance, no migration commit, no
Live or Telegram enable. This file is a local continuation record;
its presence is not a push claim.

**Base for ROUND17 = the local tree state described here, NOT a
pushed commit.** The ROUND16 tree at `~/workspace/az03/2c8e290/` is
LOCAL-ONLY and has NOT been pushed — push needs a separate user
go-ahead (confirmation 1 below, first among them). This tree carries
no `.git` metadata, so no git diff against base `2c8e290` was
possible on the Linux side; a blob diff at push time (with that
go-ahead) is the stronger scope proof, as in ROUND13/ROUND14. The
tree's frozen hash is recorded in
`continuation/round16-final-tree-hash.txt` (method: SHA-256 over
sorted per-file SHA-256 lines, excluding `__pycache__/`,
`.pytest_cache/`, `.ruff_cache/`, `.tmp/`, `*.pyc`, and the hash
record file itself, which is excluded because it contains the hash
value). Any file change after that hash invalidates it: recompute
before quoting it for a changed tree. Label: NOT-FINAL until Windows
closure runs.

## What ROUND16 completed (code level only, Linux side)

All of the following are reviewed at code level + Python mirror
level. Every native case is NOT RUN here (no MT5/MetaEditor/
PowerShell/Wine/runner/private state on the Linux machine) and native
compilation is unproven here. Nothing below is Windows/MT5 proof,
native acceptance, or release certification.

- **Task 1 baseline** — tree verified against base `2c8e290`; no
  source change.
- **P1+P3 canonical 258-bound path work** — ACCEPT WITH LIMITATIONS.
  The bound is 258 UTF16 units at the store boundary on every
  publication path traced; the Tester-only short root
  `AZ03-T/<32hex>/` is accepted alongside the 43-char root;
  production roots unchanged. Never loosen the bound to 259.
  Services fixture migration remains OPEN with the services owner.
- **P2+P4 coalesce/recovery** — FIXED and parent-verified. Producer
  Poll uses the actual committed writer digest (captured after
  commit and the writer-independent group append); the controller
  recovery case uses a genuinely published head + coverage fixture
  under the short root. The one FAIL finding (registry count) was
  fixed by the fix worker (producer 77 literal + 1 harness = 78,
  total 3610).
- **Section A (wire/lease contracts)** — PASS WITH LIMITATIONS.
  F2 absent optional-text sidecar contract resolved (canonical
  encoder native-identical, legacy format preserved/versioned with
  a tested migrate path, frozen bytes unchanged); strict same-head
  lease equality restored (changed lease id against the same head
  refuses); the wrapped-head 768 decision returned OPEN (stored
  head 817 > 768, no limit changed). Section A M1 was later closed
  by Section C (below).
- **Section B (bounded replay/restart)** — PASS WITH LIMITATIONS.
  ≤256 distinct records per Timer call, no production full-prefix
  loop in the Timer path, PENDING installs nothing,
  accept-only-after-commit with commit-time marker/`Now` recheck,
  restore from verified retained head with no lease revival and no
  outage backfill. Section B M1, M2, and M6 were later closed (or
  closed-with-residual) by Section C (below).
- **Section C (native ceremony/export)** — PASS WITH LIMITATIONS.
  Panel candidate-request publication + native `ValidateCandidate`
  via the real producer, immutable file store, and replay cursor;
  Initial AND recovery Confirm (candidate gate first, then
  Observe/flat/resolved guards, policy authorizability or
  checkpoint staging); commit-once + descriptor-last export +
  journal-tip repair helper; Loop load gates refusing absent/torn/
  foreign/stale/revoked exports before acquisition; Python Confirm
  hardened (complete bound account, explicit lease, monotonic
  non-future time, consumed-mapping recompute, store replay when
  supplied). Total suites 3650: clock_provisioning 76,
  clock_integration 71, clock_producer 85, controller 334.
- **Task D (this return)** — whole-return review
  (`continuation/round16-taskD-return-review.md`); resolution audit
  of every ROUND16 review finding; full Python run with classified
  counts (§ "Evidence from the Linux side" below); native count
  reconciliation (clock suites literal+1, controller executed
  count 334, 12 loop/vector suites left to observed counts); one
  mechanical fix only (activation pin test, § "Evidence"); this
  handoff; and the tree-hash record. No new feature implementation.

### Closures verified by Task D (do not reopen without new evidence)

- Section A M1: `service_contracts.py:3295-3303` refuses empty
  coverage carrying proof references unconditionally, mirroring
  native — CLOSED.
- Section B M1: `RestoreViewFromCursor` passes cursor-verified
  coverage directly; `RestoreView` refuses a non-empty view and
  validates rows — CLOSED (residual: `RestoreView` itself remains
  directly callable; only tests call it; future production wiring
  must use `RestoreViewFromCursor`).
- Section B M2: commit-time marker/`Now` recheck now runs for EVERY
  frame reaching completion, advancing and repeat alike —
  CLOSED.
- Section B M6: mirror phase-0 marker-instance alignment —
  CLOSED WITH DOCUMENTED RESIDUAL (mirror proves marker
  consistency, not fresh disk-read freshness; native Timer
  provides the fresh read).
- P2P4 I1/M1/M3: registry correction, report wording, Ownership
  comment — CLOSED (fix worker, parent-verified).
- P2P4 M9: no own long-root-refusal assert for the recovery case —
  CLOSED as acceptable (covered by the Timer block's case).

## Why the status stays CODE_INCOMPLETE (not IMPLEMENTATION_REVIEWED)

Task D judged that `IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING`
would overclaim, because three items are unfinished source/spec
work, not Windows execution gates: (1) the §A wrapped-head 768
decision is unmade by the design owner (stored head 817 > 768; the
48 h total is unre-derived); (2) the services fixture migration
decision is unmade by the services owner; (3) the registry counts
are predictions, not observed runtime counts. Added to those are
the small native gaps (Section C M1 coverage comparison, M3 repair
wiring) and every Windows gate below. Neither status means
release-ready. The M1/M3 gaps are fail-closed (verified coverage is
discarded, never installed; export failure poisons, never presents
a partial export as current) — they are carried limitations, not
hidden authorization holes — but they are still unfinished work, so
they are listed as OPEN below rather than absorbed into a
"reviewed" label.

## Evidence from the Linux side (what it does and does not prove)

- **Full Python (final run, after the pin fix): 92 failed, 2827
  passed, 36 skipped, 22 errors, 46.66 s**, from the tree root
  with `PYTHONPATH=src:tests` in an isolated `/tmp` venv holding
  the declared dependencies (`backtesting`, `python-dotenv`) plus
  `ijson`. Log:
  `continuation/round16-taskD-full-pytest.log`. Classification
  (full detail in the Task D review §4): every failure/error is
  environmental for this partial tree — missing
  `.tmp/az03-native-reference-final/manifest.json` (migration,
  observe, installer, strategy, contracts-vectors, stage3/stage4
  identity branches), missing `powershell` (runner, execution,
  service_contracts), Windows-only modules/APIs (`MetaTrader5`,
  `ctypes.windll`), and missing report artifacts (cross-asset).
  All 36 skips are pre-existing opt-in/Windows/playwright gates.
  **This is NOT a full pass and must not be quoted as one.**
  The Windows lane must re-establish full pytest from scratch on
  the frozen source; neither the 92/22 partial-tree figures nor
  the older Windows 2880/22 final03 figure validates this closure.
- **Scoped Ruff (ROUND16-touched Python files + pin test): all
  checks passed.** Full-project Ruff: 2 pre-existing E501 long
  lines in `tests/test_cross_asset_strategy_transfer.py` (untouched
  by ROUND16), reported not fixed. Python 3.12.3, Ruff 0.17.3.
- **Native counts:** clock suites reconciled literal+1
  (provisioning 75+1=76, producer 84+1=85, integration 70+1=71);
  controller reconciled as an executed count (direct 237 +
  subfunctions 96 + harness 1 = 334, derivation in the Task D
  review §6.3); feed/replay/migration/broker_sessions also satisfy
  literal+1; the other 12 suites (contracts, h1, ifvg, strategy,
  order_block, state, risk, execution, execution_tester,
  management, services, observe) are loop/vector-driven and were
  NOT statically reconciled — they await observed counts.
- **Guards verified unchanged:** 258, 600/300/3000, 2000 ms,
  `release_producer_unavailable`, Tester-only EffectiveLive,
  1 GiB/record/batch, USD1000/order, TP 2.25R, SL, BE, regional
  locks, daily 3%, floor 90000, buffer 200.

## Windows lane execution order (do these in order; stop at any blocker)

1. **Compile first** — native suites serially via
   `scripts/test_az03_mql5.ps1` with 0/0 compile. Any compile error
   is a blocker, not a test failure to work around. Record the
   Common path length (resolved home + suffix arithmetic) with
   every integration/services result: Timer positive fits only
   while Common ≤ 60 units; services 43-root publication only
   while Common ≤ 57. On Common ≥ 58, expect the services Loop
   block and (pre-P2P4-shape) controller recovery case to refuse
   at the capacity gate — that refusal is the reviewed behaviour,
   not a regression to work around by loosening the bound.
2. **Proof revalidation** — correct `suites.json` to OBSERVED
   runtime `case_count` values for all 22 suites (registry I-4).
   Confirm controller 334 as observed (or correct registry + pin
   to the observed value, and record which executions account for
   the +2 delta from the old 289+40+3 formula). Confirm the
   ServiceRuntime hex64 fixture fix, the Section A M5
   boundary-equal Accept timing, the Section B native call-count
   bounds (~2B−1 `Advance` calls; 3-batch frame needs 5, restart
   frame ~6), and the Section B marker-block timing inside the
   3000 ms window across the two 1001 ms refresh waits. Confirm
   no consumer ignores `End()` after a bare-optional decode
   (Section A M2).
3. **P4 diagnostics** — six controller phase failures (rejection/
   management phase progress, two variants) + ~299 s latency gap
   after `local_input_bound_directory`: collect both Ticks'
   health reasons, gate inputs, per-ticket sends, History-advance
   consumption, strategy Step error, Init error code, `Load`
   return code, and service.bin existence before AND after the
   gap; compare standalone local-input vs full preceding-case
   order. Do NOT infer a new Load algorithm bug (its source is
   unchanged across 1fee133/dcab4df/current). No fixable defect
   is visible from Linux; the failure signature for the
   `operating_coalesce_commit` path is recorded in the Task D
   review (P2P4 M2) for recognition. Do not propose a fix until a
   gate is identified by these diagnostics.
4. **Full pytest on the frozen source** — full checkout (including
   the `.tmp` reference artifacts and Windows tools), same
   commands as the Task D review §4 but with the project's real
   environment. Re-classify every failure/skip/error from scratch.
5. **Installer preview, then apply** — real installer run on the
   final build.
6. **Operator attach + native Import/Commit** — produces a real
   `committed_native` receipt. **User-only step; no agent performs
   the migration commit.** Observe-only until the user's separate
   Live decision.
7. **Real monitor run** on the final build.
8. **Real Observe ≥ 2 complete broker trading days + 1 rollover +
   1 accepted setup on the FINAL build / same closure-config
   identity.** Old accepted runs describe their exact source
   snapshots, not this closure.
9. **Trust ceremony C1–C8** with a real reviewer/key owner + an
   independent fingerprint channel. Trust pin stays EMPTY; no
   fixture key is to be created or pinned; the unsigned capability
   must never be wired as-is. The native activation reader
   verifies NO Ed25519 signature — that stays in the Python
   verifier.
10. **Final freeze, independent final review, signed
    review/trust/certificate** — requires the recomputed frozen
    source hash, the observed counts, and the Observe evidence.
11. **User Live decision** — separate and explicit, after all of
    the above. Live stays disabled until then.
12. **Telegram** — stays disabled; a real send needs a separate
    permission.

## Complete pending/blocked list with owners

- **Push** — owner: user (separate go-ahead). See confirmation 1.
- **768 stored-head bound decision** — owner: design owner /
  Windows lane. Written decision: (A) raise the stored-head bound
  with production-binding margin (not merely to 817 — 817 is a
  lower bound, fixture bindings are short) and re-derive the 48 h
  total, or (B) change the head format. Blocks
  IMPLEMENTATION_REVIEWED.
- **Services fixture migration** — owner: services owner / next
  services worker. (a) Short-root migration WITH Loop/Credentials
  segment-parsing fix first, or (b) Common ≤ 57 machine + recorded
  Common length. Never a bound loosening. Blocks services-green
  claims on Common ≥ 58.
- **Registry I-4 observed counts (all suites)** — owner: Windows
  lane (execution order items 1–2).
- **Section C M1** — owner: whoever next touches candidate
  validation / Windows lane. Require verified coverage == frame
  coverage (empty) in `AZValidateClockCandidate` + one native test
  with a stepped candidate stream + one recovery-branch candidate
  native test (operating lineages present). Small fix; re-review
  only the changed lines.
- **Section C M3** — owner: service / Windows lane. Wire
  `AZRepairPolicyExportFromJournal` into an operator/service repair
  step or document the manual repair procedure + one native test
  (publish, delete export files, repair from journal, verify).
  Until then, describe repair as a helper, not an operational path.
- **Section C M2/M4/M5/M6, I1/I2, L4, L5, L7** — owners: mirror
  owner / service owner / report author / Windows lane, as listed
  in the Task D review §1. M5 corrections (revoked-before-stale
  order; initial branch preserves consumed regions; Python repair
  test re-verifies a copied journal object) are documented in the
  Task D review, not applied to the preserved Section C report.
- **Section A M2/M3/M4/M5/I1** — owners: Windows lane; holder of
  retained sidecars; design owner (I1). Retained legacy Python
  sidecars must be migrated (legacy decode → canonical re-encode,
  by provenance, never by trial decode) before native consumption;
  no new legacy bytes may be produced.
- **Section B M3/M4/M5, I1/I2/I3** — owners: Controller
  commit-semantics owner; next touch; service owner; Windows lane.
  Includes wiring `BeginStep` per Step at startup if bounded
  startup is wanted (I1), and the mid-Timer marker-after race note
  (I2).
- **P1P3 M1/M2/M3, R1/R2, L2/L4** — owners: next Python mirror
  worker; report author/coordinator; Windows lane.
- **P2P4 M2/M4/M5/M6/M7/M8** — owners: Windows lane (diagnostics/
  probes/notes); next Python worker (M4/M5).
- **Everything else from ROUND14/ROUND16 as previously recorded**
  (installer/monitor/operator/Observe/ceremony/freeze/review/
  certificate/Live/Telegram/push gates above; the ROUND14 Task 15
  documentation-only points; the state-vectors generator and
  final-review signature items). Section C closes no gate beyond
  the code-level items listed above, and this return closes no
  Windows gate.

## Exact confirmations still needed from the user (in order)

1. **Push** — go-ahead to push the ROUND16 tree from
   `~/workspace/az03/2c8e290/` to `feature/az03-native-mql5`,
   including a real git diff against base `2c8e290` at push time
   (the Linux tree has no `.git` metadata, so the diff could not
   be produced here). No push happens without this.
2. **768 decision route** — whether the design owner decides
   option (A) or (B) above, or delegates it; the decision itself
   must be written, not implied.
3. **Services fixture route** — option (a) or (b) above, or
   delegation to the services owner.
4. **Windows runner/operator execution** — a real runner endpoint,
   operator channel, private state, reviewer identity, or key
   material, if Windows work is to proceed by delegation; a chat
   permission alone does not satisfy any Windows/MT5 gate.
5. **Operator Import/Commit (`committed_native`)** — the user-only
   MT5 step, when the Windows lane reaches it.
6. **Trust ceremony C1–C8** — reviewer/key owner participation and
   the independent fingerprint channel.
7. **Live decision** — separate and explicit, after final review
   and certification. Live stays disabled until then.
8. **Telegram** — separate permission for any real send; disabled
   until then.

## Standing hard rules (carried, not negotiable in this handoff)

No push without confirmation 1; no Live enablement; no production
EA attach by an agent; no migration commit except the user-only
operator Import/Commit producing `committed_native`, Observe-only
until the user's Live decision; no real Telegram send without
separate permission; never loosen a guard (258, 600/300/3000,
2000 ms, `release_producer_unavailable`, Tester-only EffectiveLive,
1 GiB/record/batch, USD1000/order, TP 2.25R, SL, BE, regional locks,
daily 3%, floor 90000, buffer 200); never mark a native case passed
until the Windows lane runs it; never present code review or Python
mirror tests as Windows/MT5 proof or release certification; never
use an Astra model; no new financial research, Pine edit, guessed
DST, deleted private continuity, pruning, production attach, or
trade is authorized by this handoff. Risk remains USD1000 price
loss, 1% of original USD100000, costs additional.
