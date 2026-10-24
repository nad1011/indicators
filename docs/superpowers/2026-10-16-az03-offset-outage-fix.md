# AZ03 stale quote offset alias

User reported `broker offset changed; clock revalidation required` on
2026-10-16 Bangkok time. Saved state and verified live clock were both +3h;
the terminal later returned fresh +3h quotes. During the quote outage, the old
tick aged across an hour and the unconstrained rounded offset became +2h.
The runtime latched that inferred offset change. Existing explicit clock-halt
recovery only recognized `stale or ambiguous broker clock`.

Once an offset is saved or verified, use it as the anchor for tick age in
feed loading, executable quotes, preflight and pending-fill reconciliation.
Old ticks remain non-executable; an apparent smaller offset is not adopted.
A real smaller offset cannot be distinguished from an old tick using one
timestamp, so it also remains non-executable until separately reconciled.
Future timestamps and nonfinite timestamps are rejected. No DST mapping,
historical archive conversion, strategy, risk, SL, TP or BE criteria changed.

Explicit Verify can now recover either exact clock halt string using the
existing reconciliation gate: stopped singleton, fresh successful verification,
same stored/configured offset, original account binding, flat account without
pending orders, no unresolved intent/amendment/tracked position or new bot deals.
The full old state is audited before clearing only halt. It never migrates the
saved offset or resets regional locks. Real offset migrations remain unsupported.

Regression tests reproduced the outage, same-offset false-halt recovery and
an hour-shifted pending-fill timestamp. The latter was independently found in
review and corrected before final deployment. Tests also cover nonfinite quote
epochs and execution/offset/lock/deal recovery refusals for both clock halts.
Final review found no remaining Critical/Important issues.

Verification: full suite 1851 passed in 35.79s, clock suite 41 passed in 1.56s,
scoped Ruff and git diff whitespace checks passed. No financial research rerun.

The dashboard independently completed fresh Verify and Preflight at +3h and
recovered the false halt using the guarded path. Its runner had started before
the final reconciliation patch, so it was then cooperatively stopped/started
through authenticated dashboard controls. Consumed regions, attempts, binding,
offset, intent, amendment and tracked position were preserved exactly. No native
order or synthetic position was created for this verification. Dashboard and
Telegram process were not restarted. Local operational evidence is in
`reports/nas100/az03-clock-offset-20261016/` (ignored by Git).
