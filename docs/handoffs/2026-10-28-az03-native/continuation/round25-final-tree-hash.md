# ROUND25 final tree hash — AUTHORITATIVE

Date: 2026-11-02 (Asia/Bangkok). Tree: `~/workspace/az03/f7b0490/`
(base remote head `f7b0490`, branch `feature/az03-native-mql5`).
Status: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. No push made.

## Final hash

- **SHA-256: `2eab91eae67f9c02b6c5f491d4250bbdd021952cacca7d74d79cfdc2dd8421f0`**
- **Files covered by the hash: 1530** (non-cache files in the tree
  at the time of computation, after the last content write).
- This note itself is excluded from its own hash (as in ROUND20/23),
  so the hash stays valid when this note's prose is corrected. With
  this note included, the tree holds 1531 non-cache files; the
  hash-covered count remains 1530.

## Method (exact, reproducible)

Walk the tree sorted by relative POSIX path; exclude directories
`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.tmp`, `.git`;
skip symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`, and
`*.muse-github-snapshot-sync.json*` files; exclude this note itself
(`docs/handoffs/2026-10-28-az03-native/continuation/round25-final-tree-hash.md`);
for each remaining file, feed relpath + `0x00` + SHA-256(file bytes)
+ newline into a running SHA-256.

## Hash history in this round (do not confuse them)

- Pre-write hash (computed after the sqlite restore, before Task D's
  deliverables were written): `88804063b6b7a3299c56c862b3f5cd385710bb33eb0a30e032e05660b430e8e0`,
  1527 files — labeled **NOT-FINAL** in `round25-taskd-review.md`
  and `round25-return-status.json`, per the ROUND14 precedent.
- **This hash (`2eab91ea…`) is the authoritative final hash.** It was
  recomputed AFTER the last content write (the review, the
  return-status JSON, and the ROUND26 handoff) and covers them. Do
  not quote the NOT-FINAL hash as the final hash; do not embed the
  final hash inside any other hashed document.

## State at hash time

- `data/processed/nas100.sqlite` restored byte-identical to the
  baseline (SHA-256
  `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`);
  no `-wal`/`-shm` sidecars present. The hash covers the restored
  fixture, not the test-mutated one.
- Registry: controller 344, clock_integration 97, total 3726
  (predictions until Windows re-runs them; see
  `round25-taskd-review.md` §1).
- The tree has no `.git` metadata, so scope cannot be diff-proven
  from this hash alone — the push-time remote diff against base
  `f7b0490` remains owed, and the push decision itself is
  OUTSTANDING (no ROUND25 push pre-authorization exists).
