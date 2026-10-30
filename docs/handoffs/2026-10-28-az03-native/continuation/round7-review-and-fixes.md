# ROUND7 Windows — review and corrections

Base: `a4ec73e7e83b172a68e53aaea8ba5dc15d13e005`, branch
`feature/az03-native-mql5`. This is implementation/test evidence, not a
production final-review signature or release certificate.

## P1: Timer progress was being recorded as symbol activity

ROUND6 `CAZBrokerSessionsDriver::Pump` called
`m_writer.NoteTick(account.server_epoch)` in all four day-lifecycle paths.
`TimeTradeServer` can advance while a symbol has no fresh quote. A complete
account snapshot need not have `quote_ready`. Thus fresh clock proofs and
Timer calls alone could supply the tick span/count required for trading-day
evidence. The independent review reproduced two apparently valid trading days
without any actual quote observation.

Correction: Pump samples the already captured account quote. It requires
`quote_ready`, exact account/quote binding, `AZQuoteValid` (including at most
15 seconds of quote age and no future timestamp), quote timestamp inside the
active server day, and a different quote ID from the last counted quote.
It records the actual quote timestamp. Unavailable/invalid/duplicate quotes
do not block rollover or turn a zero-tick day into a trading day. An old
quote cannot populate the next day. The explicit `NoteTick` test seam remains
unwired in `Controller.Tick`; no OnTick API or trading behavior was added.

The Python driver remains a logic mirror, not an evidence producer. Its
successful no-quote sampling also clears the advisory suspended flag, matching
native Pump. Synthetic positive native fixtures now explicitly supply quotes
instead of relying on Timer-generated activity.

Regression evidence:

- Python: 10 new failing cases before the fix, then all 51 driver cases passed.
- Native RED: nonce `7a6795ea8dde4663ac1fc8f62d1e9979`, compile 0/0,
  110 assertions, 2 failures: `broker_driver_timer_no_synthetic_ticks` and
  `broker_driver_actual_quote_time_preserved`. Runner correctly rejected it.
- Native focused GREEN: nonce `82214216cc6341b88c2ecefdeaaa65d7`, 110/0,
  accepted by the then-current full-source validator. Final all-suite evidence
  is separate because the runner was subsequently strengthened below.

The 18 added native assertions are in synthetic Fixture G. Registry total is
3056 across 19 suites; broker_sessions 110 = 34 writer + 75 driver + 1 harness
version assertion. Execution remains 214, including 17 O1 assertions.

## Both retained bundles must be verified

ROUND6 retained the driver fixture, but only the writer's three literal files
were explicitly hash/path/canonical-chain validated by the runner. The runner
now emits `broker_sessions_driver_artifacts` as well. Acceptance requires both
fixed retained directories, all three files in each, matching SHA256, canonical
manifest/records, valid chains, and both writer/driver summary markers.

The missing-driver-bundle regression failed before correction because the old
validator accepted it. Missing bundle, changed hash and wrong retained path
now refuse. This validates synthetic bytes only; neither fixture establishes
real Observe duration, session-edge tick coverage, or market truth.

## Executing verifier checkout must match the checked tree

Previously `--verifier-root` could point at a different approved tree while
the CLI executed code from its own checkout. Trust mode now refuses a root
that resolves differently from the executing checkout, before certification
or trust checking. Certificate-only behavior is unchanged. Production trust
pins remain empty; no fixture key or trust record was installed.

The regression first failed because certification was called for the other
tree. It now verifies an early, explicit refusal. Its certificate/trust calls
are test sentinels, not genuine passed-certificate evidence. An independent
review also found the test depended on `scripts` in PYTHONPATH; loading the
CLI through its absolute file specification fixed clean focused invocation.

## Validation maintenance and documentation

The first full Python run produced 2609 passed, 22 skipped, 2 failed in
136.29 seconds. The failures were stale cross-suite count assertions:
the S2 test still required execution=197 after ROUND6 added 17 O1 cases;
the O1 test required a global total of 3038 after Fixture G added 18 cases.
These tests now enforce their own suite's count; fresh native summaries
enforce all registry counts. No count gate was removed from the native runner.

The EA guide no longer says the production broker-session driver/permanent
suite is absent. It describes actual quote sampling and distinguishes
implemented driver code from the still-owed real forward coverage. The
approved single Observe attach is distinguished from additional unapproved
attachments in the stop wording.

Independent reviewer: `/root/round7_review`, `gpt-6.1-sol`, no Astra. Source
review found no further production defect. Its test-import finding was fixed
and independently reproducible focused execution passed: 103 passed,
4 skipped. This review is not a trusted signed production final review.

The subsequent full run without PYTHONPATH exposed an existing comparator CLI
startup dependency: `compare_az03_native.py` could exit on its import before
writing its failure report. It now bootstraps the checkout's `src` exactly as
the migration/release CLIs do. Its regression explicitly removes PYTHONPATH;
RED was the missing report, then the comparator/trust group passed 41 cases.
This small CLI bootstrap follow-up was self-reviewed; the independent source
review above preceded it. It changes no replay/strategy comparison rules.

## Preserved limits and unresolved work

- Real same-broker Observe, at least two complete trading days, rollover and
  an accepted setup, is still owed. Timer-sampled quote activity is observed
  activity, not an exhaustive exchange tick census. The adapter bounds stay
  unchanged; insufficient span is a refusal, not permission to invent ticks.
- Overnight-session finalization and restart gaps remain fail-closed; no
  backfill. Manifest-only recovery limitations remain documented.
- O1 remains INFORMATIONAL. A fresh reconciliation receipt is not proof that
  every later operation succeeded. Commit-before-amend, journal poison and
  exact target matching remain the protection; the 17 native cases cover this.
- `review_max_age_days=None` reader policy, bare-string revoked IDs,
  annotated (`AnnAssign`) pin parsing, lock/import audit and startup-kind vs
  actual fence consistency remain ROUND6 follow-ups. CLI production reviews
  still stamp 90 days. Do not silently change these policies.
- No actual `committed_native`, production attach/install, AlgoTrading change,
  Live activation, real Telegram send or evaluation trade was performed.
- A native source/registry/runner byte change invalidates this round's native
  source proof. Preserve exact bytes, including line endings, when transferring
  the frozen closure; do not treat code-equivalent bytes as hash-identical.
