
- No replacement numeric position cap; retain original source merge and regional one-fill/new-structure rules.
- Planned price loss <=100 USD at entry quote; costs/slippage additional; structural SL buffer `max(tick, 0.25 * original ATR)`; fixed TP2.25R from actual fill, outward rounding.
- Preserve liquidity BE: separate earlier close >1R, six contiguous previous M5 bars, sweep and rejection body >=0.25 original ATR.
- USD hedge account, bound server/login/NAS100/magic; total floor90000USD, verified Summer daily fraction0.03, existing operational buffer200USD.
- No new research/optimization, database/Pine/third-party EA edits, live test orders, close/partial-close controls or automatic live activation.
- All trading, BE, calendar acquisition and Telegram delivery work without Python or the dashboard.
- Preserve existing dirty authorized Python fixes; freeze their exact bytes. Do not reset/stash them indiscriminately or port only Git HEAD.
- All plans require independent review and real native test results; never select `gpt-6-astra` or claim a model change.
- Execution starts only after this written plan is reviewed and the user selects an execution method. Use worktree skill at execution time; carry the frozen reference into that worktree.
