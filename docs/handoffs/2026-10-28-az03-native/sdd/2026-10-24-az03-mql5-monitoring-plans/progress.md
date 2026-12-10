# SDD ledger — plan: docs/superpowers/plans/2026-10-24-az03-mql5-monitoring.md

Preparation only while core Task12 implements. No monitor code dispatched. Worktree C:/Dev/indicators/.worktrees/az03-native. Binding spec docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md, core13 telemetry/service contracts. One implementer across plans; no gpt-6-astra.

## Preflight interface and internal-consistency scan

| Tasks/interface | Produced / consumed | Finding |
|---|---|---|
| M1 / M2 telemetry, monitor_service | Validated bound committed snapshots/events + stale/error/cache status / HTTP/UI | Service owns generation/sequence continuity across reads. M2 must not replace stale last-good labels with healthy state. Optional missing values remain null; IDs strings. |
| M1 / M3 bound root/config | Explicit local root and account binding / validated preview/install | Browser never supplies filesystem path. Traversal/reparse checks remain independent of configured binding. No secret/token fields read. |
| M2 / M3 monitor CLI/server, local port | GET-only localhost app at8780 / reversible validated launcher handoff | Tests use isolated fixture ports/processes; actual production listener/shortcut only in audited core14 cutover. No legacy trading imports. |
| core13/services / M1-M2 schemas/status/outbox | EA committed health/positions/orders/deals/events + service status / monitoring reader | Consume final reviewed contracts; malformed/partial/wrong-binding/replayed sequence never healthy. Broker time remains labeled; event ticket basis is explicit. |
| M1 internally | Partial/checksum/version/root/sequence/restart tests / strict reader+cache | 10s heartbeat stale, event<=1MiB/last150, deals<=500/truncation disclosed; concurrent rewrite testing fixtures only. No contradiction. |
| M2 internally | Method/Host/XSS/string IDs/multi-position/browser tests / GET-only app and package data | POST/PUT/PATCH/DELETE405 including legacy paths; unknown GET404. No forms/control dialogs. Independent native fixture continues when web stops. No contradiction. |
| M3 internally | Preview/no-change/ownership/busy/wrong-listener tests / reversible installer | Default preview, Apply deferred while Python trader owns execution. Backup shortcut; stop only proven owned idle web process after core14 checks. No AlgoTrading/EA attachment. No contradiction. |

No preflight conflict requires a ruling. Existing core/spec constraints apply verbatim. Implementation remains sequential after core13 and services. No production launcher/process/credential/account writes are authorized by this preparation; local fixture tests only. Final core14 controls actual handoff, core15 forward certification remains required.

STOP CHECKPOINT 2026-10-28: user stopped all work for device handoff. Preparation only; no companion implementation or dispatch. See portable handoff README.
