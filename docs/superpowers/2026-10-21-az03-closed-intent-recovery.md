# Verified closed-intent recovery

The user requested unblocking live and questioned why position loss is only
70–80 USD despite a 100 USD requirement. These are related but distinct.
Sizing currently budgets 100 USD including reserve. Order 618300422 had 72.32
USD native price-to-stop loss plus 27.72 USD reserve after actual fill, total
100.04 USD. Its entry quote plan was 99.456 USD total. The actual-fill guard
latched; once SL exited, reconciliation retained the intent and replaced the
halt with `intent_without_verifiable_open_position; inspect orders/deals`.

New read-only proof requires a saved successful full order result, retained
attempt/region locks, one full entry, complete opposite-side exits, exact native
order coverage, matching ownership/identity/volume/protection and an unchanged
verified offset. Duplicate, partial, foreign and unrelated bot deals fail closed.

Explicit Verify recovery additionally requires a stopped singleton, fresh
successful verification, a bound connected USD hedge account, no positions,
pending orders or amendments, two identical order/deal proofs and an unchanged
account/state snapshot. A complete previous-state and broker-history audit is
saved before clearing only halt/intent/position. Attempts, consumed regions and
last close are preserved. No trade APIs are called.

Runtime can retire an already fully closed intent without introducing a false
missing-position halt when no halt exists. It never clears a pre-existing halt.
Unknown sends, nonfull results and incomplete histories remain blocked.

Verification: 22 new tests cover successful recovery, state/lock preservation,
runtime closure and refusal cases. Full suite 1940 passed in 44.64s; subsequent
89 scoped tests passed after adding arithmetic-error handling. Scoped Ruff and
diff checks passed. Independent review found no Important issues. Native
read-only proof confirmed the real position had two deals and two orders,
net -75.48 USD. Verify then recovered it at 2026-10-21 04:27 UTC; state comparison
confirmed only halt/intent/position changed. Dashboard Verify reported no blockers.
The bot remains stopped; no financial request or historical signal replay issued.

The user subsequently selected 100 USD price loss to structural SL with
costs/slippage additional. The new `price_to_stop` sizing mode implements this
separately from recovery; see `2026-10-21-az03-price-risk.md`. The saved order
above remains evidence of the previous inclusive policy.
