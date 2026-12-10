# ROUND16 Task D — WHOLE-RETURN REVIEW

Reviewer: Task D whole-return reviewer + handoff author (single worker;
review + handoff only, no new feature implementation, no subagents).
Base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, branch
`feature/az03-native-mql5`, repo `nad1011/indicators`, local tree
`~/workspace/az03/2c8e290/` only. No push, no Live enablement, no
production EA attach, no migration commit, no real Telegram send, no
`gpt-6-astra`. This review read, in full: `CONTINUE-HERE-ROUND16.md`
(§D and the whole handoff), the ROUND14 clock-integration repair plan,
and every ROUND16 report/review — Task 1 baseline, P1P3 path report +
review, P2P4 coalesce/controller report + review + fix report, and
Section A, B, C reports + reviews — and re-verified the headline
claims below from code before writing anything. No prior report was
overwritten; the only source file changed by this task is the
mechanical activation-pin fix in §5. All native cases remain NOT RUN
on this machine (no MT5/MetaEditor/PowerShell/Wine/runner/private
state); native compilation is unproven here.

## Verdict and STATUS DECISION: retain CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING

**Status: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
`IMPLEMENTATION_REVIEWED_WINDOWS_ACCEPTANCE_PENDING` is NOT claimed,
and neither status means release-ready — neither is release
certification, native acceptance, or Observe evidence, all of which
still require Windows/MT5 execution (§9).

Justification, in one paragraph tied to the open items: the §A/§B/§C
authorization paths are implemented and independently reviewed
(candidate publication + native validation, Initial and recovery
Confirm, commit-once + descriptor-last export, load gates, bounded
replay, restore-from-cursor), and the two Section C minors that touch
that path (M1 coverage comparison, M3 repair wiring) are genuinely
fail-closed and are legitimately carried as limitations (§2) — but
three items are unfinished source/spec work, not Windows execution
gates, so the §D criterion ("all §A/§B/§C checklists implemented and
reviewed") is not met: the §A wrapped-head 768 decision is still
unmade by the design owner (stored head measures 817 > 768, no bound
changed, the 48 h total is unre-derived), the services fixture
migration decision is still unmade by the services owner (it blocks
any services-suite green claim on Common ≥ 58 machines), and the
registry counts are still predictions, not observed runtime counts
(registry I-4, §6). Added to those are the still-OPEN native gaps
(C-M1, C-M3, A-M2–M5, B-M3–M5, B-I1–I3) and every Windows gate in §9.
Claiming implementation-reviewed status while a checklist item (the
768 decision) awaits a design decision and the registry awaits
observation would overclaim exactly what this review exists to
prevent. The remaining list is §9, with owners.

## 1. Resolution audit — every Important/Critical finding from every ROUND16 review

Severity note: no ROUND16 review raised a Critical finding. The only
Important finding in the whole round was P2P4 I1 (registry count),
which was fixed and parent-verified. Everything else was Minor or
Informational. Each item below states RESOLVED (with evidence) or
OPEN (with owner). Nothing was silently moved into "external gates".

### P1P3 review (verdict: ACCEPT WITH LIMITATIONS)

| Item | Status | Evidence / owner |
|---|---|---|
| M1 Python accepts non-letter drive prefixes; native refuses | OPEN, non-blocking | Owner: next Python mirror worker. Fix: require ASCII-letter drive or valid UNC in the Python absolute check. No Windows publication flows through Python. |
| M2 Python commit overwrites pre-existing different-bytes batch; native file store refuses | OPEN, non-blocking | Owner: next Python mirror worker. Fix: pre-existing batch check mirroring native `PutBatch`, or explicitly document the accepted difference. Tamper-evidence loss only; the name is the digest of the new bytes. |
| M3 Python writer has no Begin/Commit capacity re-check | OPEN, no fix required | Recorded for exactness only; Python has no reconfigure, so no bypass path exists. |
| R1 Loop gate attribution (report precision) | OPEN (wording) | Owner: report author / coordinator. Operative gates: `Loop.mqh:374` direct capacity call; `TryOperatingAcquire` for `AZOperatingLoopCases`; `ConfigureProducer` gates only the producer-clock lane. Outcome (refusal) unaffected. |
| R2 Controller reason-change is a prediction, not observed | OPEN, observation owed | Owner: Windows lane. P2P4 §4 confirmed the two-layer ordering at code level (pre-P1 Timer failed on the head; current-tree Timer fails on the path before replay), but the `operating_path_capacity` reason itself is unobserved until the Windows controller run. |
| L1 Native compilation/execution unproven (18 new asserts NOT RUN) | OPEN | Owner: Windows lane. Blocks any native pass claim. |
| L2 Timer fits only while Common ≤ 60; services 43-root only while Common ≤ 57 | OPEN | Owner: Windows lane — record Common path length (resolved home + suffix arithmetic) in every integration/services report. |
| L3 Services fixture decision | OPEN | Owner: services owner / next services worker. Option (a) short-root migration WITH Loop/Credentials segment-parsing fix first, or (b) Common ≤ 57 machine + recorded Common length. NEVER a bound loosening. Blocks services-suite green claims on Common ≥ 58 machines. |
| L4 No native relative-home unicode case | OPEN (note only) | Owner: Windows lane (note when reporting unicode cases). Relative-home astral preservation rests on inspection + Python tests. No new case demanded. |
| L5 Full native-file sweep not re-run by that reviewer | SUPERSEDED by this review | This review ran the full Python suite (§4); the native-file sweep itself remains Windows work. |

### P2P4 review (verdict: FAIL on one narrow registry finding) + fix report (parent-verified)

| Item | Status | Evidence / owner |
|---|---|---|
| I1 (Important) suites.json producer count 77, must be 78; total 3609, must be 3610 | RESOLVED | Fix report: producer 77 literal + 1 harness = 78, total 3610; focused 8-file re-run 125 passed / 1 skipped; scoped Ruff clean. Re-verified in this review's recount (§6: producer literal 84 after Sections B/C, registry 85 — the chain is consistent). |
| M1 P2 report wording (capture after group append, not "before any further mutation") | RESOLVED | Fix report corrected the wording; `ClockProducer.mqh` group append precedes the head capture. |
| M2 `operating_coalesce_commit` failure leaves old partial state | OPEN, no fix | Recorded failure signature for the Windows lane (unreachable shape, same as old post-commit failure). Not a regression. |
| M3 Ownership P3 comment stale | RESOLVED | Fix report updated the comment (Timer block AND recovery case use the short root). No code changed. |
| M4 Python `_maybe_coalesce` no longer clears stale `_pending_coalesce` at entry | OPEN, no fix demanded | Owner: next Python worker. No reachable stale path. |
| M5 Dead expression in Python `poll()` (`if False else`) | OPEN, optional cleanup | Harmless. |
| M6 Phase diagnostics gaps + ReconcileOne wording | OPEN | Owner: Windows lane / next phase worker. Diagnostics still owed (§9): both Ticks' health reasons, gate inputs, per-ticket sends, History-advance consumption, strategy Step error, Init error code; "unconditionally" → "once past the validation/commit section". |
| M7 Latency probe additions | OPEN | Owner: Windows lane. Record the `Load` return code and service.bin existence before AND after the gap. |
| M8 Recovery Confirm timing sensitivity (~999 ms budget) | OPEN (note) | Owner: Windows lane. Note if `clock_recovery_confirm_success` ever fails with `operating_quote_stale`. |
| M9 Recovery case has no own long-root-refusal assert | CLOSED as acceptable | Covered by the Timer block's case and the same arithmetic; no new case demanded. |
| L1 Native unproven (6 new asserts + changed recovery case NOT RUN) | OPEN | Owner: Windows lane. |
| L2 Short-root fit ceilings (recovery ≤ 60, long-root ≤ 57) | OPEN | Owner: Windows lane (record Common length with every controller/integration report). |
| L3 Services fixture decision | OPEN | Same as P1P3 L3 above. |
| L4 Phase failures (6) + latency OPEN | OPEN | Owner: Windows lane (diagnostics owed, §9). |
| L5 Full Python not re-run by that reviewer | SUPERSEDED by this review | Full suite run in §4. |

### Section A review (verdict: PASS WITH LIMITATIONS)

| Item | Status | Evidence / owner |
|---|---|---|
| F2 absent optional-text sidecar contract | RESOLVED | Canonical encoder verified both languages; legacy format preserved/versioned with a tested migrate path; frozen reference bytes unchanged. |
| I-2 strict same-head lease equality restored | RESOLVED | Native equality-path check + Controller post-commit checks verified; Python mirror faithful. |
| M1 Python mirror lacks native's empty-coverage proof-refs refusal in the equality branch | RESOLVED by Section C | Verified in code by this review: `service_contracts.py:3295-3303` now refuses empty coverage carrying proof references UNCONDITIONALLY after the equality/append branches, mirroring native `OperatingClock.mqh:2417-2419`; the pre-existing broker-driver operating test (empty coverage, no refs) is unaffected. |
| M2 Native trailing-byte case proves detection, not codec refusal | OPEN (wording) | Owner: Windows lane. Rename to `..._trailing_detected` or comment that refusal is by the caller's `End()` check; confirm no consumer ignores `End()`. |
| M3 Native mixed absent/present combos not asserted | OPEN (optional) | Owner: Windows lane. Two optional native asserts; both optionals pass through the identical encoder, so no new code path is involved. |
| M4 Legacy vs canonical bytes carry no in-band version tag | OPEN | Owner: holder of retained sidecars / Windows lane. Migrate by provenance, never by trial decode. No code change required for acceptance. |
| M5 Native renewal Accept timing is boundary-equal | OPEN (Windows re-confirmation) | Owner: Windows lane. `ClockIntegrationCases.mqh:490` produced uptime equals test uptime (15600); also no native grown-head renewal assert exists (Python covers grown-head). |
| I1 Append branch takes a new lease with grown coverage (pre-existing, not a Section A defect) | OPEN (design-owner note) | Owner: design owner. Same head + same coverage is refused (fixed); same head + digest-valid grown coverage via the append branch is theoretically passable, but carries genuinely new records, not a mere lease swap. No Section A action required. |
| 768 capacity decision | OPEN — blocks IMPLEMENTATION_REVIEWED | Owner: design owner / Windows lane. See §2 judgment. No limit changed. |

### Section B review (verdict: PASS WITH LIMITATIONS)

| Item | Status | Evidence / owner |
|---|---|---|
| Bounded replay (≤256 distinct records per Timer call), PENDING installs nothing, accept-only-after-commit | RESOLVED (code level) | Verified by the Section B review; Timer path contains no production full-prefix loop. Native execution still Windows-owed. |
| M1 RestoreView provenance caller-contract only; native lacks fresh-view-only + row-validity checks | RESOLVED by Section C | Verified in code by this review: `RestoreViewFromCursor` (`Services/ClockProducer.mqh:216`) passes the cursor's `VerifiedCoverage` output DIRECTLY into `RestoreView`, requires `VerifiedHead` == supplied head; `RestoreView` now refuses a non-empty view (`:233`) and validates every row with `AZClockRowValid` (`:248`). Residual (stated, not hidden): `RestoreView` itself remains directly callable with caller-supplied coverage; only tests call it today, and any future production wiring must use `RestoreViewFromCursor`, never a rebuilt coverage. |
| M2 Repeat-frame path skips commit-time and marker-after rechecks (native) | RESOLVED by Section C | Verified in code by this review: the marker byte-identity + `Now` recheck in `TimerOperatingReplay` (`Controller.mqh:824-847`) now runs BEFORE the sequence gate, for EVERY frame reaching completion; only trailer staging differs (advancing stages + commits; repeat stages/commits nothing, but the marker-after check still runs and poisons on mismatch). |
| M3 Native failed-commit poisons the Controller flag while Python retries clean | OPEN (documentation only) | Owner: whoever next touches Controller commit semantics. Safety property (no acceptance without durable commit) holds in both languages; only the recovery shape differs. |
| M4 `BeginScratch` does not clear accepted cursor state | OPEN (wording or one clear) | Owner: Section C successor / next touch. `ProvesCoverageAdvance` and `MarkAccepted` compare against stored accepted state, so stale state can only match an unchanged commitment. No bypass found. |
| M5 `Advance`'s empty-head path calls `ResetAndVerify` despite the "never inside Advance" comment | OPEN (wording only) | Owner: next touch. Zero-record head, so boundedness is unaffected. Qualify the comment ("except the zero-record empty head"). |
| M6 Python mirror divergences (caller-supplied marker, always-commit) | RESOLVED with a documented residual | Section C aligned the mirror: phase-0 now also requires the attempt-start marker to name the frame's service instance, and repeat = ready with unchanged state, no commit. Residual (documented, not hidden): the mirror receives both markers from its caller, so it proves marker consistency, not the fresh disk-read freshness the native Timer gets from `AZReadClockProcessMarker`. A caller fabricating two equal markers is outside what the mirror can prove. The mirror must not be quoted as proving native repeat behaviour. |
| I1 Service startup still full-replays via `Begin`; bounded startup is API-only | OPEN | Owner: service owner / Section C successor. `BeginStep` has no production caller yet; until one drives it per Step, the service pays one full replay at startup (once per startup, not per Timer). |
| I2 Mid-Timer marker-after race (code-reviewed only) | OPEN (note) | Owner: Windows lane. A swap after the final marker-after read but before `m_service` assignment is not caught; the window is one assignment wide and has no deterministic harness trigger. |
| I3 Python work-count evidence does not mirror native walk cost | OPEN (Windows confirmation) | Owner: Windows lane. Python cursor pre-reads all raw batch bytes at target setup, so its counts fold only; native takes ~2B−1 `Advance` calls (walk + fold, anchor overlapping). Native loop bounds (≤50) accommodate the 3-batch frame (needs 5) and restart frame (needs ~6) — the Windows run, not the Python counts, must confirm native call counts. |

### Section C review (verdict: PASS WITH LIMITATIONS)

| Item | Status | Evidence / owner |
|---|---|---|
| Candidate publication + native validation via real producer/store/replay cursor; Initial AND recovery Confirm; commit-once + descriptor-last export + journal-tip repair; Loop gates; Python Confirm aligned | RESOLVED (code level) | Verified by the Section C review and spot-verified by this review (§7 guards/scope). Native execution still Windows-owed, including the 11 new native asserts and the reworked Timer/restart blocks. |
| M1 Native candidate validation never compares replayed coverage to claimed empty coverage | OPEN — carried as a limitation, NOT blocking (§2 judgment) | Owner: whoever next touches candidate validation. Fix (small): in `AZValidateClockCandidate`, after READY, require verified coverage == frame coverage (empty for the candidate case), plus one native test with a stepped candidate stream. Also owed: one recovery-branch candidate native test (operating lineages present) — by code reading it works when the store stream is continuous or `m_operating.lineages` is empty and fails closed otherwise, but it is unproven. |
| M2 Python Confirm's runtime/store/consumed checks are opt-in (when supplied) | OPEN (wording + optional hardening, mirror-only) | Owner: whoever next touches the Python mirror. The export-test helper confirms with none of them supplied; the authoritative native path validates whenever a candidate file exists. The Section C report's §2 headline must carry the when-supplied qualifier. |
| M3 Native journal-tip repair helper has no production caller and no native test | OPEN — carried as a limitation, NOT blocking (§2 judgment) | Owner: service / Windows lane. Wire `AZRepairPolicyExportFromJournal` into an operator/service repair step or document the manual repair procedure, plus one native test (publish, delete export files, repair from journal, verify). Until then, repair must be described as a helper, not an operational path. |
| M4 Config link vacuous when no config is loaded | OPEN (optional, fail-closed) | Owner: service owner. Mitigations verified: config-before-policy reload order; journal-tip byte equality. Optional fix: pass empty (not the policy's own id) at `Loop.mqh:830`. |
| M5 Report overstatements (refusal order; initial-branch consumed mapping; Python repair test wording) | OPEN (wording corrections, documented here) | Owner: report author / coordinator. Corrections, stated here so they are not repeated: (a) BOTH languages check REVOKED before STALE (native `ClockProvisioning.mqh:514` before `:516`; Python `clock_adoption.py:452` before `:458`) — the report's "absent → torn → foreign → stale → revoked" ordering sentence is wrong; the languages agree with each other. (b) The initial branch preserves consumed regions rather than re-deriving them; F-C5 re-derivation is a recovery-branch check. (c) The Python repair test re-verifies a copied journal object; it deletes no files and reloads no file journal — the file-level repair path is native-only and NOT RUN (M3). These corrections are NOT applied to the Section C report itself: prior reports are preserved, not overwritten. |
| M6 Python mirror lineage binding (caller-supplied id) and config/history coverage | OPEN (mirror-only, optional) | Owner: mirror owner. Native derives the lineage id from the staged policy and checks loaded config/history when loaded; the mirror gaps cannot affect the authoritative path. |
| I1 Confirm-time replay loop guard (1,000,000) vs head caps (≤1048576 records / 1 GiB) | OPEN (note) | Owner: Windows lane. A pathological many-tiny-batch stream fails closed at the guard (`operating_replay_error`) rather than hanging; note it if a Confirm ever reports replay-error on a very fragmented stream. |
| I2 Candidate request-id collision within one millisecond | OPEN (note, fail-closed) | Owner: none for acceptance. Two publications in the same tick produce the same id and the second overwrites the first; the first candidate then fails request linkage, fail-closed. A monotonic counter could disambiguate if the operator path ever publishes rapidly. |
| L4 Journal-absent homes acquire on descriptor verification alone | OPEN | Owner: Windows lane. Tighten (refuse acquisition when no `journal.bin` exists) once deployment home equality is confirmed on the real service host. |
| L5 Native service-side candidate acquisition mode (literal `candidate-<request_digest>` lineage naming) | OPEN | Owner: service owner. Validation currently binds to the unconfirmed-policy lineage id (decision D2), which is sound but is not the plan's literal naming. |
| L7 Per-record kind gate wording (corrected by M1) | OPEN, folded into M1 | Owner: service owner / Windows lane. The gate as built depends on active-index position for D2 ids, not on the `"candidate-"` role; M1's coverage comparison closes the practical gap. |
| Registry I-4 + activation accounting test (334 vs stale 332 formula) | PIN FIXED mechanically by this task (§5); OBSERVED-count confirmation still OPEN | Owner: Windows lane. The test now pins the reconciled executed total 334; the Windows lane must still confirm 334 as the OBSERVED runtime count before any controller pass claim, and record which executions account for the +2 delta from the old 289+40+3 formula. |

## 2. Judgments required by this task (no blanket PASS may hide an unimplemented authorization path)

**Section C M1 — legitimately carried as a limitation, does NOT block
an IMPLEMENTATION_REVIEWED claim on its own.** The gap is real: a
stepped candidate stream passes natively while the Python mirror
refuses it, because `AZValidateClockCandidate` requires verified
coverage to be buildable but never compares it to the frame's claimed
(empty) coverage, and D2 lineage ids never carry the `"candidate-"`
prefix that would trigger the native kind gate. It does not mint
authority: verified coverage is DISCARDED by the validator — it is
never installed, and the committed checkpoint's coverage comes from
elsewhere (preserved `m_operating` coverage on initial Confirm;
`StageWithCheckpoint` on recovery). Frame freshness, lease
structure/window, challenge echo, digest-chained head verification,
and the Confirm guards all still run, so a stepped stream proves a
live pair with MORE evidence, not less, and forgery still requires
breaking the digest chain or the pair recomputation. The fix is small
and defined (one comparison + one native test), but its absence is a
strictness gap against the mirror, not an unimplemented authorization
path: the authorization path itself (candidate gate → Confirm guards
→ commit-once → descriptor-last export → load gates) is implemented
and reviewed.

**Section C M3 — legitimately carried as a limitation, does NOT block
on its own.** The repair helper is unwired and untested (verified by
grep: `AZRepairPolicyExportFromJournal` is defined at
`ClockProvisioning.mqh:478` and referenced nowhere else in
`mt5/`). Its absence costs operability, not safety: on export
publish failure `Apply` poisons and returns false, so no partial
export is ever presented as current, and the load gates refuse
torn/foreign/stale/revoked exports regardless. What is missing is a
wired recovery path after that fail-closed poison, plus its native
test — that must be described as a helper, never as an operational
path, until the service/Windows lane wires or documents it.

**The 768 decision — OPEN and DOES block IMPLEMENTATION_REVIEWED.**
This is not a Windows execution gate; it is an undecided design
question. The stored (wrapped) head measures 817 > 768, so the plan's
768 figure fails under the stored-head reading (raw head 350; wrapped
817 = 28+4+704+68+13; 48 h wrapped total 983184128 vs plan total
974716928; reserve remaining 90557696 under the wrapped reading).
Options remain (A) raise the stored-head bound with production-binding
margin (not merely to 817 — 817 is a lower bound, fixture bindings are
short) and re-derive the 48 h total, or (B) change the head format.
No limit was changed to hide the overrun, and no retained evidence was
deleted or pruned. Until the design owner decides in writing, the §A
checklist item "correct the 768 capacity decision" is unimplemented,
and the capacity claim for retained evidence is ungrounded.

**Services fixture migration — OPEN and DOES block any services-green
claim (not the whole return on its own).** The 258 bound was never
loosened to 259; the correct outcome is refusal of the services Loop
cases on Common ≥ 58 machines until the services owner chooses
short-root migration (with the Loop/Credentials segment-parsing fix
first) or a Common ≤ 57 machine with recorded Common length. Owner:
services owner / next services worker.

**Registry I-4 — pin fixed, observation still OPEN.** The stale
formula is fixed mechanically (§5), but a statically reconciled
prediction is not an observed runtime count. The Windows lane must
correct `suites.json` to OBSERVED runtime `case_count` values before
claiming any suite passes — for the clock suites, literal+1 happens to
equal the predicted runtime count only because their asserts are
straight-line; for the controller suite, 334 is a predicted executed
count (§6); for the 12 loop/vector-driven suites in §6, no static
reconciliation was possible at all.

## 3. Guards / scope — spot-verified, no loosening found

Present and unchanged in value in the touched files and neighbours:
258 path bound (`clock_producer.py:78`); 600/300/3000 clock limits
(`OperatingClock.mqh` policy-limits comment and lease/freshness
checks); 2000 ms quote agreement (`OperatingClock.mqh:567`);
`release_producer_unavailable` (`Controller.mqh:465`); Tester-only
EffectiveLive (`Controller.mqh:194,464`: `MQL_TESTER` +
`AZ03-Test/` + verified activation); 1 GiB / 1048576-record /
1..256-batch limits; USD1000/order economics (capital 100000 in
`Risk.mqh:8`, TP 2.25R at `:55`, daily 3% / floor 90000 / buffer 200
at `:76`); regional locks, structural SL, liquidity BE unchanged (no
touched file alters them). Section A/B contracts untouched by later
sections except as recorded: F2 canonical optional-text encoder
unchanged; strict same-head lease equality still present; bounded
replay, accept-only-after-commit, and RestoreView semantics from
Section B extended, not rewritten. Secret/binary scan over the Task D
changed file (the pin test) and this report: no credential values,
private bindings, journal/ledger contents, account data, keys, or
binaries; only synthetic fixture values already in-tree. No
`gpt-6-astra` model selection is involved in this review. This tree
carries no `.git` metadata, so NO git diff is possible; scope was
verified by reading every changed region and by the inventories in
§7, and a blob diff at push time (with a separate go-ahead) remains
the stronger scope proof, as in ROUND13/ROUND14.

## 4. Full Python run — attempted, classified, NEVER a pass claim

### 4.1 Exact commands

Working directory for every run: the tree root
`~/workspace/az03/2c8e290/`. Python 3.12.3, pytest 9.2.0, Ruff 0.17.3.

Attempt 1 (system Python, as in prior reviews):

```
cd ~/workspace/az03/2c8e290
PYTHONPATH=src:tests python3 -m pytest tests -q -p no:cacheprovider --tb=line
```

Result: **collection interrupted, exit 2: 161 errors, 3 skipped,
0 tests run, 12.32 s.** Every error was a missing third-party module
at import time: 158 × `ModuleNotFoundError: No module named
'backtesting'`, 3 × `No module named 'dotenv'` — both are declared
project dependencies (`pyproject.toml`) that the system Python lacks.
(Note: the ROUND14 "missing legacy test_h1_m5 modules" description
does not match this tree: `tests/test_h1_m5_*.py` files ARE present
here; the collection block was the missing dependencies, not missing
test modules.) System pip refused under PEP 668 (externally managed
environment), so no system packages were installed or modified.

Attempt 2 (isolated venv, no tree changes): a venv was created in
`/tmp` (ephemeral, outside the tree) with `--system-site-packages`,
and only the declared dependencies were installed into it:

```
python3 -m venv --system-site-packages /tmp/taskD-venv
/tmp/taskD-venv/bin/pip install backtesting python-dotenv
```

Then:

```
cd ~/workspace/az03/2c8e290
PYTHONPATH=src:tests /tmp/taskD-venv/bin/python -m pytest tests -q -p no:cacheprovider --tb=line
```

Result: **105 failed, 2814 passed, 36 skipped, 22 errors, 51.30 s**
(logs, ephemeral: `/tmp/taskD-full-pytest.log` is attempt 1,
`/tmp/taskD-full-pytest2.log` is this attempt 2; both are superseded
by the final run's in-tree log below). The venv was later extended with `ijson`
(another missing third-party module, not a project dependency pin —
see §4.3), and a second full run gave **93 failed, 2826 passed,
36 skipped, 22 errors, 46.96 s**. Skip reasons were collected with
`-rs` on that run (all 36 pre-existing opt-in/Windows/playwright
gates, §4.3).

### 4.2 Final full run (after the mechanical pin fix, §5)

```
cd ~/workspace/az03/2c8e290
PYTHONPATH=src:tests /tmp/taskD-venv/bin/python -m pytest tests -q -p no:cacheprovider --tb=no
```

Result: **92 failed, 2827 passed, 36 skipped, 22 errors, 46.66 s.**
The full `--tb=no` log is preserved in-tree at
`docs/handoffs/2026-10-28-az03-native/continuation/round16-taskD-full-pytest.log`
(and is included in the tree hash, §7). The activation pin failure
present in the earlier runs is gone; the arithmetic is exact
(93 − 1 pin fix = 92; 2826 + 1 = 2827). **This is NOT a full pass and
must never be described as one**: 92 failures and 22 errors remain,
all classified below as environmental (partial tree / Linux-only /
Windows-only), except that the classification itself is evidence
about this partial tree, not about the final frozen source — the
Windows lane must still run full pytest on the frozen source (§9).

### 4.3 Classification of every failure, error, and skip

Failure counts by file (final run):

| File | Failed | Cause (all environmental) |
|---|---|---|
| test_az03_native_migration_strict.py | 37 | Missing `.tmp/az03-native-reference-final/manifest.json` in this partial tree: the fixture reads it as REFERENCE, so every migration input refuses with the generic `ValueError: missing or oversized migration input` (34×) or with a regex mismatch against that generic message where a specific refusal reason was expected (3×: expected `unique`, `CommonFiles`, `bounds`). Fail-closed refusal, wrong message detail — not an acceptance and not a ROUND16 assertion. |
| test_az03_native_observe.py | 17 | Same missing `.tmp` manifest (every failure's error is that FileNotFoundError). Pre-existing, as in the Section A review. |
| test_az03_native_migration_native.py | 8 | Same generic migration refusal (missing reference manifest). |
| test_az03_native_runner.py | 7 | `FileNotFoundError: 'powershell'` — the runner shells out to PowerShell, which does not exist on Linux. Windows-only. |
| test_az03_native_stage4_signed_review.py | 4 | "checkout files missing: contracts schema and frozen reference are required for the valid-manifest identity branch" — the frozen reference is the same missing `.tmp` manifest. |
| test_cross_asset_strategy_transfer.py | 3 | Missing report artifacts in the partial tree (`reports/nas100/earned-target-monthly/declaration.json` ×2, `reports/cross-asset/all-strategies-20261013-review/reviewed-source-bindings.json` ×1). See ijson note below. |
| test_az03_native_service_contracts.py | 3 | `FileNotFoundError: 'powershell'`. Pre-existing, as in the Section A/B reviews. |
| test_az03_native_stage3_identity.py | 2 | Same valid-manifest identity branch / missing frozen reference as stage4. |
| test_az03_native_order_block.py | 2 | Missing `.tmp` manifest. |
| test_az03_native_h1.py | 2 | Missing `.tmp` manifest. |
| test_recent_minute_acquisition.py | 1 | `ModuleNotFoundError: No module named 'MetaTrader5'` — Windows-only package, not installable on Linux. |
| test_az03_native_migration.py | 1 | Subprocess returncode 1 with stdout `refused: missing or oversized migration input` — same missing-reference root cause. |
| test_az03_native_ifvg.py | 1 | Missing `.tmp` manifest. |
| test_az03_native_execution.py | 1 | `FileNotFoundError: 'powershell'`. |
| test_az03_native_contracts.py | 1 | Vectors generator subprocess fails on the missing `.tmp` manifest (verified by running `tests/az03_native_contract_vectors.py vectors .` directly). |
| test_az03_native_broker_sessions.py | 1 | Valid-manifest pending branch / missing frozen reference. |
| test_az03_mt5_telegram.py | 1 | `AttributeError: module 'ctypes' has no attribute 'windll'` — Windows-only API. |
| **Total failed** | **92** | |

Errors (22, all at fixture setup, all environmental):

| File | Errors | Cause |
|---|---|---|
| test_az03_native_installer.py | 12 | Missing `.tmp` manifest at setup. |
| test_az03_native_migration_receipt.py | 8 | Generic migration refusal at setup (missing reference manifest). |
| test_az03_native_strategy.py | 2 | Missing `.tmp` manifest at setup. |

Skips (36, all pre-existing, none a ROUND16 skip, none a pass):
Windows-installer gates (`test_az03_native_monitor_install_windows.py`,
12 tests: "actual Windows installer"); missing `playwright`
(`test_s04_browser.py`, `test_continuity_reclaim_report.py`,
`test_az03_native_monitor_browser.py`,
`test_az03_mt5_web_browser.py`,
`test_az03_mt5_telegram_browser.py`,
`test_az03_mt5_manual_be_browser.py`); opt-in native/DEMO gates
(runner, controller, contracts, execution, h1, ifvg, order_block,
state, risk, strategy, management, legacy_ownership, observe_writer,
timepack); replay-integration env gate (`AZ03_REPLAY_INTEGRATION`,
3 tests); Windows sharing semantics (legacy_ownership, 1 test).

ijson note (proves the dep-only nature of the cross-asset failures):
in the first venv full run, cross-asset contributed 15 failures
(14 × `No module named 'ijson'` from
`scripts/cross_asset_profile_stream.py:11` + 1 × declaration.json).
After installing `ijson` in the venv and re-running that file with
`PYTHONPATH=src:tests:scripts`, it went to 3 failed / 44 passed —
the 3 being the missing report artifacts above (the third,
reviewed-source-bindings.json, was previously masked behind the
ijson failure). `ijson` is not needed for any ROUND16 test; it is
reported here only to complete the classification.

**No failure in the final run is an assertion on ROUND16 code.**
Every non-environmental Python signal in this round is green: the
focused ROUND16 sets (sectionA 13, sectionB 10, sectionC 28,
activation 25) pass together (76 passed, §5), and the reviewers'
focused sets were re-verified in their reviews. That statement is
about the Python mirrors and the reviewed native code structure — it
is NOT a native pass claim and NOT a full-suite pass claim.

### 4.4 Ruff

Scoped project Ruff (ROUND16-touched Python files + the pin test),
exact command:

```
cd ~/workspace/az03/2c8e290
python3 -m ruff check src/az03_native/clock_producer.py src/az03_native/clock_adoption.py src/az03_native/service_contracts.py tests/test_az03_native_sectionA.py tests/test_az03_native_sectionB.py tests/test_az03_native_sectionC.py tests/test_az03_native_activation.py tests/test_az03_native_path_bound_p1p3.py tests/test_az03_native_coalesce_digest_p2.py tests/test_az03_native_controller_recovery_p2p4.py
```

Result: **All checks passed!**

Full-project Ruff (`python3 -m ruff check src tests`): **2 errors,
both pre-existing E501 long lines in
`tests/test_cross_asset_strategy_transfer.py` (lines 31 and 880),
a file no ROUND16 work touched.** They are reported, not fixed:
fixing them is out of scope for Task D and is not a mechanical
Task D fix. No ROUND16 file contributes a Ruff finding.

## 5. Mechanical fix applied by this task (the ONLY source/test change)

File: `tests/test_az03_native_activation.py`, function
`test_native_activation_case_count_matches_suites_json` (line 322).

Before: `assert suites["controller"]["case_count"] == 289 + count +
len(runtime_cases)` (= 332), which FAILED against the registry (334)
in every full run before this fix — verified by the Section C review
and reproduced in this task's first venv full run
(`AssertionError: (40, 334)`).

After: `assert suites["controller"]["case_count"] == 334`, with a
comment documenting the derivation (see §6). The `count == 40`
(ActivationDormant literals) and runtime-cases checks are unchanged;
no production behaviour and no other expectation changed.

Verification after the fix: `tests/test_az03_native_activation.py`
alone — **25 passed**; sectionA + sectionB + sectionC + activation
together — **76 passed** (13 + 10 + 28 + 25); final full run §4.2 —
92 failed (one fewer than before, exactly the pin test).

Why this fix is legitimate and not a count fudge: the total 334 is
derived from code structure from scratch (§6), not by copying the
registry value. What it does NOT do: it does not prove the Windows
runtime will execute 334 asserts (loop short-circuits, e.g. a failed
fixture seed followed by `continue` in ManagementFix, would execute
fewer) — so registry I-4's observed-count confirmation remains OPEN
for the Windows lane (§2, §9). If the observed count differs, the
registry — and this pin — must be corrected to the observed value,
not defended by the derivation.

## 6. Native selectors/counts — verified from code, both conventions stated

### 6.1 Counting conventions (explicit, and where each applies)

- **Literal+1 convention** — applies to suites whose asserts are
  straight-line (no assert inside a loop or conditional that changes
  execution count): registry `case_count` = literal `AZAssert(`
  occurrences in the suite's case file(s) (comment- and
  string-stripped, proper scanner) + 1 common runtime-build assert
  (`AZ03Harness.mq5:171`, `actual_native_version`, which executes
  once per harness run regardless of suite). Applies to the three
  clock suites and to feed, replay, migration, broker_sessions,
  smoke, and smoke-red (see §6.2).
- **Executed-count convention** — applies to the controller suite
  ONLY (among reconciled suites): registry `case_count` = the number
  of asserts actually executed at runtime, counting loop iterations
  and conditional branches, + 1 harness assert. A literal+1 check
  will misjudge the controller suite by construction (185 literals
  in `ControllerCases.mqh` + 1 ≠ 334).
- **Observed-count convention (required, unmet)** — the arbiter for
  every suite: the Windows lane must correct `suites.json` to the
  OBSERVED runtime `case_count` before claiming any suite passes
  (registry I-4). Static reconciliation, however exact, is a
  prediction, not an observation.

Method for all literal counts below: a scanner stripping `//` and
`/* */` comments and string literals (so `//` inside strings cannot
corrupt the count), counting `AZAssert(` occurrences. Raw counts
equal stripped counts in every clock file (no commented-out asserts,
no multi-assert lines in those files).

### 6.2 Clock suites — reconciled exactly (literal+1)

| Suite | Literal asserts | + harness | Registry | Status |
|---|---|---|---|---|
| clock_provisioning (`ClockProvisioningCases.mqh`) | 75 | +1 | 76 | ✓ (was 73 after A; +3 Section C descriptor asserts, straight-line) |
| clock_producer (`ClockProducerCases.mqh`) | 84 | +1 | 85 | ✓ (was 78 after P2P4 fix; +7 Section B restore asserts) |
| clock_integration (`ClockIntegrationCases.mqh`) | 70 | +1 | 71 | ✓ (was 63 after B; +8 Section C candidate/restore asserts, no asserts inside drive loops) |

Chain verified by direct summation of all 22 `case_count` values in
`suites.json`: **3650** = 3586 (base) → 3604 (P1P3: producer 60→74,
integration 49→53) → 3610 (P2P4 fix: producer 77→78) → 3626 (A:
provisioning 61→73, integration 53→57) → 3639 (B: producer 78→85,
integration 57→63) → 3650 (C: provisioning 73→76, integration
63→71). No other suite value changed silently across the round:
every other suite matches the Section B review table.

### 6.3 Controller suite — reconciled exactly as an executed count (334)

Recomputed independently from code by this review (not inherited
from the Section C review's arithmetic, though it matches it):

- Called-function literals: `AZControllerCases()` calls 18 case
  functions with literals ConfigurationFix 5, IdleFix 6,
  ReceiptStageFix 7, ManagementFix 8, Publication 21, HistoryOnly 5,
  ManualConfirmation 5, NoClock 5, Baseline 6, Receipt 3, Deadline 4,
  Bootstrap 5, LocalInput 13, ClockCases 16, Lifecycle 25,
  ClockExtension own 10, ClockRecovery 11, ActivationDormant 40 =
  **195** (185 in `ControllerCases.mqh` + 10 in
  `ClockMaintenanceCases.mqh`).
- Loop/conditional multiplication (+42): ConfigurationFix mode<3
  executes 13 (init + corrected + restart every mode, replacement
  only on mode 2; literal 5, +8); Baseline mode<2 executes 8 (mode 0:
  3, mode 1: 5; literal 6, +2); Deadline mode<4 executes 8 (owner +
  one branch assert per mode; literal 4, +4); ManagementFix
  order<2 executes 16 (8 asserts per order; literal 8, +8);
  ClockCases mode<9 executes 24 (1 assert × 9 + 15 outside; literal
  16, +8); ClockExtension own executes 22 (reject × 13 + exposure
  fixture assert on mode 12 only + 8 outside; literal 10, +12).
  All other called functions execute their literals once (their
  loops contain no assert, verified by reading: e.g. Lifecycle's
  component loop contains no assert; the assert follows it).
  Direct executed subtotal: **237** (195 + 42).
- Subfunction executed counts (+96): AppendBoundary 8 (1 × 6 modes
  + 2 outside; literal 3), Populated 14 (3 per mode × 4 + restart
  assert on the 2 success modes; literal 4), OperatingClockCases 60
  (straight-line only, loops contain assignments not asserts),
  OperatingFixCases 14. Subtotal **96** (literal 81, +15).
- Total: 237 + 96 = 333 executed controller asserts + 1 harness
  smoke assert = **334 = the registry value. EXACT.**
- Caveat (stated plainly): this derivation assumes every loop
  iteration executes its asserts — in particular ManagementFix
  assumes the phase fixture seeds successfully on both orders (a
  failed seed `continue`s past its asserts). The Windows ROUND15
  observed controller count (332 assertions / 7 failures, on the
  older source whose registry was also 332) is consistent with
  executed-count semantics for THAT source; it does not validate
  the current 334, which is UNOBSERVED (NOT RUN).

### 6.4 Other suites — literal+1 holds for four more; twelve remain OPEN

Literal+1 verified: feed 71+1=72 ✓; replay 12+1=13 ✓; migration
32+1=33 ✓; broker_sessions (34+98)+1=133 ✓; smoke 1 (harness only)
✓; smoke-red 1 (harness only, deliberate failure) ✓.

NOT reconcilable from literal counts (asserts sit in data-driven
loops over vector tables, and/or the suite's asserts span multiple
files with loop multiplication this review did not expand):
contracts (42 literals vs 135), h1 (21 vs 118), ifvg (33 vs 253),
strategy (17 vs 578), order_block (16 vs 431), state (82 vs 103),
risk (83 vs 112), execution (132 vs 234), execution_tester (no
case-file mapping — separate Tester init path, 64),
management (65 vs 403), services (ServiceCases 29 + Delivery 69 +
Runtime 151 + OptionalDelivery 52 = 301, +1 = 302 ≠ 348; loop
multiplication inside the service cases was not expanded),
observe (45 vs 52). Each is flagged **OPEN with owner: Windows lane
(observed runtime counts)**. No registry value for these suites was
changed by this review, and none may be claimed as verified until
the Windows lane reports its observed count. This does not indicate
any of them is wrong — ROUND15 Windows evidence described 1088
assertions / 12 failures across 7 selected suites on the older
source — it indicates only that static literal counting cannot
verify them, and the registry remains a prediction until observed.

Fixtures: no integration assertion was replaced with a hand-built
summary or a weaker expectation anywhere in this round. The Section
C review's genuine-test findings stand: the restart/recovery tests
publish genuine producer frames and drive Timer; the synthetic
successor test is labelled as NOT genuine journal recovery and
asserts refusal; the candidate tests are genuine pair-only producer
runs. The one fixture-format fix (hex64 placeholder `"e"` in
`ServiceRuntimeCases.mqh:120`) proves descriptor linkage only, not
journal-tip linkage, per its own comment — it must be confirmed on
the Windows run.

## 7. Inventories

### 7.1 Changed-file inventory for the whole ROUND16 (verified against the tree)

This tree has no `.git` metadata, so NO git diff is possible; the
inventory below is built from the section reports' file lists and
verified file-by-file against the tree (all 25 source/test files
exist; the docs list is the continuation directory listing). Task 1
(baseline) changed no source or test file — it produced only its
report.

Native implementation (7 files):

- `mt5/Include/AZ03/OperatingClock.mqh` — P1P3 258 bound + store
  preflight/verification; Section A lease-equality restoration;
  Section B replay cursor (`Advance`/`BeginStep`/`BeginScratch`);
  Section C runtime `ValidateCandidate` + `CurrentUptime`.
- `mt5/Include/AZ03/Ownership.mqh` — P1P3 Tester-only short root;
  P2P4 fix comment only (Timer block AND recovery case).
- `mt5/Include/AZ03/Services/ClockProducer.mqh` — P2P4 coalesce
  head-capture fix; Section B `RestoreView`; Section C
  `RestoreViewFromCursor` + `RestoreView` hardening.
- `mt5/Include/AZ03/ClockProvisioning.mqh` — Section C ceremony
  block (candidate publish/read/validate, authority descriptor,
  journal-tip checkpoint reader, authorized-policy publish,
  journal-tip repair helper, committed-authority verification).
- `mt5/Include/AZ03/Controller.mqh` — Section B persistent replay
  + `TimerOperatingReplay`; Section C candidate gate, completion
  recheck for every frame, export publish on commit.
- `mt5/Include/AZ03/Panel.mqh` — Section C `PublishCandidateRequest`.
- `mt5/Include/AZ03/Services/Loop.mqh` — Section C policy reload
  descriptor requirement + `ConfigureProducer` acquisition gate.

Native tests + registry (6 files):

- `mt5/Tests/AZ03/ClockProducerCases.mqh` — P1P3 +14, P2P4 +4,
  Section B +7; literal 60 → 84.
- `mt5/Tests/AZ03/ClockIntegrationCases.mqh` — P1P3 +4 (+root
  switch), Section A +4, Section B +6 (one reworked), Section C
  +8; literal 49 → 70.
- `mt5/Tests/AZ03/ClockProvisioningCases.mqh` — Section A +12,
  Section C +3; literal 60 → 75.
- `mt5/Tests/AZ03/ControllerCases.mqh` — P2P4 short-root recovery
  case +2 asserts (file deliberately untouched by Section C).
- `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` — Section C descriptor
  provisioning helper + hex64 fixture fix; NO assert count change.
- `mt5/Tests/AZ03/suites.json` — total 3586 → 3650 (§6.2 chain).

Python implementation (3 files):

- `src/az03_native/service_contracts.py` — P1P3 path capacity +
  tester roots + store overwrite refusal; Section A canonical
  optional-text encoder + legacy codecs + coverage-equality +
  lease checks; Section C Section A M1 fix (unconditional
  empty-coverage proof-refs refusal).
- `src/az03_native/clock_producer.py` — P1P3 writer preflight +
  canonical verification; P2P4 post-commit-only coalesce install;
  Section B `begin_step`/`begin`/`restore_from_coverage`
  (Section A changed only docstrings here).
- `src/az03_native/clock_adoption.py` — Section B
  `BoundedAdoption`/`timer_step`; Section C hardened
  `confirm_policy`, consumed-mapping recompute, candidate proof
  validation, export/descriptor/verify/repair, repeat rule D1,
  phase-0 marker-instance strengthening.

Python tests (9 files):

- `tests/test_az03_native_path_bound_p1p3.py` — NEW, 19 tests.
- `tests/test_az03_native_coalesce_digest_p2.py` — NEW, 5 tests.
- `tests/test_az03_native_controller_recovery_p2p4.py` — NEW,
  3 tests.
- `tests/test_az03_native_sectionA.py` — NEW, 13 tests.
- `tests/test_az03_native_sectionB.py` — NEW, 10 tests.
- `tests/test_az03_native_sectionC.py` — NEW, 28 tests.
- `tests/test_az03_native_clock_adoption.py` — UPDATED call sites
  (complete-account helper, Section C).
- `tests/test_az03_native_service_contracts.py` — comment only
  (Section A F2 note).
- `tests/test_az03_native_activation.py` — Task D ONLY: the
  mechanical pin fix (§5). No other ROUND16 section touched it.

ROUND16 docs (in
`docs/handoffs/2026-10-28-az03-native/continuation/`, preserved,
none overwritten by this task):

- `round16-task1-baseline-report.md`
- `round16-taskP1P3-path-report.md`, `round16-taskP1P3-path-review.md`
- `round16-taskP2P4-coalesce-controller-report.md` (amended once by
  the fix worker: §6 recount + §1 wording),
  `round16-taskP2P4-coalesce-controller-review.md`,
  `round16-taskP2P4-fix-report.md`
- `round16-sectionA-report.md`, `round16-sectionA-review.md`,
  `round16-sectionB-report.md`, `round16-sectionB-review.md`,
  `round16-sectionC-report.md`, `round16-sectionC-review.md`
- This file: `round16-taskD-return-review.md`
- `round16-taskD-full-pytest.log` (final full run, §4.2)
- `round16-final-tree-hash.txt` (the freeze record, §7.2)
- The next handoff: `../CONTINUE-HERE-ROUND17.md` (sibling of the
  continuation directory, not inside it).

### 7.2 Source-freeze inventory and tree hash

Method (ROUND13 method, as in ROUND14): SHA-256 over the sorted list
of per-file SHA-256 lines (`<hex>  <relative path>`, one line per
file, sorted by relative path) for all files under
`~/workspace/az03/2c8e290/`, excluding `__pycache__/` directories,
`.pytest_cache/`, `.ruff_cache/`, `.tmp/`, and `*.pyc` files. The
hash was computed AFTER writing this report, the ROUND17 handoff,
and the full-pytest log, so all three are INCLUDED in the hashed
set. The ONLY exclusion beyond the standard set is the hash record
file itself (`docs/handoffs/2026-10-28-az03-native/continuation/round16-final-tree-hash.txt`),
which is excluded because it contains the hash value — that
exclusion is documented here and in the record file, so the recorded
hash actually describes the delivered tree (report + handoff + log
included, hash file itself excluded). Any later file change
invalidates this hash; the pushing/Windows agent must recompute
after any change and must NOT report this value for a changed tree.

**Final tree SHA-256: recorded in
`docs/handoffs/2026-10-28-az03-native/continuation/round16-final-tree-hash.txt`
(see that file for the value and the hashed file count).**
Label: NOT-FINAL until Windows closure runs — this hash freezes the
Linux-side source as delivered, not a release. It is quoted in the
Task D delivery message to the parent agent (outside the tree) so
the value travels with the handoff without circularity.

## 8. What this task did NOT do (explicit non-goals, honoured)

No push; no Live enablement; no production EA attach; no migration
commit (Observe-only preserved); no real Telegram send (stays
disabled); no guard loosened (258, 600/300/3000, 2000 ms,
`release_producer_unavailable`, Tester-only EffectiveLive,
1 GiB/record/batch, USD1000/order, TP 2.25R, SL, BE, regional locks,
daily 3%, floor 90000, buffer 200 — all spot-verified in §3); no
native case marked passed (all NOT RUN here, compilation unproven);
no Windows diagnostics, Observe evidence, or reviewer/key material
fabricated; no prior report overwritten; no private
bindings/journal/ledger/account data, credentials, keys, binaries,
or local `.tmp` output included in any handoff or report. The single
test-expectation change (§5) is mechanical, documented, and
reversible: if the Windows observed controller count differs from
334, the registry and the pin must both move to the observed value.

## 9. Complete pending/blocked list with owners (for ROUND17)

Windows lane first — this machine has no MT5, so every item below
requires the Windows machine, the user, or a design/services owner.
Order for the Windows lane is given in the ROUND17 handoff; owners:

1. **Native suites, serially via `scripts/test_az03_mql5.ps1`,
   with 0/0 compile** — owner: Windows lane. Compile first (any
   compile error is a blocker, not a test failure to work around).
   Report Common path length with every integration/services
   result. Includes: all ROUND16 new asserts (P1P3 18, P2P4 6 +
   changed recovery case, A 16, B 13, C 11) plus reworked
   Timer/restart blocks; the Section B marker-block timing inside
   the 3000 ms window across the two 1001 ms refresh waits; the
   Section A M5 boundary-equal Accept re-confirmation; native
   call-count bounds (B-I3: ~2B−1 `Advance` calls); the
   ServiceRuntime hex64 fixture fix confirmation; the recovery-
   branch candidate test gap (C-M1 related, unproven path).
2. **Proof revalidation** — owner: Windows lane. Correct
   `suites.json` to OBSERVED runtime counts for all 22 suites
   (registry I-4), including the 12 suites statically
   unreconciled in §6.4 and the controller 334 prediction (§6.3);
   record which executions account for the +2 delta from the old
   289+40+3 formula. No suite passes until its observed count
   matches its registry value.
3. **Full pytest on the frozen source** — owner: Windows lane.
   On the FINAL build, with the full checkout (including the
   `.tmp` reference artifacts and Windows tools this partial tree
   lacks), the §4 classification must be re-established from
   scratch: the 92 failures / 22 errors here are partial-tree
   artifacts and must not be inherited as "known failures" of the
   frozen source, nor may the Windows 2880/22 final03 figure be
   inherited as validation of this closure.
4. **Installer preview/apply** — owner: Windows lane. Real
   installer run (preview first, then apply) on the final build.
5. **Operator attach + native Import/Commit producing a real
   `committed_native` receipt (user-only step)** — owner: user
   (operator) with Windows lane support. No migration commit may
   be performed by any agent; Observe-only until the user's
   separate decision.
6. **Real monitor run** — owner: Windows lane.
7. **Real Observe ≥ 2 complete broker trading days + 1 rollover +
   1 accepted setup on the FINAL build / same closure-config
   identity** — owner: Windows lane + user. Old accepted runs
   describe their exact source snapshots, not this closure.
8. **C1–C8 trust ceremony with a real reviewer/key owner + an
   independent fingerprint channel** — owner: user + reviewer/key
   owner. Trust pin stays EMPTY; no fixture key is to be created
   or pinned; the unsigned capability must never be wired as-is.
9. **Final freeze, independent final review, signed
   review/trust/certificate** — owner: independent reviewer +
   user. Requires the frozen source hash (recomputed after any
   change), the observed counts, and the Observe evidence.
10. **User Live decision** — owner: user. Separate, explicit, and
    after all of the above. Live stays disabled until then.
11. **Telegram** — stays disabled; a real send needs a separate
    permission. Owner: user.
12. **Push** — owner: user (separate go-ahead, first among the
    confirmations in the ROUND17 handoff). This tree is
    LOCAL-ONLY, not pushed. At push time, a blob diff against
    base `2c8e290` (with real git metadata) is the stronger scope
    proof that this tree could not provide.
13. **P4 six controller phase failures + ~299 s latency gap** —
    owner: Windows lane (diagnostics owed, P2P4 §5.2/§6): both
    Ticks' health reasons, gate inputs, per-ticket sends,
    History-advance consumption, strategy Step error, Init error
    code, `Load` return code, service.bin existence before AND
    after the gap; compare standalone local-input vs full
    preceding-case order. Do NOT infer a new Load algorithm bug
    (its source is unchanged across 1fee133/dcab4df/current).
    No fixable defect is visible from Linux; no diagnostics were
    fabricated here.
14. **Services fixture migration** — owner: services owner / next
    services worker. Decision (a) or (b) in §2; never a bound
    loosening. Blocks services-green claims on Common ≥ 58.
15. **Wrapped-head 768 decision** — owner: design owner / Windows
    lane. Written decision for option (A) (raise stored-head bound
    with production margin, re-derive the 48 h total) or (B)
    (change the head format). Blocks IMPLEMENTATION_REVIEWED.
16. **Registry I-4 / activation pin observed confirmation** —
    owner: Windows lane (see items 1–2). The pin fix (§5) is
    mechanical only.
17. **Section C M1 coverage comparison + stepped-stream native test
    + recovery-branch candidate native test** — owner: whoever
    next touches candidate validation / Windows lane. Small fix;
    re-review only the changed lines.
18. **Section C M3 repair wiring or documented operator repair step
    + native test** — owner: service / Windows lane. Until then,
    repair is a helper, not an operational path.
19. **Section C M2 wording (when-supplied qualifier), M4 config-link
    option, M5 report corrections, M6 mirror derivation** —
    owner: mirror owner / report author / service owner as listed
    in §1. Wording/mirror-only; no production change.
20. **Section C L4 journal-absent tightening** — owner: Windows
    lane. Refuse acquisition when no `journal.bin` exists, once
    deployment home equality is confirmed on the real service
    host.
21. **Section C L5 service-side candidate acquisition mode** —
    owner: service owner. Literal `candidate-<request_digest>`
    lineage naming for the producer.
22. **Section C I1/I2 notes** — owner: Windows lane (I1: note
    fail-closed replay-error behaviour on very fragmented streams;
    I2: operator semantics only, optional monotonic counter).
23. **Section A M2/M3/M4/M5/I1** — owners as listed in §1 (Windows
    lane; holder of retained sidecars; design owner for I1).
    Retained legacy Python sidecars must be migrated (legacy
    decode → canonical re-encode, by provenance, never by trial
    decode) before native consumption; no new legacy bytes may be
    produced.
24. **Section B M3/M4/M5, I1/I2/I3** — owners as listed in §1
    (Controller commit-semantics owner; next touch; service owner;
    Windows lane). Includes wiring `BeginStep` per Step at startup
    if bounded startup is wanted, and the mid-Timer marker-after
    race note.
25. **P1P3 M1/M2/M3, R1/R2, L2/L4** — owners as listed in §1 (next
    Python mirror worker; report author/coordinator; Windows lane
    for Common-length recording and unicode-case noting).
26. **P2P4 M2/M4/M5/M6/M7/M8** — owners as listed in §1 (Windows
    lane for diagnostics/probes/notes; next Python worker for
    M4/M5). M9 closed as acceptable.
27. **Everything else from ROUND14/ROUND16 as previously recorded**
    (installer/monitor/operator/Observe/ceremony/freeze/review/
    certificate/Live/Telegram/push gates above; legacy sidecars;
    the ROUND14 Task 15 documentation-only points and the
    state-vectors generator / final-review signature items remain
    as recorded in MEMORY, untouched by this round).

## 10. Handoff pointer

The next-machine handoff is
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND17.md`
(written by this task, local tree only, NOT pushed). It restates the
base, the per-section status, the pending/blocked list above with
owners, the Windows-lane execution order, and the exact user
confirmations still needed (push first). This review and that
handoff are the final Task D deliverables; there is no further
Linux-side implementation in this task.
