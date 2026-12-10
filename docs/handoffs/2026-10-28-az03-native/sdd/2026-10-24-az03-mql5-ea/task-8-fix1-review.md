# Task 8 fix round 1 rereview

## Finding verdicts

- **I1 — Default tests require ignored workstation artifacts: ADDRESSED.** `tests/test_az03_native_replay.py:12` adds a fixture that skips the prepared-input integration tests unless `AZ03_REPLAY_INTEGRATION=1`; `tests/test_az03_native_replay.py:29` reports the specific missing prepared input paths when opted in without artifacts. Only the three artifact-dependent tests receive that fixture, at lines 34, 63, and 74. Their historical/frozen assertions are unchanged. The self-contained codec test at line 91 and the unchanged comparator tests remain in the default run.

## New breakage in the fix diff

- **None.** The complete `a5f32f3..a9d970a` diff changes one test file by 26 insertions. The separate environment flag controls offline prepared-input tests; the fixture invokes neither native tests nor terminal operations. Explicit integration still exercises the original assertions when the prepared inputs exist.

## Checks and evidence

- Read the scoped rereview instructions, original Task 8 brief, appended fix report, and complete supplied fix diff once. No test suite, native test, Git command, or source/index/HEAD mutation was performed during rereview.
- Inspected `.tmp/task8-fix1-portability.py`: its projection copies the named tracked source/test/config/CLI/codec files into an OS temporary directory, sets `PYTHONPATH` to that projection, removes both integration flags by default, and asserts no `.tmp` input directory exists. The decisive RED includes the tracked comparator CLI; the separately disclosed earlier incomplete-projection experiment was not used as the decisive failure evidence.
- Read `.tmp/task8-evidence/fix1-red.txt` and `fix1-red.json`: exactly 3 failed/18 passed, exit 1, with missing raw manifest, quality map, and frozen manifest paths. Metadata records no ignored artifacts and an unset offline integration flag.
- Read `.tmp/task8-evidence/fix1-green.txt` and `fix1-green.json`: 18 passed/3 skipped, exit 0, without ignored artifacts. All three skip reasons name `AZ03_REPLAY_INTEGRATION=1`.
- Read `.tmp/task8-evidence/fix1-missing-optin.txt` and corresponding metadata: 18 passed/3 skipped, exit 0, with the offline flag set and ignored artifacts absent. Skip reasons explicitly list missing prepared input paths.
- Independently hashed the current changed test file: `4faf7545d8f70ae5bbaba903fe323e1ac4223b00861c6cebbb9d8eab6eb0e5cd`. It matches both GREEN projection records; the retained RED record binds different pre-fix test bytes. This confirms the retained passing portability evidence corresponds to the reviewed fix.
- Read `.tmp/task8-evidence/fix1-covering-default.txt`: worktree default coverage has 18 passed/3 skipped. Read `.tmp/task8-evidence/fix1-prepared-integration.txt`: explicitly selected prepared historical/frozen tests have 3 passed/1 deselected. The retained outputs contain no test warnings. These existing runs answer the scoped portability and integration-preservation questions; no rerun was needed.

## Out-of-scope observations

- M1 and M2 from `task-8-review.md` remain deferred by the controller. The comparator malformed-row behavior and early runner rejection handling were not changed or rereviewed in this fix round.
- Accepted native provenance remains the separate unmet Task 8 acceptance prerequisite. This test-only fix and its Python results do not accept the prior metadata-rejected native invocation.

## Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.** I1 is closed.

**Code quality: Approved for the reviewed scope**, with the previously deferred minor findings retained.

**Task 8 acceptance: BLOCKED on accepted guarded native provenance**, independently of this approved fix.
