# SDD ledger ? plan: docs/superpowers/plans/2026-10-24-az03-mql5-services.md

Owner: root. Approved for subagent execution; prerequisite core contracts still pending.
- [ ] Task S1
- [ ] Task S2
- [ ] Task S3

STOP CHECKPOINT 2026-10-28: user stopped all work for device handoff. Preparation only; no companion implementation or dispatch. See portable handoff README.

Resume 2026-10-28 baseline3edad72. All S1-S3 incomplete per .tmp/az03-3edad72-review.md. Main Task13 execution197/0 compiled0/0 but rejected because runner copies four unused headers absent include closure (Migration,MigrationCases,FakeTransport,ServiceCases). Ruling: S1 registers actual services suite and wires all copied test headers; includes migration parser for compile only, migration assertions implemented Task14. Recursively inventory/copy/hash includes Services. No guard exclusions. This actual runner/source change justifies fresh Task13 regressions; no unchanged retry. Spec wire consumer ServiceInputs.mqh authoritative, avoid AZServiceSnapshot collision. No real network/trades during fixtures.

Task S1: complete scoped implementation and fix1 review approved at42253b4; accepted services36/0 proof0a0f7e retained. S2 ongoing under native_services_s2. First integrated105/0 native result3dd3998... rejected protected installed Config/terminal.ini mtime change; installed terminal PID13792 confirmed running. User asked asynchronously to close temporarily, no stop or guard weakening. Cross-instance outbox lock genuine RED106/1dedd12d... pending fix.


## WIP HANDOFF CHECKPOINT 2 — 2026-10-28 Asia/Bangkok

User requested stop, commit/push WIP and detailed portable continuation. Do not
resume implementation in this handoff turn. Authoritative latest status and next
worker instructions: docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE.md.
Core1-12 and S1/M1/M2/M3 scoped complete; 13/S2/S3/14/15 remain open. S2 timestamp/
Unicode fixes landed but no final native GREEN/re-review. Task14 Python installer/
migration/legacy exclusion and offline control-pack encoder are incomplete WIP.
Task15 strict verifier committed but genuine producers/adapters/final review pending.
Fresh offline WIP check: 77 passed, 5 failed, 8 fixture errors in14.63s; see handoff
for exact command and all failure categories. Scoped Ruff and git diff check pass.
Do not claim WIP release-ready or reuse prior native source proof for new edits.
Installed MT5 remains open by user instruction. No current native run, production
installation, ownership cutover, real Telegram send, order or Live activation done
while closing this checkpoint. Next worker: finish all remaining plans, independent
reviews and regression fixes, preserve real Observe/activation evidence gates.
