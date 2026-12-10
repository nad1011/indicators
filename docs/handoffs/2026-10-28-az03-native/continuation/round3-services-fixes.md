# ROUND3 native services fixes

Scope: `Services/Loop.mqh`, `ClockEvidence.mqh`, `Calendar.mqh`, `ServiceRuntimeCases.mqh`, `ServiceDeliveryCases.mqh`, plus coordinator-authorized optional-string initialization in `Services/Outbox.mqh`. No strategy, risk, Live guard, ownership, Controller, registry or harness changes by this worker. No native/MT5 launch, real HTTP, notifications or trading actions by this worker. Native reruns are serialized by the coordinating agent.

## Genuine RED evidence

Native nonce `78a9d4c987fc418782f440251ce0b180`, evidence `.tmp/round3-native-services-fix1/78a9d4c987fc418782f440251ce0b180/provenance.json`: 264 assertions, 26 failures. Only the last run's journal interval at 23:43:18–23:43:19 was inspected; older historical runs in `native-journal.log` are not included.

Failure groups: two request-event consumer identity assertions; one calendar week ID assertion; seven clock assertions; sixteen restart/recovery assertions. Existing failing native assertions provide the RED for the changes below.

## Confirmed causes and first patch

1. **Calendar week identity:** `AZParseCalendar` passed Monday epoch seconds into `AZCivilDateText`, which accepts epoch *days*. The actual saved checkpoint has `calendar_id: "ff-week-"`. Convert Monday seconds to days at that call. Keep week boundaries, UTC mapping, exclusion windows and all calendar gates unchanged.
2. **Checkpoint write/read mismatch:** `SaveCheckpoint` wrote raw state JSON using `AZServiceWrite`, while `LoadCheckpoint` requires `AZLoopEnvelopeRead` schema-1/hash/state_json envelope. Actual saved `service-state.json` artifacts are raw state objects, explaining all restart refusals before digest rebuild can run. Writer now computes SHA-256 over exact state JSON and writes the envelope already required by the reader. No raw JSON fallback or reset was introduced. Existing missing/corrupt publication recovery and substituted-map refusal assertions stay intact.
3. **Clock failure reason parity:** native `AZValidateClock` returned `service_clock_empty` for fewer than two samples; the existing native assertion and Python mirror `service_contracts.py:321–322` require `service_clock_source`. Native reason now matches the declared contract, while still refusing the sample set.
4. **Clock fixture lifecycle:** fixture shrank `samples` to one element then expanded it back to two, recreating the second struct with empty `source`. It restored epochs and durations but omitted `source`, causing the skew/map/expiry/proof cases to fail the earlier source gate. Restore `google_generate_204` explicitly on the recreated second sample. No production gate weakened.
5. **Delivery investigation:** preserve both failing consumer identity assertions. Add failure-only native diagnostics for found/consumed, event ID/name/reason/proof/ticket/position/error. The manual compound expression is evaluated once into `manual_consumed`; all its original predicates remain in the assertion. Existing native producer artifacts already show the expected IDs, unknown reason and manual ticket, so changing the expected identity without a decoder diagnostic would be unjustified.

Root's earlier compile repairs remain present: missing `AZHttpHeaderValue` output argument, and a mutable local for MQL const-reference codec requirements. They were not reverted.

## Verification state

`git diff --check` for these five files: passed after first patch. Assertion count unchanged at 264. First patch is frozen and handed to coordinator for a new services native compile/run. No GREEN claim yet; the two delivery assertions still require the diagnostic rerun. Final native proof and remaining defects will be recorded below when available.

## Second native run and second patch

Coordinator ran nonce `5c958daa04614afe8f76800eef1b7843`, evidence `.tmp/round3-native-services-fix2/5c958daa04614afe8f76800eef1b7843/provenance.json`: **264 assertions / 6 failures**, compile 0 errors / 0 warnings and matching guard hashes reported by coordinator. Read this nonce's completed interval at 23:48:32, not earlier retained journal failures. The first patch resolved twenty failures. `runtime_loop_restart_refetch_no_republish` passed, so its fixture was not changed.

Two failure-only diagnostics show correct IDs, found/consumed=true, expected event name/proof/reason/manual ticket, but `position=[]` still fails comparison with explicit empty string. `AZServiceDecodeEvent` creates a dynamic optional-string array; newly allocated absent slots remain MQL NULL and overwrite `AZEvent`'s explicit empty defaults. Coordinator extended scope to `Services/Outbox.mqh` for the narrow fix: initialize each slot to `""` before decoding a present field. Present empty fields remain refused and no wire gate was relaxed. The original failing assertions remain intact.

The other four failures are missing/corrupt publication rebuilds before clock validation. `BinaryIO.mqh::Text` intentionally distinguishes NULL (`-1`) from explicit empty string (`0`). `CalendarEvidence()` left absent ID/source NULL and `BuildSnapshot()` left absent clock proof NULL; checkpoint JSON serializes them as `""`, and `LoadCheckpoint` restores explicit empty strings. Their encoded snapshot digest therefore differed after restart. Normalize these three absent optional fields to explicit empty **at snapshot production**, so the published original and checkpoint reconstruction have identical bytes. The exact digest equality guard remains unchanged, including substituted-map refusal. No fallback accepts a mismatched digest.

Two native HTTP-header regression assertions were then added: `date:` and `dAtE:` must both parse the same independently fixed UTC epoch. HTTP field names are case-insensitive; the existing header scanner is case-sensitive. Source is frozen with those two new tests pending coordinator RED, and production header lookup remains unchanged at this point. Runtime assertions become 125; total services assertions become **266**. Registry ownership remains with the native-writer/coordinator agent, which was notified of the +2 delta.

## Additional real producer/monitor status contract RED

Coordinator identified another integration mismatch: `Loop::WriteStatus` writes `service-status.json` with a string schema and no commit marker, but `telemetry.read_service_status` consumes `service.status.json` with integer schema 1, positive sequence, exact binding and a separate `.json.commit` marker containing schema/sequence/SHA-256 over exact raw JSON. The native service status is therefore unavailable to the real monitor despite locally valid service.bin.

Staged three native assertions before changing the producer: status is absent before initial service publication; after the real clock/calendar producer reaches sequence 3, its canonical file has the required schema/binding/sequence and ready statuses; its actual marker carries sequence 3 and exact SHA-256 over the saved body bytes. Tests do not synthesize a status file. These add three assertions to the two header assertions: runtime 128, total services **269**. Writer/coordinator notified; header and status production edits remain pending the combined native RED run. EA `service.bin` contract is unchanged.

## Combined RED and final production patch

Native nonce `cb1cdd2ea65c45668869520f596de005`, evidence `.tmp/round3-combined-red-services/cb1cdd2ea65c45668869520f596de005/provenance.json`, completed at 23:54:16 with **269 assertions / exactly 4 failures**: `runtime_clock_date_lowercase_valid`, `runtime_clock_date_mixedcase_valid`, `runtime_service_status_matches_monitor_contract`, `runtime_service_status_committed_digest_matches_bytes`. All original 264 assertions passed, establishing the NULL fixes before the next production change. The run's registry still declared 266 at the time; treat this as behavioral RED evidence, not count-correct acceptance. Coordinator was notified and owns the registry correction to 269.

After that observed RED, changed `AZHttpHeaderValue` to scan complete header lines and compare only field names case-insensitively. Values retain original bytes; `X-Date` or text embedded inside another header value cannot qualify as a `Date` header. Existing header-spoof rejection remains tested.

Changed `WriteStatus` to the real M1 monitor contract:

- Canonical body `<bound home>/service.status.json`: integer `schema: 1`, positive current service sequence, exact binding and existing status fields. `producer_schema: "az03.service.status.v1"` identifies the producer format without replacing the monitor's numeric schema.
- Marker `<bound home>/service.status.json.commit`: only integer schema 1, matching sequence and SHA-256 of exact raw body JSON bytes.
- Body is written with the existing atomic temp/flush/replace helper, then the marker is atomically replaced last. A crash between these operations leaves checksum disagreement, so the existing reader refuses incomplete publication. No marker or body is written before the first positive committed service sequence.
- This is monitor display evidence. EA `service.bin` schema, field order and Live/readiness authority remain unchanged.

This supersedes the current-status filename/schema assertions in the historical `s3-runtime-report.md` lines 124–125 and 228–230. That report is retained as historical evidence; its original claim that the status writer already emitted an envelope was incorrect on the inspected source. No silent reader fallback to the old filename was added.

Final native source frozen for coordinator GREEN verification. `git diff --check` on all six scoped files passes. Final services count is 269; final GREEN still pending at this report revision.

| Final scoped file | SHA-256 |
|---|---|
| `Services/Loop.mqh` | `8065b2f2e99a97705c77d5d2226893f2f433418c565c4816f0b3d7184332df07` |
| `Services/ClockEvidence.mqh` | `b977c36ea258e8f4f9cb27c1cb001fd1b5c0ea7d25c8caf9eca7aacbdbbd15c7` |
| `Services/Calendar.mqh` | `739712ac5b575b9ccbd9df9df9c3cadd563281a2170b7ac8986d47dd6f5bceb5` |
| `Services/Outbox.mqh` | `9e83cee3a19ca6c7e1d17ea0bb34e7b96fa2e381ea5eadca9286afa69fd7b01f` |
| `ServiceRuntimeCases.mqh` | `40859e737862fed3d8ef926bd3fbd52ad409f8748c646a8ab8c59533b7948009` |
| `ServiceDeliveryCases.mqh` | `cf9814de0e4c37580759e1f12220795cb17dfacd9c08f00ac452ae6063ea8610` |

## Source-specific HTTP response fix (coordinator, 29 October)

Review found that `AZClockSampleFromReply` accepted only HTTP200 while the actual
Google `generate_204` endpoint returns204. Three new native assertions require
Google204 acceptance, Cloudflare204 refusal and unknown-source refusal. The
runtime fake now models Google's actual204 response separately from its generic
scripted200; no real HTTP was sent. Services total becomes **272** (141 +131).

Genuine RED nonce `0d0a5c13f20b4511af2487164a1120fd`: compile0/0,
272 assertions/14 failures with protected metadata equal. The newly realistic
response also exposed clock-dependent downstream integration failures. Minimal
production fix uses expected204 for `google_generate_204`, expected200 for
`cloudflare_trace`, and refuses unknown sources before parsing. No clock
freshness/map/expiry gate changed.

First GREEN `fd716104453e4d958cfa7f35a3ae952d`: 272/0, actual service compile0/0,
accepted by the runner. Final frozen-closure run and exact current hashes are
recorded in `round3-windows-results.json`; the earlier milestone hash table above
is historical. Actual native status files were also consumed successfully by the
production Python `read_service_status` reader, with stale=true reported honestly
after the fixture stopped. This is synthetic integration, not actual forward
network/calendar operation.
