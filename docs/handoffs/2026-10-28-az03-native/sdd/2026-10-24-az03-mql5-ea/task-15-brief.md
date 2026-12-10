### Task 15: Native release evidence and observed certification

**Files:** Create `src/az03_native/certificate.py`, `scripts/verify_az03_native_release.py`,
`tests/test_az03_native_certificate.py`; update `docs/az03-mql5-ea.md` and create
`docs/superpowers/2026-10-24-az03-native-validation.md` with actual results.
Generated private reports/packs go under ignored `reports/native-az03/`.

**Interfaces:** `certify(manifest: dict, results: list[dict], observation: dict) -> dict`
returns `passed`, `pending`, `failed`, `blockers`, exact artifact bindings and
`live_activation_allowed`; it cannot mutate account/config/EA mode.

- [ ] Assert a missing native report, wrong binary hash, unresolved parity mismatch, stale calendar/time proof, no observed rollover or no accepted setup yields `live_activation_allowed=False`. Synthetic rollover alone must fail the forward gate; restart gaps cannot count as continuous coverage.

```python
assert certify(manifest, results, synthetic_rollover_only)["live_activation_allowed"] is False
assert certify(manifest, results, incomplete_observation)["pending"]
assert certify(manifest, results, completed_observation)["passed"] is True
```
- [ ] Run certificate tests RED.
- [ ] Implement evidence aggregation and coverage matrix against spec sections1-12, with pending vs failed distinct. Include compile/runtime builds, toolchain isolation, complete input hashes/quality/time assumptions, full native differential replay, execution fault coverage, services/browser results and migration state audit. Pine parity stays unverified without exact TV feed/candles; do not claim otherwise.
- [ ] Run fresh core/service/monitor gates, scoped Ruff, `git diff --check` and full pytest; then same-broker native Observe for at least two complete server trading days, one rollover and an accepted setup. As of planning Oct24 is Saturday; do not manufacture the live observation on weekend or truncate its window. Extend if no setup occurs. If a session ends before coverage is complete, report pending and leave Live disabled. Independent final review must find no unresolved Important/Critical issues.
- [ ] Commit validation/docs changes: `test: certify native AZ03 parity and rollout readiness`. Report exact observed coverage and limitations. A passed certificate permits the user to activate Live explicitly in MT5; it does not auto-activate or place a test trade.

## Execution handoff

Spec coverage: sections1-2 map to constraints and Task13/M2 decision diagnostics;
section3 to Tasks1,13/S1-S3/M1-M3; section4 to Task13; section5 to Tasks2-8;
section6 to Tasks9-11; section7 to Tasks3,10/S3; section8 to Task12;
section9 to Tasks9,11,13; section10 to Task13/M1-M2; section11 to all test gates
and Task15; section12 to Task14/M3; section13 to this reviewed-plan handoff.
Self-review checks source identity versus wire JSON, common type/method names,
all five Review Focus cases, independent native execution tests, test data
namespace isolation and no automatic-live path.

All task checkboxes are intentionally unchecked: this turn creates plans, not
implementation. Recommend **Subagent-driven** execution with one implementer
and an independent reviewer per task, using clean task contexts and the approved
source manifest. Source/identity and execution tasks are sequential despite
separable service/monitoring work. The alternative is **Native** execution in
this session followed by independent final review. The user chooses after
reviewing this plan and its two companions.
