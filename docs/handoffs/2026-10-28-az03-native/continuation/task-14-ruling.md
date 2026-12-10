# Task 14 ruling — migration and cutover (filed BEFORE implementation, 2026-10-28)

Account and cutover status: **NOT READY. No account, terminal,
chart, or cutover is assumed ready. No cutover is performed by this
task.** This ruling decides the six advisory proposals from the
preflight. It is a decision document, not a migration record.

## Rulings

1. **Ownership-only scope — ADOPTED, with one amendment.**
   New `src/az03_mt5/ownership.py` plus narrow gates in `runtime.py`
   (main, before MT5 init, except `stop`/`status` which must always
   work), `execution.py` (`enabled()` fail-closed plus a
   `require_python` check immediately before each `order_send`),
   `manual_be.py` (covered by its existing `gates()` → `enabled()`
   calls at three boundary points, plus the same owner check in
   `enabled()`), and `web_service.py` (`command()` live/observe
   launch and `manual_be()` enqueue). `web.py` needs NO gate: it is
   read-only dashboard rendering; its service layer carries the
   gates. No strategy, risk, TP/SL/BE, lock or notification rule is
   reinterpreted by this task.

2. **Canonical durable ownership values — ADOPTED, with a narrower
   registry.**
   Values are `python`, `native`, `handoff_pending`; anything else,
   a malformed config document, or a migration-handoff record with
   no matching config owner is **blocked** (Python writes refuse).
   A missing `execution_owner` key in a config with no handoff
   record keeps the legacy default `python` — this is the only
   backward-compatible default. The registry is NOT a new
   `%LOCALAPPDATA%/AZ03-ExecutionOwners/` directory: ownership
   lives in the existing home `config.json` plus the migration
   handoff record `migration-handoff.json` in the same home, so
   there is exactly one home to back up and no second store that
   can disagree silently. Binding-keyed lookup (server/login/
   symbol/magic) is enforced inside `verify_migration`, not by a
   separate registry.

3. **OS lock order and state machine — ADOPTED as written.**
   Order: OS singleton/process lock first, then reread owner,
   then act, then reread owner at the send boundary. States:
   `prepared` → `fenced` → `staged` → `imported_observe` →
   `committed_native`. Only `apply-observe` moves a prepared
   artifact to `staged` (and fences Python by setting
   `handoff_pending`); `committed_native` is **not** performed by
   any script in this task — it requires an explicit user action
   in MT5 after the EA has imported the handoff in Observe mode.
   No script in this task enables Live, attaches a chart, or
   enables AlgoTrading.

4. **Strict source preservation — ADOPTED.**
   The migration artifact is a verbatim copy of the durable
   legacy state (binding, halt, intent, amendment, consumed,
   ledger summary) plus a hash. No strategy reinterpretation, no
   recomputation of entries, BE, or costs. If any field cannot be
   copied verbatim, migration refuses.

5. **Missing-history halt resolution — ADOPTED with a restriction.**
   `inspect` and `prepare` never recover a halt. A recovery is
   allowed only as a separate, explicit recovery artifact whose
   hash is allowlisted by the user at apply time, and only when
   that recovery is fully proven in the Windows lane. No recovery
   artifact is created or allowlisted by this task, and no
   recovery is assumed here.

6. **Versioned read-only broker envelope — ADOPTED.**
   Envelope `az03.migration.broker.v1` with server/login/symbol/
   magic, positions, orders, amendments, halt, and daily-evidence
   age. Command matrix: `inspect` (read-only summary),
   `prepare` (write prepared artifact only), `apply-observe`
   (verify envelope + fence Python + write staged handoff).
   There is no `apply-live` command.

## Hard refusals (unchanged from the brief)

Halted or unknown execution, open AZ03 positions, pending orders
or amendments, wrong account, expired daily evidence, or a
changed artifact hash all refuse migration. No halt/ledger file
is deleted, no order is closed to force migration, and Live
stays DISABLED.
