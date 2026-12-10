# ROUND16 Task P1 + P3 — canonical artifact publication path bound and positive Timer fixture root decision

Date: 2026-10-31, Asia/Bangkok. Worker role: Priority 1 + Priority 3
implementer only. Repo: `nad1011/indicators`, branch
`feature/az03-native-mql5`, base `2c8e2909afedfbe9aaba58f49827a68fdd8e427a`.
Local tree: `~/workspace/az03/2c8e290/`. **No push was made.**
Live DISABLED, production Observe-only, migration Observe-only, Telegram
disabled, no production EA install/attach, no MT5 migration commit, no
cutover, no real Telegram send, no evaluation test trades, no deleting
halt/ledger, no resetting history/halt/locks, no weakening any guard
(600/300/3000 limits, 2000 ms agreement, production refusal
`release_producer_unavailable`, Tester-only EffectiveLive, trust pin
EMPTY, dormant activation reader verifies NO Ed25519 signature), no
fake/synthetic Observe evidence, no fabricated receipt/key/reviewer
identity, no self-approved trust, no changing proof/hash/nonce to
legitimise a source, no native approval inferred from Python/static
tests, no optimisation, no financial rerun, no Pine/frozen-data edits,
no gpt-6-astra, no private data in this report. **All native assertions
added here are NOT RUN on this Linux machine (no MT5/MetaEditor) and
must never be reported as passed; they are WINDOWS-PENDING.**

Status carried forward: CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.
This report covers P1 and P3 only. Coalesce reconstruction (the next
worker's task) was NOT touched, nor were producer replay logic,
controller logic, ceremony/export code, 1 GiB/record/batch limits, or
frozen reference bytes.

## 1. The bound definition (P1, both languages, same definition)

**Resolved physical path** — the string whose UTF16 length is bounded:

- Absolute home: the home itself, separators normalized to backslashes,
  trailing separator required.
- Relative (Common Files) home: `TerminalInfoString(TERMINAL_COMMONDATA_PATH)`
  + `"\Files\"` + the home, separators normalized to backslashes — the
  same construction `Services/Loop.mqh` already uses. This resolved
  string is used for the capacity check ONLY; actual I/O stays relative
  with `FILE_COMMON`. Production I/O was NOT switched to absolute paths.

**Units:** UTF16 code units. MQL `StringLen` counts UTF16 units and the
Python mirror counts `len(text.encode("utf-16-le")) // 2`, so a
supplementary character (astral plane) counts twice in both languages,
and a BMP character counts once. Code-point or UTF-8-byte counting
would wrongly accept a 259-unit path and is explicitly tested against
(see `test_codepoint_count_must_not_mask_a_259_unit_path`).

**Suffixes** (home must end with a separator, so these are exact):
batch `clock-proof/` + 71-char `v2-<64hex>.bin` = 83; artifact
`clock-proof/artifacts/` + 64-hex name = 86; head pointer
`clock-proof-head.bin` = 20. The artifact suffix (86) binds.

**Bound: 258 resolved UTF16 units for the longest destination.**
A 258-unit destination ACCEPTS; a 259-unit destination REFUSES, in both
languages, before any write. Native `AZOperatingProofPathCapacity`
changed 259 → 258; Python `proof_path_capacity` / `PATH_CAPACITY_UNITS`
were already 258 (the WIP state) and are now joined by the native side
plus the shared resolver.

**Relative-home rules (both languages, mirrored exactly):** a relative
home must end with a separator, must not be rooted (leading separator),
must not be drive-qualified (any `:`), and must not contain a `..`
segment — traversal refuses rather than being normalized away (the
resolved length would otherwise be ambiguous). Duplicate interior
separators collapse, matching Windows semantics. A relative home
without a Common root cannot resolve and refuses.

**Worked example (reporting Windows machine):** Common path 58 units.
Timer owner directory under the 43-char root is 108 relative units
(43 + 64-hex binding hash + separator), so resolved home = 173 and the
artifact destination = 259 → REFUSES. Under the P3 short root the owner
directory is 105 units, resolved home = 170, artifact destination =
256 → ACCEPTS (2 units of margin). This arithmetic is proven by Python
test `test_reporting_machine_arithmetic_long_refuses_short_accepts`
and by native cases `timer_short_root_home_fits_bound` /
`timer_original_home_bound_consistent` (NOT RUN).

## 2. What P1 enforces (native + Python)

Native (`mt5/Include/AZ03/OperatingClock.mqh`):

- `AZOperatingProofPathCapacity`: bound 259 → 258 (absolute homes).
- New `AZOperatingResolvedProofHome`: the resolver defined in §1.
- New `AZOperatingProofHomeCapacity`: resolve + bound, for absolute
  AND relative homes. This closes the reported skip: the Writer
  previously preflighted absolute homes only (`HomeIsAbsolute` guard
  at Begin/Commit), so relative production homes reached FileMove
  unchecked. The now-unused `HomeIsAbsolute` helper was removed.
- `CAZFileProofStore.Configure`: runs the resolved preflight for every
  home; on ANY failure (including a failed reconfigure) it clears
  `m_home` and `m_configured`, so no stale writable home survives.
  All read/write methods refuse with `operating_store_config` when
  unconfigured; `LatestHeadPresent` returns false when unconfigured.
- `CAZFileProofStore.PutBytesAtomic`: final name must be a plain
  basename; after a successful FileMove it verifies
  `FileIsExist(final_path, FILE_COMMON)` — FileMove reported success
  on build 6230 while silently publishing a truncated 63-hex name, so
  success alone is no longer trusted.
- `CAZFileProofStore.PutArtifact`: full 64-hex names only
  (`AZOperatingIsHex64` — a 63-hex name refuses, never shortens);
  input bytes must digest to the claimed SHA256 BEFORE any write (so a
  mismatched put can never poison a canonical name); a pre-existing
  file under the full name is accepted only when read-back digests to
  the same SHA256; after a new publish, read-back via `ReadArtifact`
  must succeed.
- `CAZFileProofStore.PutBatch`: full 71-char `v2-<64hex>.bin` names
  only; input bytes must digest to the embedded hash before writing;
  existing and newly published batches are read-back verified the
  same way.
- `CAZClockProofWriter.Configure`: requires a configured store, runs
  the resolved preflight for every home, and on failure clears store
  pointer, home, head and configured flag. `Begin`/`Commit` refuse
  when the store is unconfigured and run the resolved preflight for
  every home (not just absolute ones). Preflight still runs before any
  store write inside `CommitInner`, so a refused commit publishes
  nothing.
- `Services/Loop.mqh` was NOT edited: its own resolved absolute-home
  preflight (line ~373) automatically tightens to 258 through the
  shared helper. See §7 for the consequence this has for Loop fixtures.

Python (`src/az03_native/service_contracts.py`,
`src/az03_native/clock_producer.py`):

- New `resolve_proof_home` / `proof_home_capacity` / `utf16_units`
  (exact mirrors of the native resolver/preflight) and
  `tester_storage_root_valid` / `tester_storage_directory` (P3 mirror,
  §3). Python on-disk stores keep host-path behaviour outside the
  explicit Windows compatibility guard, per the ROUND15 review; the
  boundary in Python is the writer's home parameters.
- `ProofWriter.__init__` now accepts `relative_home` +
  `common_data_path` in addition to `absolute_home`, resolving and
  bound-checking relative homes the same way; passing both homes
  refuses. A refusal raises before the writer object escapes, so no
  failed configuration leaves a usable writer (Python has no
  reconfigure; true reconfigure invalidation is covered by native
  cases).
- `ProofWriter.commit` now canonically verifies publication: a
  pre-existing artifact whose bytes do not digest to its address
  refuses; a newly published artifact is read back and must digest to
  its address; a newly published batch is read back and must equal the
  wrapped bytes. Verification runs before the writer head advances or
  any pointer references the publication, so a failed verification
  leaves the head unadvanced (same discipline as the existing
  `fail_after` fault injection). Stores exposing no read method skip
  verification; every store in this tree exposes reads.
- `MemoryProofStore.put_artifact` and `DictStore.put_artifact` now
  refuse when a DIFFERENT payload already exists under an address
  (previously they silently overwrote), matching `FileProofStore`
  and the native store. Same-bytes re-put still succeeds.

## 3. The P3 decision (documented in code AND here)

**DECISION: option (b) — implement the reviewed tester-only
namespace change.** A second tester-only root, `AZ03-T/<32hex>/`
(40 characters), is accepted by `AZStorageDirectory` in the Tester
only, and ONLY the positive Timer block in `ClockIntegrationCases.mqh`
uses it (via the new `AZCITimerRoot()` helper). Every other fixture
block keeps the exact 43-character root.

**Justification.** With the exact 43-character root, the controller
owner directory is fixed at 108 relative characters (43 root + 64-hex
binding hash + separator). Whether its artifacts fit the 258-unit bound
then depends solely on the machine's Common path length: 58 units on
the reporting machine gives a 259-unit artifact destination, which must
refuse. No fixture-side change under option (a) can move that number —
the binding hash is always 64 hex, the root is fixed at 43, and the
directory layout is fixed by `AZStorageDirectory`. The short root saves
exactly 3 units (259 → 256 on the reporting machine, 2 units of
margin) while keeping the complete 32-hex nonce (validated character
by character, never shortened), strict isolation (distinct `AZ03-T/`
prefix that cannot collide with `AZ03-Native/` or `AZ03-Test/`, still
nonce-scoped and binding-hash-scoped), and unchanged production roots
(the non-Tester branch still requires exactly `AZ03-Native/`).

**Rejected alternative: option (a)** — keep the exact 43-character
root and write the positive Timer case against a home that fits with
that root. Rejected because no such home exists for the controller
Timer block on the reporting machine (see above), and a case that only
passes on machines with a Common path of at most 57 units is not a
reviewed positive case — it would fail again on the very machine that
reported the failure. The original overlimit home is kept as an
explicit rejection case (native
`timer_original_home_bound_consistent`, which evaluates to a refusal
on the reporting machine, plus the machine-independent exact-259
refusals in P1 and `timer_short_root_overlimit_still_refused`), never
silently bypassed.

**Fail-closed side effects, stated explicitly:**

- Controller `EffectiveLive` and `InstallActivationEvidence` still
  require the `AZ03-Test/` prefix, so under the short root Live is
  impossible and activation install is refused — strictly safer. The
  Timer block asserts Observe adoption only, so it is unaffected.
  `Controller.mqh` was NOT touched.
- The Timer block's four root uses were switched consistently
  (`AZStorageDirectory`, `controller.Init`, `restarted.Init`,
  `wowner`/`wjournal` reopen); `AZControllerFixture` uses no root and
  `Telemetry`/`ServiceInputs` derive from the owner directory, so the
  block stays internally consistent.
- **OPEN LIMIT for the reviewer:** `Loop.mqh`/`Credentials.mqh`
  reconstruct a root from a home by fixed offsets assuming the
  43-character form. They are NOT used by the Timer block, and the
  short root must not be used with them until they parse segments
  instead of offsets. Those files were NOT touched (out of P1+P3
  scope).

**Positive-case fit ceiling:** the Timer block under the short root
fits while the machine's Common path is at most 60 units (reporting
machine: 58). Beyond that it must refuse, fail-closed, like any
overlimit home. This ceiling is stated in the native case comment.

## 4. Files changed (complete list; nothing else touched)

| File | Change |
| --- | --- |
| `mt5/Include/AZ03/OperatingClock.mqh` | 259 → 258 bound; `AZOperatingResolvedProofHome`, `AZOperatingProofHomeCapacity`; store configured-flag, resolved preflight, failed-Configure invalidation, basename + post-move canonical checks, full-name + digest + read-back verification in PutArtifact/PutBatch; writer Configure/Begin/Commit resolved preflight + invalidation; `HomeIsAbsolute` removed as unused |
| `mt5/Include/AZ03/Ownership.mqh` | Tester-only short root `AZ03-T/<32hex>/` accepted alongside the 43-char root; production branch unchanged; full P3 decision comment at the decision point |
| `mt5/Tests/AZ03/ClockProducerCases.mqh` | P1 helpers (`AZPathPadAbsolute`, `AZPathPadRelative`) + 14 new asserts (NOT RUN) |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` | `AZCITimerRoot()` helper; Timer block switched to the short root (4 sites); 4 new P3 asserts (NOT RUN) |
| `mt5/Tests/AZ03/suites.json` | clock_producer 60 → 74; clock_integration 49 → 53; total 3586 → 3604 (see §6) |
| `src/az03_native/service_contracts.py` | `utf16_units`, `resolve_proof_home`, `proof_home_capacity`, `tester_storage_root_valid`, `tester_storage_directory`; `MemoryProofStore.put_artifact` refuses different-bytes overwrite |
| `src/az03_native/clock_producer.py` | `ProofWriter` relative-home parameters + preflight; commit canonical verification; `DictStore.put_artifact` refuses different-bytes overwrite |
| `tests/test_az03_native_path_bound_p1p3.py` | NEW: 19 Python tests (all pass; §5) |
| `docs/handoffs/2026-10-28-az03-native/continuation/round16-taskP1P3-path-report.md` | This report (the deliverable) |

NOT touched (deliberately): coalesce reconstruction in
`Services/ClockProducer.mqh` (next worker's task); `Controller.mqh`;
ceremony/export code; `Loop.mqh`/`Credentials.mqh`; any guard; 1 GiB /
record / batch limits; frozen reference bytes; `suites.json` entries
other than the two clock suites above.

## 5. Tests added and run (Python, run by this worker)

New file `tests/test_az03_native_path_bound_p1p3.py` — 19 tests, all
PASS on this machine (Python 3.12.3, `python3 -m pytest
tests/test_az03_native_path_bound_p1p3.py -q` → `19 passed`):

- P1 bound: `test_absolute_258_accepts_and_259_refuses`,
  `test_unicode_bmp_counts_one_unit`,
  `test_unicode_supplementary_counts_two_units`,
  `test_codepoint_count_must_not_mask_a_259_unit_path`,
  `test_relative_resolution_exact_string`,
  `test_relative_258_accepts_and_259_refuses`,
  `test_relative_traversal_rooted_drive_and_separator_refuse`,
  `test_no_publication_on_absolute_refusal`,
  `test_no_publication_on_relative_refusal`,
  `test_failed_commit_writes_nothing`,
  `test_failed_construction_leaves_no_writer_and_store_stays_usable`,
  `test_canonical_publication_uses_full_names_only`,
  `test_canonical_readback_failure_blocks_head_advance`,
  `test_existing_artifact_mismatch_refuses`.
- P3 decision: `test_short_root_valid_and_nonce_intact`,
  `test_short_root_malformed_refused`,
  `test_production_root_is_not_a_tester_root`,
  `test_reporting_machine_arithmetic_long_refuses_short_accepts`,
  `test_short_root_overlimit_still_refused`.

Native cases added (NOT RUN — Windows-pending, never PASS):

- Producer suite (+14): `path_bound_absolute_258_accepted`,
  `path_bound_absolute_259_refused`,
  `path_bound_unicode_258_accepted` (astral pair via
  `ShortArrayToString`, 2 units),
  `path_bound_unicode_259_refused`,
  `path_bound_relative_258_accepted`,
  `path_bound_relative_259_refused` (both padded to exact resolved
  lengths via `AZPathPadRelative`, so they are exact on any machine),
  `path_bound_relative_traversal_refused`,
  `path_bound_relative_rooted_refused`,
  `path_bound_store_failed_reconfigure_invalidates`,
  `path_bound_writer_failed_reconfigure_invalidates`,
  `path_bound_writer_relative_overlimit_refused`,
  `path_bound_canonical_publication_verified` (full 64-hex exists,
  63-hex truncation absent, read-back bytes equal),
  `path_bound_truncated_names_refused` (63-hex artifact, 70-char batch),
  `path_bound_existing_artifact_mismatch_refused`.
- Integration suite (+4): `timer_short_root_home_fits_bound`,
  `timer_original_home_bound_consistent`,
  `timer_short_root_overlimit_still_refused`,
  `timer_short_root_malformed_refused_long_root_kept`.
- The Timer block's existing asserts
  (`timer_replays_producer_frame`, `repeat_frame_idempotent`,
  `restart_requires_new_pair_and_preserves_mapping`,
  `checkpoint_commit_before_feed_watermark`) are unchanged in name
  and count; only their root changed to the short root.

Focused Python runs on the changed closure (commands exact):

- `python3 -m pytest tests/test_az03_native_path_bound_p1p3.py
  tests/test_az03_native_clock_producer.py
  tests/test_az03_native_clock_producer_extra.py
  tests/test_az03_native_service_contracts.py
  tests/test_az03_raw_v2_codec.py
  tests/test_az03_native_clock_adoption.py
  tests/test_az03_native_replay.py
  tests/test_az03_native_controller.py
  tests/test_az03_native_observe_writer.py
  tests/test_az03_native_operating_certification.py -q`
  → **191 passed, 5 skipped, 3 failed.** The 3 failures are the
  pre-existing, environmental PowerShell-missing failures in
  `test_az03_native_service_contracts.py` (provisioner tests shell out
  to `powershell`, absent on Linux); they failed identically at
  baseline BEFORE any edit by this worker and are unrelated to path
  work.

Note on the "63 focused path tests" from the WIP: no 63-test path file
exists in the 2c8e290 tree. A full-tree search for
`proof_path_capacity` / `PATH_CAPACITY` finds only the WIP helper
itself, one existing capacity test
(`test_az03_native_clock_producer.py::test_wrapped_size_preflight`)
and the pre-existing boundary test
(`test_az03_raw_v2_codec.py::test_direct_proof_path_utf16_budget`).
The WIP's 63 tests were evidently Windows-local and never committed;
they cannot be re-run from this tree, so they are NOT claimed here.
What is claimed is the focused run above on this closure, including
the 19 new tests and the two pre-existing boundary tests, all passing
except the 3 PowerShell failures.

Full native-file sweep (for triage only, not a pass claim):
`python3 -m pytest` over all `tests/test_az03_native_*.py` plus
`tests/test_az03_raw_v2_codec.py` (excluding
`test_az03_native_send_exclusion.py`, which cannot even be collected
here: `ModuleNotFoundError: No module named 'backtesting'`) →
**816 passed, 31 skipped, 87 failed, 22 errors.** Triage: ZERO
failures in any file this worker touched, except the PowerShell ones
above (service_contracts 3; runner 10, also `powershell`-missing, in a
file this worker did not touch). The other failures sit in files this
worker never modified (migration, observe, certificate, monitor,
compare, trust_record, installer, stage2/3/4, telemetry, control_pack,
h1, reference, strategy, order_block, state, ifvg, execution,
contracts, broker_sessions) and none of those files imports
`MemoryProofStore`/`DictStore` (checked by grep); sampled reasons
(migration-input expectations, certificate wiring, missing
`powershell`/`backtesting`) do not involve path/store code. No
before/after comparison for the full set is possible from this tree
(no git metadata; Task 1 ran no full set), so these 87/22 are reported
as un-triaged-beyond-coupling, NOT as pre-existing proof and NOT as
regressions. The Windows full-Python figure (2880/22) belongs to the
base source snapshot only and is NOT inherited as validation of this
closure.

Environment note: during triage, `/tmp` (512 MB tmpfs) filled with
stale `pytest-of-root` directories from repeated sweeps and caused
transient `OSError: No space left on device` failures in 3 store
tests; those pass standalone and in the redirected-TMPDIR sweep, so
they were disk artifacts, not regressions. Stale pytest tmp dirs were
removed; no other `/tmp` files were touched.

## 6. Native recount (mechanical, straight-line)

Method: count literal `AZAssert(` occurrences per Cases file (the
header convention: straight-line asserts only, no assert inside any
loop or helper), plus the single common runtime-build assertion per
suite established in ROUND15.

| Suite | Before (occurrences + runtime) | After (occurrences + runtime) | Delta |
| --- | --- | --- | --- |
| clock_producer | 59 + 1 = 60 | 73 + 1 = 74 | +14 |
| clock_integration | 48 + 1 = 49 | 52 + 1 = 53 | +4 |
| clock_provisioning | 60 + 1 = 61 | 60 + 1 = 61 | 0 |
| **suites.json total** | **3586** | **3604** | **+18** |

The old ROUND14 "49/58" shorthand was NOT re-applied; the base
61/60/49 registry was already correct and only the two suites above
changed, by exactly the new asserts listed in §5. The Timer-block
root switch itself adds zero asserts.

## 7. Open decisions and consequences left for the reviewer

1. **Loop operating fixtures on Common ≥ 58 machines (consequence of
   the mandated bound, NOT a new bug in this change).** The services
   suite includes `AZOperatingLoopCases` (via `AZServiceCases` →
   `AZServiceRuntimeCases`), whose producer home is a 43-root owner
   directory (108 units → 259-unit artifact destination on the
   reporting machine). Loop's own resolved preflight
   (`Loop.mqh` ~line 373, now 258) and `ConfigureProducer`'s
   `store.Configure` will both refuse there, so those Step cases will
   fail on the reporting machine where they passed 348/0 at baseline
   (when relative homes skipped the preflight and FileOpen writes
   could pass silently — note the writer/FileMove path in those same
   cases carried the same truncation defect). This worker did NOT
   switch Loop fixtures to the short root: that is a services-fixture
   decision with wide blast radius (`CAZServiceProducer` feeds
   delivery/runtime suites too) and belongs to the reviewer/services
   owner — either apply the same P3 pattern there, or run those cases
   on a machine with a Common path of at most 57 units. The bound
   itself must NOT be loosened to make them pass.
2. **Controller `clock_recovery_timer_accepts_operating_frame`.**
   Already failing (one of the controller 7); its Timer replay path
   configures a proof store on a 43-root owner directory, so on a
   Common ≥ 58 machine it will now refuse with
   `operating_path_capacity` instead of failing downstream. It stays
   with the controller worker; the same P3-style decision would apply
   if that worker wants it green on this machine.
3. **Short-root reuse outside the Timer block** (§3 open limit):
   Loop/Credentials fixed-offset root reconstruction assumes the
   43-character form. Do not reuse the short root there until they
   parse segments.
4. **Positive-case fit ceiling** (§3): Timer block fits while Common
   ≤ 60 units; Loop/service 43-root publication fits only while Common
   ≤ 57 units. The Windows lane should record its Common path length
   in evidence (resolved home + suffix arithmetic, not an assumed
   username length) when reporting these suites.
5. **Native compilation and execution are entirely unproven here.**
   MQL edits were re-read for syntax (balanced braces, existing
   call-site shapes, `ShortArrayToString` for the astral pair) but
   there is no MetaEditor on this machine; the Windows lane must
   compile first and treat any compile error as a blocker for these
   cases, not as a test failure to work around.
6. **The 63-test WIP set** (§5) is not in the tree and is not claimed.

## 8. Ruff result (scoped, project config)

Project config exists in this tree (`pyproject.toml`: line-length
100, target py312, lint select E,F,I,UP,B). Command:
`python3 -m ruff check src/az03_native/service_contracts.py
src/az03_native/clock_producer.py
tests/test_az03_native_path_bound_p1p3.py` (ruff 0.17.3) →
**All checks passed!** Two initial import-order findings in the new
test file (one fixed by `ruff check --fix`, one unused import removed
by hand) are resolved; no findings remain on any touched Python file.
No project-Ruff claim is made for files this worker did not touch.

## 9. Secret scan (every file touched)

Pattern scan over all files in §4 (plus this report) for private-key
headers, GitHub/secret token formats, and non-empty non-placeholder
token/password/secret assignments: **CLEAN.** No private-key headers,
no token-format hits, no real credentials. Fixture values are
synthetic (nonces, binding hashes, `delivery-fixture` bindings);
the only `SECRET`-looking strings in touched files are pre-existing
redacted/harness placeholders in files this worker did not author
(e.g. `bot123:SECRET` in ServiceCases test data, untouched). No private
binding, journal/ledger content, account data, credential, key, binary
or local `.tmp` output is in this report or in the changed files.
