# AZ03 Observe provisioning and initial-capital risk addendum

Implements the user's authorized steps 1–2 after ROUND10. The final correction
is **1% of initial capital**, not current equity: initial capital is USD100,000,
so the native planned entry-to-SL price-loss budget is USD1,000. Lot steps and
broker volume limits can reduce the achievable loss. Commission, financing and
slippage reserves are additional; account-wide daily/total/margin admission
remains unchanged. Existing positions retain their original risk and stops.

## Clock maintenance

Do not infer broker DST from the New York calendar. Prepare only explicit dated
intervals supported by retained independent alignment evidence. Uncovered times
remain blocked, including future transitions. New York rows use dated IANA
America/New_York evidence independently of broker-offset rows.

Add an explicit MT5 Review/Confirm action `clock_extension`, using the existing
typed configuration payload. It is allowed only for an already configured,
requested-Observe, flat account, with no pending orders or unresolved execution.
The configuration identity/version and every non-clock field remain identical.
Clock lineage identity/version, envelope and original interval prefix remain
identical. Only ordered forward broker intervals and optional forward NY
intervals can be appended; both server and UTC overlap/backtracking refuse.
Require a new evidence ID and finite bounded rows. Gaps are explicit, never filled
or inferred. A no-op, deletion, historical edit or arbitrary metadata change
refuses without a journal mutation.

Update the saved strategy map transactionally, then use existing staged feed and
strategy Restore to validate retained original timestamps before commit. Preserve
regions, attempts, feed bars, source cursor, service sequence and collection
identity. Existing exact-map service validation requires fresh matching service
proof before clock capability returns; an old publication cannot authorize the
new map. Ordinary configuration retains its immutable-clock guard.

Clock-only maintenance may carry an expired but otherwise structurally valid,
unchanged economics policy. It does not refresh that policy or grant entry
readiness. A subsequent ordinary configuration can renew costs after mapping
is restored; simultaneous expiry must not create an unrecoverable circular gate.

## Actual local proposal

Build an unconfirmed, account-bound configuration from private binding, measured
symbol economics, retained ledger anchor, exact build/reference hashes and the
bounded historical clock evidence. Keep all account identifiers/history local.
Write an immutable proposal and a human-readable expiry/limitations manifest.
Preview and encoding grant no authority. Do not attach EA/service, toggle
AlgoTrading, fence/import/commit migration, amend positions, send orders or send
Telegram messages. Production Live remains disarmed.

## Verification

Native behavioral tests must cover fixed1,000 sizing at different equity levels,
lot flooring/minimum, independent costs, aggregate admission, send revalidation
and preserved actual fill overruns. Test accepted append/restart and rejected
historical mutation, identity/non-clock edit, overlap, stale service proof,
exposure and unresolved intents. Python tests exercise actual proposal bytes.
Fresh accepted native proofs are required before installing changed native
bytes; retained ROUND10 proofs do not certify the new closure.
