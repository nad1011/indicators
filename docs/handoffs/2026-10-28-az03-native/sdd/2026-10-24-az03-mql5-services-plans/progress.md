# SDD ledger — plan: docs/superpowers/plans/2026-10-24-az03-mql5-services.md

Preparation only as of core Task12 start. No service implementation dispatched. Worktree C:/Dev/indicators/.worktrees/az03-native; core plan owns current sequential implementation. Spec: docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md. Companion execution is already authorized; independent task gates remain required. Never gpt-6-astra.

## Preflight interface and internal-consistency scan

| Tasks/interface | Produced / consumed | Finding |
|---|---|---|
| S1 / S2 Transport, Credentials, FakeTransport, ServiceCases, contract tests | Bounded redacted native HTTP and bound local secret access / notification delivery | Shared tests and schema evolve sequentially; real HTTP never enabled by harness fixtures. No contradictory timeout/credential values. |
| S1 / S3 Transport, Credentials, shared schema | <=3s bounded native transport / fair calendar-clock loop | Loop handles one bounded call per iteration, independently scheduled; credential load cannot leak endpoint. Service-only dependency graph must exclude Broker. |
| S2 / S3 Outbox, Telegram, ServiceCases, service status | Durable attempted/sent/uncertain cursors and capped retries / fair event/calendar scheduling | A calendar failure cannot stall notification progression; one network call limit applies across all jobs. |
| core13 / S1-S3 Types, Wire, schema, ServiceInputs, Telemetry | Versioned service snapshot and committed event outbox / producers/readers | Consume final reviewed core13 contracts. Add fields centrally; do not create incompatible parallel schema or confuse order-basis event ticket with position ticket. |
| S1 internally | Tests UTF8/redaction/isolation + transport/provisioning + compile service / entrypoint listed in S3 | Plan names compile of service before S3 creates full entrypoint. Ruling below resolves minimal compile artifact only. |
| S2 internally | Native event reason/identity and crash/retry tests / outbox+Telegram | Sent requires Telegram ok/result; timeout stays uncertain. Exactly-once remote delivery not promised. Initial baseline and >15min expiry must both be tested. |
| S3 internally | Stale/cached/timezoneless refusal/fairness tests / calendar-clock-loop+entrypoint | Empty data without coverage never establishes valid week; local-midpoint limit and <=3s use measured samples, not current wall clock renewal. No historical DST inference. |

Ruling: S1 may create the smallest service entrypoint needed to compile the production transport dependency closure and verify service-context support, without starting network jobs or implementing S3 scheduling. S3 owns final production loop. Why: S1 explicitly requires native service compilation but lists its full entrypoint under S3. Cost if wrong: tiny entrypoint rework in S3; no account/network effect. Unsupported service WebRequest must stay an explicit blocker, never migrate HTTP into EA/Python.

## Binding execution constraints

No service dispatch before core Task13 independently approved. One implementer at a time across all companion/core plans. No production secret reads/provisioning or Telegram delivery during deterministic tests. Existing local credential helper implementation may be prepared, but actual secure provisioning is separate from test fixtures. Guarded namespace and private demo fixture rules remain unchanged. Actual service attachment, launcher cutover, Observe and Live are separate later gates.

STOP CHECKPOINT 2026-10-28: user stopped all work for device handoff. Preparation only; no companion implementation or dispatch. See portable handoff README.
