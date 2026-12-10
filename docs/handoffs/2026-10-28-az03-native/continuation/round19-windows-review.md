# ROUND19 — Windows verification of ROUND18 source

Date: 2026-11-01 (Asia/Bangkok). Source:
`9e73bf2825cf6ad4a5f741e7c646a65d8291d9e3`.
Role: review and Windows testing only; fixes belong to the other machine.
Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING**.

## Fresh results

Actual EA and network service compile on MetaEditor6230 with 0 errors and
0 warnings (19.763s / 5.917s). The harness also compiles0/0. The compile-only
generated identity is local test identity, not an installed/release identity.
Frozen reference manifest SHA256:
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

Full command: `C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q -ra`
from the feature worktree. Result: **2988 passed / 22 skipped / 0 failed**,
164.26s, exit0. Skips are opt-in native lanes, one platform-specific migration
branch, and three browser tests requiring replay artifacts; they do not prove
native or production acceptance. Scoped Ruff passes. Received diff whitespace
check passes. No tracked product, fixture, registry or runner edits were made.

See `round19-windows-results.json` for the complete 22-suite matrix, expected
and observed counts, accepted/rejected proof outcomes, failed assertion names,
local evidence indexes and artifact hashes. All native invocations were serial
and used the authorized isolated demo, build6230. Execution Tester used a
test-only custom symbol. Common data path length is **58 UTF16 units**.

Nineteen registry suites finish:2930 cases, including the expected single RED.
Forty-two unexpected failures occur across Controller36, Services2, Contracts2,
Broker Sessions2. Three suites time out without a final summary: Integration,
Producer, Strategy. Their partial journals contain72/33/486 assertions,
including9/0/4 failures. Partial counts are diagnostics, not accepted suite
counts. The registry prediction3677 is not a completed accepted total.

Fourteen ordinary suites pass; smoke-red separately proves deliberate native
failure propagation and exits nonzero by design. P4 standalone14/14 passes
in addition to the registry. Replay13/13 passes using the existing frozen
129092-M5-close task8 pack; no financial study or account optimization occurred.

## P4 findings

P4 standalone nonce: `45fad17aa4af416280ed40970cd406e9`.
Full Controller nonce: `7ef800ec3c3149b7b2b9c70a5a9ac531`.
Sanitized P4 lines are retained in the two adjacent `round19-p4-*.txt` files.
The results JSON carries sanitized summary objects, not private account state.

- Standalone:14 cases /0 failures; complete current-source validator ACCEPTED.
- Full order:334 cases /36 failures; complete validator REJECTED.
- Earlier six management-phase assertions all PASS now, both execution orders.
  First drive succeeds; Tick1 stabilizes inputs; Tick2 advances management,
  issuing the two expected fixture sends. These are fake adapter operations,
  not real orders or SLTP changes. Tick2 History counters are2→0 in both orders.
  First-drive/Tick1 0→0 counters remain nondiscriminating by construction.
- Absent local-input load: standalone wall00:32:32.619, mono17794546→17794546,
  0ms (micro0.012ms). Full-order wall00:37:31.953, mono18093875→18093875,
  0ms (micro0.014ms). No ~299s gap at that load on this closure. This does not
  establish the cause of the prior stall or justify a Load rewrite.
- Phase Tick2 callbacks are22024.830ms /21870.429ms. The separate Controller
  summary `processing_latency.max_callback_ms=906.571` is scoped differently
  and cannot be reported as the maximum over these diagnostics. Performance
  and noncontroller timeout adequacy remain open for investigation.

## Interpretation and next owner

There are both real native acceptance failures and unfinished source work.
Candidate production mode is explicitly absent in `Services/Loop.mqh`; the
ceremony cannot be declared end-to-end complete. Integration reports
`operating_head_digest` before timeout. Services' two restart failures,
Strategy's four partial guard failures, Controller's36 failures and the two
Wednesday driver failures need implementation-owner diagnosis, without
lowering integrity/risk guards. The two Contracts positives demonstrably
request259-unit paths against an approved258-unit limit: fix the fixture.

Follow [ROUND20](../CONTINUE-HERE-ROUND20.md) for the concrete implementation
batch and return contract. Installer/monitor gates were not opened because
native acceptance failed. Real operator Commit, trust ceremony, real Observe,
Live and real Telegram remain unperformed and unclaimed.

## Evidence handling and local incidents

Raw evidence is local under `.tmp/round14-validation/round19-*`; full Python,
compile-only evidence, extraction and revalidation are under
`.tmp/round19-validation`. Private bindings/journals are not published.
Daily tester journals append multiple runs: extracted assertions/P4 lines
start at this invocation's last `actual_native_version` before its matching
nonce completion; counting the whole journal falsely includes older failures.
The expected smoke-red summary counts one intentional failure; its extra
logged version assertion is not substituted for the authoritative count.

Disk exhaustion interrupted initial Migration setup, then initial Observe
could not create its backup. No native result was produced by these attempts.
Fresh nonce-scoped runs passed after storage recovery. Replay setup initially
received a manifest file instead of a pack directory; a fresh corrected run
passed. No product fix or guard change was used to resolve either incident.

Late tester exit on timed-out invocations briefly prevented isolated tool
restoration. After process exit, the demo binaries were restored from their
own backups and independently hash checked before the next invocation.
Duplicate immutable executable snapshots were consolidated with SHA256-checked
NTFS hardlinks, preserving evidence paths and bytes. Read-only/protected files
are skipped rather than changing permissions. No production terminal/state,
market data, frozen research report, or raw failure log was deleted.
