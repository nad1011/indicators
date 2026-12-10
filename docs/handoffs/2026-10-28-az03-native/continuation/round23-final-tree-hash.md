# ROUND23 final tree hash (recomputed, post-write)

- Tree: `~/workspace/az03/1e3f488/` (local tree only, base
  `1e3f488cc2b3c7a165dab8d3dce80baffd56d52e`; no push authorized or made
  by Task D).
- Status at this hash: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`
  (ROUND23 Task D review decision; neither this status nor any earlier
  status means release-ready).
- **Recomputed SHA-256 (post-write): `6ebacbf732ecab25a4946bde868288d1fa0ab5f85408d463c7e01791a900b7bb`**
- **File count: 1520.**
- **This recomputed hash SUPERSEDES the hash quoted inside
  `continuation/round23-return-status.json`** (`de9edd95aaa3f4ce3333106a1e35e2d67336391a34d97ca8991bad8a122ad36f`,
  1517 files, labeled NOT-FINAL). ROUND14 precedent: the JSON-quoted hash
  was computed before the JSON write and was superseded on recompute.
  The same applies here: the JSON-quoted hash was computed before the
  three Task D deliverables (review, return-status JSON, ROUND24 handoff)
  were written, so it does not cover them. The hash in this note was
  computed AFTER those three files were written and verified (JSON
  validated with `python3 -m json.tool`), AFTER the test side-effect
  cleanup described below, and covers the final deliverables and the
  restored fixture.

## Method (exact, reproducible)

Walk the tree sorted by relative POSIX path; exclude directories
`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.tmp`, `.git`; skip
symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`, and
`*.muse-github-snapshot-sync.json*` files; and exclude this note itself
(`continuation/round23-final-tree-hash.md`) from its own hash, so the hash
is stable under edits to this note's prose. For each remaining file, feed
relpath + `0x00` + SHA-256(file bytes) + newline into a running SHA-256.
The result is the hash above. The script used is Task D scratch (outside
the tree, `~/workspace/az03/taskd-tmp/hash23.py`, not a deliverable).

## Self-reference note (stated plainly, not hidden)

This note itself is excluded from its own hash by the method above, so
the hash stays valid when this note's prose is corrected. **A document
inside the hashed set cannot contain the final hash**: that is why the
review and the return-status JSON quote only the NOT-FINAL pre-write
hash, and why this note is the single authoritative place for the final
hash. Do not embed this final hash inside any other hashed document.

## Test side-effect cleanup (disclosed, not hidden)

Task D's full-suite run mutated a tracked tree fixture:
`data/processed/nas100.sqlite` had its hash moved to
`e41714dc9ddd0cdbe658927943c6cb0a55282d4320dc5835abd5ad8f25a6443e`
(the known research-DB timestamp side effect; row counts unchanged).
That file was restored from the ROUND22 base tree copy
(`~/workspace/az03/7d9d882/data/processed/nas100.sqlite`) with `cp -p`,
verified byte-identical afterwards (SHA-256
`89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2`),
and the SQLite `-wal` / `-shm` sidecars were removed. The hash above was
computed AFTER that restore and removal, so it covers the restored
fixture, not the test-mutated one. This side-effect is a test-hygiene
issue, not a ROUND23 code change, and it does not affect any count,
disposition, or Python result in the Task D review (the mutated file is
a research fixture, not an AZ03 native source, test, or registry file).

## What this hash does and does not prove

- It proves the file set and bytes of this local tree at Task D
  completion, under the method above. It is NOT a commit hash, NOT a
  push receipt, and NOT Windows/MT5 proof. No push was made; the tree has
  no `.git` metadata, so scope cannot be diff-proven from this hash
  alone — the push-time remote diff against base `1e3f488` remains owed.
- Native cases on this tree state remain NOT RUN and compilation unproven
  here.
