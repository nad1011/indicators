# ROUND20 final tree hash (recomputed, post-write)

- Tree: `~/workspace/az03/d4f497c/` (local tree only, base `d4f497c`; no push authorized or made).
- Status at this hash: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING` (ROUND20 Task D review decision;
  neither this status nor any earlier status means release-ready).
- **Recomputed SHA-256 (post-write): `ab696bba2f85f2f62b2e7817ddf69045c2d166145d7c766f216ee56e6759acdd`**
- **File count: 1502.**
- **This recomputed hash SUPERSEDES the hash quoted inside
  `continuation/round20-return-status.json`** (`186f91c7c4fd399b0243b327999cae03a1b894e74c1051a9a706c75ec91ab387`,
  1499 files, labeled NOT-FINAL). ROUND14 precedent: the JSON-quoted hash was computed before the JSON
  write and was superseded on recompute. The same applies here: the JSON-quoted hash was computed before
  the three Task D deliverables (review, return-status JSON, ROUND21 handoff) were written, so it does not
  cover them. The hash in this note was computed AFTER those three files were written and verified
  (JSON validated with `python3 -m json.tool`, including a final wording edit to the JSON), AFTER the
  test side-effect cleanup described below, and AFTER the review's own disclosure paragraph about that
  cleanup was added, so it covers the final deliverables and the restored fixture.

## Method (exact, reproducible)

Walk the tree sorted by relative POSIX path; exclude directories `__pycache__`, `.pytest_cache`,
`.ruff_cache`, `.tmp`, `.git`; skip symlinks, `*.pyc`, `*.sqlite-wal`, `*.sqlite-shm`, and
`*.muse-github-snapshot-sync.json*` files; and exclude this note itself
(`continuation/round20-final-tree-hash.md`) from its own hash, so the hash is stable under edits to
this note's prose. For each remaining file, feed relpath + `0x00` + SHA-256(file bytes) + newline into
a running SHA-256. The result is the hash above. The script used is Task D scratch (outside the tree,
not a deliverable).

## Self-reference note (stated plainly, not hidden)

This note itself is excluded from its own hash by the method above, so the hash stays valid when this
note's prose is corrected.

## Test side-effect cleanup (disclosed, not hidden)

Task D's own full-suite run mutated a tracked tree fixture: `data/processed/nas100.sqlite` had its
`runs[].created_at` timestamps rewritten to 2026-10-31T21:37:56 / 21:37:59 UTC (during the Task D full
run; every other row and table was byte-identical in logical content). That file was restored from the
baseline source copy (`~/workspace/az03/5e67416/data/processed/nas100.sqlite`, the tree this ROUND20
tree was copied from) with `cp -p`, verified byte-identical afterwards
(SHA-256 `89660043f2082f7c917bf3acbd245cc1bc69f049d28b603533922510c5a096b2` on both copies, mtime
restored to 2026-10-31 16:32), and the SQLite `-wal` / `-shm` sidecars left by inspection were removed.
The hash above was computed AFTER that restore and removal, so it covers the restored fixture, not the
test-mutated one. Lesson carried to ROUND21: full-suite runs must be treated as potentially mutating
this fixture — re-verify `data/processed/nas100.sqlite` bytes after any full run, or run the suite
against a scratch copy of the tree. This side-effect is a test-hygiene issue, not a ROUND20 code change,
and it does not affect any count, disposition, or Python result in the Task D review (the mutated file
was a research fixture, not an AZ03 native source, test, or registry file).

## What this hash does and does not prove

- It proves the file set and bytes of this local tree at Task D completion, under the method above. It is
  NOT a commit hash, NOT a push receipt, and NOT Windows/MT5 proof. No push was made; the tree has no
  `.git` metadata, so scope cannot be diff-proven from this hash alone — the push-time remote diff
  against the pre-ROUND20 head remains owed (and must confirm only the review §5.1 files differ, with
  Item 6 changing only two fill literals).
- Native cases on this tree state remain NOT RUN and compilation unproven here.
