# Task13 independent review preparation

Not a review verdict. Await completed implementer report, exact source-bound native proofs and committed full diff from base dec6ccc873e8411de56e5b1ebfb54ea0ba920039 before dispatching review. No tests requested by this preparation.

Review scope is EA integration and the changed shared contracts. Concrete cross-cutting risks to judge:

- Shared CAZMutableState must remain authoritative after executor, bot and manual callbacks, including partial target failure; a stale controller copy must never overwrite a committed intent, earned state, consumed lock or event.
- Confirmed broker events from internal Reconcile calls and fill-plus-full-exit between captures enter the same durable commit as their proof. Pending events are not confirmations. Manual protection confirmation is observed at snapshot, not an invented deal timestamp.
- Commit-before-outbox interruption, repeated reconciliation and restart publication preserve events exactly once locally or detect uncertainty; event IDs and publication sequence remain strings and committed readers reject partial/checksum failures.
- Observe is default, native Live requests need confirmation and remain effective Observe with ordinary adapter DISARMED absent the later trusted bound cutover/release capability. Test capability must not escape the private Tester/custom-symbol lane.
- Startup/backfill never trades history or old BE rejection. Resumed fresh unsent management opportunities retain the original close and <=15second boundary; actual sent unknown requests never receive reconstructed tokens.
- Independent entry/BE/service capabilities: missing day evidence blocks entry, target-local BE errors do not starve other tickets/phases, service/network absence does not block the EA thread. Unavailable rates and empty history cannot become verified empty state.
- Initial clock/account waiting events may lack position IDs or verified UTC. Preserve null/broker/local-unverified provenance instead of fabricated ticket/time; confirmed financial events still require their actual native proof.
- Measure bounded controller scheduling separately from exact native O(history)/O(positions)/whole-state costs. The ledger performance ruling requires honest measured envelope and a later release-scale gate, not a hard platform-latency claim.
- Actual AZ03 EA and harness compile provenance must bind the current complete source closure, generated build header, binary and frozen reference. Do not accept historical Task12 proofs as current changed-code validation.

Binding requirements are the exact plan Global Constraints and approved spec. Controller rulings in progress.md are inputs for review, not instructions to suppress findings. If a ruling conflicts with the binding spec, report it explicitly.

Deferred diagnostics from Task12 M1: mapped UTC mismatch in ManualBE.Process and native tick-size mismatch in Execution.SubmitAmend can return false with empty AZError; check changed error-boundary treatment if touched. Task8 comparator malformed-row and runner early-catch minors remain for final whole-branch review unless this diff changes those boundaries.
