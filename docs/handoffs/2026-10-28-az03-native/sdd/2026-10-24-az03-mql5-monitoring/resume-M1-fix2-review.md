# M1 fixround2 scoped re-review

Reviewed `resume-M1-fix2.diff` and the appended implementation report. Scope was limited to the two residual findings from fixround1 and the changes addressing them. No broad crawl, fuzzing, tests, source/index/HEAD edits or native/network/account actions.

**Spec compliance for the reviewed residuals: PASS. Quality/correctness for the reviewed residuals: PASS.**

No blocking findings remain in this scope.

- The event reader checks that `event_json` is a string before calling `.encode()`. A non-string payload now becomes a caught `ValueError` and visible event error instead of escaping as `AttributeError`.
- Snapshot validation requires `server_epoch` and the other named native integer fields to be exact integers before accepting/caching the snapshot. The reported list-valued server clock cannot reach deal-filter arithmetic; existing last-good/stale handling receives the invalid result.
- `_binding_valid` requires ASCII decimal login/magic through `re.fullmatch(r"[0-9]+", ...)`, closing acceptance of the reported invalid identifiers. Both snapshot and independent service consumers use this check.
- Added regression tests cover the precise reported inputs, including both invalid binding fields. The additional credential checks and exception handling do not introduce a blocking regression visible in this scoped diff.

Evidence: the parent reports actual RED 4 failures/14 passes, followed by GREEN 33 passes in 7.20 seconds including HTTP/Edge, plus Ruff clean. This review inspected the supplied changes and tests without rerunning them. Full integration and S3 producer compatibility remain separate pending evidence; this scoped approval does not certify those boundaries.
