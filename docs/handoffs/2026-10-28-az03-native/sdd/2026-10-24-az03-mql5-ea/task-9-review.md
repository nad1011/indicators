### Spec Compliance

- Spec compliant for Task9. Reviewed the complete 179408-byte package for `a9d970a76903231eb2537ec8138bb858509f9c2c..6adc87967e90e98a474394fb4647227edc86b9e3`; all four brief-listed native files are implemented. The additional codec, contracts, runner/helper and fixture changes fit the controller's explicit scope rulings.
- Durable state: `mt5/Include/AZ03/Journal.mqh:104` validates the entire committed chain before publishing state; binding, sequence, generation, payload checksum and commit marker are checked. `Journal.mqh:151` retains a read/write session permitting readers only, validates its cached size/tip, publishes the cursor after both flushes, and poisons/closes a failed session. No corruption fallback or history deletion was added.
- Full state: `mt5/Include/AZ03/StateCodec.mqh:649` includes positions/original setups, consumed regions, attempts, intents, feed and all pure checkpoints. `mt5/Include/AZ03/BinaryIO.mqh:77` preserves NULL, explicit empty, UTF8 and exact signed64 values. `tests/test_az03_native_state.py:12` binds the full member inventory and generated production codec; the independent stdlib oracle is in `tests/az03_native_state_vectors.py:51`.
- Feed handoff: `mt5/Include/AZ03/Journal.mqh:178` commits the pending checkpoint before acknowledgement and persists the acknowledged checkpoint afterwards. Failed initial commits cannot acknowledge; a failed later persistence leaves the previously durable pending prefix available for recovery. `mt5/Tests/AZ03/StateCases.mqh:255` observes 391 revisions without a lifetime384 ceiling.
- Regions: `mt5/Include/AZ03/Regions.mqh:19` checks every live overlap, campaign precedence, evidence reuse and all original freshness clocks; `Regions.mqh:43` preserves consumed intervals and refuses fills preceding confirmation. Compared these predicates with unchanged `src/indicators/structure_campaign.py:85`; no predicate mismatch found. Protective pivots do not supply replacement structure clocks. No numeric position cap was introduced.
- Ownership: `mt5/Include/AZ03/Ownership.mqh:81` combines the exclusive CommonFiles handle, terminal-global CAS and durable generation. ACTIVE/missing-lineage state requires reconciliation regardless of heartbeat age. `scripts/StateLockHelper.ps1:14` guards canonical nonce paths/reparse points; its actual process proves both directions of Windows file exclusion within the authorized mechanism.
- Cannot verify from this task: pure component Restore semantics, broker reconciliation, order lifecycle and production controller integration belong to later tasks. Neither the arbitrary codec sentinel nor the ownership helper is presented as executable strategy state or two connected MT5 terminals. Existing Task8 review items were not reopened.

### Strengths

- `mt5/Tests/AZ03/StateCases.mqh:127` compares nonempty nested native bytes with an independent 27680-byte Python oracle, avoiding an encoder/decoder common-omission-only roundtrip test. Final NULL permission assertions exercise the distinction the codec preserves.
- `mt5/Tests/AZ03/StateCases.mqh:154`, `:194` and `:202` exercise actual writer exclusion, poisoned retries/cursor preservation and six real disk fault stages. The accepted journal records these assertions passing, including transactional corrupt/foreign loads and a real CAZFeed Restore.
- `mt5/Include/AZ03/Journal.mqh:25` keeps ordinary appends independent of accumulated record count; full-chain startup validation remains explicit. Generated state encoding is separated from durability, ownership and regional policy rather than enlarging Journal into a codec implementation.

### Issues

#### Critical (Must Fix)

- None found in this task's diff.

#### Important (Should Fix)

- None found in this task's diff.

#### Minor (Nice to Have)

- None raised. The retained regression failure below is an unresolved validation limitation, not an attributed defect in changed Task9 code.

### Named Checks and Retained Evidence

- Requirements checked first: `task-9-brief.md`, `task-9-handoff.md`, `global-constraints.md`, `shared-contracts.md`; implementation claims checked against `task-9-report.md` and the full diff. One output chunk cut off the tiny Attempt/Intent codec methods; recovered just those methods from the diff. No changed source file was separately reread.
- Named outside-diff risk: regional-policy drift. Read only the unchanged original ledger/predicate context in `src/indicators/structure_campaign.py:74`; matched it against Regions. No broader source crawl or whole-branch review.
- Read actual final native summary, final invocation journal section, compiler result and helper result under `.tmp/az03-native-tests/d4bbc2869f3b4a4f95542f543e3d4b90/`: 74 assertions, failed0, compiler0 errors/0 warnings; helperPID5320, protected-before equals protected-after, remaining private agents0. Both OS contention directions are visible in the native assertion log; helper result records `helper_refused:true`.
- Read `.tmp/task9-controller-proof.json`: current-closure validation acceptedtrue for that nonce. Independently hashed all43 current native-source entries and all34 retained state artifacts against provenance: zero mismatches. Read the retained NULL RED journal's final invocation: exactly seven NULL refusal failures, then the final GREEN74/0. No native invocation or existing test was rerun.
- Read `.tmp/task9-regression-scoped-fixes.txt`: 6passed. Read `.tmp/task9-full-regression-final.txt`: 2044passed,15skipped,1failed in40.71s. The sole failure is `tests/test_az03_mt5_web.py::test_mutations_require_token_and_same_origin[override2]`, observing localhost `ConnectionAbortedError: [WinError10053]`. Root cause is unproven; this is not a clean full-suite result. No legacy web change or retry was made during review.
- Remaining limits: startup Load is O(history); snapshot64MiB/string1MiB are explicit technical budgets. Flush/fault injection proves MQL/disk behavior, not a hardware power-loss experiment. Task13 must assess retained-history storage/startup cost. Binding, trading constants and frozen research/reference/Pine/database constraints are unchanged by this task.

### Assessment

**Task quality:** Approved for the Task9 scope, with the retained full-regression limitation above.

**Reasoning:** The implementation meets the task's persistence, ownership and regional-lock requirements, with substantive native failure and restart evidence tied to current sources. No concrete blocking defect was found; later integration and the unresolved localhost failure remain separate controller gates.
