# AZ03 Cross-device Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (user-selected). Execute task-by-task with independent review. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hoàn tất phần còn lại của rollout trên máy tiếp nhận/Windows runner và bàn giao về với chỉ các kiểm tra nghiệm thu ngắn, không để lại code/native/Observe/trust gate chưa làm mà gọi là xong.

**Architecture:** Kế hoạch này điều phối các task/subplan đã có, không mở lại research hay thay architecture. EA MQL5 sở hữu trading/BE, companion sở hữu clock/calendar/delivery, dashboard chỉ đọc. Ưu tiên final runtime ở máy Windows đích hiện tại để không tạo thêm migration lúc trả việc.

**Tech Stack:** Python3.12–3.13, MQL5/MetaEditor/MT5, Windows PowerShell, native Strategy Tester, browser monitor, approved cryptographic trust tooling.

**Spec:** `docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md`; `docs/superpowers/specs/2026-10-30-az03-observe-provisioning-design.md`; proposed `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md` (implementation approval pending). Read `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND12.md` first.

## Global Constraints

- Risk giá theo ngân sách USD100000×1%=USD1000/lệnh, không phải1%equity. Phí/swap/slippage riêng; lot floor/broker limits vẫn có thể giảm mức đạt được.
- TP2.25R, structuralSL, sweep/rejectionBE, regional locks, nhiều vị thế, daily3%, floor90000, buffer200 và aggregate risk/margin giữ nguyên.
- Giữ archive, ledger, attempts, consumed regions/watermark và single execution owner; không reset để tạo fresh install.
- Không optimization, financial rerun, sửa Pine/frozen data, bịa receipt/Observe/key/reviewer identity hay tự duyệt trust.
- Không Astra. Subagents dùng explicit model khác Astra, không tự spawn reviewer/helpers.
- Native approval không suy từ Python/static tests. Không đổi proof/hash/nonce để hợp thức hóa source mới.
- EA/service attach, Review/Confirm, native Import/Commit và Live là operator actions; plan không cho agent tự làm. Không test trade trên evaluation The5ers dù MT5 báo DEMO.
- Telegram disabled; real send/test cần phép riêng. Không push binding/credentials/private ledger/binaries.
- Dùng authorization đã có; chỉ hỏi ở design/security/operator gate thật. Không hỏi “continue?” giữa các task.

## Review Focus

1. Máy nhận thiếu Windows hoặc bound account access: phát hiện ngay Task1, không hẹn cuối vòng mới trả Windows work.
2. Proof/source/runtime đổi: Task5 phải có final closure thật; không cộng assertions từ nhiều closure thành release.
3. Máy đích thay đổi khi trả việc: Task6 từ chối return-ready nếu cần migration/recollection hoặc đổi target trust.
4. Gaps/partial trading day/missing accepted_setup: Task5 giữ pending và thu tiếp, không dùng weekend/calendar máy hay synthetic backfill.
5. Thiếu operator/reviewer/key/clock approval: Task1/4 ghi gate và người phụ trách; không tự cấp quyền hoặc fake chữ ký để đóng plan.

## Trạng thái kế thừa

Rollout Task2 COMPLETE tại1fc2e3f: native324/0, Python67passed/3skipped, independent review approved. Không implement lại optional delivery. Task1 preparation/design re-review xong, implementation approval/code/coverage chưa xong. Tasks3–8 pending. Chỉ read-only kiểm checkpoint; không rerun baseline vô điều kiện.

### Task 1: Nhận baseline, Windows runner và private continuity

**Files:** Read handoff ROUND12, `continuation/round12-evidence/`; create local `.superpowers/sdd/2026-10-30-az03-cross-device-completion/progress.md`; maintain public `docs/handoffs/2026-10-28-az03-native/continuation/receiving-progress.md` without private data.

**Interfaces:** Consumes committed branch and dated evidence. Produces capability matrix, exact execution target, owner/private-state inventory and task status ledger. No trading config/state writes.

- [ ] Fetch branch; use `git pull --ff-only` in its existing worktree or clone the branch separately. Record `git rev-parse HEAD`, dirty state and source hashes. Never overwrite concurrent changes/force-push.
- [ ] Check OS, Python version, MT5/MetaEditor versions, PowerShell and whether approved Windows runner is available. Record real accessible paths; missing Windows is a hard gate for Windows tasks, not a passed skip.
- [ ] If building a new environment, install from `pyproject.toml` in a venv: `python -m pip install -e '.[dev]'`; on Windows needing read-only MT5 capture also install `'.[bot]'`. Keep separate demo account/testing binding; never infer evaluation is test account.
- [ ] Select final runtime target. Prefer existing Windows target; coordinate authorized access/operator commands. If unavailable, identify required access/operator now and continue portable code while pending; don't return as completed.
- [ ] Obtain private migration/ledger/artifact via allowed local/secure channel if required. Validate canonical migration/projection hashes from handoff and exact2regions/2attempts/watermark. Missing private state refuses real cutover, not permission to start empty.
- [ ] Ask the concrete pending clock-spec/subplan approval, including same-offset refresh with exposure and strict gap recovery. Task2 approval does not cover it. Record answer. Commit public capability/progress note after secret check.

**Done:** Receiver knows what it can really execute and how every Windows/operator/private gate will be completed before return-ready; no stale baseline promoted to current proof.

### Task 2: Hoàn tất operating clock, không mở lại Task2 delivery

**Files:** Exact files/interfaces/tests in `2026-10-30-az03-operating-clock-implementation.md` Tasks A/B/C/E; `OperatingClock.mqh`, typed codec/native service/feed/controller consumers. Task D already done.

**Interfaces:** Use approved spec's `CAZClockRuntime`, `AZClockLeaseValidate`, `AZClockProofReplay`, `AZClockCoverageAppend`, `AZOperatingView`, runtime-taking `AZServiceClock`, `AZClockRecoveryStage`; copy exact signatures/wire order from approved spec, not this coordinator's shorthand.

- [ ] After required written approval, dispatch subplan tasks sequentially. Tests first; run focused RED, implement minimum, GREEN, independent review, scoped commit.
- [ ] Exercise frozen frame+quote expiry with monotonic advance, EA/service restart/challenge, original lease expiry, missing/corrupt proof preimages, coalescing, replay and atomic cross-digest recovery. Use fixed600/300/3000 policy limits from spec; no tuning by P&L.
- [ ] Exercise M5/H1 full-span coverage, open/close/successor, internal gaps and no catchup entry. Same-offset exposure refresh cannot weaken full-flat policy/offset/history changes; expiry leaves broker SL/TP intact.
- [ ] Run current-source native gates through `scripts/test_az03_mql5.ps1`, fresh unique run roots, genuine0errors/0warnings and exact assertion counts. Revalidate proof with `scripts/export_az03_native_reference.py verify` against actual checkout. User closes production terminal if guard needs it; agent never does.
- [ ] Establish actual bootstrap/Confirm coverage and independent NY rows; refresh economics/ledger separately. Keep current proposal immutable/unconfirmed; no quote+1second usability claim. If evidence absent, record blocked gate and acquire legitimate source, no guessed DST.
- [ ] Commit source/tests and redacted proof reports. Update original rollout Task1 only when implementation/tests and genuinely applicable coverage all satisfy Done.

**Done:** Operational clock proven on native runner with usable approved input coverage, not merely design PASS.

### Task 3: Đóng signal/BE/session follow-up trước final source freeze

**Files:** Original rollout Task5: `mt5/Tests/AZ03/{ExecutionCases,BrokerSessionsDriverCases}.mqh`, registry and Python checks; changed source only for reproduced bugs. Read `scripts/compare_az03_native.py`.

**Interfaces:** Direct native `be_position_changed` after failed TP-correction journal; G3 quote15s/active-day/rollover boundaries; hashed common-input journal comparison.

- [ ] Add O1 direct manager assertion with durable receipt/state/no extra SLTP send and restart/reconcile. Show meaningful RED/GREEN; refused write is not torn-write proof, document the latter disposition exactly.
- [ ] Add G3 exact15s/vs16s, active-day boundary and rollover `quote_ready=false` behavior, update actual count/validator and run native execution/management/broker suites affected.
- [ ] Plan a full real Observe signal window. After Task5 provisions Observe, inspect every setup/source/rejection/admission cutoff in that window. If port doubt exists, run common-input differential command from original Task5; require zero unexplained discrepancy, not equal TradingView entry count.
- [ ] Fix only reproduced defects, tests/review/commit. Any bug fix during forward Observe invalidates affected final closure evidence; repeat final-gate/collection steps as required rather than borrowing old success.

**Done:** Technical follow-ups closed by evidence and real missed-entry diagnosis completed before final handoff. Code/test preparation may precede Observe; real diagnosis cannot be replaced by fixtures.

### Task 4: Dormant activation, independent trust và final freeze

**Files:** Original rollout Task6 and guide C1–C8; `Controller.mqh`, native/CLI trust readers, `src/az03_native/{observe,certificate,trust_record}.py`, dependency lock; create concrete approved activation spec/subplan before changing guards.

**Interfaces:** Production activation must bind final certificate/review/trust to binding/build/config/reference/generation/expiry and resist replay/revocation/substitution. Existing `release_producer_unavailable`/Tester-only guard remains until replacement is proven; no Python boolean grants native authority.

- [ ] Design/review actual native signature/transport trust boundary and certificate/build cycle; dormant reader must be in final source before final Observe, capability issued afterward. Obtain required design/security approval; use existing user choice of subagent execution.
- [ ] Tests first for valid fixture capability and every refusal branch, missing key/trust, revoked key, stale copy, wrong closure/generation, missing review age. Fixture pass does not install production trust.
- [ ] Implement default-off path, independent review and Windows behavioral tests; no production trading test. Preserve intended account/SL/TP/BE/risk controls.
- [ ] Complete real C1–C8 with operator/reviewer/key owner and independent fingerprint channel; no invented identity or fixture production key. Keep private keys outside Git.
- [ ] Freeze source/config target/runtime identities after code/pin stability; record exact source tree/build/reference and binaries. Later changes trigger explicit revalidation/re-sign/recollection assessment.

**Done:** Final code/trust producer ready; production still Observe. Pending real key/reviewer is a pending gate, not passed code review.

### Task 5: Chạy Windows đích, native migration/monitor, đủ real Observe và certificate

**Files:** Original rollout Tasks3/4/7/8; EA/service installers, migration CLI, monitor installer/browser, proof evaluator inputs, private final evidence collection. Public redacted evidence under handoff continuation only.

**Interfaces:** Preserve actual `write_control_proposal` workflow; `inspect`→fresh startup→`apply-observe`→operator native Import/Commit→real receipt→`finalize-observe`; `evaluate_observe/broker_sessions/clock/calendar/migration/monitor`; verify CLI trusted options.

- [ ] Run final closure required native suites/replay and full `python -m pytest -q`, scoped Ruff, `git diff --check`; record counts/skips/exits and compile0errors0warnings. Missing raw historical proof requires safe secure transfer or fresh current-target native runs; never fabricate it from public summary.
- [ ] Installer preview/apply with current controller/services proofs and exact runtime, independently hash every installed file. Prepare usable immutable account config, bytes decode, fresh clock/economics/ledger, minimum200completedM5/100completedH1 including supplied successors. Operator attaches EA/service disabled delivery and Review/Confirm; verify actual progressing startup before attestation.
- [ ] Preserve legacy state and single owner; fence with actual startup. Operator native Import/Commit produces real `committed_native` receipt; validate unchanged regions/attempts/watermark then finalize. Pending/unknown execution refuses migration. No Python receipt construction.
- [ ] Run actual monitor installer preview/apply with OwnershipHome and valid receipt, browser read-only/endpoints/IDs/SLTPBE/headroom/staleness/restart. Record actual shortcut/runtime checks, not only mocked installer tests.
- [ ] Complete Task3's real diagnosis. Collect at least2complete broker trading days+rollover+real accepted_setup on same FINAL closure/config identity. Gaps/partial days retained; extend when setup absent. Clock/economics renewal obeys lineage, never edits collection history.
- [ ] Run actual evaluators, independent final review, signed review/trust/certificate CLI with approved trust options. Require exit0, certificate passed, activation_trust passed and live_activation_allowed=true; exit2 remains pending. Out-of-band installer/monitor/trust requirements still matter.
- [ ] Telegram real test only with separate permission; otherwise keep disabled and have final reviewer accept explicit disabled/not-tested disposition. Leave production Observe; no account order to “prove” readiness.

**Done:** All original rollout technical/actual-runtime gates complete on intended final target; only independent local acceptance and separately user-controlled Live decision remain.

### Task 6: Trả việc có kiểm chứng, không trả nợ kỹ thuật

**Files:** Create `docs/handoffs/2026-10-28-az03-native/RETURN-HANDOFF.md`, `continuation/return-status.json`, redacted evidence manifests/reviews; update original plan/progress accurately. Raw keys/binding/state/binaries stay private.

**Interfaces:** JSON `status` must be one of `RETURN_READY_FOR_LOCAL_ACCEPTANCE`, `CODE_COMPLETE_EXTERNAL_GATES_PENDING`, `BLOCKED`; include `source_commit`, `final_source_tree_sha256`, `target_runtime`, `gate_results`, `remaining_operator_actions`, `raw_evidence_inventory`, `rollback`, `live_enabled:false`. These are handoff records, not native activation payloads.

- [ ] For every original rollout checkbox, cite artifact path/hash, exact command/result, owner and date. List all skip/refusal/open reviews. No unresolved Important/Critical, unexplained port mismatch or missing gate may become return-ready.
- [ ] Verify final target is the prepared Windows/account/config/owner/collection. A different return device needing migration, rebuild/rebind/recollection or clock recovery is still pending. Define those tasks explicitly instead of calling them “simple checks”.
- [ ] Write a recipient acceptance runbook containing exactly hash/proof/trust check, read-only runtime Observe/health/owner check, and separate user Live decision. If those steps cannot suffice, use pending/blocked status and identify the real prerequisite; continue work where authorized rather than misreport done.
- [ ] Secret-scan staged files, run doc/reference/diff checks, commit scoped artifacts and push branch without force. Confirm remote head and read back selected source/handoff blobs; record exact pushed SHA without self-hash placeholders.
- [ ] Return actual ready/pending/blocked result and link RETURN-HANDOFF. Do not report completion solely from Git push, code review, synthetic tests or a certificate without activation trust.

**Done:** Receiving Windows reviewer can verify an already completed target deployment or see precise remaining external gates; user is never told an incomplete rollout is ready.

## Execution handoff

This is the user-requested stopped-work transfer plan. Execution method remains subagent-driven, no Astra. Do not start new product work on the sending machine. The receiver resumes at the first genuine unmet gate, preserving approvals already given (Task2), seeking only the still-required clock/activation/security/operator approvals. No generic “continue?” gates. A new plan document itself grants no Live, key, Telegram or account mutation authority.
