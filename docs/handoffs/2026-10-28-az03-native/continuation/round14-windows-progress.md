# ROUND14 — Windows receiving validation

Date: 2026-10-30 (Asia/Bangkok). Baseline: `9792c7b8807533f91ef35ccf1879a0f7913fc68c`.
Status: **IN PROGRESS / NOT RELEASE-READY**. Live and Telegram remain disabled.

## Verified baseline

- Fast-forwarded the existing `feature/az03-native-mql5` worktree from `eac8318` to `9792c7b`; the main checkout was not changed.
- Target Windows has MT5/MetaEditor build 6230. The isolated demo tools had updated to 6283; testing backs them up, temporarily copies the production runtime into the isolated demo, and restores them. Production binaries remain untouched.
- Operator confirmed production MT5 was closed for native testing. No production terminal is stopped by an agent.
- Frozen reference manifest SHA256 remains `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`; it was not regenerated.
- Initial full Python: **2740 passed, 22 skipped, 3 failed**, exit 1, 148.91 seconds. Three failures are in service suite arithmetic/caller expectations; their precise disposition is still owed.
- Scoped Ruff on 15 changed Python files and `git diff --check`: passed.
- Initial native controller compile: **100 errors, 10 warnings**, no accepted runtime proof. Private run nonce `e235e51d3b74458ba0aedbb9536eece7`. Missing type declarations, MQL5 array/reference restrictions and duplicate constants are being investigated before any runtime claim.
- Mechanical fixes committed in `4c72c9f`, independently reviewed PASS. Eight MQL files changed; reachable 72-struct field inventories and generated codecs remain identical. Third invocation compiled harness, EA and bootstrap with **0 errors, 0 warnings**. Runtime is not passed: three clock-capability assertions failed, and the bounded invocation is still running. Native proof remains unaccepted.
- Private continuity independently verified: original raw migration bytes, canonical content hash (excluding its own `hash` field), projection and binding match the retained baseline; two consumed regions and two attempts remain present. The verifier only reads private files and prints booleans/counts.
- Python service test corrections committed in `6783d3d`: exact assertion arithmetic and explicit legacy/disabled caller checks. Focused **19 passed**; full Python **2743 passed, 22 skipped**, exit 0. Independent review passed; these are not native runtime results.
- Flushed controller03 journal shows **189 observed assertions: 153 pass / 36 fail**, followed by a fatal empty-array access in the clock-extension fixture after Init/configuration prerequisites failed. This is an incomplete run (required 329 assertions), not a passed suite. The initial timing-hang hypothesis was disproven by the flushed runtime log and is withdrawn. Cause-specific diagnosis is in progress; failing evidence is preserved.
- Journal repair committed as `f0c185b`: deterministic trailer flags, ordinary-commit preservation, two corrected native `ArrayCopy` extraction offsets, and invalid-replacement staging cleanup. Actual **103-assertion state suite, zero failures**, build 6230, independently accepted provenance and independent source review. Legacy state/migration/reference bytes remain unchanged.
- Controller05 finished all **329 assertions with 9 failures**, no crash, on real source before the final staging-cleanup regression. Its failed runtime/recovery clock assertions remain open under the integration repair; no controller/native release pass is claimed.
- Independent clock-contract review accepted the repair plan in `cad5538`, including distinct raw-v2 proof wrappers and cursor verification of skipped intermediate publications. Read-only inspection found no intended production native home, journal, proof head, policy, service or proof files; no consumed prototype lineage needs conversion. C1a raw-codec implementation has started. Producer/consumer behavior and actual operator gates remain open.

## Work order

### C1a FIX1 actual Windows acceptance

The 260-character proof path failure was reproduced as MQL5003; identical bytes
at shorter paths succeeded. The independently reviewed locator amendment uses a
fixed71-character name derived from the complete wrapped batch SHA256, with exact
name/link/content checks and a259-UTF16-unit absolute path preflight. The optional
services fixture collision is repaired with an unused binding and fail-fast setup;
all assertions and ownership guards are retained.

Fresh6230 results: services348/0, contracts132/0, state103/0. All applicable
compiles0errors/0warnings; original runners and separate actual-checkout
verification accepted all three provenances. Details and nonces are in
`round14-codec-native-results.md`. Isolated tools restored and hash checked.
Independent C1a review is separate. These passes do not close the controller,
producer/consumer integration, other repair tasks, actual Observe or release.

C1a subsequently passed independent review and was committed locally as
`c09aa89`. Separate M4 adds standard SHA256(empty) support and a truthful
no-mutation sentinel: contracts RED135/2 then GREEN135/0; controller329/2,
still rejected. Recovery checks now pass; two runtime/quote-gap cases remain
Task4. Full current Python2770passed/22skipped, exit0; scoped Ruff/diff pass.
M4 independent review PASS. See `round14-empty-sha-results.md` for actual
nonces, limits and the remaining failures. No install or live authority follows.

1. Reproduce and repair MQL5 compilation without changing wire bytes or loosening guards; independent review.
2. Close stale Python service expectations against the real registry/assertion set.
3. Repair the approved operating-clock integration and test actual file-based producer/consumer behavior. Initial targeted review found missing production tick plumbing, proof replay/checkpoint consumption, renewal/continuation and freshness gaps. Review details are private scratch until verified and recorded in the repair report.
4. Run native suites and provenance validation on the resulting source closure, then full Python checks. Earlier proofs are closure-limited.
5. Only after these pass: prepare installation/configuration and actual Observe/operator steps under the existing rollout plan. No attach, Confirm, Import/Commit or Live action is inferred from a test pass.

## Preserved constraints

Risk is USD 1000 of entry-to-SL price loss, based on 1% of original USD 100000; fees/swap/slippage additional. TP 2.25R, structural SL, liquidity sweep/rejection BE, regional locks, multiple positions and account exposure guards remain fixed. Preserve migration, consumed regions, attempts, watermark and historical clock evidence. No research reruns, Pine edits, fabricated receipts/proofs, production trust keys or Telegram sends.

Real Observe for two complete broker trading days plus rollover and an accepted setup, actual migration/monitor, independent trust and activation remain pending. This document does not grant release or Live authority.
