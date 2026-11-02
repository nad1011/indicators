# ROUND29 final tree hash — AUTHORITATIVE

Date: 2026-11-02 (Asia/Bangkok). Tree: `~/workspace/az03/f6c64e1/`
(base remote head `f6c64e1`, branch `feature/az03-native-mql5`).
Status: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. No push made.

## Final hash

- **SHA-256: `d29af0699f4e22db0e4ee28c09f9c5be3992791a8985bc1332afca351ac9c978`**
- **Files covered by the hash: 1555** (non-cache files in the tree
  at the time of computation, after the last content write).
- This note itself is excluded from its own hash (as in
  ROUND20/23/25/27), so the hash stays valid when this note's prose
  is corrected. With this note included, the tree holds 1556
  non-cache files; the hash-covered count remains 1555.
- No pre-final hash is quoted anywhere in this round's Task D
  deliverables: the review and return-status JSON deliberately do
  not embed a hash value (per the ROUND14 NOT-FINAL precedent, a
  hash computed before the last write cannot cover the last
  write), so there is no NOT-FINAL hash in this round to confuse
  with this authoritative value. **This hash
  (`d29af069…`) is the authoritative final hash.** It was
  recomputed AFTER the last content write (the review, the
  return-status JSON, and the ROUND30 handoff) and covers them.
  Do not embed the final hash inside any other hashed document.

## Method (exact, reproducible)

Walk the tree sorted by relative POSIX path; exclude directories
`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.tmp`, `.git`;
skip symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`, and
`*.muse-github-snapshot-sync.json*` files; exclude this note itself
(`docs/handoffs/2026-10-28-az03-native/continuation/round29-final-tree-hash.md`);
for each remaining file, feed relpath + `0x00` + SHA-256(file bytes)
+ newline into a running SHA-256.

## State at hash time

- `data/processed/nas100.sqlite` byte-identical to the baseline
  (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`);
  no `-wal`/`-shm` sidecars present. Task D's runs did not mutate
  the fixture, so no restoration was performed or needed (verified
  observation, not a claimed restoration). The hash covers the
  unmutated fixture.
- Registry: controller 401, clock_integration 97, total 3783
  (predictions until Windows re-runs them; see
  `round29-taskd-review.md` §1).
- The tree has no `.git` metadata, so scope cannot be diff-proven
  from this hash alone — the push-time remote diff against base
  `f6c64e1` remains owed, and the push decision itself is
  OUTSTANDING (no ROUND29 push pre-authorization exists).
- Cache noise (`.pytest_cache`, `.ruff_cache`, `__pycache__`) is
  excluded from this hash; its presence in the tree is not a
  deliverable and must not be included in any push selection.
