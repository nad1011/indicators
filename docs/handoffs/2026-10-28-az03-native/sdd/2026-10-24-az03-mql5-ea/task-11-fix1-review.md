# Task 11 fix round 1 scoped re-review

Range: `cb7da474047251d0853cd454513aa25afd90e796..9307147e92249357e25dfbca657d64c19b49cb70`. Reviewed the complete prepared 12-file diff against both original Important findings, brief/handoff and fix-review focus. Scope includes fix-introduced regressions, not a second review of untouched Task 11 code.

**Scoped spec verdict: APPROVED. Scoped code-quality verdict: APPROVED.** Both findings are ADDRESSED. No new scoped Critical, Important or Minor finding.

## Finding 1 — ADDRESSED

`mt5/Include/AZ03/Execution.mqh:158` derives expected protection from the saved entry request and confirmed durable SLTP amendments. At line 350, every captured fill, including its first capture, is compared against that expectation. `Quarantine` at line 169 records expected and observed SL/TP, exact native identity, snapshot digest and observation time without replacing the trusted stop. The fill, attempt, consumed region and committed fill event survive; the durable unknown blocks subsequent entry and amendments. Lines 217–224 also check the fresh amendment-boundary capture, preventing a later external TP change from being treated as permission to overwrite it.

Legitimate correction remains distinct: a live target still matching the original saved request can be corrected to the outward actual-fill 2.25R target; a target differing from the expected original/confirmed request is quarantined. The native controls at `mt5/Tests/AZ03/ExecutionCases.mqh:220` and line 275 cover legitimate slippage correction, first-capture altered SL/TP, later TP change, failed commit, disk restart/no retry and exact expected-protection restoration. All are PASSED in the current nonce's journal. Independently decoded conflict frames retain trusted SL 950 alongside observed SL 940, or expected TP 1112.60 alongside observed TP 1120, with one attempt and one consumed region.

## Finding 2 — ADDRESSED

`mt5/Include/AZ03/Execution.mqh:298` gathers native opening/closing deals and cash; lines 324–332 derive first-open and full-exit transitions even when both live-position arrays are empty. `DealEvent` at line 188 preserves the native order/stable-position/deal IDs, reason, millisecond timestamp and mapped UTC. History-only events explicitly use the actual triggering order ticket with `ticket_basis=order`; they do not invent a position ticket or create an amendable position. Event IDs distinguish open and close. Entry `position_id` and position removal provide durable duplicate/restart suppression.

Publication still follows successful state commit at lines 373–375. Controls at `mt5/Tests/AZ03/ExecutionCases.mqh:242` and line 257 cover pre-write commit refusal, fresh recovery, fill/full exit before first capture, actual opening cash -2.50 and cumulative closing cash 215.25, native close milliseconds/reason, duplicate/out-of-order callbacks and fresh-disk no republication. The current journal confirms both history-only controls and both commit-failure controls passed. Independently decoded final journals retain the closed-event marker, no position, one attempt and one consumed region.

## Independently checked evidence

- All five retained proof source closures match the current **51 source files**; every referenced artifact hash matches. Actual compiler logs report **0 errors/0 warnings**; protected before/after metadata agrees and remaining private-agent counts are zero. Native results: execution **197/0**, execution_tester **58/0**, state **75/0**, risk **110/0**, contracts **93/0**. Raw command outputs report accepted results with their exact final nonces. The execution journal's final nonce section contains exactly **197 PASSED, 0 FAILED** assertions; earlier failed invocations in the shared journal are historical.
- Rechecked all **17,280** retained ticks independently, custom-symbol volume/contract/tick/CFD properties, Model 4 dates/deposit and manifest/header binding. Native tester scope remains two direct protected SL/TP exits and one protected executor position while open, with the observed history wait and margin refusal retained.
- Independently compared the full **46-struct** AZState declaration closure to the separate inventory: exact, including **16 AZIntent fields** and the three new proof fields. AZEvent remains outside that closure. Reconstructed the stdlib oracle: **34,238 bytes**, SHA256 `d2f43903364ca548b8b4e663a6d30f41a97fe27a82f74f3280c569db162845e2`, matching the regenerated vector. Independently decoded **119 execution frames** and **23 state frames**, including six literal new-field recovery frames and all six review fixture journals. ReplayCodec is unchanged by this diff.
- Retained focused log records **123 passed, 6 skipped, 3.16s**. The earlier **2111 passed** full-suite result belongs to the pre-fix base; it is not current fix verification. No suite or native execution was repeated for this review.

## Scope and remaining gates

No additional out-of-scope defect was investigated. Task 13 event-outbox/controller integration, production inputs, forward Observe and cutover remain deferred; this approval does not certify delivery across a crash after reconciliation commit or enable Live. Ordinary production sending and all native isolation/provenance guards remain unchanged by the fix.

Only this review file was written. No source/index/branch mutation, account/native API, terminal control, network delivery, subagent or test rerun occurred. Full Types declarations were mechanically inspected only to verify the required inventory closure; other source judgment used the prepared diff and retained evidence.
