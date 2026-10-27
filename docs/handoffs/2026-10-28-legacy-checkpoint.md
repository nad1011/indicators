# Legacy AZ03 checkpoint — 2026-10-28

User requested stopping implementation and committing/pushing all unfinished work
for another device. This branch preserves the original checkout's pending Python
recovery, broker clock, volume-only revision, daily evidence, price-to-stop risk,
dashboard and associated tests/docs. This is a preservation checkpoint, not a new
release or a claim that all tests were rerun today.

Continue the native EA project on `feature/az03-native-mql5` using
`docs/handoffs/2026-10-28-az03-native/README.md` on that branch. It contains the
approved plans/spec links, portable progress/review reports, frozen reference
archive, exact active fix-round state and outstanding gates.

Do not merge this branch into the native branch merely to recover these fixes:
native commit `e06e4b37e7b330e16701d564e929cd492f39ec42` already preserved the
authorized Python baseline before freezing its comparison reference. Compare
bytes and history before any integration. No research, trading or migration was
performed for this checkpoint. Credentials, live execution state and market data
remain local and must not be recovered through Git.
