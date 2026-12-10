# CONTINUE-HERE-ROUND24 — Windows lane first

Date: 2026-11-01. Return head: the ROUND23 push (base remote head
`1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`).
Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**. Live remains
disabled. This is a Windows verification handoff, not release acceptance.

The Linux lane has done everything it can on this closure: six items
fixed or diagnosed in code, counts recomputed from code, Python run on
Linux with no genuine failure found. **No native case on this closure
has run anywhere.** Everything below is owed by the Windows lane, in
this order. Do not skip ahead to installer, monitor, operator,
Observe, C1–C8, freeze, review, certificate, or Live until the native
gates in §2–§4 pass — and those later steps each need their own
separate authorization in any case (see §6).

## 1. Recompile first — stop on any compile failure

Recompile EA, service, and common harness (MetaEditor 6230 or current).
Required: **0 errors / 0 warnings** for all three. If any compile fails,
stop here and return the compiler diagnostics: do not run the native
matrix on a partially built closure, and do not "fix forward" on the
Windows machine without returning the failure to the Linux lane (the
Linux lane owns source fixes; the Windows lane owns verification).

ROUND23 changed one production file (`mt5/Include/AZ03/Strategy.mqh`:
`m_use_effective=false` in Init and Restore) and four test files
(`ServiceRuntimeCases.mqh`, `StrategyCases.mqh`,
`ControllerCases.mqh`, `ClockIntegrationCases.mqh`). The harness itself
is unchanged, but only a clean recompile proves that on this closure.

## 2. Affected native gates, in order

Run with the guarded runner (standard invocations, not the 600 s
diagnostic wrapper — the strategy 600 s run reproduced the fatal and
is not a gate). Registry prediction for every suite below is unchanged:
**3720 total across 22 suites** (`suites.json` git blob
`4db82da2c87bcf54e2e8472278fb2513f17a1281`, SHA-256
`ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`).
**Never reduce the registry to fit observations.** For each suite,
compare the observed summary count against the registry count and
report both; a count mismatch is itself a finding, even if every
logged assertion passes.

### 2.1 Services (registry 372) — Item 1 negatives + Item 2 legacy restart

Confirm all five previously failing assertions pass:

- `round20_candidate_stale_challenge_refused` (fresh home, magic 9841)
- `round20_candidate_wrong_marker_refused` (magic 9842)
- `round20_candidate_substituted_digest_refused` (magic 9843)
- `round20_candidate_expired_refused` (magic 9844)
- `round20_legacy_restart_producer_not_restored`

For the legacy restart assertion, green alone is NOT closure. Capture
the new print and confirm it reads exactly:

```
step=1 configured=0 action=clock last_error=operating_http_proof
coverage_ok=0 coverage_error=operating_producer_config
```

Any deviation — in particular `action=calendar`, or a different
`last_error` — reopens Item 2 with the print as evidence, even if the
combined assertion somehow passes. Also confirm the neighbors still
pass: `round20_legacy_restart_home_provisioned`,
`round20_legacy_restart_journal_absent_home`,
`round20_legacy_restart_loop_configured`, both ROUND18 restart
asserts, and the unchanged positive candidate assertions. If any
negative still fails, report which conjunct (home, publish, configure,
Step 1, tamper/swap/republish, final error/state) failed — the combined
assertions still log no individual conjuncts.

### 2.2 Controller (registry 338) — BOTH orders, phase fixtures + Timer + recovery

Run the controller suite in **both** orders. Confirm:

1. Both phase fixtures seed:
   `phase_fixture_has_real_feed_strategy_bot_and_manual_evidence_0`
   and `_1` pass.
2. The 14 previously skipped cases now execute (seven downstream
   assertions per order) and the summary count returns to **338**:
   `controller_adopts_exact_consent_across_fresh_uptime_{order}`,
   `controller_rejects_stale_consent_without_adoption_{order}`,
   `controller_rejects_changed_manual_selection_{order}`,
   `controller_releases_only_new_consent_before_rejection_{order}`,
   `completed_rejection_reaches_controller_management_phases_{order}`,
   `controller_manages_both_phases_across_advancing_native_observations_{order}`,
   `phase_progress_retains_independent_original_risk_and_manual_consent_{order}`.
   If the seed passes but any downstream assert then fails, that assert
   is a new failure in its own right — do not fold it back into "seed"
   evidence. The management suite passing 403 cases does not validate
   these phase tests.
3. If any seed still fails, report the `p4 phase seed stage=*` line for
   that order (stage name, ran/ok, code, and for `strategy_step` the
   `fail_i`). That line, not the old empty `code=`, is the input to the
   follow-up fix. Shortlist: `strategy_step` first, `feed_ready`
   second. Triage rule (corrected in ROUND23): a persistent
   `strategy_step` with `fail_i=0` / `strategy_h1` on this tree
   **refutes** the stale-flag explanation (fresh stack object, Item 3
   reset already in-tree) and points to the other `strategy_h1`
   conditions at `Strategy.mqh:187-193`, needing a new H1-validation
   fix; `feed_ready` with an empty code implicates the `Wait` path;
   any other stage/code names its own follow-up.
4. `clock_recovery_timer_accepts_operating_frame` passes (previously
   `timer_advance_error phase=2 code=operating_replay_lineage
   staged_seq=1 committed_seq=0`). If it still fails, capture the new
   diagnostic line (phase/code/staged_seq/committed_seq) — do not
   re-attribute it to the Item 5 lineage mismatch without that
   evidence, since the lineage presented is now the committed one.
5. No regression in the neighboring recovery assertions:
   `clock_recovery_fixture_head_verified`,
   `clock_recovery_short_root_home_fits_bound`,
   `clock_recovery_confirm_success`,
   `round20_item3_recovery_checkpoint_lineages_committed`,
   `clock_recovery_confirm_stale_refused_without_mutation`,
   `clock_recovery_pending_order_refused_without_mutation`.
   Note: these passing does NOT close the Item 5 evidence gaps
   (before/after journal-sequence invariance, before/after
   record-digest invariance, exported policy content, exported
   authority content) — those need new assertions in a separate item.

### 2.3 Clock integration (registry 97) — 3 candidate assertions + item6 stage pattern

Confirm all three previously failing assertions pass, with the suite
summary still at 97 cases (96 literals + 1 harness assertion — the
96-vs-97 difference is the established harness convention, not a gap):

- `round20_candidate_loop_published`
- `round20_candidate_confirm_commits_policy`
- `round20_candidate_result_unchanged_after_confirm`

Closure requires the expected stage pattern, not just green assertions.
Report the `AZ03 item6 stage=…` journal lines and confirm:

- `init`, `cfg_stage`, `cfg_confirm`, `pol_stage`, `pub_req`: ok=true
  with empty codes and `request_file=true`;
- `loop_configure`: ok=true;
- `step1`: ok=true with `acquired=true` (pair in progress);
- `step2`: ok=true with `published=true`;
- `step3`: ok=true with `published=true, failed=false`;
- `confirm`: ok=true with empty code and both policy and authority
  files true;
- `after_read`: ok=true.

Any `ok=false` line reopens Item 6 at that stage. Caution: a
short-circuited Step's printed `loop_last_error` is stale from the
prior Step — do not attribute it to the skipped step; the first
`ok=false` identifies the failing stage. If `confirm` fails on
freshness/quote timing (3000 ms freshness, ~2000 ms quote agreement,
pair fit, cursor replay/coverage) despite a published result, report
the exact code and the Step-to-Confirm elapsed time: that is a
fixture-sequencing question, NOT a license to weaken the guards.

### 2.4 Strategy (registry 588) — 4 guard assertions + isolated + corrupt + lifecycle

Confirm, with the standard guarded runner:

1. The suite completes with a summary (no fatal, no tester-stopped).
   The old fatal was `array out of range in 'StrategyCases.mqh'
   (332,48)` in corrupt variant 0; the `corrupt_built` guard now
   prevents it, but only a completing run proves the suite gets past
   it.
2. The new `strategy_seed_stage` lines: `stage=init ok=1` for every
   seed, then either all `stage=step ok=1` through the stop index,
   or — if any step still fails — the first `ok=0` line's step index
   and error code. **That line is the proven first failing stage.**
   If it is `i=0 error=strategy_h1` on the pre-fix build and it
   disappears on this build, the Item 3 effective-map cause is
   confirmed. If it shows a different step/code, that print — not the
   Item 3 prediction — is the proven stage, and Item 3 is NOT closed
   by the Init/Restore reset alone (the corrupt guard still prevents
   the fatal while the new stage is diagnosed).
3. The 4 previously failing assertions now pass:
   `strategy_bad_step_rejected_5`, `strategy_bad_step_valid_retry_5`,
   `strategy_bad_step_rejected_6`, `strategy_bad_step_valid_retry_6`,
   with guard diags showing `ready=true` and a non-`strategy_input`
   seed error (empty).
4. All 10 ROUND20 Item 4 isolated assertions execute and pass, all 17
   corrupt variants execute with `built=1` and pass
   (`rejected/unchanged/continued`), and the lifecycle section executes
   and passes.
5. The executed strategy count is **588** against the unchanged
   registry blob. Do not use the 600 s diagnostic wrapper as the gate
   or as evidence: it reproduced the identical fatal and its wrapper
   exit −1 records a cancelled summary wait, not a verdict.

## 3. Full matrix + observed counts vs registry 3720

After the affected gates, rerun the full native matrix and report, per
suite: registry count, observed summary count, failed assertion names
(if any), and the proof-revalidation result. Accepted-matrix scope
reminder from ROUND22: partial logs, skipped cases, and extra diagnostic
invocations must not be counted as passing coverage. The ROUND22
baseline for comparison (old closure, not inherited as evidence): 18
accepted including deliberate RED, 3 complete-but-rejected, 1 native
fatal; accepted proofs 2325 cases; complete summaries 3118 cases; 3604
logged assertions with 15 unexpected failures + 1 expected RED. The
P4 standalone diagnostic (14/14 on ROUND22) is separate and is not added
to the registry's 3720 cases.

## 4. Full Python on Windows on the final build

Run the full Python suite on Windows on the FINAL build and report
passed / skipped / failed with test names for any failure. ROUND22
Windows baseline: 3010 passed / 22 skipped / 0 failed. Linux Task D
found no genuine Python failure on this closure (venv full run: 2867
passed / 104 failed / 36 skipped / 22 errors, all 104 + 22 classified
environmental: missing `.tmp` reference manifest, missing powershell,
Windows-only APIs, missing research data) — but that Linux result does
NOT substitute for this Windows run, and no full-Python pass may be
claimed until this run lands.

## 5. Diagnostics still owed per item (checklist for the return)

- Item 1 negatives: pass on all four fresh homes + positives still pass.
- Item 2 print: exact values as in §2.1.
- Item 3 seed prints: confirming or replacing i=0/`strategy_h1`.
- Item 4 stage prints: naming the failing stage (or confirming both
  seeds pass), for both orders.
- Item 5 Timer: pass + neighbors still pass.
- Item 6 stage pattern: full 11-line pattern as in §2.3.
- Every suite: observed count vs registry count (prediction 3720,
  never reduced).

## 6. ONLY after §§1–4 pass (and only if separately authorized)

Each of these needs its own separate go-ahead; none is authorized by
ROUND23 or by this handoff:

1. Installer / monitor acceptance (real runs, not fixture runs).
2. Operator Import / Commit.
3. Real Observe: ≥ 2 full server trading days + 1 rollover + 1 accepted
   setup on the FINAL build (the native Observe suite is synthetic-only
   and does not count).
4. Trust ceremony C1–C8.
5. Final freeze + independent final review + signed certificate.
6. User Live decision.
7. Real Telegram send (separately authorized; disabled by default).

Design decisions that must NOT be settled by code change alone on the
Windows lane: operating-home lineage/transition (design owner), latch
ratification Q1–Q3 + L6/L7 behavior (ceremony-design owner), and the
768/stored-head budget + 48 h decision with real binding margin (design
owner). The Item 5 evidence gaps (journal-sequence invariance,
record-digest invariance, exported policy/authority content) need new
assertions in a separate item.

## 7. Push note (for the parent coordinator, not a Windows-lane action)

The user has pre-authorized the ROUND23 push ("push when done, no need
to ask again"), pending the parent's independent verification. Task D
did NOT push. The parent runs a separate push worker (base still
`1e3f488`, blob-SHA selection, manifests + sync record). That
pre-authorization covers the ROUND23 push ONLY — NOT Live, Telegram,
migration, EA attach, operator Import/Commit, or trust-key actions.
ROUND23 inventory for that worker (diff vs the ROUND22 base tree
`7d9d882`, excluding caches): 5 source files
(`mt5/Include/AZ03/Strategy.mqh`, `mt5/Tests/AZ03/ServiceRuntimeCases.mqh`,
`mt5/Tests/AZ03/StrategyCases.mqh`, `mt5/Tests/AZ03/ControllerCases.mqh`,
`mt5/Tests/AZ03/ClockIntegrationCases.mqh`) + 6 item reports + Task D's
4 deliverables. The Step 0 overlaid docs (`CONTINUE-HERE-ROUND23.md`,
`round22-windows-results.json`, `round22-windows-diagnostics.json`)
are already on remote at `1e3f488` and are NOT round changes. The
authoritative final tree hash is in
`continuation/round23-final-tree-hash.md`; the hash quoted inside
`round23-return-status.json` is labeled NOT-FINAL (computed before the
last write) and must not be quoted as final.

## 8. Evidence to return

- Compiler result (EA/service/harness, errors/warnings, MetaEditor build).
- Per-suite observed counts vs registry, with failed assertion names.
- The Item 2, Item 3, Item 4, and Item 6 diagnostic prints quoted
  verbatim (not summarized as "as expected").
- Full Windows Python result on the final build.
- Any new failure: its assertion name, its diagnostic lines, and the
  stage it reopens — not a re-assertion of the Linux theory.

No product, fixture, registry, or tracked runner change is authorized
by this handoff itself. Risk remains 1000 USD price loss per trade (1%
original capital), with costs separate; other strategy/account controls
are unchanged.
