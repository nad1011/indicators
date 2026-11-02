# ROUND27 final tree hash — AUTHORITATIVE

Date: 2026-11-02 (Asia/Bangkok). Tree: `~/workspace/az03/3f5c321b/`
(base remote head `3f5c321b`, parent `cb11d424`, branch
`feature/az03-native-mql5`). Status:
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. No push made.

## Final hash

- **SHA-256: `05431157dc39b68ddf3bd5f590427b0607b7a9e78e30fb33cfe586f2525a6ea2`**
- **Files covered by the hash: 1539** (non-cache files in the tree
  at the time of computation, after the last content write).
- This note itself is excluded from its own hash (as in
  ROUND20/23/25), so the hash stays valid when this note's prose
  is corrected. With this note included, the tree holds 1540
  non-cache files; the hash-covered count remains 1539.
- No pre-final hash is quoted anywhere in this round's Task D
  deliverables: the review and return-status JSON deliberately do
  not embed a hash value (per the ROUND14 NOT-FINAL precedent, a
  hash computed before the last write cannot cover the last
  write), so there is no NOT-FINAL hash in this round to confuse
  with this authoritative value. **This hash
  (`05431157…`) is the authoritative final hash.** It was
  recomputed AFTER the last content write (the review, the
  return-status JSON, and the ROUND28 handoff) and covers them.
  Do not embed the final hash inside any other hashed document.

## Method (exact, reproducible)

Walk the tree sorted by relative POSIX path; exclude directories
`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.tmp`, `.git`;
skip symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`, and
`*.muse-github-snapshot-sync.json*` files; exclude this note itself
(`docs/handoffs/2026-10-28-az03-native/continuation/round27-final-tree-hash.md`);
for each remaining file, feed relpath + `0x00` + SHA-256(file bytes)
+ newline into a running SHA-256.

## State at hash time

- `data/processed/nas100.sqlite` restored byte-identical to the
  baseline (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`);
  no `-wal`/`-shm` sidecars present. The hash covers the restored
  fixture, not the test-mutated one.
- Registry: controller 344, clock_integration 97, total 3726
  (predictions until Windows re-runs them; see
  `round27-taskd-review.md` §1).
- The tree has no `.git` metadata, so scope cannot be diff-proven
  from this hash alone — the push-time remote diff against base
  `3f5c321b` remains owed, and the push decision itself is
  OUTSTANDING (no ROUND27 push pre-authorization exists).
- Scratch package files (class (b) in the Task D review §8.2)
  are included in this tree hash because they are files in the
  tree; inclusion in the hash is NOT inclusion in a push
  selection — any future push manifest must EXCLUDE them.
