# ROUND16 Task 1 — baseline report (READ-ONLY + fetch + this report)

Date: 2026-10-31, Asia/Bangkok. Worker role: Task 1 baseline only.
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`.
Base commit: `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`
("test(az03): hand off Windows ROUND15 failures with Live disabled",
parent `dcab4df71618034636cf2aff70a6bdca5b96b43a` — the ROUND14 push).

**Status carried forward: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.**
No release certificate, no actual Observe acceptance, no migration commit,
no Live, no Telegram enable. This report is a baseline record, not a push
claim and not a native/Windows verification.

**What Task 1 did and did not do.** READ-ONLY work plus fetching plus this
one report. No source, test, or registry file was modified. No push, no
Live, no AlgoTrading, no production EA install/attach, no MT5 migration
commit, no cutover, no real Telegram send, no evaluation test trades, no
deleting halt/ledger, no resetting history/halt/locks, no weakening any
guard, no fake/synthetic Observe evidence, no fabricated receipt/key/
reviewer identity, no self-approved trust, no changing proof/hash/nonce to
legitimise a source, no native approval inferred from Python/static tests,
no optimisation, no financial rerun, no Pine/frozen-data edits, no
gpt-6-astra, no private data in Git or in this report. Native/Windows
results below are labelled WINDOWS-REPORTED and were never re-verified on
this machine. New files created by Task 1 live outside the tree (fetcher,
logs, manifest, verification JSON) except this report, which the task
required at this path.

## 1. Remote verification (exact commands and results)

Connector doc read first: `/opt/hatch/connectors/github/CONNECTOR.md`.
Account check:

```text
/opt/hatch/bin/github status
→ {"auth_status":"connected","authenticated":true,...}
```

Branch head check (note: `list_commits` takes the branch in its `sha`
parameter; an earlier call without it returned default-branch commits and
was discarded, not used):

```text
/opt/hatch/bin/github call-read-tool --name list_commits --arguments-json \
 '{"owner":"nad1011","repo":"indicators","sha":"feature/az03-native-mql5","perPage":10,"fields":["sha","commit"]}'
→ head: 2c8e2909afedfbe9aaba58f49827a68fdd8e427a
  message: "test(az03): hand off Windows ROUND15 failures with Live disabled"
  date: 2026-10-31T03:11:24Z
→ second entry: dcab4df71618034636cf2aff70a6bdca5b96b43a (ROUND14 push)
```

**Head verification result: PASS — remote branch head is still 2c8e290.**
The head did not move during Task 1, so the tree below was built on a
live base, not a stale one.

Handoff blob check:

```text
/opt/hatch/bin/github call-read-tool --name get_file_contents --arguments-json \
 '{"owner":"nad1011","repo":"indicators",
   "path":"docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND16.md",
   "sha":"2c8e2909afedfbe9aaba58f49827a68fdd8e427a"}'
→ "successfully downloaded text file (SHA: 66edeec9cadd8677291dbecc10d08976538e825d)"
```

**Handoff blob match result: PASS — 66edeec9cadd8677291dbecc10d08976538e825d
matches the expected blob exactly.**

Note on tool limits: `get_commit` is NOT in Muse's reviewed read-only set
(`call-read-tool` rejects it and directs the caller to write-capable
approval), so Task 1 did not use it. The parent chain above comes from
`list_commits` ordering instead, which is sufficient for the head check.

## 2. Fresh local tree

New tree: `~/workspace/az03/2c8e290/` (fresh; older trees
`~/workspace/az03/1fee133/`, `~/workspace/az03/eac8318/` untouched).
Fetcher: `~/workspace/az03/fetch_2c8e290_targeted.py`, copied from
`~/workspace/az03/fetch_eac8318_targeted.py` (original unmodified), with
REF changed to the full 2c8e290 SHA and BASE to the new tree, and with the
ROUND16 difference applied: FULL checkout as MCP allows — no script/test
allowlist, no size cap (oversize text files fetched individually, including
the 764,543-byte `mt5/Tests/AZ03/H1ExpectedVectors.mqh`, which returned
complete). Idempotent: existing local files are skipped, so re-runs after
interruption lose no work.

Fetcher history (all runs append to their logs; final state, not log-line
counts, is authoritative):

- Run 1, 8 parallel workers: 1,469 jobs collected (one transient directory
  failure dropped the round7-evidence subtree from that run's list), then
  809 FAILs / 36 OK before the process was killed by the launching session
  ending. Diagnosis: the MCP endpoint rejects most concurrent calls, while
  a single sequential call succeeds (verified directly on
  `scripts/run_early_sweep.py`, SHA `f9e29570…`). The fetcher was changed
  to sequential with 3 attempts per file.
- Run 2, sequential, killed mid-run by the same session cleanup: 1,532 jobs
  collected (the correct full set), 248 OK / 33 EXISTS before the kill.
- Run 3 (main, sequential) + shard A (`mt5`, `scripts`) + shard B (`src`,
  `tests`), relaunched together: main's collect hit transient directory
  failures under 3-way concurrency for `docs/superpowers`, `mt5`,
  `scripts`, `src`, `notebooks`, `tradingview`, and
  `round3/5/7/9-evidence`, collecting only 452 jobs; shards collected
  their subtrees fully (323 and 504–506 jobs). All three finished (DONE).
- Catch-up, SINGLE client (no concurrency, to avoid the directory-failure
  mode): `docs/superpowers`, `round3/5/7/9-evidence`, `notebooks`,
  `tradingview`, plus `mt5/Tests/AZ03/ClockIntegrationCases.mqh`,
  `scripts/prepare_final_two_rounds.py`, `src/az03_native/__init__.py`.
  521 jobs, finished (DONE, exit 0).

**Tree file count: 1,424 files on disk** (before this report; this report
is file 1,425). Per-top-directory counts on disk: docs 578, tests 268,
src 237, scripts 231, mt5 92, tradingview 3, config 3, contracts 2,
.vscode 2, and 1 each for pyproject.toml, notebooks (.gitkeep), data
(.gitkeep), README.md, AGENTS.md, .gitignore, .gitattributes, .env.example.

Remote tree at 2c8e290 (from a full remote directory walk, saved at
`~/workspace/az03/tree_manifest_2c8e290.json`): 1,706 entries = 1,660
files + 46 directories, 24,169,956 bytes total. Fetchable after policy
skips: 1,532 files. On disk: 1,424. Missing: 108 (see §3).

**Byte-exactness verification (not just presence):** for every one of the
1,424 on-disk files, the git blob SHA-1 (`SHA1("blob <len>\0" + bytes)`)
was recomputed locally and compared with the remote blob SHA from the
directory listing. Result: **1,424 MATCH, 0 DIFF.** The `SIZEWARN` log
notes (local character count below remote byte count) are explained by
non-ASCII UTF-8 content (characters vs bytes), not by truncation: blob
hashes match exactly. Full verification output:
`~/workspace/az03/fetch_2c8e290_verify.json`.

### Files read in full in the new tree (Task 1 §3)

- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND16.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-windows-validation.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-clock-authority-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-path-coalesce-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-controller-latency-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-mechanical-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-runtime-patch-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-handoff-review.md`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-artifact-boundary-evidence.json`
- `docs/handoffs/2026-10-28-az03-native/continuation/round15-windows-evidence-summary.json`
- `docs/superpowers/plans/2026-10-30-az03-round14-clock-integration-repair.md`
  (241 lines, in full)
- The repair plan's operating-clock specification:
  `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`
  (572 lines, in full; option2, approved 2026-10-30 with same-offset
  refresh-with-exposure)
- `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND15.md`, header
  only (see §6).
- Also read for grounding: the tree's `AGENTS.md` (house rules: never
  select gpt-6-astra; fixed TP/SL/BE/risk; no financial reruns/Pine edits
  — all consistent with this task's prohibitions).

## 3. Fetch gaps — every one, with reason and remote blob SHA

### 3a. Policy-skipped (never attempted): 128 files

- `sdd/` subtree: 122 files under
  `docs/handoffs/2026-10-28-az03-native/sdd/` (old task reports/briefs).
  Reason: standing rule never to stage `sdd/` (with `.tmp/`,
  `.superpowers/`, `__pycache__/`, `*.pyc`). These are historical docs,
  not source; a later worker may fetch individual files if needed. Full
  list with SHAs: Appendix A. (Note: `docs/superpowers/` is NOT
  `.superpowers/` and WAS fetched in full — it contains the required
  ROUND14 plan and operating-clock specification.)
- Binary artifacts: 6 files, listed with SHAs in Appendix B. No binary
  content was fetched or copied.

### 3b. Genuinely unfetchable via MCP: 108 files

- **107 Windows evidence logs** in `round10-evidence` (9),
  `round3-windows-evidence` (18), `round5-windows-evidence` (40), and
  `round7-windows-evidence` (40). Reason: MCP returns an error string
  instead of content for these entries
  ("failed to inspect repository file: blob … is not a valid internal
  symbolic link target"). An early fetcher run wrote that error string as
  file content for 94 of them; those 94 bogus files were detected and
  DELETED, and the fetcher was fixed to treat such content as a failure
  (never written). The remaining 13 were never written. All 107 are
  historical compile/log evidence, not source, tests, or schemas; none
  blocks ROUND16 implementation. Full list with SHAs: Appendix C.
- **1 empty source file:** `src/az03_native/__init__.py`, remote size 0,
  remote blob SHA `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` (the
  well-known empty blob). MCP persistently returns no content for it
  (FAIL in shard B, DIR FAIL in catch-up). It was NOT fabricated: the
  tree has no such file, and later workers must note that a package
  `__init__.py` is absent (Python 3 namespace packages still import, but
  any strict file-presence check will flag it).
- **No other gaps.** In particular, every legacy test file (268 tests,
  including all non-`test_az03_*` legacy tests ROUND14 skipped), every
  vector file (including all four large `*ExpectedVectors.mqh`), all
  project config (`pyproject.toml`, `config/*`, `contracts/*`), all
  schemas, and all Pine files are on disk and blob-verified. This tree
  must NOT be described as a partial fetch, and no later Python result
  may be called a full pass unless it actually runs against this tree.

### 3c. Private material: none fetched, none copied

No private binding, credential, account journal, terminal file, `.tmp`
content, or binary artifact was fetched or copied. `Credentials.mqh`
(parser code only, no secret values) and `.env.example` (placeholder/empty
values only) were fetched as ordinary source. Raw Windows `.tmp/`
evidence directories are explicitly local-only and were never fetched.

## 4. Capability matrix for this Linux machine (checked, not assumed)

| Capability | Result | How checked |
| --- | --- | --- |
| OS | Ubuntu 24.04.5 LTS, kernel 7.0.0-39-generic x86_64 | `uname -a`, `/etc/os-release` |
| Python | 3.12.3 at `/usr/bin/python3` | `python3 --version`, `which` |
| MT5 / MetaEditor | ABSENT | `which terminal64 metaeditor64 mt5`; `/opt` listing; filesystem search — no MT5 install, no terminal binaries |
| PowerShell | ABSENT | `which pwsh powershell` — nothing; no `pwsh`/`wine` in `/usr/bin` |
| Wine | ABSENT | `which wine wine64` — nothing; no `~/.wine` |
| Windows runner | ABSENT | No runner endpoint, directory, or config in `~/workspace/az03/` |
| Operator channel | ABSENT | No operator channel, reviewer identity, or key material provided |
| Private state | ABSENT | No private bindings, account journals, terminal files, or `.tmp` state on this machine |

Consequence, unchanged from ROUND14: native assertions are NOT RUN here
and must never be called passed; Windows/MT5 gates stay pending until
real runner/operator execution is provided. A chat permission alone does
not satisfy them.

## 5. WINDOWS-REPORTED baseline (exactly as reported, NOT locally re-verified)

Source: `continuation/round15-windows-validation.md` and
`continuation/round15-windows-evidence-summary.json` (recorded
2026-10-31T03:09:19Z, received commit `dcab4df…`, native source-map
SHA-256 `66dcb5b51095d57f6c5dac1f2efa5688f399662586d3c3684cba2eca82a1d52d`,
evidence class "sanitized_local_test_index_not_release_certificate").
Status in both: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live and
Telegram disabled. No production install/attach, Confirm, migration
Import/Commit, trade, SL/TP change, key provisioning, or Telegram send
occurred in the validation lane.

- **Full Python on final working source ("final03"): 2,880 PASS / 22 skip
  in 151.82 s** (`pytest-final03.log`, log SHA-256
  `73e6a02b…`). Earlier runs on the same lane, retained as history (not
  as validation of a later closure): baseline 2 failed / 2,866 passed /
  22 skipped in 172.44 s (one stale activation-arithmetic assertion, one
  Windows WinError10053 in a legacy web security test — both addressed
  without changing web code); final01 2,871 / 22 in 149.95 s; final02
  2,880 / 22 in 149.12 s. Scoped Ruff: 36 errors initially, repaired
  (imports/unused/formatting, canonical percent-format preimages kept);
  final project-config scoped Ruff and `git diff --check` PASS. Skipped
  native/Observe checks are not passes.
- **Initial native compile: FAILED with 101 errors / 13 warnings**
  (contracts-baseline, nonce `50fa7c68…`, no runtime). After
  compiler/API/scope repairs: compile 0 errors / 0 warnings on build
  6230 for every selected invocation.
- **Selected native evidence: 1,088 assertions / 12 failures across 7
  invocations on the same final native source map.** Five suites PASS,
  707/0: contracts 135/0 (nonce `e7150283…`), state 103/0
  (`0ba8a678…`), services 348/0 (`2e3e8bb1…`), clock_provisioning 61/0
  (`6e7a4666…`), clock_producer 60/0 (`ea627e4c…`). Two suites FAIL and
  remain unaccepted: clock_integration 49/5 (integration04, nonce
  `049e2ed6…`, current-source match true), controller 332/7
  (controller01, nonce `fa3d1c9d…`, current-source match true). This is
  selected Windows regression evidence, not complete release acceptance.
- **Integration history:** integration01 — setup failures, invalid
  pointer, no summary; integration02 — 49 assertions / 9 failures
  (`clockint_config_confirmed`, `clockint_policy_confirmed`,
  `timer_replays_producer_frame`, `repeat_frame_idempotent`,
  `restart_requires_new_pair_and_preserves_mapping`,
  `checkpoint_commit_before_feed_watermark`,
  `coalesced_frame_postcommit_readiness`, `marker_race_refused`,
  `clockint_bar_h1_completed_successor`); integration03 — tester
  virtual-Sleep loop, no summary (real-time wait must use bounded
  GetTickCount64 polling; Strategy Tester Sleep advances virtual time
  and caused a retained failed invocation); integration04 — the 5
  failures below, superseding integration02's list.
- **Integration04 remaining failures (5):** `timer_replays_producer_frame`,
  `repeat_frame_idempotent`,
  `restart_requires_new_pair_and_preserves_mapping`,
  `checkpoint_commit_before_feed_watermark`,
  `coalesced_frame_postcommit_readiness`. Timer explicitly reports
  service blocked with `operating_artifact_missing`, sequence 0.
  Underlying causes (see §8, priority 1–2): five artifact filenames at
  the 259-UTF16 intended-path boundary truncated to 63 hex characters
  (evidence: `round15-artifact-boundary-evidence.json`, nonce
  `049e2ed6…`), and coalesce replay reaching READY with 45 correct rows /
  300 mapped seconds but failing exact coverage-digest equality.
- **Controller01 remaining failures (7):**
  `completed_rejection_reaches_controller_management_phases_0`,
  `controller_manages_both_phases_across_advancing_native_observations_0`,
  `phase_progress_retains_independent_original_risk_and_manual_consent_0`,
  and the same three with suffix `_1`, plus
  `clock_recovery_timer_accepts_operating_frame`. An observed logging gap
  of about 299 s after `local_input_bound_directory` (last assertion
  09:56:29, suite completed 10:01:28 local) is UNRESOLVED — not a
  demonstrated infinite loop (see §8, priority 4).
- **Other Windows facts:** runner tests 25 passed / 3 skipped; registry
  arithmetic 61/60/49 (see §7); generated native StateCodec unchanged
  against `dcab4df`; test terminal/tester processes exited; isolated-demo
  tools restored with hashes checked after runs; no production terminal
  started or closed. Actual native execution exposed invalid test data
  that source review missed (wrong clock binding, missing NY rows,
  future produced uptime, wrong coalesced row count, an invalid
  marker-race setup, a half-open successor endpoint, an orphan mistakenly
  treated as committed recovery) — corrected using synthetic fixture
  evidence, not changed production guards.

## 6. ROUND15 handoff stale-base confirmation + scope correction

**Stale-base point confirmed from the header in this tree:**
`CONTINUE-HERE-ROUND15.md` begins: "Base for this return:
`1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`" and "Local tree of this
return: `~/workspace/az03/1fee133/` (no push yet — pushing requires a
separate user go-ahead…)". Both statements are now superseded and must
not be used as a base: ROUND14 was pushed to
`dcab4df71618034636cf2aff70a6bdca5b96b43a`, and the Windows ROUND15
handoff was pushed as `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`. The
next ROUND15 tree/agent must start from `2c8e290`, never from `1fee133`
(which would create a duplicate/divergent tree).

**User scope correction of 2026-10-31, in Task 1's own words:** partway
through Windows ROUND15 work, the user redrew the lane boundary: the
Windows machine is now review-and-Windows/MT5-tests ONLY. It must not
write further product fixes or implementation. Every remaining bug fix
and every piece of new implementation belongs to the other (Linux)
machine, which works from the ROUND16 handoff. Work the Windows machine
had already done before the correction is kept and clearly identified —
it is not thrown away, and it is not silently treated as finished either.
In particular, no path/coalesce/namespace patch was applied on Windows
after the correction: the path and coalesce repairs exist only as
reviewed proposals (see §8), not as committed native code.

**Reconciliation with the handoff's WIP state note:** ROUND16's
"Explicit WIP state of the path change" says that before the correction,
Python's pure `proof_path_capacity` helper and `PATH_CAPACITY_UNITS`
were changed 259 → 258, with a real RED then 63 focused tests PASS, while
native path/store code is still 259 and unchanged. Task 1 verified this
directly in tree source (see §9): it is a PARTIALLY implemented
cross-language fix — Python moved, native did not — NOT a completed
contract and NOT a verified closure. Consequences enforced for later
workers: (1) do not quote the Python 63-test pass, or the Windows
final03 full-Python pass (2,880/22), as validation of any later closure
that changes either side of the contract; (2) the fix must be completed
and reviewed on the Linux machine (native 258 bound + store-boundary
guard + mirror alignment) and re-run on Windows before anyone claims the
path contract holds.

## 7. suites.json counts at base (read, not executed) — new total 3,586

File: `mt5/Tests/AZ03/suites.json` in the 2c8e290 tree. Every suite has
`expected_failures: 0`.

| Suite | Cases | Suite | Cases |
| --- | --- | --- | --- |
| smoke | 1 | execution_tester | 64 |
| smoke-red | 1 (expected failure 1) | controller | 332 |
| contracts | 135 | management | 403 |
| feed | 72 | services | 348 |
| h1 | 118 | migration | 33 |
| ifvg | 253 | observe | 52 |
| strategy | 578 | broker_sessions | 133 |
| order_block | 431 | clock_provisioning | 61 |
| state | 103 | clock_producer | 60 |
| risk | 112 | clock_integration | 49 |
| replay | 13 | **TOTAL** | **3,586** |
| execution | 234 | | |

Delta vs the ROUND14 local tree's suites.json (3,581):
+5, exactly the three clock suites: clock_provisioning 60 → 61,
clock_producer 57 → 60, clock_integration 48 → 49. (The ROUND14-tree
figure is a comparison reference only; the base figure is 3,586.)

**Registry-correction reconciliation (ROUND14 open item I-4):** the
ROUND14 note framed this as "48/57 vs expected runtime 49/58 — correct
to OBSERVED runtime counts before claiming any clock suite passes."
At base 2c8e290 the registry already reads **61/60/49**, which matches
the final Windows runtime assertions exactly (provisioning 61/0,
producer 60/0, integration 49/5; the runtime-patch review's static count
of 60 literal provisioning + 59 producer + 48 integration assertions
plus one unconditional harness runtime-build assertion each gives
61/60/49). The "49/58" shorthand does NOT match the final producer
count (60, not 58 — 58 was the superseded producer01 run, 58/1 before
fixture repairs). Later workers must therefore NOT re-apply a 49/58
correction: the authoritative base state is suites.json 61/60/49 plus
the final-run assertions, and any future count change must be justified
by a fresh native run, not by the stale shorthand.

## 8. Preserved vs scoped-out repairs (scope-correction item (e))

**A note on the quoted message first, stated plainly:** Task 1 searched
for the exact string "Preserve repairs made before the user's review-only
scope correction" in (a) branch history — `list_commits` shows
`2c8e290` directly on `dcab4df`, with no intervening commit — and (b)
every one of the 1,424 fetched tree files (full-tree grep, zero hits).
**That exact message does not exist as a commit message on the branch
or as text in the fetched tree.** If it comes from another channel (for
example a local Windows commit message that was squashed into the
`2c8e290` handoff push), it is not verifiable from branch history or
tree content, and this report does not assert it. What IS documented —
in ROUND16, in `round15-windows-validation.md` ("Final scope"), and in
`round15-handoff-review.md` — is the substance below, and later workers
should cite the documents, not the unverified quotation.

**The scope correction it refers to:** the 2026-10-31 user instruction
that the Windows machine does review and Windows/MT5 tests only, with
all further bug fixes and implementation belonging to the other machine
(see §6). The `2c8e290` commit itself ("test(az03): hand off Windows
ROUND15 failures with Live disabled") is the vehicle that preserves the
pre-correction work by pushing it to the branch.

**Repairs PRESERVED in 2c8e290 (made before the correction, kept):**

- Mechanical compile/API/scope repairs: string-digest API use, proof
  wrapper `.bytes` passed to the byte-array encoder, process marker moved
  to the enclosing adoption scope (Controller.mqh:686), duplicate
  fixture locals renamed, missing error argument supplied, private
  ArraySize-derived cursor offsets changed long → int, ASCII fixture
  codes explicitly cast to ushort. Serialized fields and generated
  StateCodec unchanged.
- Runner selectors: the three clock suites added to ValidateSet
  (`scripts/test_az03_mql5.ps1`), plus evidence-selector checks
  (exact clock-suite compile define required; a synthetic summary with
  the right count but wrong/missing define is now refused — 6 negative
  tests, then GREEN).
- Native count accounting: activation arithmetic fixed (289 + 40 + 3
  ClockMaintenance = 332, matching the controller registry); registry
  corrected to 61/60/49 (see §7).
- Unconfigured-producer crash guard: `PollFromSource` refuses before
  dereferencing a NULL source; Configure validates non-NULL source;
  new failed-Configure negative case (empty nonce).
- Fixture/binding corrections (NOT production-guard changes): clock map
  and policy bound to the actual controller fixture binding (magic1, not
  a constructed magic9799 controller) before digesting; lineage
  coverage/head bound; integration setup gates downstream calls on
  established configuration/lease; orphan-transition fixture corrected
  to a valid old continuation plus a retained committed successor for
  the frozen-lineage refusal branch (synthetic caller input — NOT
  genuine journal authority, see §10C).
- Python/Ruff cleanups: unused imports/locals removed, import order,
  explicit `zip(strict=False)`, `datetime.UTC` alias; canonical
  percent-format preimages preserved via noqa (no digest-input change);
  service_contracts.py wrapping/whitespace only.
- The Python-only path WIP: `proof_path_capacity` / `PATH_CAPACITY_UNITS`
  259 → 258 with RED then 63 focused tests PASS (see §9) — preserved as
  WIP, not as a completed fix.
- Evidence: final03 Python 2,880/22 (151.82 s) and the seven selected
  native invocations (1,088/12) on the final source map, with all
  earlier failed runs retained as history.

**Repairs SCOPED OUT (reviewed as proposals, NOT applied to native):**

- The store-boundary physical-path guard (258 bound, resolved
  Common-Files root, refuse-before-write, failed-Configure invalidation,
  canonical-publication verification, 258-accept/259-refuse + Unicode +
  no-publication + failed-reconfigure cases). Native still 259.
- The coalesce committed-digest fix (use the writer digest captured at
  commit; no post-commit `BuildRecords`). Post-commit reconstruction
  still present.
- The Timer fixture namespace/retention change (reviewed tester-only
  change to a shorter root keeping the full nonce; explicit rejection of
  the original overlimit home). Ownership still requires the exact
  43-character root.
- Controller 7-assertion fixes and the ~299 s latency diagnosis (probes
  not performed; see §10 priority 4).
- All of §10 Sections A, B, and C implementation (wire/lease contracts,
  bounded replay/restart, native ceremony/export + Python mirror).

## 9. WIP path state, verified in tree source (not just in prose)

- Python: `src/az03_native/service_contracts.py:2011-2022`
  `proof_path_capacity()` — "Windows MQL counts UTF16 code units" —
  `return all(units + suffix <= 258 for suffix in (83, 86, 20))`, with
  the comment "Build6230 FileMove truncated canonical259-unit artifact
  destinations. Preserve complete hash names and refuse before native
  publication." `src/az03_native/clock_producer.py:75`
  `PATH_CAPACITY_UNITS = 258`, and `clock_producer.py:401` enforces the
  helper. Python side: **258**.
- Native: `mt5/Include/AZ03/OperatingClock.mqh`
  `AZOperatingProofPathCapacity()` — "MQL StringLen counts UTF16 units;
  longest final destination is artifacts/<64hex>" —
  `if((!drive && !unc) || !trailing || n+83>259 || n+86>259 || n+20>259)`
  → fail. Native side: **259, unchanged**. Writer's `Begin` still guards
  only absolute homes; `CAZFileProofStore.Configure` still checks only
  nonempty string; `PutBytesAtomic` still trusts FileMove success
  without checking the canonical target (per the path-coalesce review).
- Fixture root: `mt5/Include/AZ03/Ownership.mqh:13` — fixture accepted
  only if `StringLen(root)==43` and root starts `AZ03-Test/` (10 chars)
  with `/` at index 42, i.e. exactly `AZ03-Test/<32hex>/`.
- Coalesce reconstruction still present:
  `mt5/Include/AZ03/Services/ClockProducer.mqh` Poll — after successful
  `CommitBatch`, in the `emit_coalesce` branch, `BuildRecords` is called
  AGAIN and `full_records[2].digest` is used as the coalesce view digest.
  This is the diagnosed cause: the second construction describes a
  hypothetical later batch, not the committed records.
- Artifact evidence: `round15-artifact-boundary-evidence.json` — five
  retained artifacts, expected 64-hex names at expected path 259 UTF16
  units, actual 63-hex names at actual path 258 units, each actual name
  equal to the first 63 characters of its content SHA-256 (sizes 873,
  873, 0, 873, 10; the 0-size entry is the empty-artifact SHA-256
  `e3b0c442…`). `fixture_only: true`, absolute paths omitted.

## 10. Task breakdown — every ROUND16 handoff item mapped to a later worker

Fixed parameters for all items (unchanged): risk USD100,000 × 1% =
USD1,000/order price loss, fees/swap/slippage separate; TP 2.25R;
structural SL; liquidity sweep/rejection BE; regional locks; multiple
positions; daily 3%; floor 90,000; buffer 200; aggregate risk/margin
unchanged. Guards fixed: 600 s lease / 300 s renewal / 3,000 ms
observation gap (3,001 breaks continuation) / 2,000 ms normalized
disagreement / 1 GiB retained evidence / 256 records per batch /
1,024 raw-step coalesce references / 512 view segments /
1,048,576 records. Live DISABLED, production Observe-only, migration
Observe-only, Telegram disabled without separate permission. No item
below authorizes production attach, trade, migration commit, or a
Telegram send.

### First priorities

1. **Canonical artifact publication fails at 259 UTF16 units**
   (ROUND16 §First priorities 1; path-coalesce review).
   Evidence/cause: five integration04 artifacts renamed to 63 hex chars
   at physical length 258; FileMove reported success; Timer correctly
   refused `operating_artifact_missing`; relative native homes skip
   Writer's absolute-home preflight. Work: reviewed resolved
   physical-path bound at the store boundary (Common-Files root +
   Files + relative home, UTF16 units, supplementary chars count
   twice in the Python mirror), preserve full 64-hex / 71-char v2
   names, refuse before writes, invalidate failed configuration,
   verify canonical publication, keep FILE_COMMON I/O relative; add
   real 258-acceptance / 259-refusal, Unicode, no-publication, and
   failed-reconfigure cases. Linux-implementable (native + Python
   mirror + fixtures); Windows-pending for real MT5 file-operation
   acceptance cases.
2. **Coalesce publishes a reconstructed digest instead of its committed
   one** (ROUND16 §First priorities 2; path-coalesce review).
   Evidence/cause: Producer Poll calls BuildRecords again AFTER
   CommitBatch advanced sequence and previous digest; 300-step view
   maps all seconds correctly but proof digests differ from replay.
   Work: in the three-record coalesce branch use the actual committed
   writer digest captured before any further mutation; preserve
   precommit coalesce sequence and failure behavior; keep the existing
   producer/replay exact-equality assertion as the real RED case
   (digest + proof_chain_digests, not just 45 rows); verify coalesce
   thresholds 256/512/768/1024, writer-failure view/head invariance,
   and post-coalesce step digests. Linux-implementable;
   Windows-pending for the native RED→GREEN run.
3. **Positive Timer fixture cannot merely shorten its root**
   (ROUND16 §First priorities 3; path-coalesce review).
   Evidence/cause: Ownership accepts only the exact 43-character
   `AZ03-Test/<32hex>/` tester root. Work: a reviewed tester-only
   namespace/retention change for a different shorter root, keeping the
   complete nonce, strict isolation, and unchanged production roots;
   do NOT shorten the nonce or bypass path checks; pair the decision
   with an explicit rejection of the original overlimit physical home.
   Linux-designable + fixture-writable; Windows-pending for execution
   (the namespace change itself needs review before any native run
   claims a positive Timer case).
4. **Controller runtime still fails 7 of 332 + ~299 s logging gap**
   (ROUND16 §First priorities 4; controller-latency review; validation
   ledger). Evidence/cause: six failures affect rejection/management
   phase progress in two variants; one affects
   `clock_recovery_timer_accepts_operating_frame`; the gap followed
   `local_input_bound_directory` (ControllerCases.mqh:340) and the
   suite later resumed and completed — exact slow operation unresolved,
   NOT a demonstrated infinite loop. Work, in order: read the latency
   review; collect boundary diagnostics (entry into Load; empty
   snapshot construction; snapshot assignment; before/after FileOpen
   with actual path/handle/GetLastError/FileIsExist; return to
   AZAssert); compare standalone local-input vs full preceding-case
   order BEFORE proposing a fix. Do NOT infer a new Load algorithm bug:
   `ServiceInputs.mqh` Load, `AZReadCommittedBinary`, and `Types.mqh`
   are byte-for-byte unchanged across 1fee133 / dcab4df / current, and
   the 1fee133→dcab4df ServiceInputs change (short same-directory
   `stg.tmp` staging) is not called by the missing-service read path.
   Linux: diagnostics design + the 6 phase-progress failures;
   Windows-pending: all probes and reruns (diagnostic-only harness).

### Section A — wire and lease contracts first

- **A1. Absent optional-text native/Python sidecar compatibility (F2).**
  Evidence/cause (clock-authority review, Important, pre-existing):
  native generated StateCodec always emits Bool+Text even when
  present=false; Python emits only Bool and consumes no Text when
  absent — a native absent optional shifts subsequent Python fields or
  leaves trailing bytes, and vice versa. New sidecars embed
  envelopes/maps with these codecs, extending exposure. Work: resolve
  with independent contract review; native StateCodec and frozen
  reference bytes stay unchanged; explicitly preserve/version old
  Python formats as necessary; add absent/present/nested/trailing-byte
  bidirectional vectors for candidate request/result and nested
  maps/envelopes. Linux-implementable; Windows-pending for native
  vector execution.
- **A2. Same-head committed lease equality (I-2).**
  Evidence/cause (clock-authority review, Important):
  `OperatingClock.mqh:2278–2285` equal-coverage path checks head
  digest/sequence but explicitly removes lease-id equality; structural
  validation and Now bind policy/process/pair/quote freshness, not
  equality with the committed lease. A genuine renewal grows the proof
  head, so it does not justify a different lease against the same
  committed head. Controller post-commit retains ID equality
  (Controller.mqh:775), so no end-to-end production exploit is claimed.
  Work: restore exact same-head committed lease equality (preferably
  canonical complete lease equality) or obtain an explicit reviewed
  equivalent-lease contract; test changed ID, changed proof fields,
  valid same-head reuse, and actual renewal; keep Controller
  post-commit checks strict. Linux-implementable; Windows-pending for
  native execution.
- **A3. Wrapped-head 768 capacity decision + 48 h retained-byte estimate
  (I2).** Evidence/cause: reported values 350 unwrapped / 817 wrapped
  and 983,184,128 total; the plan's capacity arithmetic (48 h =
  172,800 dense observations, ≤169 sealed/current groups + 255 tail
  rows = ≤424 view segments, fixture budget ≤355,572 records, total
  974,716,928 bytes leaving 99,024,896 below 1 GiB) must be verified
  from actual encodings. Work: verify calculations from actual
  encodings; test limits WITHOUT deleting or pruning retained
  evidence; do NOT change 1 GiB / record / batch limits to hide a
  shortfall. Linux (analysis + fixture budgets); Windows-pending for
  measured component sizes on real runs.

### Section B — bounded replay and restart

- **B1. Controller retains pending replay/cursor state across Timer
  calls.** Evidence/cause (clock-authority review, High): Controller
  constructs a new cursor per adoption and calls ResetAndVerify on the
  full prefix; OperatingClock explicitly walks the entire prefix in one
  unbounded call; only Advance is incremental. Work: retain a
  cursor/pending head across Timer calls; at most 256 NEW records
  (including uncached dependencies) verified in one Timer; remove
  production full-prefix ResetAndVerify loops; PENDING blocks
  capability without installing state; recheck quote/account/marker
  freshness at the eventual journal commit; mark accepted only after
  commit. Linux-implementable; Windows-pending for work-count
  measurement on native.
- **B2. Producer coverage/proof/coalescing view restoration at restart.**
  Evidence/cause (clock-authority review, Important): Loop calls writer
  Begin then producer Configure; OperatingClock verifies/saves the
  retained head but discards its replay cursor/coverage; producer
  Configure binds dependencies but does not restore view rows/proofs/
  digests; Python likewise initialises `_view=[]` on resume. Result is
  fail-closed at Controller's full replay/equality gate (availability
  failure, not proof loss). Work: restore verified retained view and
  coalescing/proof metadata from the exact writer head in native AND
  Python mirrors; runtime anchors remain invalid until a fresh
  process/challenge pair; preserve old mappings and the uncovered
  outage — never backfill it or revive an old pair. Linux-implementable;
  Windows-pending for restart execution.
- **B3. Regression cases for B1/B2.** Measured work-count, multi-batch,
  restart, skipped-head, coalescing, marker-change, and failed-commit
  cases. Restart tests must publish a genuine producer frame and drive
  Timer, not only compare dictionaries. Linux-writable;
  Windows-pending for execution.

### Section C — native ceremony/export + Python mirror

- **C1. Panel candidate-request publication + native candidate
  validation.** Evidence/cause (clock-authority review, High): Panel
  only stages/Confirms typed control evidence and publishes no
  candidate request; no `ValidateCandidate` entry point exists in
  native include code; Controller initial Confirm (Controller.mqh:
  486–505) enforces Observe/full-flat/resolved, build/reference, and
  policy authorizability, then sets confirmed=true and stages a
  trailer — with no candidate request/result, store replay,
  unique-offset fit, candidate quote/expiry check, or consumed-mapping
  content verification. (Recovery has stronger checks at :534–554 but
  does not fill initial ceremony.) Work: implement request publication
  and candidate evidence-store validation using the real producer,
  immutable file store, and replay cursor, before initial/recovery
  authorization. Linux-implementable; Windows-pending for execution.
  This is the item that keeps the status at
  CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING: native Task 4
  Stage/Confirm/export ceremony is NOT implemented at all, and the 8
  Python ceremony tests pass only on hand-built dicts.
- **C2. Initial/recovery Confirm rechecks.** Independently recheck
  current binding, quote, full-flat positions AND orders,
  Observe/resolved state, unique offset, candidate expiry, challenge,
  historical/consumed mapping content, and actual proof records. Do NOT
  accept caller summary digests as proof. Linux-implementable;
  Windows-pending for execution.
- **C3. Commit-once, then export committed authority; interrupted-export
  repair.** Commit policy/trailer once, then export the already
  committed authority with its descriptor. Repair an interrupted export
  from committed journal state without another Confirm or a fabricated
  record. Linux-implementable; Windows-pending for execution.
- **C4. Service policy loading verifies committed authority.**
  Evidence/cause (clock-authority review, High): Loop.mqh:243–254 reads
  only `clock-policy.bin`, checks `confirmed`, binding, map, config —
  never the policy-authority descriptor or its committed journal
  record; Loop.mqh:890 falls back to last-good policy when the file is
  missing after a successful load. An operator-provided confirmed
  policy can therefore activate the service producer without authority
  evidence (this alone does not prove an EA/Live bypass: Controller
  independently requires committed operating policy and replay gates).
  Work: load policy only through a journal-authorized export; verify
  descriptor binding, sequence, owner generation, record digest,
  policy digest, and current committed checkpoint; define
  revocation/stale behaviour; absent, torn, foreign, stale, and revoked
  exports must refuse before acquisition. Linux-implementable;
  Windows-pending for execution.
- **C5. Python Confirm mirror.** Evidence/cause (clock-authority review,
  High): `clock_adoption.py:145–204` has no store/runtime/current-quote
  inputs and cannot independently replay or validate candidate
  evidence; future produced uptime is not rejected (negative age
  passes); missing positions/orders appear flat; absent resolved
  defaults True; any non-None consumed digest passes; lease may be
  absent. Work: require complete bound account state, explicit lease,
  nonfuture monotonic time, runtime/source quote, and real store
  replay; missing positions/orders/resolved fields cannot default to
  safe; recompute consumed mapping partitions; keep native and Python
  refusal semantics aligned. Linux-implementable AND Linux-testable
  (Python), subject to the full-checkout rule in §3b.
- **C6. Real-path tests.** Real request/store/Confirm/export/load
  paths; crashes before/after commit/export; replayed or forged
  candidates. The current synthetic caller-retained successor fixture
  only tests a replay refusal branch; it is NOT a genuine
  journal-authorized recovery test. Linux-writable; Windows-pending
  for native execution.

### Section D — return requirements

- **D1. Independent reviews** with every Important/Critical finding
  resolved or explicitly returned OPEN. No blanket PASS WITH
  LIMITATIONS may hide an unimplemented authorization path. (Linux
  review + Windows review of the return.)
- **D2. Full Python and scoped project Ruff results with exact
  commands.** Report ALL skips and failures. Preserve previous failed
  evidence and old reports. The prior final03 2,880/22 pass belongs to
  the final03 source snapshot only and must not be inherited as
  validation of a later closure. (Linux-executable on the COMPLETE
  checkout; a partial-fetch collection failure or an ignored test set
  must never be described as a full Python pass.)
- **D3. Native selectors/counts match actual code**, including the
  single common runtime-build assertion. Add fixtures for real
  mechanisms; do not replace integration assertions with hand-built
  summaries or weaker expectations. (Linux: selector/count audit;
  Windows: execution.)
- **D4. Cohesive commit/diff + source-freeze inventory.** No private
  bindings, journal/ledger contents, account data, credentials, keys,
  binaries, or local `.tmp` output in a source handoff. (Linux-prepared;
  push only on separate go-ahead with a real git diff.)
- **D5. Status rule.** If source work is complete and reviewed, report
  IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING. Otherwise retain
  CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING with a specific remaining
  list. Neither status means release-ready.

### What necessarily remains Windows-only (no Linux worker can satisfy)

After the final source return, the Windows machine only reviews and
executes fresh guarded Windows/MT5 tests, including actual EA/service
compilation and evidence validation; it does not implement or repair
the returned source. Only after implementation is complete can the
actual installer/monitor, operator configuration/candidate Confirm,
migration Import/Commit producing `committed_native`, and real Observe
begin. Real Observe requires at least two complete broker trading days,
a rollover, and an accepted setup on the final identity. Then
independent trust C1–C8, final review/freeze/certification, and the
user's separate Live decision remain. Dated broker operating intervals
remain unavailable (broker FAQ gives only GMT+2/+3 wording, no dated
transition schedule) and production tick plumbing remains an open
blocked item (AZ03Network never calls SetBoundQuote in production).
Telegram stays disabled without separate authorization.

## 11. Secret scan (handoff/report paths touched)

Method: pattern scan over the fetched tree's handoff/report paths
(`docs/handoffs/2026-10-28-az03-native/` in the new tree) for private-key
headers, GitHub/secret token formats, and non-empty non-placeholder
token/password/secret assignments; plus whole-tree key-header and token
format greps; plus direct read of `.env.example`.

Result: **CLEAN.** No private-key headers anywhere in the tree. No
token-format hits. No non-empty, non-placeholder credential assignments
in handoff/report paths. `.env.example` contains placeholder/empty
values only ("Never commit real API keys"). The only login-number hits
are synthetic fixture values in native-summary JSONs (demo server,
boundary test values such as 2^53−1 logins) — test data, not private
account content. Names of private files mentioned in reports (e.g.
"private-demo-binding" in `wip-verification.json`'s `not_transferred`
list) are names only; no private content appears in this report or was
copied into the tree. Note: `wip-verification.json` itself is a stale
2026-10-28 checkpoint (parent `359a626`, open tasks 13/S2/S3/14/15) and
is not ROUND15/ROUND16 evidence.

## 12. Open items carried into ROUND16 (consolidated)

From ROUND14 (still open at this base): lease-id deviation I-2
(recommendation only — see §10 A2); capacity-768 I2 (wrapped head 817
vs bound 768 — see §10 A3); absent-optional F2 (see §10 A1); registry
correction I-4 — RESOLVED at this base to 61/60/49 (see §7), do not
re-apply 49/58; producer view restoration after restart (see §10 B2);
marker-after scope correction preserved (Controller.mqh:686 moves the
process marker into the enclosing adoption scope); the remaining
controller failure touching recovery timing is
`clock_recovery_timer_accepts_operating_frame` (see §10 priority 4); I-3 mirror gap + Task C
minors (see ROUND14 handoff; the I-3 transition-descriptor contract is
specified in the repair plan but its native integration remains part
of §10C). From ROUND15: the seven authority findings (§10 A1, A2, C1,
C2/C4, B1, B2, C5 in review order), the wrapped-head capacity question,
the path/coalesce/Timer/controller priorities (§10 priorities 1–4), and
all external gates (installer/monitor, operator Confirm,
committed_native, real Observe ≥2 days + rollover + setup, C1–C8, final
freeze/review/certificate, user Live decision, Telegram separate
permission). Live stays disabled; production stays Observe.

---

*Task 1 worker note on evidence discipline: every number in §5 is quoted
from Windows documents and labelled WINDOWS-REPORTED; every number in
§§2–3, 7, 9 was computed or read on this machine from the 2c8e290 tree
or from GitHub MCP responses quoted above. Nothing in this report claims
a native run, a Windows run, or a Python pass on this machine.*

## Appendix A — policy-skipped sdd files (122, never attempted)

Reason for all: standing rule never to stage `sdd/` (with `.tmp/`, `.superpowers/`, `__pycache__/`, `*.pyc`). Remote blob SHA from the directory listing.

- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/controller-resume.md — size 15441, blob `d687a207c182f341c5b61f531da08939131a087f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/global-constraints.md — size 1273, blob `dbdb0e83f8c3506476878ca9ecfb6b166ccb9bcf`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/progress.md — size 137609, blob `114614f33e3a62d7174213bed597c43742d916f4`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/resume-task-13-brief.md — size 2264, blob `dd59d0b19a48b292852eeb2f7e5c8c609036e071`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/resume-task-13-report.md — size 4742, blob `49db36b80e9266fe98607cee5ce5451d64da93b1`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/resume-task14-implementation-preflight.md — size 27439, blob `4a73fc5960a7912d4de44d37952b869c6600a9cd`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/resume-task15-certificate-report.md — size 12191, blob `e2e7f3b360d3c55106b96422f8caae6f5cd5abd5`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/shared-contracts.md — size 8229, blob `cc53158b7914fda6924059a5cb46791de70bff77`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-1-brief.md — size 3118, blob `09ecd15b2dad7c1edc7f5d8143d0bbb50d3e196e`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-1-fix1-review.md — size 5871, blob `23fd337bf2bb4b40f285936045426b43237058df`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-1-report.md — size 23442, blob `14cb5001bd856d8c64a33e5cc4bc02d0a0ab4d09`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-1-review.md — size 8793, blob `860067b68fbfe5eda073f60d5d4769c5935abe65`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-brief.md — size 2643, blob `c6b844ac0348ca291a6d1fe16ed4295848501456`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-fix1-review.md — size 7997, blob `3efc0910201ea61369568174a591efa7ce257fcc`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-fix2-review.md — size 4024, blob `90da1ea236fa88c8fda0495cd24c9697b54e299a`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-handoff.md — size 3810, blob `95a1ff0a0c7cb198a78c94b5b1f20fe2ad0efdb9`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-report.md — size 27578, blob `9bdec7e4e28ec647518ebd23a45fc8d3c440ba8a`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-10-review.md — size 8979, blob `7a0146ce5b7830ee944a2f8c8f238f60cb164255`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-brief.md — size 2300, blob `9d2bf90018e82e81fc1a9b1e2d50d6f6988f2249`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-fix1-review-focus.md — size 1869, blob `3de6811269d68d684c08d42f8f841ab85e3057a7`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-fix1-review.md — size 5636, blob `f785db55ad4060c798a5fdfc60c1e699230c8520`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-handoff.md — size 4925, blob `bab1ccd45cc544d62469ca9ce3d7cbf5118790a8`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-report.md — size 19162, blob `bf9922204c38a559bbb0cdd8b53301a522db2f16`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-review-focus.md — size 5268, blob `0a24590b890364273e703c06c2b354bb490823c7`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-11-review.md — size 5847, blob `efca71f3f70014874e0c35c5b35762177597c416`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-brief.md — size 1912, blob `5e0ac51d9a93c98cf20e5671ac4062e83ceab7c9`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-fix1-review.md — size 10207, blob `187b1e296c92638094f94e04640afd27d915b6db`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-handoff.md — size 6551, blob `f6c0ee5a794b99bd92800c3c620fd491a5f917ac`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-report.md — size 26154, blob `0d51626fab73d7775b55a6d6fa2c709e80a1638c`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-review-focus.md — size 3563, blob `3b50ff33902600bc5c70b22ea4e68ce5dfc8e469`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-12-review.md — size 22793, blob `1d1aa2e058e23f8bf8f5a3ce1e7e66fdc6019a05`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-brief.md — size 2264, blob `dd59d0b19a48b292852eeb2f7e5c8c609036e071`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-fix1-brief.md — size 8846, blob `d3f85e406f736be075bda0dc8b4e54756877447f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-fix1-rereview-handoff.md — size 2397, blob `664f146f0086e23d2bda7d38fb13aa63c8641f41`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-handoff.md — size 8255, blob `ef20d30cdabbb640ec9878e6e58c08d5275ebdfa`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-report.md — size 28814, blob `91b71a2bba664b235b1a25dc9b1c430decc2f125`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-review-focus.md — size 3169, blob `28be4deac000b731469c9d26b9bedf93946437fb`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-review.md — size 12546, blob `115161c8137097cccf4b7fd181d48244608fdb83`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-13-reviewer-handoff.md — size 3561, blob `55d8b82602e287354e95884c4e771007da4608d8`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-14-brief.md — size 2993, blob `6981086f6ef938bf282f89132d7de487e1d7cd56`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-14-handoff.md — size 3691, blob `743cf2440bebf219b6c4921f940fa7a8129d0425`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-14-legacy-preflight.md — size 19192, blob `27dc415156dd28601e674330eb2126e3dcd95503`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-14-preflight-proposals.md — size 23601, blob `dac41f3938b17d3e08caa34e6194583a4b90c0e4`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-15-brief.md — size 3520, blob `a89dba8b7975e5d41d2e86553dc848fbc78f37a7`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-15-handoff.md — size 3285, blob `82c29f9970f5f702e7541a0023c45ad124821068`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-2-brief.md — size 2181, blob `5db3efb4eaddf63bf53e15f90f69d84cb7b2d764`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-2-fix1-review.md — size 4771, blob `0af70a5057827c0396e4d4d18f8179ebdee2b0fd`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-2-report.md — size 28449, blob `8d9af783e1f0a49f66f1082037339e2796909a72`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-2-review.md — size 7715, blob `574289d1b873f1dbaf264ce4782b5c5e9e459245`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-3-brief.md — size 2002, blob `b648607a252a8ffb590c5598d185bcadfc2c5a56`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-3-fix1-review.md — size 3719, blob `97294ba3d21262289f34a3e01a49f561bc01d115`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-3-report.md — size 26879, blob `7f58dc47db3d5f7124219925546133ed845ecbd5`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-3-review.md — size 6407, blob `0827d01536b4c10514a1873585efa39b27e7c2ad`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-4-brief.md — size 1586, blob `276795f375198ba8ab1469faa54185fd320b7045`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-4-fix1-review.md — size 3587, blob `75fa322802c09c2c14f535f3a6f09e7930ec2d95`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-4-report.md — size 23951, blob `982d7b7d61c3773be175e17ee1ace52b1b105cca`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-4-review.md — size 7501, blob `75ceea7d28e61536b478c50acfd51990e42aafbf`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-5-brief.md — size 1518, blob `92feddd2eba305e65fb368de39efa1f69400c60e`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-5-fix1-review.md — size 3981, blob `3578084ea1a8d805e0541f952adf7a1e0eb908b7`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-5-handoff.md — size 3670, blob `8275d801813da59ffe75c1295e1254ec71cc105a`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-5-report.md — size 15655, blob `7ff36817003d4cd8e5646ee2fe89cb54a89e391a`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-5-review.md — size 7785, blob `46fd0151f45abe3f636399533bb8fc478ee10d68`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-6-brief.md — size 1384, blob `e8fc3b080973fa10c0e4539e56d29726d38734fa`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-6-fix1-review.md — size 4065, blob `58a9c0e164b9aa952c693decfda0bdb1d567fa74`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-6-handoff.md — size 4068, blob `876d045495d4c9e4dd736c382181915a2dcbd6b7`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-6-report.md — size 20154, blob `a2de247f4e06a07fbb9767768bbdc02096a9f2e3`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-6-review.md — size 7834, blob `5dfc09ba473df69fb45e02bc203ad143869d6c69`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-7-brief.md — size 1727, blob `2878048ad0d9b7abb756175ec6901c5bbb1222fe`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-7-fix1-review.md — size 4819, blob `52b0c8143b31546d1783ec68a69c70abf60d211f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-7-handoff.md — size 5945, blob `7bf56706743aaa9b53a208449adcc6f71d6b6c82`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-7-report.md — size 28021, blob `779a2dbd9302a2f0bea13e705783c0e5a22b72e1`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-7-review.md — size 8833, blob `3fcb5afc0d4a143fcf48d11e1adf363b2f1fb0e0`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-brief.md — size 1800, blob `4100b242ad19a2cb9d234db6abff8f3117cb7869`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-checkpoint-preflight.md — size 30777, blob `9ee5b4a101b758a72a87557d0b4c47ff2468a4d9`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-fix1-review.md — size 3770, blob `21ef50d65e82e1403e219a75982ab7479de977bb`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-handoff.md — size 8688, blob `64add1f4cfef37718df25b3f35539a4e7a5d9f42`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-preflight.md — size 13378, blob `88db1f0dbd5beda5f251d1960a8c455cbd8c3efb`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-report.md — size 26051, blob `7dd271f11ef0efcb24cd96741854a19b6790a925`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-8-review.md — size 11106, blob `36485a615cb1cbcb93fa99516adb433acf1d3399`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-9-brief.md — size 1705, blob `67c7160defe610431a5be537f017f6e1173b37b1`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-9-handoff.md — size 3631, blob `cecac025612f4c2cb52ffa12b6df3869861b7fdc`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-9-report.md — size 19244, blob `d72957a6e0d7111caec7492e11a13c28a7ad5f8f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-ea/task-9-review.md — size 6609, blob `b2b687b8bfeaf42bf23810ac423ac561058d7cb0`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring-plans/progress.md — size 2887, blob `d2196319aa24036f8a4871a0aca5a712bcd248fa`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring-plans/task-M1-brief.md — size 1650, blob `1e52418992b4df23af84732c9f06f789f4a54795`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/global-constraints.md — size 697, blob `17a999fcbfe7556542999fe4a3eac9b852f34ed6`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/progress.md — size 3517, blob `acdd3bfef04c3d87ab76f8d623db9ce958976848`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M1-brief.md — size 4906, blob `782e182367339035d3570874c6e7a14a51e50f3f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M1-fix1-review.md — size 3637, blob `598ed6538529476b56e9de5154d59ba25f79d3d8`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M1-fix2-review.md — size 1730, blob `a43928a3240d7935335845b77868acac0fadd52c`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M1-report.md — size 1898, blob `770b39579a5270e142940e6e669105d93acf7253`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M1-review.md — size 4290, blob `b63253b2b989e225a8776f009b32d89cedfbe968`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M2-brief.md — size 5287, blob `463ccca66cabaf761d3d6baf37212bebe26eb24c`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M2-report.md — size 1449, blob `6cdb128dc0a47184705ad643f7d890694b9cb44a`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M2-review.md — size 6675, blob `1ce457a189e88df2fdfe911199f845c6fd0add87`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M3-brief.md — size 4987, blob `eb979fc9b68c36fe748dca59b0e66cf64b7d733b`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M3-fix1-review.md — size 2379, blob `6b118acbdb8c5d473821b602556dce2ea37fb15e`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M3-report.md — size 1556, blob `c2bbf2143cfb3dc8f115cc5f33768d27029adfab`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M3-review.md — size 5125, blob `9cc404343f848ed1f1fe2f16b25588f38ec6e961`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/resume-M3-startup-review.md — size 2137, blob `fadee1c4531d3df77b3654b7d436dd1adbf9b9f2`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/shared-contracts.md — size 1016, blob `7c2fc51dcdda421e8712fb964bc499c75c650bd2`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/task-M1-brief.md — size 1650, blob `1e52418992b4df23af84732c9f06f789f4a54795`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/task-M2-brief.md — size 2032, blob `0ed9450a59c31af3afcfaafb7e81811aaed19699`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-monitoring/task-M3-brief.md — size 1730, blob `7f69dab7420ab1837bf1f6891262b0c6542e813f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services-plans/progress.md — size 3655, blob `af043e3b651616242a620fea8d4b99eabfde9a9f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services-plans/task-S1-brief.md — size 1939, blob `d3cda19045b2a12ec1984dde0ed2a65136d96448`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services-plans/task-S1-handoff.md — size 3598, blob `7c373e97d1db7163cf7b18b20116424297db8f91`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services-plans/task-S2-brief.md — size 2127, blob `b793a421fbefcafd98e5e3bc13c10233752a1e5f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services-plans/task-S3-brief.md — size 2659, blob `bae6c5b577a67ebcc137ed499db09446d90bd5cd`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/global-constraints.md — size 687, blob `06d48273255715428f57047a7e7cb40623da21aa`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/progress.md — size 2744, blob `73af02b4588fd90f41c2c58e41c29c5443ee38e4`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S1-brief.md — size 5284, blob `dbeacb8761167400e0b2b54d3555f9f590df3810`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S1-report.md — size 13902, blob `c8bf40a991f648340886823c070d18085505a5ec`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S1-review.md — size 7294, blob `0987d6244105facd5dcef7028a50ebe31eb3d7d9`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S2-brief.md — size 5472, blob `44b7282837a684f5f761af09cc896b629e7d4de1`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S2-report.md — size 11909, blob `f1f371e81cfdf0b24e1f9cf177bdf97b9f6dbd64`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S2-review.md — size 7894, blob `441adce444b5d47c9785e875d88743f01303d6f6`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S3-brief.md — size 6003, blob `90b908afec0e67ddc4c47df661bc8ccddca149f9`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/shared-contracts.md — size 1079, blob `4ef52e26927ec2a1a32d1d16df13da2965c27339`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/task-S1-brief.md — size 1939, blob `d3cda19045b2a12ec1984dde0ed2a65136d96448`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/task-S2-brief.md — size 2127, blob `b793a421fbefcafd98e5e3bc13c10233752a1e5f`
- docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/task-S3-brief.md — size 2659, blob `bae6c5b577a67ebcc137ed499db09446d90bd5cd`

## Appendix B — policy-skipped binary artifacts (6, never attempted)

Reason for all: binary artifact; never fetched or copied. Remote blob SHA from the directory listing.

- docs/handoffs/2026-10-28-az03-native/continuation/round3-native-fixtures.zip — size 41931, blob `a1890194708b1e09708ac5c8c0ba8d664a2daa7d`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-native-broker-fixture.zip — size 1284, blob `caa1200b82ad23a96315a21167910da31f856054`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-native-broker-driver-fixture.zip — size 1207, blob `a73c6acda4d041f6458262aa2eeb1e09eb75a2e4`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-native-broker-fixture.zip — size 1284, blob `055dbd1fb9b321da4ec944f3e276d85c57214158`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence.zip — size 116175, blob `c69f17145fdaca9f73c32e079ef06737f2e2e3c9`
- docs/handoffs/2026-10-28-az03-native/frozen-reference.zip — size 346241, blob `35cd268bd18424c19d7cebd6c0c5e76b1a00888c`

## Appendix C — MCP-unfetchable evidence logs (107) + empty file (1)

Reason for the 107 logs: MCP returns an error string instead of content ("failed to inspect repository file: blob … is not a valid internal symbolic link target"). Each was attempted 3 times per fetcher run and never written as content. Remote blob SHA from the directory listing.

- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/controller-compile.log — size 57390, blob `fe0478287091dfa11c985b721c89d160093989d8`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/ea-compile.log — size 30350, blob `82e6bb602b58ef8679f73bffa2aec5f7415807fd`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/full-python-final.log — size 6250, blob `1745368d8be124b2ad44884850471545f87c7b0e`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/installer-apply-portable.log — size 11428, blob `b624779c3eed689fc0cad570d5774d5fb110e2c8`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/installer-preview-portable.log — size 11368, blob `10f3ebd3af8570f671de968398738239873a098f`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/portable-installer-green.log — size 206, blob `b433bd18a41535e5800a329d61695d161549c71e`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/portable-installer-red.log — size 10470, blob `cb1d066b9b20a20093d84a35898f57aaabd7839c`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/service-compile.log — size 19068, blob `8fa2fa44443ee4fce024fd7b9d2bf140d5f9884b`
- docs/handoffs/2026-10-28-az03-native/continuation/round10-evidence/services-compile.log — size 56766, blob `c2a62674e29743ddcc9bf6d37beb8203830c9a2c`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/controller-bootstrap_compile_log.txt — size 4724, blob `df23bfa5763e33b17669f769e2c06456c15ebc15`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/controller-compile_log.txt — size 50954, blob `fa4c77d8e1da83959156f9781cd25d9cb5354104`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/controller-ea_compile_log.txt — size 27094, blob `c7e3df5fcff8a858e4a7012198662a9aa4738316`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/execution-bootstrap_compile_log.txt — size 4712, blob `5dfc29198ef86015c88e5c9c42fcbebea7e534a4`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/execution-compile_log.txt — size 50656, blob `1adc229235c9f1f3c097d9d487d2005da55f9759`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/execution_tester-bootstrap_compile_log.txt — size 4796, blob `577c017464e0d3a3fd8d3035e6e929da5aab06e5`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/execution_tester-compile_log.txt — size 52728, blob `b01583c5dec756046f1c7ab888b68fc7bf722b13`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/management-bootstrap_compile_log.txt — size 4724, blob `e1a685f9105f23cc7207f2796baa9b79d3659ea9`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/management-compile_log.txt — size 50954, blob `34e22bff31e78728e2ed61178753da54a366cf8f`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/migration-bootstrap_compile_log.txt — size 4712, blob `3f2aa382357cee4e438f395861e46be5309b7bda`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/migration-compile_log.txt — size 50656, blob `62fe2fd388e8b351e02c73b7eab379f89df05b6d`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/observe-bootstrap_compile_log.txt — size 4688, blob `5140c2ceea5cc8e6ac5019ad2f18e50af37c8398`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/observe-compile_log.txt — size 50064, blob `32eab997cbec38f8e606dc8c9b0444cec47b90f0`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/services-bootstrap_compile_log.txt — size 4700, blob `407f742a864e4566562b1e5559fd5aa66f61c202`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/services-compile_log.txt — size 50362, blob `60f222028cd997006b058903ddfa469ed0a816e8`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/services-service_compile_log.txt — size 17964, blob `7a635df05db47fad6a08cc994a55dc38f3dcffef`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/state-bootstrap_compile_log.txt — size 4664, blob `d2257717495d9a13409a80bb7ea63a72e72d109a`
- docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-evidence/state-compile_log.txt — size 49472, blob `5557c4a06080704cd74b32b8ed5288b18b53f0e7`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/broker_sessions-bootstrap_compile_log.txt — size 4664, blob `5b2f51df6d82bd0a031b57c8e8527905e2b89bb9`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/broker_sessions-compile_log.txt — size 50774, blob `60aa90aa09cd057e10a35b0a0892254aaa0c057a`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/contracts-bootstrap_compile_log.txt — size 4664, blob `44dbd0a786443fb3092907e906711a201a7284b0`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/contracts-compile_log.txt — size 50774, blob `cc49ab94d2bd942945f245cdaf3049960ac2e2f7`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/controller-bootstrap_compile_log.txt — size 4664, blob `99537b489014e4b08a90b0bbdb42cd0df06cace1`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/controller-compile_log.txt — size 50776, blob `47584ee494b65b8f301c532c0c139923c280eae2`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/controller-ea_compile_log.txt — size 26354, blob `61f6eb759fe264887cc64d8dc5d3f4c3ffcaa981`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/execution-bootstrap_compile_log.txt — size 4664, blob `6b0309183fefdb398cacffb34f76faf0372f31aa`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/execution-compile_log.txt — size 50774, blob `1cac515b595ca86aa058ae57bdf1701915d24ce6`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/execution_tester-bootstrap_compile_log.txt — size 4664, blob `563e63ea05fcc5cf1309645b983fbc6b4f8ad744`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/execution_tester-compile_log.txt — size 50774, blob `f29a1be714502a7d01cd0e4c5570a194956ef395`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/feed-bootstrap_compile_log.txt — size 4664, blob `06875fe80ee840e60877fb4dc766066366776507`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/feed-compile_log.txt — size 50774, blob `ae66dc1ba7b4f748e6370f6f9b6675a11e0d5cb5`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/h1-bootstrap_compile_log.txt — size 4664, blob `e9af167585d06a97add370fc58aae63159b44b58`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/h1-compile_log.txt — size 50776, blob `94d7ce76e6419c72332a236b7ceca417d26cf454`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/ifvg-bootstrap_compile_log.txt — size 4664, blob `9e8bd9a0ddd4743682602312e13606bdb14c2e49`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/ifvg-compile_log.txt — size 50776, blob `836cfc17d49f135021311336dc790ab794a4e997`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/management-bootstrap_compile_log.txt — size 4664, blob `fca988e048985ec8eb6ff4a33d1b82ca1a35c1b4`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/management-compile_log.txt — size 50776, blob `a876555bbf254b0f72a10f6f09a74fa1b78c47c2`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/migration-bootstrap_compile_log.txt — size 4664, blob `92400e74e845d2d21cfc7b974f5ec27a3cb72dc4`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/migration-compile_log.txt — size 50774, blob `6516e18814153c27901f21c359a527583fc73afb`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/observe-bootstrap_compile_log.txt — size 4664, blob `8b2f346644f3cdd6bd4200fb3d99aabefade9ae5`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/observe-compile_log.txt — size 50774, blob `189e7d71de17f2adcccea4660f94c2d3f2d3298e`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/order_block-bootstrap_compile_log.txt — size 4664, blob `692f97adb8cc410556a3b806aec1eb25c4b718ab`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/order_block-compile_log.txt — size 50776, blob `8716c02836fd7fc5ffddfd791723e86d6b27880d`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/replay-bootstrap_compile_log.txt — size 4664, blob `cf97a2b2b18fc28ef713abff3f873369b451b4fe`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/replay-compile_log.txt — size 50776, blob `2a0cbbf38c369b04ca480e7b1aa437c97cf34c16`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/risk-bootstrap_compile_log.txt — size 4664, blob `a016ce157ffc7bd64f57a040ca00f23d84bb2031`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/risk-compile_log.txt — size 50774, blob `824b7dd8b50adad815c3b0d759cda3772a642c08`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/services-bootstrap_compile_log.txt — size 4664, blob `15a912cb62270768c59a22e12f39eb8bb45d3b94`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/services-compile_log.txt — size 50776, blob `9a0581277c32c2b1da9c055f11a0f4a9a4489f77`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/services-service_compile_log.txt — size 17688, blob `06ae415b03e539d2f8fd8e3ebd2c662310ec8000`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/smoke-bootstrap_compile_log.txt — size 4664, blob `071409145c224cff7607c2c39ee21b291cfc38e7`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/smoke-compile_log.txt — size 50772, blob `320ea428159f7068d6c008c564b95e83f5adf1b7`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/smoke-red-bootstrap_compile_log.txt — size 4664, blob `9caa2b1c38c1fd267f648dcfcfada0340e091830`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/smoke-red-compile_log.txt — size 50772, blob `d22dcf9e8aad7eaf08325de4dc8e85440c059e59`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/state-bootstrap_compile_log.txt — size 4664, blob `071fe7cdfa984170a38e14255b39ed1fbaa6f6d3`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/state-compile_log.txt — size 50774, blob `ed189bd1c084deeed63daa2c532d3703c7375546`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/strategy-bootstrap_compile_log.txt — size 4664, blob `6c820f6846e4cda7c881cebfeec2c0384af41fb0`
- docs/handoffs/2026-10-28-az03-native/continuation/round5-windows-evidence/strategy-compile_log.txt — size 50776, blob `4420099b0d20ecfe28218be35dbc104da50ef104`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/broker_sessions-bootstrap_compile_log.txt — size 4856, blob `26b4b4db48536fa478e4e15ece663e37f06514e7`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/broker_sessions-compile_log.txt — size 57076, blob `c06b7f39e5e74f33ed624f00bab301d7964137b1`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/contracts-bootstrap_compile_log.txt — size 4784, blob `3f6a55d75161f3dd020ad0a2ffe2a70fc0023a26`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/contracts-compile_log.txt — size 55204, blob `7a7868bb1edb5c0f861cd640daeb25e996db7e9a`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/controller-bootstrap_compile_log.txt — size 4796, blob `dc9f5025efa45f1874552b798ed273574b4da459`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/controller-compile_log.txt — size 55518, blob `2a9db522e0abe905a25b383128c427dfc4ef2de2`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/controller-ea_compile_log.txt — size 29414, blob `c89b435099fa362a67bf71e89f27e088d45c1d7c`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/execution-bootstrap_compile_log.txt — size 4784, blob `901538f7ba4c5d1859b7ab1af95fc45c84d23f33`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/execution-compile_log.txt — size 55204, blob `7a56c087aa578929e1994098175194ae1f56fd46`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/execution_tester-bootstrap_compile_log.txt — size 4868, blob `ad723a922a1e0ba795d17a836ed14d274428ee3e`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/execution_tester-compile_log.txt — size 57388, blob `ac7373c976aa50c8e409f7dc65fc42eeb763386e`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/feed-bootstrap_compile_log.txt — size 4724, blob `a2b8d09f8e8fc2b686bd84663659e8cb2fe0ae5a`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/feed-compile_log.txt — size 53644, blob `bb0348c9fbcd480416dbba95aca12956bbcbe7d6`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/h1-bootstrap_compile_log.txt — size 4700, blob `e4ae6c3449a86f061472a21d6b041185984e991f`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/h1-compile_log.txt — size 53022, blob `b22b53481c5a28c61ede8f40a9761e91715a09a6`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/ifvg-bootstrap_compile_log.txt — size 4724, blob `f1a7aa9da4602bd516277e98f328231412b300bd`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/ifvg-compile_log.txt — size 53646, blob `59b9f102b848bc0f29c36edb648c13e5d0937af8`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/management-bootstrap_compile_log.txt — size 4796, blob `159417608013f60e5d6ab851e8df23b6a143a3dc`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/management-compile_log.txt — size 55518, blob `7d4d345a605a9f3db9a28a3ee80e238f104db912`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/migration-bootstrap_compile_log.txt — size 4784, blob `5bccd7788d5871e2ddf662d20b03505cb1b60a10`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/migration-compile_log.txt — size 55204, blob `2edae631eca6abca698213b0e1d87f6e9c543cc1`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/observe-bootstrap_compile_log.txt — size 4760, blob `68a7b2de570c6702cadf11e1e62bbfd35b851b89`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/observe-compile_log.txt — size 54580, blob `936fda666ed6c24ea646f5c9bd1ca4c8df78ce9a`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/order_block-bootstrap_compile_log.txt — size 4808, blob `4121c471002633de47818bb3be017697d5d3532b`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/order_block-compile_log.txt — size 55828, blob `54c5247174d33b8e0c606359e2447f5bc2eee5dc`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/replay-bootstrap_compile_log.txt — size 4748, blob `1eb11ed240585fb7828faa1c6db9cb55a75ec8b2`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/replay-compile_log.txt — size 54270, blob `c442bf075ba7dbe3ceec2376dda79d14001a6dcb`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/risk-bootstrap_compile_log.txt — size 4724, blob `df5e35736c5551da3114bc4bcbf109e8ae3aa03a`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/risk-compile_log.txt — size 53644, blob `11239e17bfbf53d1b3d04af75ca48a80153421b0`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/services-bootstrap_compile_log.txt — size 4772, blob `1924e6d9b1c126ef58f6334bf67402422de94907`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/services-compile_log.txt — size 54894, blob `3c9fe3353ec8b429f7b04e8ba236dc09d16a2b6f`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/services-service_compile_log.txt — size 18516, blob `6c07a9491e5f917a067b42e6004a8321376be041`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/smoke-bootstrap_compile_log.txt — size 4736, blob `ee41a6464b152b2e393c61ddfe447ae144bbb476`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/smoke-compile_log.txt — size 53954, blob `d031ec955465c08f339f2802e33284b0c10cfb8b`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/smoke-red-bootstrap_compile_log.txt — size 4784, blob `c26b02511f72f5eb7e8446c51d9d8f95dd7bec54`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/smoke-red-compile_log.txt — size 55202, blob `1de9e262953bef1ad1c99f0770e92df5909fd972`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/state-bootstrap_compile_log.txt — size 4736, blob `3c21f31d2ff57688a2c0226716877204985e50fe`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/state-compile_log.txt — size 53956, blob `2530275e086f0ec8daeeda8576f624bb80c3af35`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/strategy-bootstrap_compile_log.txt — size 4772, blob `2e74da7a5222cdbdbba1ab153dbbc3a032c1298e`
- docs/handoffs/2026-10-28-az03-native/continuation/round7-windows-evidence/strategy-compile_log.txt — size 54894, blob `3631a32b93ced27dda7ff5312f3a9de02bd9fc01`

Empty file (MCP persistently returns no content; NOT fabricated):

- src/az03_native/__init__.py — size 0, blob `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`

## Appendix D — fetch logs and verification artefacts (outside the tree)

- Fetcher: `~/workspace/az03/fetch_2c8e290_targeted.py` (adapted from `fetch_eac8318_targeted.py`, original unmodified).
- Logs: `~/workspace/az03/fetch_2c8e290_targeted.log` (main runs), `fetch_2c8e290_shardA.log` (mt5+scripts), `fetch_2c8e290_shardB.log` (src+tests), `fetch_2c8e290_catchup.log` (single-client catch-up, 521 jobs, DONE).
- Remote manifest: `~/workspace/az03/tree_manifest_2c8e290.json` (1,706 entries).
- Missing/diff verification: `~/workspace/az03/fetch_2c8e290_verify.json` (missing 108, blob DIFF 0).
- Pre-catch-up missing list: `~/workspace/az03/fetch_2c8e290_missing.json` (477 files; all resolved except the 108 in Appendix C plus this section's empty file).
