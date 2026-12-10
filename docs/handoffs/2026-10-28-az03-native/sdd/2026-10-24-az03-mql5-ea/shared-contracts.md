
Native source: `mt5/Experts/AZ03.mq5`; `mt5/Include/AZ03/*.mqh`; test harness
`mt5/Experts/AZ03Harness.mq5`; fixture-only broker under `mt5/Tests/AZ03/`.
Network services live under `mt5/Services/`; installed binaries/data stay outside Git.

Python port tools: new `src/az03_native/{reference,contracts,fixtures,compare,migration,certificate}.py`.
These are offline/read-only tools, not another execution engine. Add their empty
package initializer in Task1. Existing `src/az03_mt5/strategy.py` and transitive
indicator modules remain the reference; no changes to their decision behavior.

`Types.mqh` defines `AZBar` (server/UTC open and close, OHLC, volume, optional
spread, original row ID), `AZSymbolSpec`, `AZClockMap`, `AZQuote`, `AZSetup`,
`AZDecision`, `AZAccountSnapshot`, `AZCosts`, `AZPlan`, `AZDailyEvidence`,
`AZPositionState`, `AZIntent`, `AZState`, `AZEvent`, `AZHealth`, `AZError`.
Setups include source/family, original IDs/priority, all original times, H1/sweep/
region/protection evidence, ATR and SL/TP. State contains per-position arrays,
consumed regions, attempts and intents; no singleton `position` field.

`contracts/az03-native-v1.schema.json` defines persisted/wire forms and required
fields. IDs are strings; UTC timestamps are ISO8601 with timezone; unknown broker
epochs retain `time_basis="broker"`. Dynamic evidence is typed internally and
encoded with explicit field order only where Python identity construction needs it.

Native functions below return `bool` for success, put failure detail in `AZError
&error`, and never silently convert a failed result into empty valid data.

**Commands after Task1:** PowerShell `$env:PYTHONPATH='src;tests;scripts'` and
`.venv\Scripts\python.exe`. Native gate shorthand in tasks means:
`& .\scripts\test_az03_mql5.ps1 -Suite <suite> -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json`.
The controller explicitly authorized reuse of the user-authenticated private DEMO
root because fresh credential-free MT5 roots cannot start Tester. The manifest
contains only nonsecret allowed/forbidden account bindings; credentials remain
in the private root and are never copied. Native provisioning checks exact root,
DEMO mode, USD, login/server, and rejects the evaluation login/server before writes.
Set `AZ03_NATIVE_INTEGRATION=1` to run fresh native invocations from the Python
integration tests. Ordinary Python suite skips these opt-in gates. Native proof
must pass for both smoke and deliberate RED, including retained immutable journals,
all compiled inputs/current sources, and runtime/compiler binary snapshots.
Runner must emit `native_summary.json` with failed0, expected case count and a fresh
run nonce; process exit0 alone is insufficient.
The report contains `cases`, keyed by the exact case names in assertion blocks
below. Values are actual native observations, not copied expected fixtures.
Python tests load these results to make the shown assertions; fixture setup
uses the task's interfaces and frozen input vectors. Each task adds its named
case and broader listed coverage to the native suite registry.

## Task 3 feed and journal handoff

`CAZFeed.Configure(symbol,map,source,error)` accepts an externally owned
`CAZRateSource*`; NULL selects the built-in native `CAZNativeRates` source.
`Observe` supplies both timeframes atomically, at most256 M5/128 H1 rows in
ascending nonoverlapping order including a later observed native successor. Initial
reads are positional latest
windows. Incremental reads locate the exact last accepted open via
`iBarShift(...,true)`, then request the bounded positional chunk forwards from
that overlap. Unavailable exact overlap waits; available long outages walk forward
without skipping to the newest bar. Tick epoch and latest M5/H1 successor times
are checked before/after the two native reads. `TimeGMT` supplies no UTC evidence.

Clock `rows` are explicit half-open server AND UTC intervals, offset seconds,
provenance and row version; `map_version` versions the full evidence bundle.
Legacy envelope fields alone never authorize conversion. `ny_rows` are explicit
dated UTC intervals with NY offsets; missing dates/years fail. Test fixture rows
are not broker historical-clock evidence. Real broker mapping remains a release
prerequisite.

`Checkpoint(state)` stores bounded original accepted inputs (200 M5/100 H1),
original IDs/flags/volume, last mapped server progression, map identity/version,
revision blocker, observed-volume fingerprints, and pending revision events.
`Restore` checks bounds, binding, original bar/UTC validity and journal ordering,
then discards unconfirmed stability samples and monotonic timers. Two new matching
OHLC/spread observations>=2seconds apart are required; a second sample may have
the same quote epoch. New-entry eligibility of backfilled bars belongs to later
execution/persistence tasks. Ongoing revision checking covers returned overlap
and retained observations, not the entire broker history.

`feed.volume_revisions` is the uncommitted, ordered journal queue (maximum384),
with consecutive integer `sequence`, original bar ID/volume, observed volume and
original server observation epoch. `next_revision_sequence` and
`last_acknowledged_revision` persist issued/committed cursors. Separate bounded
`volume_fingerprints` deduplicate repeated observations of the same revised volume;
original decision input remains immutable. Pending events never auto-drop or get
overwritten when input leaves retention. Fingerprints may be retired only when
that input leaves retained/pending observation scope.

Task9 must durably commit pending events and the corresponding checkpoint, then
call `AcknowledgeVolumeRevisions(through_sequence,error)` for that committed prefix
and persist the returned acknowledgement cursor. Duplicate already committed
acknowledgements are idempotent; future/negative sequences, corrupt ordering and
missing queued events are rejected. A failed durable write must not acknowledge.
Queue capacity blocks further feed advancement explicitly until durable handoff;
there is no lifetime384-change ceiling once this handoff is integrated. Task3
contains no writer and does not auto-acknowledge.

Ordered positive observed gaps pass unchanged through Poll and Restore. They are
neither rejected nor filled, and no future closure calendar is inferred. Completion
requires a later nonoverlapping native successor observed at/before the source
cutoff, with mapped UTC no earlier than the prior bar close; a supplied future row
cannot prove completion or H1 availability. Overlap/backward ordering and invalid
bar duration/data remain errors. H1 coherence uses the latest actually observed,
valid mapped H1 interval whose nominal close strictly exceeds the M5 cutoff in
both server and mapped time. This permits reopening M5 input before the first
postgap H1 closes while retaining genuinely delayed H1 successor protection.
Only stable completed H1 with close<=processed M5 cutoff may be emitted.
A stale quote (>60seconds of monotonic time with
no mapped server progress) withholds readiness/output before any new-bar commit;
no-new-quote weekends cannot fabricate successors. Reconnect/CopyRates failures
return recoverable waiting, not a durable halt. The 60second freshness threshold
is an operational conservative feed gate, not a strategy filter or timezone rule.

An integrity revision on an already observed closed row (OHLC, spread presence/
value, original row ID or exact quality_flags array) blocks the feed. Original
accepted input is retained unchanged; `integrity_revision` stores the named field
and both original and observed full bars. `blocked_reason` and health identify
that field explicitly. Restore retains this blocker and its diagnostics. This is
an evidence-integrity guard, not a new strategy quality filter or bar exclusion.

Fix round1 input validation: both observation and Restore use the same native
finite-positive-OHLC/geometry/volume/spread predicate, matching frozen Candle.
Zero and negative prices cannot enter the accepted decision input arrays.
