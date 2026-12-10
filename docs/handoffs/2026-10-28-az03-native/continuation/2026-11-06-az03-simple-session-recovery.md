# AZ03Simple bounded session recovery — 2026-11-06

## Approved scope and cause

Operator approved recovery of genuine native bar endpoints across at most two hours
between independently sourced live clock observations having the same broker offset.
This is an explicitly approved unchanged-offset assumption, not independently
observed historical UTC coverage. Strategy, structural SL, TP2.25, liquidity BE,
USD1,000 entry risk, account admission and regional locks remain unchanged.

The actual November6 stall followed a75minute native M5 session gap. Fresh current
clock verification succeeded, but historical coverage missed three exact supplied
bar endpoints: M5 server1793927100 and H1 server1793923200/1793926800. Refreshing
only the current clock could not repair those endpoints.

## Implementation

- New `Simple/SessionRecovery.mqh` validates bounded, synchronized, genuinely bound
  native arrays, fresh dual-source current clock and same-offset live brackets.
  Only1second endpoint rows are added. Original maps and raw bars are preserved;
  unmapped interval interiors and future endpoints receive no inferred coverage.
- Historical rows and previously recovered singleton rows cannot become inference
  anchors. Conflicting evidence, gaps over7200seconds, weekend/NY transition or
  missing NY coverage are refused. Assignment is transactional.
- Market and controller adopt the map through existing Save/Committed persistence,
  advance the replay cutoff and suppress recovered/replayed trade candidates.
  No network recovery while exposed or unresolved; no automatic entry enablement.
- No profile/state schema change, initial exporter rerun, legacy migration,
  strategy research, service start, Telegram activation or real test order.

## Verification

Build6230 actual Simple EA and common harness compiled0errors/0warnings.
Native nonce `1964e03b3a114422aa045b2d3c5c9c78`:291assertions,0failed,
including22new recovery checks. Controller recreated the three missing endpoints
and caught up201/201M5bars. Another fixture generated an exact genuine AZ03 setup
during recovery replay and required zero sends/intents.

RED01 reproduced the original recovery failure. RED02 reproduced the review finding
where a previously persisted singleton shadowed a live bracket. Both are addressed.
The guarded GREEN02 runner initially rejected otherwise passing assertions because
the Python interop verifier still pinned268internal assertions; its exact pin is now
290(291overall), with tests rejecting289, old268, failure flags and modified bytes.
Full evidence validation was rerun and accepted after that correction. Original
rejected-run records remain retained; do not rewrite them as accepted runner exits.

Scoped Python:108passed/3skipped,22.08seconds. Independent follow-up code review:
no remaining Critical/Important findings. This is not a claim of full legacy suite
recertification or actual broker send/fill/BE validation.

Private evidence, source hashes and review are retained under
`.superpowers/sdd/2026-11-04-az03-simple-ea/session-recovery-*`.

## Installation and operator resume

Operator closed MT5 again. Final guarded native run accepted with exit0, nonce
`5c8450b9b8d04a2aa29eeb0021ed353a`,291assertions/0failed; private demo tools
restored and independently hash checked. Binary-only installation completed at
2026-11-06 09:47Asia/Bangkok. Installed735786byte binary SHA256
`80ecd066405ddd0600c9894c93112eacee74b9342c29aaf042cf99a33f1f2116`
matches this final tested artifact. Runtime profile/state/all existing Simple files
and preset hashes were unchanged. Previous binary retained with verified old hash
in private `session-recovery-install/AZ03Simple.previous.ex5`; installation success
and protected-file hashes retained there. Do not rerun the initial installer or
overwrite runtime state with any earlier staging snapshot.

Operator attached AZ03Simple on NAS100 M5 and explicitly confirmed entries OFF.
Actual09:47:58log confirms bounded endpoint recovery;09:48:00log returns `ok`.
Read-only native/runtime capture at09:48:38 confirms connected build6230,
0positions/0orders, fresh Cloudflare+Google clock, reconciliationready and45/45
processed M5 rows through the latest completed bar. Seven genuine endpoints were
recovered: the original three and four from the test downtime. All32previous clock
rows, dated NY rows and profile bytes are preserved; no position, intent or request
was created. Startup cutoff advanced beyond recovery observation. Calendar remains
valid. Exact actual evidence is retained in private session-recovery-actual files.

Installation and actual recovery checks are complete; manual entry enablement is
the next operator action. No service or Review/Confirm files are required.
Profile expiry is still2026-11-09 02:34:24Asia/Bangkok
(2026-11-08 19:34:24UTC); renewal was not part of this change.

## Source synchronization and local storage

Before the operator-requested Git push, the full Windows Python suite passed:
3184passed,26skipped,224.12seconds. This source snapshot includes the previously
uncommitted ROUND32–39 changes, the approved Simple EA, its installer/profile
support and the bounded session-recovery fix. Native Simple291/0failed and actual
MT5 recovery evidence above remain the relevant current Simple checks. This is
not full legacy release certification.

Local `.tmp` contains repeated copies of MT5 executables created by isolated
compile/test runs. The November6 cleanup retains current final Simple evidence,
the running terminal outside the repo, demo/tool pools, installation rollback,
private state/provisioning and all research data/reports. Obsolete executable
copies are removed only after SHA256-verified archival of each unique version;
original paths and timestamps are recorded with a restore utility under root
`.tmp/cleanup-20261106`. Old provenance may require restoring its recorded tool
paths before complete revalidation. Logs, manifests and compiled EA artifacts are
retained. These local private archives are intentionally excluded from Git.
