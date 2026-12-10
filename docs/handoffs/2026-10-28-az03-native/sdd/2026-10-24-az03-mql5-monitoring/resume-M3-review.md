# M3 scoped independent review — 2026-10-28

Reviewed the exact resume brief, report and review diff, then the current installer,
decision helper and named installer tests at HEAD `42253b48bc3fcad63cc54fd01707f12eb3431951`
plus the uncommitted M3 changes. Read the monitoring ledger's Task14 interface
ruling. No source, index or HEAD changes; this review file is the only deliverable.

## Findings, in priority order

1. **P1 — Validate every ownership evidence and lock leaf against reparses.**
   `scripts/install_az03_native_monitor.ps1:42` reads JSON without calling
   `Assert-LocalPath`. At lines 82–96 only `OwnershipHome` itself is validated;
   its `config.json`, `migration-handoff.json` and `ownership.lock` children
   are subsequently followed directly. An ordinary local parent directory
   therefore does not enforce the promised no-reparse boundary for the very
   evidence authorizing shortcut replacement. The native migration files and
   supplied binding path already receive explicit validation, making this an
   inconsistent gap in the current implementation.

   **Actual reproduction:** for each of those three leaf names separately,
   place a file symlink at the expected path targeting another file outside
   the ownership home, with otherwise valid temporary fixture evidence. The
   actual Windows PowerShell installer returned `0` and created `installed`
   in all three cases. The lock case also proves `File.Open` follows the
   linked leaf rather than refusing it; `FileShare.None` provides exclusivity
   on the target but does not validate that it is the canonical local lock.
   This does not demonstrate an interrupted trading process or an existing
   Task14 lock bypass: Task14's producer remains pending.

   Validate the canonical owner/handoff/lock leaf paths before reading/opening
   them, including the reread boundary, and add actual temporary-root refusal
   cases. Preserve the exclusive lock and owner reread.

2. **P2 — Require an integer owner generation before the positive check.**
   `scripts/install_az03_native_monitor.ps1:104` checks only
   `$native.owner_generation -lt 1`. PowerShell's coercing comparison accepts
   malformed JSON values instead of enforcing the declared positive generation
   contract. With valid fixture checksum and other evidence, each of JSON
   `"not-a-generation"`, `1.5`, and `true` returned `0` and installed files
   through the actual PowerShell installer. The string comparison is lexical;
   the fraction and boolean also pass the current test. These are not valid
   monotonic owner generation identifiers.

   Require a scalar JSON integer of the supported positive range, rejecting
   booleans, strings, fractions and containers before comparison. Add actual
   installer rejection cases for those malformed values; retain a valid
   positive-integer success case.

## Verification and accepted boundaries

- Named suites rerun: `tests/test_az03_native_monitor_install.py` and
  `tests/test_az03_native_monitor_install_windows.py`: **9 passed in 2.80s**.
  They pass despite both defects above, so they need the targeted refusal
  cases rather than a broader suite rerun to expose these defects.
- The extra reproductions used only temporary roots, real Windows `.lnk`
  creation and explicit resolved Python paths. No native terminal, account,
  production installation or running process was changed. Temporary fixture
  installers started/stopped no processes.
- An apply with an apostrophe and square brackets in the temporary path also
  returned `0`. Generated PowerShell arguments use single-quoted literals
  with apostrophes doubled; no shell interpolation defect was found in the
  reviewed launcher construction. The launcher itself was not executed.
- Preview is a no-write path. The generated config selects only the four
  binding fields. Backups are created for existing config/launcher/shortcut;
  the installer starts/stops no process and refuses every occupied TCP port.
- The conservative occupied-port ruling is accepted: proving/stopping the old
  owned web process with no active command belongs to Task14. Its absence
  from standalone M3 is not a finding. Likewise, the pending Task14 producer
  for the committed Observe marker/shared lock and parent documentation append
  are acknowledged integration work, not additional defects in this review.
  No real cutover, production installation, or release certification is claimed.
- The pure decision helper correctly no longer claims writes or a successful
  apply. It is not evidence that the actual installer enforces all gates.

## Verdicts

**Spec compliance: FAIL, targeted fixes required.** The implementation follows
the agreed standalone/Task14 ownership split, but its no-reparse ownership
boundary and positive generation gate currently accept invalid inputs.

**Code quality: FAIL, targeted fixes required.** Real PowerShell/shortcut tests
are useful and pass; add strict evidence type validation and the missing
ownership-leaf refusal cases before accepting M3. No unrelated implementation
or future migration redesign is requested.
