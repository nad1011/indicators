# Task15 certificate continuation — scoped implementation report

Date: 2026-10-28. Worktree: C:/Dev/indicators/.worktrees/az03-native.

**Task15 and real release certification remain incomplete.** The read-only
aggregator is implemented for the artifact adapters listed below. It deliberately
cannot permit Live. No new native execution, account access, MT5 interaction,
network call, Observe recording, cutover, installation or activation occurred.
No strategy/account research was run. Existing protected-terminal guard failures
remain failures; assertion counts cannot override those guards.

## Root cause and scope

The original certificate accepted a truthy `native_report` and matched missing
binary hashes through `None == None`. The exact empty-manifest exploit was
reproduced in RED. Summary fields also permitted invented forward coverage.

Owned code only:

- src/az03_native/certificate.py
- scripts/verify_az03_native_release.py
- tests/test_az03_native_certificate.py

No native, schema, shared documentation, service, controller or migration source
was edited by this task. This report is the separately requested ignored handoff.

## Release v1 interface and strict artifacts

The arity `certify(manifest, results, observation)` is preserved. Results must be
an array, as specified in the implementation plan. The old truthy result-summary
object is intentionally rejected. Status strings and blockers/pending reasons,
artifact bindings and `live_activation_allowed` remain; boolean `passed`,
`pending`, `failed`, component coverage, and spec sections 1–12 are also emitted.
Inputs and retained files are not mutated. `live_activation_allowed` is always
false in this version: future producer adapters require implementation and review.

Top-level retained artifact descriptors have exactly:

    {"path": "LOCAL ABSOLUTE PATH", "sha256": "64 lowercase hex", "size": INTEGER}

All three fields are checked against real bytes. Relative, UNC/network and
reparse/symlink paths are rejected for retained artifacts. Provided missing files,
wrong hashes/sizes, malformed shapes, duplicate JSON keys, nonfinite JSON numbers
(including exponent overflow), invalid native counts and contradictions fail.
Absent gate evidence remains pending. Empty `{}`, `[]`, `{}` inputs produce a
pending certificate rather than a false pass.

A nonempty release manifest uses:

- `schema`: `az03-release-v1`.
- `workspace`: local absolute workspace directory.
- `files`: exact mapping from every current `native_sources(workspace)` relative
  filename to its SHA256. Missing/extra files or changed bytes fail.
- `build_hash`: SHA256 of case-insensitively sorted `filename=sha256` lines joined
  with LF, without trailing LF, matching the current runner's source closure.
- `not_before_utc`: explicit UTC invocation floor, never a future time.
- `binding`: exactly nonempty string `login`, `server`, `symbol`, `currency`;
  login must contain ASCII digits. This is declared release binding; genuine
  same-broker runtime binding is still a missing forward gate.
- `binary`, `binary_hash`: retained actual EA artifact and its exact digest.
  The artifact remains pending without accepted controller EA-build provenance.
  A harness binary or unrelated file cannot stand in for that provenance.
- `reference_manifest`, `reference_hash`: the approved frozen reference manifest,
  pinned to 84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a.
  All manifest-listed files under sibling `bytes/` are rehashed, and the declared
  loaded project closure must be contained. A copied controller manifest without
  its frozen source bytes is insufficient.

The native source closure is the runner's `native_sources` contract. It is not a
claim that Python comparison tooling, external contracts, MT5 installations, or
unimplemented release producers have been independently certified.

## Supported evidence records

Native record, with exactly these keys:

    {"kind":"native", "suite":"SUITE", "nonce":"32 lowercase hex", "provenance":ARTIFACT}

The retained provenance file is loaded strictly. The verifier then reruns
`fixtures.validate_native_evidence` against the complete current native sources,
explicit nonce and manifest invocation floor. It checks actual retained source,
compiled inputs, toolchain binaries, compile logs, Tester journal, native summary,
and the existing suite-specific execution/state/management/replay/service checks.
Zero compile counts must be integers, not booleans. Explicit runner rejection,
incomplete/mismatched protected before/after hashes, source drift, count changes,
nonce mismatches and duplicate suites/nonces fail. The genuine deliberately RED
`smoke-red` suite remains required and uses the runner's expected failure count.

All 16 known suites are required. Registry counts must be typed integers and at
least the accepted minima: smoke1, smoke-red1, contracts93, feed72, h1=118,
ifvg253, strategy578, order_block431, state75, risk110, replay13, execution197,
execution_tester64, controller165, management403, services115. Counts above those
minima use the current hashed registry. Adding a registry name does not create a
release adapter for a previously unsupported suite.

The separate isolation gate also requires genuine private-demo mode, matching
nonempty protected-state metadata, nonempty evaluation-root snapshot mapping,
owned private terminal PID list and zero remaining private agents. Missing
isolation metadata remains pending; supplied contradictory metadata fails.

Parity record:

    {"kind":"parity", "manifest":ARTIFACT}

Its comparison manifest/files are verified even before native replay provenance
exists. Acceptance additionally requires an accepted retained native replay run,
matching nonce/input-manifest digest, lossless copies of every InputPack and native
replay artifact, the pinned frozen reference, full declared stages and approved
recent input scope: 129092 closes, 10887 consumed H1 rows, all 40 M5 and 958 H1
quality flags, checkpoints 200/64546/120000. Source/quality archive pins come from
the existing replay pack module. Historical `clock_certified` must remain false.
The verifier invokes read-only `compare_journals` for the full baseline,
incremental and restart matrix, then directly compares every declared synthetic
baseline/restored trace through the existing streaming row/difference validators.
It checks retained timing counts, eligible setups and the 15-second processing
budget. `compare_bundle` is deliberately not used because it writes synthetic
manifest files. Synthetic traces never count as forward Observe.

Browser record:

    {"kind":"browser_junit", "report":ARTIFACT, "source_hashes":SOURCE_MAPPING}

The exact current browser test, monitor_web.py, monitor_service.py, telemetry.py
and monitor.html bytes must match the mapping. The actual JUnit XML must contain
both real browser test cases [1280] and [390], accurate testcase counts, no errors,
failures or skips, and no duplicate case identities. DTD/entities are rejected,
including UTF-16 encoded declarations. This validates retained served-page tests;
it does not satisfy the separate native-producer/browser integration gate.

## Missing producer contracts: integration must remain fail-closed

No arbitrary summary object can satisfy these gates. For now observation must be
empty `{}`; any nonempty or malformed observation is failed unsupported evidence.
Implement and independently review concrete adapters before changing that rule:

1. **Observe:** an actual native producer must retain immutable account/server/
   symbol/build/binary/reference-bound records, committed monotonically ordered
   sequences, explicit broker trading-day boundaries and trading calendar, time
   mapping proof, raw heartbeat/processing events and loss/restart markers.
   Coverage must establish continuous intervals spanning two complete broker
   trading days, a genuine server rollover and an accepted native setup, with
   offline-reference decision parity. Check source epochs and interval coverage;
   do not accept precomputed day counts, Boolean rollover/setup claims, synthetic
   events, tester summaries, partial days or gaps as proof. The verifier must
   recompute coverage from retained records, and extend recording if no setup.
2. **Current clock/calendar:** retain the actual native service committed wire
   snapshot, identity/generation/sequence, independent raw clock samples and
   provider responses, versioned broker-to-UTC rule, calendar source coverage,
   fetch/effective/expiry epochs and native readiness decisions. Recompute binding,
   integrity, freshness, current-day/week coverage and known ambiguity refusals.
   A stale/clear flag or an accepted synthetic service suite is insufficient.
3. **Migration:** register a real executable native migration suite and validator;
   retain exact original and imported state bytes, attempts/consumed-region IDs,
   account binding, independent broker flatness/in-flight/clock/day evidence,
   ownership lock/exclusion audit, durable one-time import marker, backups and
   imported-state parity. Validate that existing locks cannot be forgotten and
   that cutover/rollback cannot permit two senders. Existing count-only artifacts
   or a caller's `migration_passed` value cannot satisfy this gate.
4. **Launcher/native monitor integration:** retain real staged-file/ownership/
   rollback checks and a genuine committed native producer/browser exercise.
   Fixture-only page tests and printed installer messages cannot replace these.
5. **Independent final review:** bind the review to exact final artifact/source
   hashes and preceding accepted evidence. Require explicit disposition of all
   Important/Critical findings and verify the reviewer artifact/provenance. A
   caller-supplied `review_passed` Boolean or a text filename is insufficient.

These requirements define what must be retained, not a fabricated accepted wire
schema. They still need producer implementation, exact typed schemas, adapters,
negative tests and independent review. Task15 remains partial until then. No
Pine/TradingView feed parity, historical clock truth or market-data certification
is inferred from native accounting or replay.

## Verification evidence

TDD: expanded baseline tests produced 48 failed / 3 passed before the replacement.
First GREEN: 51 passed. A follow-up RED batch reproduced five further failures:
bool-as-zero compile counts, ignored partial protected metadata, malformed parity
hidden behind a missing native prerequisite, UTF-16 DTD, and nonfinite exponent.
Those were fixed; incomplete comparison manifests were then separately RED/GREEN.
Final certificate-only run: 61 passed in 23.14s.

Read-only retained source checks:

- Obsolete initial frozen snapshot SHA56927c3d... was rejected by the approved pin.
- Final `.tmp/az03-native-reference-final/manifest.json`, SHA84796537..., passed
  manifest binding and all 121 retained source-file hashes.
- The existing retained controller source-closure digest matched the verifier's
  case-insensitive sorting/LF algorithm. This does not accept that older run
  against current changed sources and is not a new native execution.

Scoped Ruff and owned-file `git diff --check` passed. The final related
certificate/comparator pytest result is recorded below.
No broad full suite was run by this task, per the controller's explicit scope.
The real full-window release comparison, current native suite acceptance,
production observation, migration and release readiness were not certified.

Related verification initially found `test_cli_failure_exit_is_nonzero` failing
with `ModuleNotFoundError: No module named az03_native` in the existing comparator
subprocess; pytest's pythonpath does not propagate to subprocesses. No comparator
source was changed. With explicit `PYTHONPATH=src`, the final related run passed
79 tests. The initial 78-pass/1-failure result is retained here rather than hidden.
