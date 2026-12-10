# ROUND4 Stage 2 — INDEPENDENT REVIEW of broker_trading_days

Date: 2026-10-29. Reviewer role: independent review only. No source file
was edited by this review (the only file this review adds is this review
itself, alongside — not inside — the implementer's report). No push, PR,
merge, Live enablement, MT5 migration commit, cutover, Telegram send,
evaluation order, or deletion of halt/ledger records was performed.
No native suite was run and no skipped native test is marked PASS.
The implementer's report was read but none of its claims were trusted;
every check below was re-derived from the code and, where stated, from
tests and probes run by this reviewer.

Report under review:
`docs/handoffs/2026-10-28-az03-native/continuation/round4-stage2-broker-trading-days-report.md`

Files reviewed (Stage 2 changes only):

- `src/az03_native/broker_sessions.py` (new, 509 lines)
- `src/az03_native/certificate.py` (gate wiring)
- `src/az03_native/observe.py` (claimed docstrings only)
- `mt5/Include/AZ03/BrokerSessions.mqh` (new, 354 lines)
- `tests/test_az03_native_broker_sessions.py` (new, 531 lines, 18 tests)

## Verdict: FAIL (narrowly — one blocking native defect)

The Python gate is sound: it is a real, recomputing gate, not a flag,
and all of its advertised refusal behaviours reproduced under my own
probes. But Stage 2 as delivered is not acceptable as-is, because the
new native producer contains a genuine defect (B1 below) that makes it
unable to recover past any session-less day — exactly the weekend /
holiday days this gate exists to handle. B1 is a small fix, but it must
be fixed and re-checked before Stage 2 can be accepted. The Windows
compile/run lane (B2) remains outstanding as well, as the implementer
honestly states; B2 alone is a known acceptance condition, not a new
defect, but B1 means the native side cannot be called complete in code
even before that lane runs.

Release certification is still pending. Live stays disabled.

## Blocking finding

### B1 — Native `Recover` cannot parse an empty session array, so it can never recover past a weekend/holiday day

File: `mt5/Include/AZ03/BrokerSessions.mqh`, `AZBrokerSessionsParse`,
lines 140–148 (called from `Recover` at lines 330–331 for both
`trade_sessions` and `quote_sessions`).

The writer itself produces empty arrays for session-less days:
`SessionsJson` (line 188) returns `"[]"` for an empty array, and
`AppendDay` accepts empty trade/quote arrays (only the >8 bound is
checked). But `Recover` cannot read such a record back:

- Line 143 finds `"key":[`; line 144 sets
  `pos = at + StringLen(key) + 3`. Counting the characters of
  `"key":[`: opening quote at `at`, the key at `at+1..at+len`,
  closing quote at `at+len+1`, `:` at `at+len+2`, `[` at `at+len+3`.
  So `pos` points AT the `[`, not after it.
- Line 145's empty-array check,
  `StringGetCharacter(line, pos) == ']'`, therefore never fires for
  `"key":[]` (the character at `pos` is `[`, not `]`). It is dead code.
- Execution falls into the `while(true)` loop, line 148 searches for
  `{` from `pos`, finds none, and returns
  `AZFail(error, "broker_session_parse", "session object missing")`.
  `Recover` then fails outright.

Consequence: after any restart, a collection containing even one
session-less day (a weekend, a full holiday closure, or any day with
empty quote sessions) cannot be recovered, and the writer refuses to
continue appending. This is fail-closed — it never accepts bad data —
but it breaks the producer's own restart contract for the most common
session-less case, and it contradicts the header comment's claim that
`Recover` "restores chain position from the preserved files". The
Python adapter handles empty arrays correctly, so a weekend bundle
verifies fine; only the native writer is self-inconsistent here.

Reproduction (code-level, not compiled — no MetaEditor exists on this
Linux VM, so this is a reading of the shipped bytes, and the Windows
lane must confirm it by compiling and driving `Recover` over a record
with `"trade_sessions":[]`): write one session-less day with
`AppendDay`, restart, call `Recover` — it fails at line 148 instead
of restoring chain position. The same failure occurs for any record
with either array empty, not only for both-empty weekends.

Fix required before acceptance: set `pos = at + StringLen(key) + 4`
(position after `[`) so the line-145 `]` check works for empty arrays
and the loop still finds `{` for non-empty arrays; then add a
Windows-lane check (or, if a native harness can be compile-checked
later, a committed case) covering `Recover` over a session-less day.
Do not "fix" this by refusing to write session-less days: weekend /
holiday records are legitimate evidence the gate must be able to
carry (the adapter already accepts them, and the weekend test depends
on that).

## What was verified as correct (checks 1–8)

### 1. The gate is real, not a flag — no misread of passed+absent / passed+failed

- `certificate.py:773` is the only trigger: the broker adapter runs
  only when `"broker_sessions_root" in bundle`. A caller key
  `broker_trading_days` (e.g. `{"verified": true, ...}`) is never read
  anywhere in `certificate.py` or `broker_sessions.py`; it is ignored.
  A caller-supplied day list likewise has no reader: the adapter only
  reads `manifest.json` / `manifest.commit.json` / `records.jsonl`
  from the sessions root (`broker_sessions.py`, `_verify_sessions_chain`).
- Observation semantics (`certificate.py:862–890`, confirmed by reading):
  observe passed + broker absent → observation **pending** (never a
  pass on calendar days alone); observe passed + broker passed →
  observation **passed**; observe passed + broker failed → observation
  **failed** with the broker reasons; observe failed → observation
  **failed**. `evaluate_broker_sessions` returns only `passed` or
  `failed` (every exception path returns `failed`), so no third
  status can be misread as a pass.
- `live_activation_allowed` is still exactly `status == "passed"`
  (`certificate.py:935`).

Caveat (test gap, see I3): the observe-passed + broker-absent →
observation-pending branch is verified by code reading only, not by a
valid-manifest test (see Important findings).

### 2. Native producer uses only broker-observed data

- `BrokerSessions.mqh` uses `SymbolInfoSessionTrade` /
  `SymbolInfoSessionQuote` (line 124), `SymbolInfoTick` (header
  harness sketch, line 80; accumulation via `NoteTick`), and
  `TimeTradeServer()` / `TimeToStruct` / `StructToTime`
  (`AZBrokerServerDay`, line 111). No trading API call and no
  `WebRequest` call appears in the file; the only `WebRequest`
  mention is the header comment stating none is used. No machine-UTC
  clock is used in the EA path, and no hardcoded Mon–Fri / weekend /
  holiday calendar is used as evidence — weekday/date come from
  `TimeToStruct` on the server epoch and are documented as labels.
- One unconfirmed convention, honestly flagged by the implementer and
  repeated here as an acceptance condition (B2): `AZBrokerSessionQuery`
  treats the first `false` return from `SymbolInfoSession*` as
  end-of-list. If the broker API can return `false` for an early index
  while a later index exists, sessions would be silently truncated.
  This needs Windows confirmation against the real broker API; the
  Python adapter cannot detect a truncation, because a truncated list
  is internally consistent.

### 3. Bounds are enforced and fail-closed (probed, not just read)

Python adapter (`broker_sessions.py`): ≤31 day records, ≤8 sessions
per kind per day, ≤32-day span (`MAX_SPAN_SECONDS`, span check after
the chain loop), ≤256 KiB records, ≤64 KiB manifest, sessions ≤86400 s,
strictly increasing day starts, contiguous sequences, finalize only
after `day_start + 82800` s and after every session end, clock expiry
within 600 s after capture (`_check_clock` via `observe.py`), no
capture after `now_server`, certification within 90 days of the newest
capture. Native writer enforces the same day/session/finalize/clock
bounds at write time (count, per-kind, 82800 s, session ends, 600 s),
except the 32-day span, which only the adapter enforces — acceptable,
since the adapter is the gate, but see Minor M3.

My probes (script in `/tmp`, using the test file's own fixture
builders; all results fail-closed as expected): overlapping trade
sessions → `failed` ("must not overlap"); records without trailing
newline → `failed`; 64 KiB+ manifest → `failed` ("exceeds 64 KiB");
non-integer `now_server` → `failed`; tick first 1801 s late →
`failed` ("tick span"); 32-day-span and 31-record and oversize cases
are covered by the shipped tests and reproduced in the suite run.

### 4. The Python adapter recomputes; tampering fails — with one overstated claim (see I1)

- Canonical session epochs are recomputed from raw values
  (`_canonical_session`, `_check_sessions`): changing only
  `start_server`/`end_server` fails with "canonical epochs differ",
  even after the hash chain is recomputed (shipped tamper test, and
  my probes agree). Record digests and the `prev_sha256` chain are
  recomputed; manifest/commit-marker digests are recomputed; identity
  (binding/build/config/reference/migration) is checked against the
  manifest, against every record, against `expected`, and against the
  Observe manifest (transitively tying broker identity to the release
  target, since the certificate checks Observe identity against the
  target).
- Coverage recomputation: quote-union coverage of every trade session
  (`_covered_by_union`, merging touching windows); Observe coverage
  with 1800 s edges, internal gap limit `2 * heartbeat_interval + 60`
  (interval itself is bounded 60..3600 s by `_verify_chain` in
  `observe.py`, so the tolerance cannot be inflated past 7260 s by a
  self-consistent bundle); no overlapping Observe gap
  (`_session_covered`, gap intervals derived from gap records plus
  the next coverage point); tick span with 1800 s edges, capped at the
  day boundary for overnight tails. My probes confirm: split quote
  windows covering a session pass (P3); a hole in the quote union
  fails (P4); a 3600 s consistent window shift fails on tick span (P6).
- The one overstatement is I1: a *consistent* shift within tolerance
  passes (see below). That does not break the gate's stated threat
  model (see check 9), but the report's tamper wording should be
  narrowed.

### 5. The ≥2-day + in-session-setup rule, and every refusal case

- Gate passes only with ≥2 verified trading days AND ≥1 accepted
  setup whose epoch lies inside a verified trading day's trade session
  (`evaluate_broker_sessions`, end of function). My probes confirm
  each refusal independently: 1 verified day → failed; weekend with no
  sessions → 0 verified days; holiday with sessions but no ticks →
  failed on tick span (shipped test); sparse heartbeat hole → 1 of 2
  days verified, gate failed; Observe gap overlapping a session →
  failed; trade session outside quote sessions → failed; wrong
  binding identity → failed; stale (91 days), future capture, 32
  records, 9 sessions, 40-day span, 300 KiB records, clock expiry at
  capture+601 s → all failed (shipped tests). My additional probe:
  2 verified days but the accepted setup outside both sessions →
  failed with exactly "accepted setup is not inside a verified broker
  trading day". Setup at exactly a session boundary counts (inclusive
  `<=` comparison) — a documented-tolerance edge, see Minor M4.

### 6. Fixtures, bindings, credentials

- The new test file labels every evidence set: module docstring
  ("Every evidence set built here is an explicitly labelled TEST
  FIXTURE. Nothing in this file is real broker session evidence"),
  plus "TEST FIXTURE" docstrings on all builders (7 occurrences) and
  an explicit statement that real evidence can only come from the
  native writer in a real MT5/Windows lane. No fixture is presented
  as real Observe.
- No private binding, credential, account journal, terminal file, or
  `.superpowers` content was found in any of the five Stage 2 files
  (grep for `superpowers`/`password`/`api_key`/`secret` returned
  nothing in those files; the fixture binding uses server
  `fixture-broker`, login `123`, symbol `NAS100`, magic `9713` —
  plainly synthetic). No `.superpowers` path exists in this tree.
- `observe.py`: broker references occur only in docstrings
  (module docstring lines 104–107; function docstrings lines 441 and
  487–489). There is no import of `broker_sessions` from `observe.py`
  and no logic change was found. The implementer's "docstrings only"
  claim checks out.

### 7. Guards and fixed parameters untouched

- `live_activation_allowed` is exactly `status == "passed"`
  (`certificate.py:935`).
- Controller `EffectiveLive` is still Tester-only
  (`mt5/Include/AZ03/Controller.mqh`, `EffectiveLive`: requires
  `MQL_TESTER`, root prefix `AZ03-Test/`, verified activation, and
  the other conditions; comment states there is no production release
  producer in Task 13). The production refusal
  `release_producer_unavailable` is intact
  (`Controller.mqh:389`, in `InstallActivationEvidence`, which refuses
  outside Tester/`AZ03-Test/`).
- Fixed parameters spot-confirmed present and not touched by Stage 2
  (Stage 2 files contain no strategy logic): TP `2.25` × risk distance
  (`Risk.mqh:50`, `Strategy.mqh:16`); structural buffer factor `.25`
  original ATR (`Strategy.mqh:16`); price risk capped at 100 USD
  (`Risk.mqh:38,43,80`); fees/swap/slippage handled separately from
  price risk by the existing risk code. Regional one-fill /
  new-structure locks, liquidity BE conditions (separate earlier close
  >1R, then sweep/rejection over 6 contiguous candles with body
  ≥0.25 original ATR), and manual-order explicit-consent + SLTP-only
  preserving TP/volume live in the untouched native strategy/
  management/manual-BE code, which Stage 2 does not modify; this
  review did not re-audit Tasks 1–12, per the task scope.
- Note on scope: this tree is not a git checkout, so "untouched" here
  means: no Stage 2 file contains strategy/guard logic, and the guard
  lines read in this tree match their documented form. A byte-level
  diff against `bd34aee` for non-Stage-2 files was not possible from
  this tree alone; the Stage 1 hash verification (74/78, 0 mismatches)
  is the baseline for those files.

### 8. Tests re-run by this reviewer (Linux)

Environment: `~/workspace/az03/.venv/bin/python` (Python 3.12.3),
`PYTHONPATH=src:tests:scripts`, `/tmp/pytest-of-root` cleaned between
runs (`/tmp` was 512 MiB tmpfs, 1% used — no false failures from a
full tmpfs in these runs).

- New file `tests/test_az03_native_broker_sessions.py`:
  **18 passed, 0 failed, 0 skipped.** Matches the implementer's claim.
- Regression set (observe + certificate + observe_writer + broker):
  **110 passed, 19 failed, 1 skipped.** This exactly matches the
  implementer's reported 110/19/1 once the observe_writer file is
  included (without it: 108 passed, 19 failed, 0 skipped). All 19
  failures are the pre-existing environmental gap the implementer
  cites: `FileNotFoundError` for
  `.tmp/az03-native-reference-final/manifest.json` (and the missing
  `contracts/` schema in the wider sweep), outside Stage 1's fetch
  scope. I sampled one failure directly and confirmed that cause;
  no failure mentions `BrokerSessions` or `broker_sessions`. No
  assertion was deleted or weakened by Stage 2 as far as this tree
  shows (the pre-existing regression test
  `test_two_calendar_days_never_certify_broker_trading_days_from_flags`
  is among the 19 environmental failures here, not a Stage 2
  regression — it fails on the missing reference manifest before
  reaching the flag logic, which is itself a weakness in test
  isolation worth noting, but it is not caused by Stage 2).
- Scoped Ruff on the four changed Python files
  (`ruff check src/az03_native/broker_sessions.py
  src/az03_native/certificate.py src/az03_native/observe.py
  tests/test_az03_native_broker_sessions.py`, ruff 0.17.3):
  **all checks passed.**
- No native suite was run (no PowerShell/MT5/MetaEditor on this VM);
  no native result is claimed from Linux by this review.

## Important findings (not blocking the Python gate, must be addressed before release claims)

### I1 — The tamper claim is overstated: a consistent within-tolerance window shift passes

Probe P5: shifting day 1's trade session by +900 s — raw values AND
canonical epochs moved together, hash chain recomputed — **passes**
(2 verified days). A +3600 s shift fails, but only because it breaks
tick-span coverage, not because the window itself is authenticated.
This is inherent to the design: the adapter has no independent broker
feed to anchor the exact window, so its tolerances (1800 s edges,
`2*interval+60` gaps) necessarily admit small consistent shifts. The
shipped tamper test only covers the canonical-only tamper (changing
`end_server` without its raw value), which correctly fails. The
report should narrow its wording from "a record whose window … was
altered — even with a freshly recomputed hash chain — fails" to
"a record whose canonical epochs are inconsistent with its raw values
fails even with a recomputed chain; a fully consistent re-write within
coverage tolerances is indistinguishable from genuine evidence (see
the authenticity limit)". This is a documentation-accuracy issue, not
a separate bypass: any fully consistent fabrication already passes by
the documented authenticity limit (check 9), and a 900 s shift is a
special case of that limit, not a new hole. Not blocking on its own.

### I2 — Equal-endpoint sessions are promoted to 24-hour sessions (fail-closed in practice)

Both sides share the rule "end ≤ start ⇒ end += 86400"
(`broker_sessions.py:_canonical_session`;
`BrokerSessions.mqh:AZBrokerSessionCanonical`). A session with
`raw_from == raw_to` (a zero-length window) therefore becomes a full
86400 s session instead of being rejected. In practice it cannot pass
verification: the 24 h window needs quote coverage and Observe coverage
over the whole window plus tick span, and a quote session starting at
or after the day start cannot cover an end at `day_start + 90000`
(the trade window's end for a 00:00-equal session starting at 01:00
is past the day boundary). My probe P8 confirms such a day fails.
Still, the semantics are wrong, and the Windows lane should confirm
whether the broker ever returns equal endpoints for a genuine 24 h
session; if not, both sides should reject `raw_from == raw_to`
outright rather than promoting it. Minor-to-important; fix with B1
if convenient, since it touches the same canonicalization code.

### I3 — Test gap: the observation-pending branch has no valid-manifest test

The branch "observe passed + broker absent → observation pending"
(`certificate.py:867–875`) is correct by reading, but no shipped test
exercises it with a valid release manifest: the calendar-only and
caller-flag certify tests both use an empty manifest, so their
observation outcome is `failed` via the common-identity refusal, not
`pending` via this branch; they assert the broker gate's `pending`
status, not observation's. Add one certify test with a valid manifest
where Observe passes, no sessions root is supplied, and observation
is asserted `pending` (and `live_activation_allowed` false). Likewise,
add a shipped test for the probe case "2 verified days, setup outside
both sessions → failed" (my probe2 confirms the behaviour, but it is
not in the suite). Neither gap changes the code verdict.

## Minor findings

- M1 — Native writer does not enforce the 32-day span at write time
  (only the 31-record count). Harmless because the adapter enforces
  the span and is the gate, but a long-lived writer could accumulate
  sparse days that only fail at certification time. Consider a native
  span check in `AppendDay` for symmetry.
- M2 — `tick_count` is not independently verifiable: the adapter
  checks only count==0 ⇔ null endpoints and that the endpoints lie
  inside the day and span the sessions. A writer (or fabricator) can
  claim any positive count with correct endpoints. Endpoints, not the
  count, carry the evidence; the report should say so plainly rather
  than implying the count itself is verified.
- M3 — The sessions manifest marker file (`manifest.commit.json`)
  has no size bound in the adapter (the manifest is capped at 64 KiB,
  the records at 256 KiB). A pathological marker is parsed by strict
  JSON and fails on content, so this is robustness trivia, not a
  bypass.
- M4 — Accepted-setup boundary is inclusive at both session ends
  (`start <= epoch <= end`). A setup timestamped exactly at a session
  end counts. Consistent with the inclusive coverage-point handling
  elsewhere; note it, don't silently change it.
- M5 — Native `Configure` does not validate that the binding argument
  is well-formed JSON; the adapter validates binding strictly, so a
  malformed binding fails at certification, not at write time. Fine
  for the gate; the Windows harness should pass a validated binding.
- M6 — `day_start_server` midnight alignment cannot be re-derived by
  the adapter (it has no broker timezone rule), so a fabricated bundle
  could use a non-midnight day start and still pass if coverage holds.
  This is part of the documented authenticity limit, not a new hole,
  but it should be named alongside the weekday/date-label limitation:
  weekday, date, AND day-start alignment are all producer assertions
  the adapter cannot independently re-derive.

## Assessment of the implementer's stated limits (check 9)

- **Adapter proves integrity/consistency/coverage/tick-span, not
  bundle authenticity — ACCEPTABLE as documented, and correctly
  documented.** No verifier without an independent broker feed can do
  better, and the report states this plainly rather than claiming
  authenticity. It must stay attached to any release claim: the gate
  is only as trustworthy as the native lane running against the real
  bound account with identity equal to Observe/migration/monitor.
- **A holiday showing normal sessions/ticks/heartbeats is
  indistinguishable from a trading day by this data alone —
  ACCEPTABLE as documented, not a defect.** Refusing to consult a
  hardcoded calendar is the right call; a hardcoded calendar would be
  worse (stale, jurisdiction-specific, and itself unauthenticated).
  The residual risk is real but bounded: it requires the broker to
  report a full normal session AND ticks AND heartbeats on a day the
  market was actually closed, which is a broker-reporting anomaly,
  not a normal holiday (normal closures remove sessions, ticks, or
  coverage, and those all fail here).
- **Weekday/date are labels only — ACCEPTABLE, correctly
  implemented.** Verified: labels are checked only for parseability
  and range; the Sunday-label test passes with real sessions, and
  weekends are detected by absent sessions.
- **Overnight tick tails checked only to the day boundary —
  ACCEPTABLE as documented.** The post-midnight tail is still
  Observe-coverage and quote-coverage verified; only the tick-span
  tail is truncated, because post-midnight ticks belong to the next
  day's accumulation by the writer's design. A gap in the tail's ticks
  would still need to defeat Observe coverage to pass, which the
  coverage check prevents.
- **Restart loses in-progress tick accumulation by design —
  ACCEPTABLE, fail-closed.** A restarted day is re-accumulated and
  may fail tick-span rather than inheriting pre-restart ticks. This
  is the safe direction. (It does not excuse B1: losing an
  in-progress day is fail-closed; being unable to `Recover` any
  collection containing a completed session-less day is a defect.)

## What must be fixed before Stage 2 can be accepted

1. Fix B1 (`BrokerSessions.mqh`, `AZBrokerSessionsParse` off-by-one)
   and re-check the fix by reading plus, on the Windows lane, a
   `Recover` run over a session-less day. This is the only blocking
   item.
2. Narrow the tamper wording per I1 (report + module docstring) so no
   future reader over-claims what the tamper test proves.
3. Add the two tests in I3 (observation-pending with a valid manifest;
   setup-outside-both-sessions with 2 verified days).
4. Complete the Windows lane already listed by the implementer
   (compile the temporary harness with 0 errors / 0 warnings; confirm
   the `SymbolInfoSession*` end-of-list convention; drive
   Configure/BeginDay/Collect/NoteTick/AppendDay against the bound
   symbol; run the Python adapter over the produced directory; add a
   permanent committed native suite case for this writer; re-freeze
   the native closure, since the new `.mqh` changes the closure build
   hash). Until then, no native claim may be made from this stage.
5. Re-run the new broker suite and the observe/certificate/writer
   regression after the B1 fix (the fix touches only native code, so
   Python counts should be unchanged, but the re-run is the evidence).

## Stage status (plain statements)

- This review wrote no source code, pushed nothing, and changed no
  guard, parameter, or gate. The only new file is this review.
- The Python broker_trading_days gate is a real gate and behaves as
  specified under adversarial probing, but Stage 2 is **not accepted**
  until B1 is fixed (verdict FAIL above).
- Release certification is still pending.
- Live stays disabled.
