# Task 3 implementation report



Status: DONE_WITH_CONCERNS (explicit native-input and release prerequisites below).

Base `c8a5528`; branch `feature/az03-native-mql5`; worktree

`C:/Dev/indicators/.worktrees/az03-native`.



## Implemented scope



Added `Clock.mqh` and `Feed.mqh`, native `FeedCases.mqh`, and Python timepack tests.

The exact task interfaces `AZMapTime`, `CAZFeed.Poll` and `CAZFeed.Restore` exist.

Types/schema extensions are additive; legacy envelope fields remain, but the

runtime never uses them as a fallback for missing interval evidence.



Clock conversion requires verified, versioned, provenanced, explicit half-open

server AND UTC interval rows. Invalid endpoint/offset relationships, missing rows,

unknown dates, overlapping effective server intervals and bars crossing a changed

clock duration fail explicitly. NY offsets use dated explicit intervals, not local

timezone inference or an algorithm guessing a broker's DST policy. Native cases

pin NY spring/autumn2026, NY/EU divergence dates, explicit spring nonexistent hour,

autumn repeated-hour ambiguity, year change and unavailable NY2027 evidence.

`TimeGMT()==TimeCurrent()` is observed in the real Tester and still does not

permit an unverified mapping. UTC text uses the existing Task2 grammar checks.

Checked errors propagate; feed code does not call unchecked price/risk helpers.



The externally owned `CAZRateSource` seam observes M5/H1 atomically. NULL selects

the production native source. Native I/O uses `SeriesInfoInteger`, `CopyRates`,

`SymbolInfoTick`, `iTime` and `iBarShift`, with 256 M5/128 H1 maximum rows per batch.

Initial reads use bounded latest positional windows. Incremental reads locate the

exact accepted open with `iBarShift(...,true)`, then read a bounded positional

chunk FORWARD from that overlap. This avoids the backward `CopyRates(start_time,

count)` overload assumption. Ascending physical order and exact returned overlap

are checked. Quote epoch and both current native successor times are captured

before/after the two reads; a changed cutoff waits rather than mixing frames.



The feed requires native successors plus two matching OHLC/spread observations

at least 2 seconds apart, and at least 200 closed M5 / 100 closed H1 observations.

Volume changes do not reset that stability timer. A matching second observation

may use the same quote epoch. Developing bars never enter the accepted arrays.

M5/H1 commit transactionally; an H1-boundary M5 waits for the matching completed

stable H1. H1 acceptance is clamped to processed M5 cutoff during chunked catch-up.

Duplicates emit no new bars. Missing history/connection/synchronization returns

recoverable waiting. Actual input gaps fail explicitly, without invented bars or

calendar inference. Raw original epochs, IDs and flags remain intact.



OHLC/spread changes on observed closed input block. A controller-approved narrow

integrity guard also blocks changed row IDs or exact quality_flags arrays; it is

not a new quality filter. The named field and BOTH original/observed full bars

remain in `integrity_revision`; the original accepted input is never rewritten.

The blocker/diagnostics survive Restore. This checking covers returned overlap

and retained observations, not ongoing full-history broker audits.



Checkpoints retain at most200 M5/100 H1 originals, map identity/version and mapped

server progression. Restore validates originals/UTC/shape, bounds, binding,

revision diagnostics, pending journal ordering and acknowledgement cursor, then

clears all unconfirmed stability samples and monotonic timers. It requires two

fresh observations before resuming. A mapped-UTC regression is rejected even if

the raw server epoch increases. A conservative operational 60 second no-progress

threshold withholds readiness/output before committing new bars; stale weekend

quotes cannot fabricate native successors.



Volume revisions retain original decision volume. Separate bounded fingerprints

deduplicate unchanged revised observations. Sequence-numbered pending events are

not overwritten or pruned, including before the affected bar becomes stable.

`AcknowledgeVolumeRevisions(through_sequence,error)` removes only a durably

committed prefix, preserves the committed cursor, rejects negative/future or

corrupt sequences and accepts duplicate committed acknowledgements idempotently.

Queue capacity 384 blocks explicitly until durable handoff; it is not a lifetime

change ceiling once Task9 consumes/acknowledges events. No writer or auto-ack was

introduced. Task9 handoff and preconditions are documented in the local

`.superpowers/sdd/2026-10-24-az03-mql5-ea/shared-contracts.md` artifact.



Harness/registry/runner/evidence validation were extended only as needed. Every

suite compiles the same complete include graph and verifies the full current-source

include closure, nonce, summary count, compiler output, copied inputs, binaries,

immutable journal and toolchain snapshots. `feed.expected_failures` stayed 0

through all RED/GREEN runs. Failed feed proofs were rejected, never published as

accepted GREEN. Existing deliberate smoke-red retains its preexisting expected 1

failure solely to prove assertion failure propagation through PowerShell/Python.



## Native API coverage versus injected native coverage



**Actual native API path:** real compiler 6230 / private runtime 6283, isolated

`AZ03-FIXTURE`, native synchronization/CopyRates, native row IDs and broker basis,

exact forward anchor/oldest-to-newest ordering, real tester clock equality, and

honest warmup waiting. At tester cutoff the actual source returned 256 M5 and 24 H1

observations; readiness=false, reason=warmup. The full fixture has 4320 M1 and 17280

ticks (72hours), but only the history available at the tester cutoff is visible,

and even 72 hours cannot supply 100 H1. No actual native 100 H1 warmup-positive claim.



**Injected observations executing the real native production feed/clock:**

200 closed M5/100 closed H1 warmup-positive, 1.999s/2s stability, closed-only and

coherent H1 boundary, successor delays/recovery, no-new-quote weekend, duplicate

no-op, recoverable repeated CopyRates/disconnect/synchronization faults, raw and

mapped backward clocks, gaps, OHLC/spread/ID/flag revisions, original volume and

pending-event deduplication, durable-prefix acknowledgement and queue restore,

corrupt originals/order rejection, map/version restore binding, two fresh restore

samples, and a 300 M5 / 25 H1 long outage walking multiple bounded chunks with every

bar and the injected quality flag retained. Injected fixtures are synthetic TEST

inputs only; production creates no synthetic bars and no research archive changed.



The Python integration test starts a FRESH native invocation and validates its

current proof before loading actual native case observations. The specified

h1_boundary, unknown_dst_map and empty_rates_recovered assertions run against

those results, not an expected-result JSON fixture.



## TDD evidence and exact commands



All commands ran from the worktree above. Python commands set

`$env:PYTHONPATH='src;tests;scripts'` and use `.venv/Scripts/python.exe`.



Initial Python RED:

```powershell

$env:PYTHONPATH='src;tests;scripts'

.venv/Scripts/python.exe -m pytest tests/test_az03_native_timepack.py -q

```

`2 failed, 1 skipped`: the existing strict schema rejected the new clock interval

rows and feed checkpoint fields. Raw output `.tmp/task3-python-red.log`.

The later journal handoff schema RED produced `1 failed, 1 passed, 1 skipped` before

sequence/fingerprint fields were added; `.tmp/task3-python-journal-red.log`.



Native RED/GREEN command (same expectation0 throughout):

```powershell

& ./scripts/test_az03_mql5.ps1 -Suite feed -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json

```

Initial deliberately incomplete interface stubs compiled and ran REAL assertions;

failures were assertion failures rather than missing-source/compiler failures.

The runner printed`{"accepted": false}` and exited1 with

`Native evidence failed complete current-source validation` for failed feed runs.



| RED nonce | Assertions | Actual failures | Cause / raw command output |

| --- | ---: | ---: | --- |

| `1539e12eac3940f1b85df035aa47fa23` | 42 | 34 | clock/feed missing behavior; `.tmp/task3-native-red.log` |

| `dbbafe2b46e247629147cc1f1440d0d0` | 48 | 32 | expanded feed missing behavior after clock implementation; `.tmp/task3-native-expanded-red.log` |

| `4c32b4e7d5ff43aea11769d86133d8fd` | 48 | 1 | gap test initially moved open only, giving malformed duration; corrected test to move both original timestamps; `.tmp/task3-native-green-attempt2.log` |

| `114309e600ab466395f8ef4d2da991c5` | 53 | 2 | corrupt Restore and mappedUTC regression accepted before their checks; `.tmp/task3-native-regressions-red.log` |

| `b69f662b244f44508c58d1d84a490f9d` | 58 | 6 | pending volume journal/ack handoff and previous Restore/UTC regressions; `.tmp/task3-native-journal-red.log` |

| `d147ebdd30b441fcb968cc826b30eb52` | 63 | 2 | changed quality_flags ignored and row-ID diagnostics absent before guard; `.tmp/task3-native-integrity-red.log` |



An intermediate compile attempt rejected an invalid ternary-array reference in

Restore (`3 errors, 0 warnings`), corrected to explicit per-frame copying.

Raw `.tmp/task3-native-green-attempt1.log`, compiler log

`.tmp/az03-native-tests/e4fda1a7d87146889d31c2a0b2bf7120/compile.log`.

No runtime pass was claimed from that failed compilation.



Final direct native GREEN: 63/63, failed 0, accepted=true,

nonce`17111761de4d41deab44aa7857bbb837`; raw final focused log

`.tmp/task3-native-final-focused.log`. Earlier 58/58 and 61/61 milestones are retained

at `.tmp/task3-native-green-attempt3.log` and

`.tmp/task3-native-focused-pre-final.log` respectively.



Full suite ONCE before initial commit, including fresh native invocations:

```powershell

$env:PYTHONPATH='src;tests;scripts'

$env:AZ03_NATIVE_INTEGRATION='1'

.venv/Scripts/python.exe -m pytest -q

```

**2016 passed, 3 skipped in 100.37s (0:01:40), exit 0.** Raw

`.tmp/task3-full-suite.log`. Native contracts, smoke, smoke-red propagation and

fresh feed observations all executed; their final nonces are below.



Scoped Ruff:

```powershell

.venv/Scripts/python.exe -m ruff check tests/test_az03_native_timepack.py src/az03_native/fixtures.py

```

`All checks passed!`; `.tmp/task3-ruff.log`. An initial import-order/long-line

lint finding was corrected before these final gates.



Staged self-review identified schema line-ending churn. Only its original CRLF

was restored after the full run (JSON content unchanged), reducing the schema diff

to 262 additive lines. Covering check after that formatting-only correction:

```powershell

.venv/Scripts/python.exe -m pytest tests/test_az03_native_timepack.py tests/test_az03_native_contracts.py -q

```

`48 passed, 2 skipped in 0.71s`, exit 0; raw

`.tmp/task3-schema-line-endings-check.log`. Those two opt-in skips apply only to

this supplemental command; the full run above enabled and passed native gates.

`git diff --cached --check` passed; exactly ten scoped source/test files staged.



## Final retained native proof



Each final proof binds 13 current source files and 15 compiled inputs, with 0 compiler

errors / 0 warnings; compiler `5.0.0.6230`, runtime `5.0.0.6283`.

Full paths/hashes/counts/observations and every source hash are retained in

`.tmp/task3-evidence-inventory.json` and the nonce-specific `provenance.json` files.

Every historical RED artifact and compiled-input hash was rechecked unchanged;

its old source hashes naturally differ from final source and remain immutable.



| Suite | Final fresh nonce | Assertions | Failures | Evidence validation |

| --- | --- | ---: | ---: | --- |

| smoke | `aef9a977aba44683bfb54c50760397b0` | 1 | 0 | accepted=true |

| smoke-red | `e2665e35cc0848a7b52a97486a166a02` | 1 | 1 | accepted=true |

| contracts | `bd25714d575244db96903a9f4c244a7c` | 93 | 0 | accepted=true |

| feed | `61e488a4188844c4a931ef66230f51e2` | 63 | 0 | accepted=true |



Final feed proof artifact SHA256:



- summary: `a2d1ea8e3b478160b849db54650b6fe4f256dba9388348467ae191d25d5c5b99`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\61e488a4188844c4a931ef66230f51e2\native_summary.json`

- journal: `20eadb48d6d407646ea28bdd825f75d1dd0dc4cabb6757a3d3fb7eabd33ed56b`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\61e488a4188844c4a931ef66230f51e2\native-journal.log`

- compile_log: `d20a8ab7db6654a4cac63b44f8d0b1d1c3935af27434dd0e838c093e5e74262f`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\61e488a4188844c4a931ef66230f51e2\compile.log`

- binary: `cc7d9b46dfac6acefed20749d6d396e9f034248609e13dbc004115c5f1bfb0e2`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\61e488a4188844c4a931ef66230f51e2\compile-portable\MQL5\Experts\AZ03Harness.ex5`

- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\61e488a4188844c4a931ef66230f51e2\toolchain\terminal64.exe`

- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\61e488a4188844c4a931ef66230f51e2\compile-portable\MetaEditor64.exe`



Historical RED summary/journal SHA256 (full paths in each provenance/inventory):



- `1539e12eac3940f1b85df035aa47fa23`: summary`6dc49733b0af45f9a6345f63f46587c21757d758317cef3d7df5f7e36bc5f28c`, journal`617c4799b3e666cb23c4ad49a789243b1fbf1602f0ed4d5f6256a67d1f8070da`.

- `dbbafe2b46e247629147cc1f1440d0d0`: summary`5ae943054140cc2f0f6cd357f2e6582b3e050243af8d9253e992b1d7ba1cbc0e`, journal`8d180a0f22cf3931bcae6c3c45d0c8d628bf429a1abae9727d42c7f4c5149897`.

- `4c32b4e7d5ff43aea11769d86133d8fd`: summary`bfd8781a45655ef3c4c0489f5aef75c6dd65f7bb36dc1977aeae0eaa90ac2dff`, journal`7f87d515817687c876a3556477b232e8a75950e2d1227bc553af7c275f799d31`.

- `114309e600ab466395f8ef4d2da991c5`: summary`8ebe5b704d91bc3c59fb398a20b72e349895dc7d0cce7a7f6eb43b7c25c494f9`, journal`4cd8e914ebc580ba369367f6f922549afa9c89c45110f4f1e8c86148e48ebcff`.

- `b69f662b244f44508c58d1d84a490f9d`: summary`7db6e8a0c18b3ea6480713dfe8da507de9bd2bf270909277d3d6bfb179865e2c`, journal`e86cb4064aec6d3a764e988e7f71b10811766d29530dcb6609c836f41d72fd58`.

- `d147ebdd30b441fcb968cc826b30eb52`: summary`3f8cc4c6507e40f108830a4d04184bd5c56a53979e9f806566cc748ff9f2b280`, journal`06c640b6d613badab6f3162ed717f3ba9c1044e5e459081ef64e4f9f9c55e223`.



## Files, preservation and self-review



Committed source/test file SHA256:



- `contracts/az03-native-v1.schema.json`: `811a5c9f4ebfe8056405b805fdd0021b3787729640fc7d16593b64dbbbba7d76`

- `mt5/Experts/AZ03Harness.mq5`: `ee7de1196d995359885aa72362ebce4785a4326f994e1ad202452751ff15d011`

- `mt5/Include/AZ03/Clock.mqh`: `027310ef2cf3e15314ed9608667dea458d1ee4c158e16d229acc9eb4c3d6628a`

- `mt5/Include/AZ03/Feed.mqh`: `dee0a22036111b0d30b20b922611cd42fb523deef21a8e379bd177cd9e7e79a7`

- `mt5/Include/AZ03/Types.mqh`: `9f59eb88576973d404a7e62921511a597e30b0366b11a8aeebbeafd20d5ffbae`

- `mt5/Tests/AZ03/FeedCases.mqh`: `2cad2b3c0eac76287b81ba3508bddc009ea5621fd7f0c6570ea2bc932cbbfae5`

- `mt5/Tests/AZ03/suites.json`: `005a3038891a5b2a76b350b4f49b789117172ffb3bb9f8406e8c6adfa865a25a`

- `scripts/test_az03_mql5.ps1`: `128054f6bd88e4e9627b59e1517197e2ea386ffd1cafab4270306ea8dd910116`

- `src/az03_native/fixtures.py`: `15ced2ff16441872c27d034b86fd2122c544f31361d65b0270b2b169991579a6`

- `tests/test_az03_native_timepack.py`: `0bdb3d935eb2baa710452d039a572f701963fe332c93131161ce6bd6b46255c5`



Local ignored deliverables: this report, shared-contracts.md handoff additions,

raw logs, immutable run artifacts and `.tmp/task3-evidence-inventory.json`.



Self-review read the staged native feed diff and central/test changes, checked

closed/successor exclusion, exact native overload direction/order, transactional

cutoffs and bounded long-outage progress, matching-sample timing/restore reset,

all revision branches, preservation of original IDs/flags/volume, pending-event

sequence/ack ownership, explicit unknown mapping and full include closure.

The discovered corrupt-Restore/mappedUTC/volume-hand-off/quality diagnostics gaps

received genuine RED tests before their guards; no known failing test remains.

Feed is 433 lines and test cases 377 lines, each kept in the task-prescribed file

with one responsibility; no unrelated refactor/splitting was introduced.



Frozen reference manifest SHA256 remains

`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

All 121 immutable snapshot files match. The only original-manifest/current mismatch

is the explicitly allowed native runner extension `scripts/test_az03_mql5.ps1`.

No strategy/indicator/Pine/research/database/third-party EA decision bytes changed.

No optimization or financial rerun, no evaluation-terminal/account API access,

no orders, DLL/network implementation, credential copying or automatic activation.

The existing exact private DEMO authorization was reused; auth stayed in place.



## Explicit concerns and later prerequisites



1. Real same-broker historical clock evidence is still absent. Fixture maps are

   not evidence of broker GMT/DST rules; production release requires that evidence.

2. Actual native API coverage honestly stops at 256 M5 / 24 H1 at the tester cutoff,

   readiness=false. Positive 100 H1 warmup/fault/recovery coverage uses injected

   native observations. Real sufficiently long same-broker forward validation

   remains a later gate, not satisfied by synthetic fixtures or accounting checks.

3. Task9 must durably write pending volume/integrity diagnostics and checkpoints,

   then acknowledge only committed event prefixes. Until integrated, queue capacity

   explicitly blocks; Task3 never claims persistence or acknowledges automatically.

4. Exact native gaps/ambiguous transition bars fail explicitly and require supplied

   evidence/available input. No inferred market-closed calendar, invented bars or

   silent reset to latest is implemented. Full old-history revision audit belongs

   to the immutable archive/journal layer, outside the bounded feed overlap.

5. Backfilled/startup output is marked by caller context later; this feed does not

   authorize entry eligibility, trading or live activation.



Commit: pending final scoped commit; appended below after creation.


Final commit: 5d91b376609910de1a1114af2b25d576b7c910d4 — feat: add synchronized native feed and versioned time mapping. Exactly ten scoped files committed; staged diff check passed; post-commit worktree clean. No extra source changes after final tests (schema CRLF restoration and its covering check are disclosed above).


## Fix round 1 - observed gaps and positive OHLC

Base `5d91b376609910de1a1114af2b25d576b7c910d4`. Both verified review findings
are fixed. This section supersedes the initial report's statements that positive
observed gaps are errors; the original report/proofs above remain historical.

`Closed` and `Restore` now preserve ascending nonoverlapping positive gaps exactly.
Only overlap/backward order, invalid durations or invalid data fail. A genuinely
later nonoverlapping successor proves completion only if its open is at/before
the source cutoff and its mapped UTC is not before the prior mapped close. Future
supplied rows cannot prove completion or coherence. No bars, prices, flags or
calendar rules are fabricated; no present rows are excluded for a positive gap.

Per the controller's explicit architecture ruling, H1 coherence uses the latest
actually observed, valid mapped H1 interval. Its nominal close must strictly
exceed the processed M5 cutoff in both server and mapped time. Thus a real
reopening interval permits M5 before the first postgap H1 closes; a delayed H1
successor at the old interval's end still withholds M5. Emitted H1 remains stable,
completed and close<=processed M5 cutoff. Original bounded reads, overlap waiting,
transactional staging and recovery remain unchanged.

One shared `AZFeedBarValid` predicate now requires every OHLC to be finite and
strictly positive, with the existing geometry/volume/spread checks. Both Poll
observations and Restore consume it, matching frozen `Candle` input semantics.
The local shared-contracts.md artifact was corrected to state these gap,
successor, observed-availability and validation rules.

### RED and GREEN evidence

Commands use the same worktree/private DEMO binding and `feed.expected_failures=0`.
The native regression vector adds startup gap preservation, reopening M5 before
postgap H1 completion, both-frame gapped Restore with fresh samples, reconnect/
catch-up across the closure, future-gap-successor exclusion, and zero/negative
OHLC rejection in observations and Restore. The existing shifted-row case is
correctly named/checked as an overlap, rather than a positive gap.

```powershell
& ./scripts/test_az03_mql5.ps1 -Suite feed -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```

- Native RED: `faa0e5b00ac442f8a2bda8e905288b57`, 72 assertions / 10 failures,
  accepted=false, exit 1; `.tmp/task3-fix1-native-red.log`.
- Python fresh-invocation RED command below: `1 failed, 2 passed in 14.58s`, exit 1;
  native nonce `4ee5316ce87643f7ae8cfa12a88564ec` also had 72 / 10 failures.
  `.tmp/task3-fix1-python-red.log` shows failed native proof propagation.
- After the positive-price predicate alone, all four nonpositive checks passed;
  the six gap/overlap regressions remained genuinely RED: nonce
  `4fe77e1d1fe5440bafb563b90b6fb367`, 72 / 6 failures;
  `.tmp/task3-fix1-positive-green-gap-red.log`.
- Final direct native GREEN: `872f8164ef734330b19de841641aaec1`, 72 / 0,
  accepted=true, exit 0; `.tmp/task3-fix1-native-green.log`.

Python RED command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_timepack.py -q
```

Final focused GREEN command (also runs fresh native contracts/smoke/regression
failure-propagation because the common native include closure changed):
```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_timepack.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q
```
**58 passed in 59.26s, exit 0**; `.tmp/task3-fix1-focused-green.log`.
Python loads the fresh native `observed_gaps` and `nonpositive_prices` observations.
No broad suite rerun was performed, as explicitly directed for this fix round;
the earlier 2016-test full run belongs to the initial commit, before this fix.

Observed native results: startup 200 M5/100 H1, original 194400 second closure gap,
reopening M5 close 1768190700 with last observed closed H1 at 1767996000; both-frame
gapped Restore=true; reconnect emits exactly 2 M5/1 H1; future successor held=true;
all four nonpositive-price rejection observations=true. These new cases are
injected native observations executing production code. Actual CopyRates remains
256 M5/24 H1, readiness=false/warmup; no additional real-history claim.

| Fresh suite | Nonce | Assertions / failures | Validation |
| --- | --- | --- | --- |
| smoke | `68868eeecafb456abf422d6256652bf8` | 1 / 0 | accepted=true |
| smoke-red | `3a6a1d3245ce48778f5c9794181885ad` | 1 / 1 | accepted=true |
| contracts | `be4ae8471fc44e2dbefa82c611f7981a` | 93 / 0 | accepted=true |
| feed | `b61609993d08444d8c6a31c7bb00e3bd` | 72 / 0 | accepted=true |

Every final suite binds 13 current sources / 15 compiled inputs, compiler 6230 /
runtime 6283, zero compiler errors/warnings. The deliberate smoke-red expectation 1
is its existing negative control; failed feed suites were never accepted.
All three RED provenance artifact/compiled-input hashes remain unchanged.
Full current proof paths/artifact hashes and case observations are in
`.tmp/task3-fix1-evidence-inventory.json`; each nonce's immutable run-local
`provenance.json` retains summary/journal/binary/toolchain hashes.

Scoped lint command:
```powershell
.venv/Scripts/python.exe -m ruff check tests/test_az03_native_timepack.py
```
`All checks passed!`; `.tmp/task3-fix1-ruff.log`. `git diff --cached --check` passes.

### Scope and self-review

Exactly four source/test files changed (SHA256 before commit):
- `mt5/Include/AZ03/Feed.mqh`: `0bbfab4b9c1873679ef58eee41f337ae4272b7f127bcd7e4c8f2d01924e20ce7`
- `mt5/Tests/AZ03/FeedCases.mqh`: `ed35357825e977e6f297d18c11214df74176788d3b8c0251ba6953f4c70a914d`
- `mt5/Tests/AZ03/suites.json`: `a17f6d9d8cdb28d0a3aed1a46616f0d165cacf6c552d4ce6f939f5b541be7087`
- `tests/test_az03_native_timepack.py`: `399652926a4fdc099672b9377af7ae74f2a3534df0388cd58cd8676d0cbfe4a0`

Self-review read the staged production/test diff and checked all four old gap
obstructions: order validation, successor eligibility, Restore ordering and H1
availability. Positive gaps now reach the strategy unchanged; overlap rejection,
2 second stability, fresh Restore observations, unavailable-overlap waiting,
future-successor exclusion, delayed-H1 withholding, H1 output cutoff and positive
prices remain covered by genuine native assertions. No known failure remains.

The frozen manifest SHA256 remains
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`;
all 121 snapshot files match, and the only original/current mismatch remains the
previously authorized native runner extension. No account/order/evaluation API,
secrets, database, Pine, financial research or strategy-decision bytes changed.
No subagents were used. Existing broker-clock evidence, actual 100 H1 warmup and
Task9 durable-journal prerequisites remain disclosed; no new blocker.

Fix round1 commit: `f891ed32bd478d4c57de5be4e631e67c1f75e73d` - fix: preserve observed feed gaps and reject nonpositive OHLC. Exactly four scoped files committed; post-commit worktree clean.
