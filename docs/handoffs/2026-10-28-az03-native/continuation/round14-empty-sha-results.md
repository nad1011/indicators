# ROUND14 M4: empty SHA256 and actual recovery checks

Date: 2026-10-30. Base `c09aa89`. This narrow change is reviewed PASS;
operating-clock integration and production release remain pending. Live and
Telegram stay disabled. No production installation, account or order action.

## Cause and change

Native CryptEncode refuses zero-length input, although SHA256(empty) is defined.
An initially empty consumed-coverage commitment therefore failed recovery before
candidate construction. `AZBinaryDigest` now returns the standard empty digest for
exactly zero bytes; the existing nonempty CryptEncode path is unchanged. No
terminator, artificial row or alternative preimage is inserted.

The five-argument recovery refusal fixture now assigns and checks a nonempty
sentinel. It no longer assumes default MQL NULL strings equal explicit empty
strings. The original false result and exact refusal error are retained; the
production refusal function is unchanged.

## Fresh evidence

Original guarded runner through `.tmp/round14-validation/run-native.ps1` in the
existing isolated demo, target6230, production MT5 closed by the operator:

| Gate | Nonce | Actual result |
| --- | --- | --- |
| contracts RED | `a5925eb83d5f45f4ac670958a023d919` | 135 assertions / 2 failed; rejected, exit1 |
| contracts GREEN | `d2f92e43cd08432da3c5c4513e475b66` | 135 / 0; accepted, exit0 |
| controller after M4 | `485175186dc34d21bebf4726ac38d8b7` | 329 / 2; rejected, exit1 |

RED failed exactly `empty_binary_sha256` and `empty_operating_text_sha256`;
SHA256("abc") passed. GREEN passes all three literal independent vectors.
All applicable compile logs have0errors/0warnings. Isolated tools were restored
and independently hash checked; no private terminal/tester remains.

Controller recovery now passes initial candidate construction, first recovery
single-lineage handling, recovery Confirm, and subsequent stale-candidate
refusal without mutation. Its9previous failures reduce to2, but the controller
suite is **not passed**. Remaining assertions are
`operating_runtime_now_3000_allowed` and
`operating_runtime_fresh_frame_refreshes`. They require the approved Task4
runtime-gap repair plus correct advancing-quote fixtures. Do not turn a fresh
old-pair frame after an observed3001ms gap into an accepted recovery.

The controller tag happens to contain `green`; this does not override its
actual failed summary. Runtime completed within the existing600-second bound
(tester397.784seconds); buffered progress was not proof of a hang.

Full Python, actual current checkout:
`python -m pytest -q -ra`: **2770passed,22skipped**,138.56seconds,exit0.
Skipped native opt-in and replay/browser prerequisites are listed in the retained
log; none counts as native approval. Scoped Ruff and `git diff --check` pass.
Independent five-file review: `.tmp/round14-review/m4-empty-sha-review.md`, PASS,
no Critical/Important findings. Retained evidence is private under
`.tmp/round14-validation/`; no private binding/credentials are committed.

## Boundaries

Generic empty hashing does not yet repair the file proof store's refusal of an
existing empty204 body; Task3 owns that regression and reader change. Task2–5
producer, writer/replay, native authority/adoption and Python certification work
remain open. These tests grant no Observe attestation, migration receipt, trust,
certificate or Live permission. Risk USD1000 from original100k, separate costs,
TP2.25R, structural SL, liquidity BE and account/region guards are unchanged.
