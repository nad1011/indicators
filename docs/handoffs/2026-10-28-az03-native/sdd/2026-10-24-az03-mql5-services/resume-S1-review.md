# S1 focused review — 2026-10-28

Reviewed commit `8c1d441` against `3edad72`, the supplied
`resume-S1-brief.md`, `resume-S1-report.md`, and
`review-3edad72..8c1d441.diff`. Scope is S1 transport, secure local provisioning,
and native suite integration. Parent's uncommitted monitor/H1 changes are excluded.

## Verdict

**Spec: S1 implementation conforms, subject to the native evidence validation
fix below. Quality: changes requested (one P2 finding).** No S1 trading or
credential disclosure defect was established. This verdict does not complete
S2/S3, Task13, runtime WebRequest validation, or activation gates.

## Finding

### P2 — Validate services protection metadata and retained state artifacts

Location: `src/az03_native/fixtures.py:351-358`.

The runner now records `execution_artifacts` for `services`
(`scripts/test_az03_mql5.ps1:504`), including the credentials/cursor fixture
evidence. The full verifier's protection equality and retained-artifact hash
checks still apply only to execution/execution_tester/management/controller.
Consequently, services evidence can be accepted with contradictory protection
metadata or an incorrect retained delivery cursor hash. This weakens the
independent acceptance gate for the newly added suite and its cursor-retention
claim, even though the original invocation's runner guard passed.

Read-only reproduction used the actual final services provenance and two
independent in-memory deep copies. No artifact was changed:

| Input | `validate_native_evidence` result |
| --- | --- |
| Original final services provenance | `accepted: true` |
| Replace only `protected_after` with `review-negative-guard-mismatch` | `accepted: true` (incorrect) |
| Replace only retained `delivery.cursor` SHA256 with 64 zeroes | `accepted: true` (incorrect) |

The retained cursor key is
`0314783fd66e9e2952c57eaf591ea00753af180b47814c5c3303f71739d623db/delivery.cursor`.

Fix: include `services` in the full protection/state-artifact validation gate,
require its retained native summary, and verify each retained artifact's actual
bytes against its recorded hash. Add negative verifier tests for mismatched
protection metadata and a cursor/artifact hash mismatch; both must reject while
untouched current evidence accepts. No native suite rerun was needed to identify
this deterministic verifier defect.

## Evidence independently checked

- Original final services provenance
  `.tmp/resume-S1-final-services/34b1072e9590456ebbd27449ee282d2c/provenance.json`
  passes the current full verifier against current complete native source
  hashes. Its actual native summary has 36 assertions and zero failures.
  Both standalone service and harness compile evidence report zero errors and
  warnings. The service compile closure excludes the trading adapter/dependencies.
- Original final management provenance
  `.tmp/resume-S1-final-management/ab0d036543d34bf0be99f0fdcdf58f1c/provenance.json`
  independently returns `accepted: true`; its reported 403/0 remains accepted.
- `Types.mqh` SHA256 is
  `9cc53cc7a088054e8501d4fcbdbfed8bb7d023febcfa796752fe66c420028372`;
  `ServiceInputs.mqh` is
  `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6`.
  Both match the supplied report. Renaming the local loop placeholder avoids
  the type collision without changing the authoritative wire contract.
- Production transport has both compile-time harness refusal and runtime
  Tester/program-type refusal, explicit opt-in, exact HTTPS authority validation,
  a 3000 ms timeout cap and bounded response acceptance. The report correctly
  distinguishes acceptance limits from WebRequest's allocation behavior.
- Credentials require the exact bound namespace and complete binding; strict
  UTF8/field parsing stages replacement state, preserves last-good credentials,
  and never modifies delivery cursors. Errors are static/redacted and no token
  getter is exposed. Provisioning applies the owner-only ACL at file creation,
  prompts securely, and replaces locally without activation or HTTP.
- `#property service` and inactive `OnStart` are valid S1 compile preparation.
  Fair scheduling, actual outbox delivery and core snapshot publication are
  explicitly pending S2/S3 and were not judged as missing S1 functionality.

## Closing gates and limits

After the finding is fixed, run the negative verifier tests and scoped Python
service/runner tests. Because changing `fixtures.py` alone does not change the
native source closure, first revalidate the exact retained services and management
evidence against the corrected verifier. Any native source/runner change needs
new exact-source guarded native evidence, not reuse of the prior accepted closure.

Keep **Task13 execution acceptance pending**: the final execution assertions were
197/0, but the installed `Config/terminal.ini` metadata guard rejected that run.
Do not promote the earlier accepted execution closure or relax the guard. Obtain
accepted exact-source execution evidence only under the existing authorized,
isolated test procedure when the independent terminal interference is resolved.

Require a fresh whole-suite Python result for the final combined worktree before
closing the overall parent task. The supplied 2186 passed/19 skipped/1 failed
whole-suite result is not all green; the parent's later scoped H1 correction is
not a substitute for that closing run. These are parent integration gates, not
extra S2/S3 implementation requests.

This review ran only read-only provenance validation and in-memory negative
checks. No source/index/HEAD changes, native suite reruns, account actions,
network calls, credential provisioning, service activation, or subagents.

## Fix round 1 focused re-review — commit `42253b4`

Reviewed `review-459f28b..42253b4.diff` and the appended implementation report.
Scope remains the single P2 above. **Finding resolved; S1 spec and quality
approved. No new findings in this focused fix review.** S2 can proceed within
its existing authorization; this does not complete later integration gates.

The one-line production change adds `services` to the existing retained-summary,
protection-equality and actual-artifact-hash gate. The three regression tests
exercise changed protection metadata, incorrect cursor hash and missing retained
summary, while requiring the unchanged fixture to accept before/after each
negative case. Synthetic fixtures are accurately identified as verifier unit
tests, not native proof. Reported RED (3 failures) and GREEN (24 passed, 2 explicit
native-opt-in skips) support the narrow fix.

Independent read-only validation of the new actual native provenance
`.tmp/resume-S1-fixround1/0a0f7edeb0e042b2997a0b01cbb958f8/provenance.json`
returns `accepted: true`; its retained native summary is 36 assertions/0 failures.
Three separate in-memory mutations of that provenance now return
`accepted: false` for each original negative case, including missing summary.
No artifact or source was modified, and no suite was rerun during re-review.

Task13 exact-source execution acceptance remains pending; no execution or
management rerun is inferred. The final combined whole-suite Python gate remains
with the parent after its concurrent work. S2/S3 runtime, activation and network
prerequisites remain unchanged.
