# ROUND19 — local storage cleanup

User requested cleanup after observing roughly175GB in the repository.
Inventory found about116GiB in the native worktree's ignored `.tmp`, plus
60.47GiB of frozen research reports. Within `.tmp`, executable copies alone
accounted for105.03GiB of logical file sizes: terminal64.exe54.70GiB,
MetaEditor64.exe48.11GiB, metatester64.exe1.76GiB, plus small snapshots.
These are repeated local test tools, not source code or Git history.

SHA256-identical immutable executable snapshots were consolidated using NTFS
hardlinks. Eligible paths were restricted to test `compile-portable` compiler
copies, `toolchain` terminal snapshots and dedicated demo-tool backups under
the worktree's `.tmp`. Production installations and the reusable private demo
runtime were excluded. The final pass consolidated788 files; earlier passes
also consolidated duplicates. Eighteen protected/read-only files were left
untouched. No ACL or read-only flag was changed to force cleanup.

Each replaced path retains identical bytes and its original name. A pool of
unique tool bytes lives in `.tmp/az03-test-tool-pool`; it and the linked frozen
tool snapshots must be treated as immutable. Future runners must copy these
into a fresh writable destination rather than overwrite a frozen snapshot.
No symlink/junction, provenance rewrite, hash substitution, or evidence pruning
was used. The pool is local tooling, not a release artifact.

After cleanup:

| Measurement | Result |
|---|---:|
| Whole repository, counting each NTFS file identity once |78.60GiB|
| Native worktree, counting each file identity once |16.85GiB|
| Frozen reports, retained |60.47GiB|
| Apparent total if every hardlink path is counted separately |178.06GiB|
| Duplicate logical bytes shared through hardlinks |99.46GiB|
| C: free space at completion |109.6GB decimal|

The unique-file measurement sums file sizes; it is not adjusted for NTFS
compression or cluster allocation. Explorer's logical **Size** may still show
the large apparent total because it counts each hardlink path. Disk space
actually available is recovered; this is not a deletion of historical reports.

Post-cleanup: all20 current invocation provenance records were independently
revalidated. The same16 accept (14 ordinary registry passes, expected RED,
standalone P4); the same4 failed suites reject. The three timed-out suites have
no accepted proof. All93 native source files still match the compile snapshot.
The private demo tools match their original backups. Native failures therefore
remain visible and unchanged by cleanup.

Source, market data, frozen studies, raw logs, private bindings, account state,
SL/TP and installed MT5 files were not deleted. Automatic approval review
rejected the proposed generated-cache deletion with `blocked by policy` and
provided no additional reason. That deletion did not execute; caches remain.

Detailed inventories, hash checks, cleanup plan/result and raw evidence remain
local under `.tmp/round19-validation`; they are not pushed as private data.
