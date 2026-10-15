# Sweep/break/first-retest independent pre-run review

No Critical or Important findings against frozen FSM rules. Ready for declared
simulation after input checks. Reviewed source/spec/tests/runner; original fixed
account/BE unchanged and no reviewer source edits.

24 supplied plus three independent scratch checks pass,27 total. Scoped Ruff
passes. Reviewer checks use analytically exact frozen ATR2 with mirrored .5ATR
displacement/.25ATR retest body equality, preserved original two-pivot forming
clocks, and cash15:55 retest versus actual16:00 fill rejection. Scratch checks:
`reports/nas100/sweep-break-retest-review/test_independent_review.py`.

Known width2 pivots are added after current evaluation; both campaign pivots are
already confirmed before sweep open. All >=tick penetrated pivots are consumed
before seed filters; unpenetrated valid opposite selection freezes original
identity/formation. Busy state captured at bar start prevents consumed hits from
replacing even a campaign completing/canceling on that bar. Gap resets state/ATR.
Current confirmation cannot provide samebar sweep/break/retest transitions.

First tick closing break consumes weak body; subtick cross preserves attempt.
Phase bars1–6 eligible/bar7 expiry. First retest touch consumes weak/failed hold.
Original sweep extreme exact touch/subtick extension are allowed, >=tick breach
cancels. Internal frozen Decimal ATR prevents later large bars changing required
body. Source prefix is causal and physical priority stable.

SL union includes all sweep-through-confirmation OHLC plus both known prices,
outward .25ATR/tick. Campaign lock is full region; tokens remain original two
confirmed pivots rather than later break/retest candles. Completed H1/cash
checks apply throughout phases; actual entry cash check remains independent.
Fixed account retains2.25R, known earned liquidityBE, entry risk/floor/margin.

Minor semantic note: two-sided hits reject a new seed. Existing pending phase
is evaluated before consumed unrelated new pivot hits; it can finish while new
hits are discarded as busy. This matches one pending campaign processing and
busy-at-bar-start rule. Do not reinterpret rejection journals as cancelling a
separate existing campaign unless explicitly redesigning the frozen rules.

Actual audit remains necessary for gap/floor/margin and quality exposure. Shared
data is reused history, not independent venue truth or untouched validation.
