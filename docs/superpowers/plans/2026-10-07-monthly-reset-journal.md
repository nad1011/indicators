# Monthly reset journals

User request: every calendar month starts a fresh account; report average monthly
trades, profit and ending account values, plus actual trades and explanations.

- [x] Test NY month boundaries, DST, independent sizing/floor and terminal marks.
- [x] Slice the frozen candle series with pre-month context; run existing 39
  configurations at both cost levels independently for each month from $10,000.
  Keep entry/SL/TP, management and seven-day fee reserve unchanged for comparison.
- [x] Record end-open positions as floating P&L, without inventing a close or
  carrying them into the next independent account. Show realized and marked
  profit separately. Average full months separately from partial endpoints.
- [x] Export a separate monthly-reset journal, CSVs, source/code hashes and
  simple comparison. Display actual loss percentages and reserve sizing.
- [x] Verify all monthly starts, trade admission windows, balances, equity,
  monthly sums, source hashes and UI; run the full test suite.

No production orders, Pine edits or changes to frozen historical outputs.
Do not use Astra models. Implement inline; existing authorization permits this
report/backtest change without another approval loop.
