# M1 fixround1 re-review

Scope: the five original findings and regressions from their fixes, using `resume-M1-fix1.diff`, the appended implementation report and the named M1 sources. No broad crawl, source/index/HEAD edits, suite rerun or native/network/account actions. Focused temporary-directory probes were run only for concrete remaining shape/binding doubts.

**Spec compliance: FAIL. Quality/correctness: FAIL.**

1. **P1 — Malformed input can still escape the adapter/service exception boundary.** `src/az03_native/telemetry.py:235` and `src/az03_native/monitor_service.py:73`. An exact outer-committed event wrapper with `event_json=[]` reaches `payload.encode()` and raises uncaught `AttributeError`, including after a last-good snapshot has been cached. A checksummed snapshot with `server_epoch=[1]` and `deals=[{"ticket":"1","server_msc":1}]` passes the new array/object checks, then raises `TypeError` during day filtering. Reproduced both. Validate the event payload string before hashing and the snapshot/history scalar fields consumed by filtering before accepting the snapshot. Return invalid/stale/error results, preserving last-good data; do not rely solely on catching `AttributeError` around arbitrary malformed shapes. This is the remaining portion of original finding 1.

2. **P2 — Known-binding validation still accepts undeclared account identifiers.** `src/az03_native/telemetry.py:254`. `_binding_valid` checks nonempty strings but not the declared login/magic numeric grammar. Reproduced `login="invalid"` in both monitor binding and committed snapshot: `valid=True`, `stale=False`, no errors. Require the declared binding field constraints, including ASCII decimal login/magic; apply the same check to the service status binding. The original empty-binding case is fixed, but original finding 2 is only partly closed.

Original finding disposition:

- Malformed marker/wrapper top-level objects, snapshot row arrays and post-read filesystem exception placement are improved; the two remaining crashes above block closure.
- Empty or missing monitor/snapshot binding is rejected; declared identifier grammar remains incomplete.
- Independent `service.status.json` plus `.json.commit` consumption now exists with schema/sequence/checksum/binding checks and separate freshness/errors. Missing status is explicitly unavailable. This closes the M1 consumer-absence finding under the supplied display contract; actual S3 producer compatibility remains pending and was not certified here. `service.bin` financial inputs remain outside this display reader.
- History now reads up to 500 bounded verified events, filters deals independently and exposes only the last 150 display events. The 151-deal regression is covered, and bounded/event-count truncation is disclosed through `deals_truncated`. This closes the original silent 150-deal truncation finding; bounded history is not a certificate of complete account-wide history.
- Integer/float identifiers in the checked snapshot ID fields are rejected. Original unsafe numeric ticket finding is closed.

The existing 1 MiB read bounds, ancestor reparse checks and exact outbox proof checks remain present. New service body/marker reads use the bounded/reparse helper. No regression in these checks was found by scoped inspection.

Evidence: implementation report supplies RED 6 failures/8 passes and scoped GREEN 29 passes including browser/HTTP. These were not independently rerun. Review independently reproduced only the two remaining crash cases and the invalid login acceptance described above. Full integration and S3 producer evidence remain pending.
