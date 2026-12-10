# Task 14 implementation preflight — preparation only

Date: 2026-10-28. Workspace: `C:/Dev/indicators/.worktrees/az03-native`.

This is a source-backed implementation plan, not an implementation, review
approval, broker-state inspection, readiness certificate or cutover record.
No account, terminal, chart, process, test runner, network endpoint or private
legacy home was accessed. Only this report was written; no commit was made.
The workspace prohibition on `gpt-6-astra` remains in force.

Task 14 remains dependent on accepted core and companion work. S2 owns the
native services, `Types.mqh` and `ServiceCases.mqh` during its native test;
those sources are frozen for this preparation. Integrate only after S2/S3
settle, against their actual accepted closure, without invalidating an active
native run or claiming its evidence covers later source changes.

## Decisions and current gaps

Authority: approved design section 12 and main plan Task 14; the adopted
`docs/handoffs/2026-10-28-az03-native/continuation/task-14-ruling.md`;
the migration findings in `.tmp/az03-3edad72-review.md`; and M3 commit
`c17b9fd`'s actual installer receipt contract. Preserve strategy, TP 2.25,
structural SL, liquidity/rejection BE, risk, regional locks and all research
artifacts. No new financial or optimization run is part of migration.

Current `migration.py` archives only a few fields and `consumed_count`.
`Migration.mqh` checks substrings, modifies journal metadata and is not called
by the EA/controller/panel. Current Python ownership checks are reads without
shared send exclusion. `install_az03_native.ps1 -Apply` prints a sentence.
None is a usable migration producer or actual native installer yet.

### Necessary protocol amendment to record before implementation

The original ruling says no Task 14 script performs `committed_native` and
requires an explicit user action in MT5. Native MQL5 file access cannot directly
rewrite the legacy `%LOCALAPPDATA%/AZ03-MT5` config/handoff outside CommonFiles.
M3, correctly, requires both those legacy records and a committed native
receipt. Do not solve this with manual JSON edits or an automatic cutover.

Record this narrow amendment in the controller's Task 14 ruling first:

> After an explicit, reviewed MT5 **Commit migration** action has durably
> committed the native migration and emitted its native receipt, a separately
> invoked local `finalize-observe` helper may verify and reflect that existing
> native receipt into legacy `config.json` and `migration-handoff.json` under
> the bot and ownership OS locks. The helper cannot authorize or independently
> commit migration, cannot create an absent native receipt, and cannot request
> Live. There is no `apply-live` command.

This proposal was supplied by the parent controller during preparation. This
report does not itself adopt the amendment or perform any action it describes.

## Exact source archive and operational mapping

Require existing, explicitly supplied source files; never let missing
`state.json` construct an empty `StateStore`. Preserve original bytes privately
with path, byte length and SHA256, plus the complete typed version-1 document,
including unknown extensions. Relevant inputs are config/state, manual registry,
readiness/daily evidence, ledger evidence and a consistent exported feed archive
when supplied. Do not copy or print credentials into public reports. Keep the
original source hashes distinct from hashes of the derived native payload.

| Legacy source | Native destination and exact rule |
| --- | --- |
| `state.binding`, config server/login/symbol/magic | Validate agreement first. Native `AZBinding` uses exact server/symbol strings and decimal login/magic strings, never floating point. Preserve original numeric/string representation in the byte archive. No new magic or namespace resets locks. Default `NAS100` is not proof of a missing binding. |
| `consumed[]` | Import every row, in order, into `AZState.consumed_regions[]`; preserve the entire original row in the immutable archive. `id` becomes `region_id`; `setup_id` stays `setup_id`; `evidence` becomes `evidence_id`; `low/high` retain their exact decoded finite double values; `entered` supplies UTC text and UTC epoch `entered`. `structure` string becomes `structure_id`; original null may map to empty native string only with explicit null provenance retained and predicate-equivalence checks. Never regenerate any ID. |
| Consumed extensions | Preserve `known_at`, optional `first_open` and all unknown fields verbatim in the archive. They are not substitute `entered` values. Current native consumed rows cannot hold these fields; do not label the typed projection a verbatim root-state copy. Refuse unsupported operational semantics instead of discarding them. |
| `attempts: list[str]` | For each original string, `AZAttempt.id = original`, `setup_id = original`, `utc = ""`, `status = "legacy_recorded"`. Legacy only records attempted setup IDs, not per-attempt time, fill or completion status. The status labels provenance, not success. Preserve order and exact list in the archive. `CAZExecutor.Attempted` checks `setup_id`, so populating only `id` would not fence retries. |
| Duplicate/invalid attempts | `AZJournalStateValid` currently refuses duplicate native attempt IDs. Reject an unsupported duplicate legacy list; never silently deduplicate or create replacement attempt IDs. Empty/non-string IDs refuse. |
| `last_close: datetime or null` | Retain the exact typed wrapper/null plus exact UTC value in durable migration metadata. It is a completed M5 processing watermark persisted **before** Python scans; it is not a feed observation epoch or proof a setup was sent. Add an imported-close execution exclusion so closes at/before it cannot become new sends. Native strategy warmup can replay observations without financial admission; do not discard bars or pretend an empty native checkpoint is the old Python checkpoint. |
| `offset`, `bootstrap`, source feed evidence | Archive exactly. An inferred offset does not become a certified `AZClockMap`, live-clock proof, native `feed.last_server_epoch`, H1 checkpoint or strategy state. Map UTC close to native server time only through an explicit, verified clock map with a unique round trip. No guessed fixed offset or calendar rule. |
| `halt`, `intent`, `position`, optional `amendment` | Archive in full. Any non-null halt, tracked bot position, unresolved intent or ordinary/manual amendment refuses cutover. Default flat migration creates no native position or intent. Do not silently import unknown execution as an empty array. No halt recovery artifact is created by this task. |
| `manual-be.json` | Archive binding, records, commands, events and amendment phases. A pending manual amendment refuses handoff. Old `watching`, `be_set`, released/expired records or queued consent never populate native manual-management permission. Manual positions remain untouched and need new explicit native consent. |
| Old mode/authorization | Archive exactly; native `controls.requested_mode` is explicitly `Observe`, with no activation capability. A legacy `live_authorized` flag confers no native permission. |
| Daily proof and ledger summary | Archive original day, binding, offset, decimal-money strings, exact ledger hash/prefix and freshness records. Legacy daily binding has program, manual binding omits symbol; validate these separate shapes rather than equating dicts. Never promote archived proof into current official native baseline merely because its age is under 24h. |

Conversion is strict: timezone-aware datetimes, explicit UTC conversion,
finite values, valid bounds, declared input schema and complete ID provenance.
Current consumed `entered` is integer seconds and native fresh-structure
comparisons use it. Subsecond legacy `entered` cannot be truncated without
changing the lock predicate: refuse it unless a separately reviewed precision
extension preserves the predicate. Likewise reject ambiguous/noninvertible
clock mappings, unsupported source wrappers or operational extensions. A
faithful archive is always required; archive fidelity alone does not prove the
native operational projection preserves behavior.

The frozen reference is a real supplied manifest and retained bytes, not the
current CLI default string `frozen-reference`. Bind its exact byte SHA256 to
the artifact, native build header, local configuration and receipt. Current
runner pins reference manifest SHA256
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Verify the actual approved manifest; do not refreeze current legacy ownership
edits or rewrite archived hashes. Preserve region/evidence/structure/setup IDs
as source identities; never replace them with migration/reference hashes.

## Minimal durable native integration

Use one immutable, bounded migration artifact containing original byte hashes,
the complete encoded legacy state, binding/reference identity, original source
home identity, the strict projection and its hash. Keep `az03.migration.v1`
compatible only through an explicit required projection version; old truncated
artifacts must fail completeness checks, even if their old hash is valid.
Define canonical JSON bytes once in Python; MQL verifies the exact retained
bytes/digest, not a JSON document reconstructed using different spacing. Native
decodes a typed bounded payload with `CAZBinaryIO` and checks `io.End()`; no
substring validation and no generic trust in the Python verifier.

Add a small typed durable migration checkpoint to `AZState` after the service
freeze: artifact/source/reference/projection hashes, phase, exact original
last-close optional text, representable UTC/server close watermarks and clock
identity, imported sequence and import/commit owner generations. Keep the source
archive immutable and bind its digest in that checkpoint. Extend full-state
codec, Python mirror and field/vector fixtures together. Current full-state
codec has no optional extension framing: explicitly version the new encoding
and either support old reads or refuse old target journals without changing
them. Never silently append a new field under an indistinguishable old schema.
Do not alter pure strategy checkpoint contracts or serialization unnecessarily.

`CAZJournal` supplies sequence/generation. The importer must never increment
owner generation or reset sequence itself. Only import into an explicitly new
target, or a demonstrably untouched initial Observe journal under its current
owner; any conflicting pre-existing native book is a refusal, not a reset.
Define/test that untouched condition; a nonempty consumed/attempt/position/
intent/manual history or conflicting migration checkpoint always refuses.

Runtime hooks, after dependencies pass:

1. `Controller.mqh` includes `Migration.mqh`. During Init, acquire native
   ownership, configure/load journal, then inspect the declared staged import
   before initializing consumers or making configuration/feed commits. A
   matching already-imported checkpoint resumes; never copies rows twice.
   Candidate state is fully validated before one journal commit. For an absent
   journal, parse/validate before `Create`; do not create an empty live book as
   the acknowledgement of an invalid import.
2. Native import verifies staged marker, artifact byte SHA, complete projection,
   binding, reference/build, no conflicting native state and current native
   account/flatness evidence. Unknown/disconnected evidence is pending. Commit
   consumed rows, attempts, exact watermark metadata and `Observe` together.
   Publish `imported_observe` receipt only after journal commit/flush succeeds.
3. Keep imported legacy watermark separate from live `controller.last_strategy_close`
   and `feed.last_server_epoch`. `ConfigureRuntime` currently initializes empty
   feed/strategy from reviewed config; subsequent warmup may process old bars.
   Admission must exclude imported-or-earlier UTC closes as well as current
   startup/server cutoff. No skipped observation, reconstructed legacy source
   state or reset-on-restart inference is permitted.
4. Extend `AZControlRequest`/Panel with a dedicated typed **Commit migration**
   action. Review shows binding, artifact/reference/source hashes, consumed and
   attempt counts, watermark, native journal sequence/generation and Observe.
   Require the existing local review/confirm timeout; a file merely proposes
   the action. Controller rechecks the current owner, account and imported
   checkpoint, commits the phase, then publishes the native commit receipt.
   Neither button nor receipt grants Live or manual adoption.
5. Resume receipts from journal truth after a publication crash. An external
   receipt without the matching committed checkpoint refuses. Matching repeat
   import/commit is idempotent; another hash, source home, binding or reference
   refuses. Generation changes require current ownership/reconciliation; do not
   replay an old-generation capability or forge a new receipt from an old file.

## Ownership exclusion and apply transaction

There are exactly three legacy financial send sites: entry and SLTP amendment
in `execution.py`, plus direct `e.api.order_send` in `manual_be.py`. Enclose
each final owner reread **and actual send** in the same OS guard used by
migration fencing. A check before acquiring a lock, a second check after the
send, or `enabled()` alone cannot close the race. Preserve already-recorded
attempt/intent/amendment uncertainty on refusal; never retry a financial send
to recover a file/owner failure. The SLTP path includes actual-fill TP repair.

Use `bot.lock` as the stopped-runner exclusion and one coherent OS ownership
guard for home record transactions. Order for a running legacy runner is
`bot.lock` then short-lived ownership guard; apply/finalize take the same order.
Legacy startup obtains its bot/process exclusion before rereading owner and
before MT5 initialization or source mutation; reload checks owner before feed/
state writes. Retain `stop` and read-only `status`. Gate verification/install,
web launch and manual enqueue under the relevant existing control exclusions;
queued workers still face the CLI/send checks. Do not acquire locks in the
reverse order, and do not try to reacquire a non-reentrant ownership lock through
`enabled()` inside its own send guard.

Choose and test a genuinely shared Windows lock primitive. Current Python
`msvcrt.locking` byte-range lock and M3's `FileShare.None` whole-file open must
be demonstrated compatible or unified; equal filenames alone are not evidence.

Home-only owner markers also do not fence another home for the same binding.
Minimal cross-home exclusion can use a non-registry CommonFiles binding-keyed
`execution.guard` held by native for its session and by Python around sends,
with equivalent deny-sharing semantics and lock order shared guard then home
ownership guard. Native acquisition and cutover must use it too. Python also
refuses a valid or uncertain native handoff/import/commit marker in that existing
binding namespace even when native is stopped; otherwise a second home's absent
key regains Python ownership. Validate canonical source-home identity from the
artifact/receipt. This introduces no second ownership registry: durable owner
values still live in config/handoff, with the native migration receipt as
required evidence. If the explicit common namespace cannot be established,
refuse migration; do not claim machine-wide exclusion from a home-local lock.

`apply-observe` requires complete fresh versioned broker evidence: explicitly
present positions/orders/amendments, exact binding, capture time, trustworthy
clock/day, daily-proof validity, coherent history/ledger and verified terminal/
data paths. Missing arrays are unknown, negative/NaN/future age is invalid, and
24-hour age alone cannot span a new server day. Recheck source byte hashes,
current config binding/owner, manual amendments/queued actions and stopped bot
while holding exclusion. No inference of flatness from old caller-supplied JSON.

Back up original local records privately, hash them and write a transaction
record before fencing. Set `handoff_pending` under exclusion, then atomically
publish staged artifact/projection/marker in the verified CommonFiles binding
namespace. This is multiple ordered durable writes, not a fictional multi-file
atomic rename. Any interruption remains fenced/unknown; no automatic Python
rollback. Keep config/handoff disagreement fail-closed. `read_owner` must validate
both records and their binding/state, rather than returning any present config
owner without inspecting a contradictory handoff. Missing valid legacy key
with no handoff retains Python compatibility; malformed/missing post-cutover
evidence does not.

## Marker handshake and M3 contract

| Phase | Durable truth and allowed next action |
| --- | --- |
| `prepared` | Private complete artifact; owner stays Python. Inspect/prepare do not stop processes, acquire production locks, recover halts or write config. |
| `fenced` | Transaction/backups written under exclusion; Python owner becomes `handoff_pending`; incomplete staging remains blocked. |
| `staged` | Legacy handoff and CommonFiles staged artifact/marker share exact artifact hash/binding. User explicitly attaches the validated EA in Observe; no script attaches it. |
| `imported_observe` | Native journal commits exact locks/attempts/watermark once; native imported receipt references that commit. Legacy owner remains pending. User reviews native import and explicitly confirms Commit migration. |
| Native `committed_native` | Journal records the explicit user confirmation in Observe; native publishes the exact committed receipt below. Still no Live. |
| Reflected `committed_native` | Only the amended `finalize-observe` helper verifies the existing native receipt/journal identity and current source transaction under exclusions, then reflects config=`native`, handoff=`committed_native`. A crash between record replacements remains blocked and can finish the same reflection idempotently. |

M3 consumes `<TelemetryRoot>/migration.commit.json` and
`migration.commit.json.commit`. The first is exact UTF-8 JSON:

```json
{
  "schema": "az03.migration.commit.v1",
  "state": "committed_native",
  "mode": "Observe",
  "binding": {"server": "<exact>", "login": "<decimal>", "symbol": "NAS100", "magic": "<decimal>"},
  "artifact_hash": "<64 lowercase hex>",
  "owner_generation": 1
}
```

The generation is the real committed native owner generation, an integer
strictly greater than zero and below `9007199254740991`; `1` above is only a
schema example. Include additional source/reference/projection hashes and
journal sequence for finalization/audit, without changing M3's required keys.
Companion marker is `{"schema":1,"sha256":"<exact JSON-byte SHA256>"}`.
Write/flush/replace payload then marker; readers validate exact bytes and marker.
The artifact hash must match legacy handoff, not a freshly reserialized copy.

M3 additionally demands config `execution_owner="native"`, handoff
`state="committed_native"`, matching binding, no occupied listener and its
ownership lock. It never stops processes. Task 14 owns the separate verified
legacy-runner/control shutdown and disabled-launch proof; do not push that
work into M3 or infer it from a free port. M3 standalone execution must retain
its refusal when cutover is pending.

## Actual installer and missing operator producers

Replace the native installer print-only Apply with real validated, reversible
copying from a retained successful build manifest: exact `AZ03.ex5`, generated
`AZ03Build.mqh`, retained `AZ03.mq5` and complete recursive Include closure;
include the actual validated service EX5/source when requested and accepted.
Never rename/copy `AZ03Harness.ex5` as the production EA. Verify source closure,
reference/header/binary hashes, compile logs and target hashes after copy.
Use explicit terminal executable/data-directory identity, bounded non-reparse
target paths, planned overwrite list and backups. Stage then replace only
listed files; no arbitrary deletion, chart/service attachment or AlgoTrading
change. Preview is read-only; installation alone leaves Observe and owner
unchanged. Tests/fixtures stay isolated; copying harness material into production
is not necessary for an installed EA.

The following producers are required for a runnable Observe workflow; current
file readers/structs and fixture-only setup are not an operator interface:

| Missing producer/hook | Minimum contract |
| --- | --- |
| Local configuration/control pack builder | Emit committed typed `az03-control-v1` bytes for Panel `ReviewFile`, with `AZBinding`, action `configuration`, complete `AZLocalConfiguration`, then exact end-of-payload. Use the actual BinaryIO codec, generated build/reference hashes, current symbol economics/reserve evidence, complete bound ledger anchor and explicitly sourced clock map. File proposes; native Review/Confirm and `PreflightConfiguration` validate. Do not mark `confirmed=true` by an offline file as permission. |
| Clock map/evidence input builder | Encode known mapping segments/source/version and their actual limitations; reject holes/ambiguity at the watermark and current interval. Legacy inferred offset is not historical/DST proof. Acquire external clock truth only in a separately authorized observation lane; do not invent it from system time. |
| Official daily baseline pack builder | Emit action `baseline` and full `AZDailyEvidence` from genuine current official The5ers day/binding/balance/equity/remaining plus ledger prefix. Controller validates `AZDailyBaseline` against complete native history. Current controller has concrete official-method/fraction/floor/buffer requirements; do not change them or derive new values from legacy research defaults. Missing official proof leaves readiness pending. |
| Service configuration producer | S2/S3 must specify the actual accepted Service Inputs schema and local writer for binding, config ID/version, endpoints/source policy and scheduling/publication identity. Current credential script only provisions owner-only ACL plaintext credentials; it does not produce clock/calendar configuration or start a functioning service. Align with accepted S2/S3 contract after freeze; do not invent another service schema here. |
| Migration pack/receipt producer | Complete archive/projection plus Init/import, local review/commit, durable receipts and amended local reflection described above. |
| Genuine Observe coverage producer | Emit durable bound interval/heartbeat/start-stop-restart evidence plus real service-clock/calendar/readiness, rollover and accepted-setup events tied to current EA binary/source/config/reference/migration hashes. Existing telemetry snapshots/decision events alone do not establish two complete continuous server days. No fixture or fabricated summary fills gaps. This is Task 15 integration work before external observation can count. |
| Production activation-capability producer/consumer | Task 15 must validate genuine release evidence, encode a bound local capability and add a production validation/install path. Exact current binding/config/version/build/reference/owner generation/expiry and evidence hash are mandatory; final user Live request remains separate. An arbitrary JSON `verified` field or certificate boolean is insufficient. |

Do not place offline Python helpers on a trading callback path. Builders may
be one-time local tools; native trading, BE, calendar and notifications retain
the approved native responsibility. Document exact commands/filenames and
operator review steps only after those producers actually exist and pass their
native round-trip tests.

## Live remains permanently disarmed in the current production controller

`EffectiveLive()` explicitly requires `MQL_TESTER` and an `AZ03-Test/` root.
`InstallActivationEvidence()` rejects production with
`release_producer_unavailable`. There is no production capability path;
changing requested mode, installing EX5, importing migration or passing a
Python certificate cannot currently make production effective Live.

Preserve that cap throughout Task 14. Later Task 15 must supply a real release
producer and narrowly replace the Tester-only limitation with validated
production evidence, retaining the Tester isolation branch and all independent
readiness/account/clock/runtime/expiry guards. Missing evidence defaults to
Observe, including after restart or owner-generation change. Capability must
not survive changed binaries/config/reference merely because its ID exists.

Genuine Task 15 release still needs exact native compile/runtime and parity
evidence, accepted services/monitor/browser/migration audits, no unresolved
Important/Critical findings, at least two complete same-broker server trading
days, one actual rollover and an accepted setup with continuous coverage.
External time/account/market evidence cannot be generated by implementing a
writer. Before those gates, the runnable deliverable is explicitly Observe;
do not claim production execution activation is complete.

## Implementation order and bounded verification plan

1. Controller records the narrow finalization ruling amendment; wait for
   accepted S2/S3 interface/build freeze and establish exact target source hashes.
2. Add strict source archive/projection/envelope validation and shared legacy
   exclusion at all three sends/startup/control paths, preserving original
   strategy and uncertainty behavior. Add complete crash-resumable staging.
3. Add versioned migration metadata/codec and actual Controller/Panel import/
   commit hooks, journal-backed import-once semantics, receipts and local
   reflection. Match M3's existing exact receipt contract.
4. Implement real validated native copying and the minimum local control/map/
   baseline/service input producers coordinated with S2/S3. Stage the read-only
   monitor handoff only once Task 14 commit receipts exist.
5. Execute focused offline tests with nonempty legacy consumed/attempts/last-close
   fixtures; compare full archived source equality and native predicate behavior.
   Test old artifact refusal, null/precision/duplicate/ambiguous mapping limits,
   changed sources/reference/hash/binding, unknown/missing arrays, stale/day-roll
   evidence, manual amendment/consent refusal and restart/import-once cases.
6. Exercise all three actual send boundaries with ownership transitions while
   the shared lock is held, cross-home contention and interrupted config/handoff
   writes. Test the actual installer against temporary fixtures, exact binary
   selection and post-copy hashes. Python mirror tests alone are insufficient.
7. Register runnable migration native cases in suites/harness/runner, verify
   recursive copied/hashed closure, then run isolated native import/controller/
   migration and control-pack round-trip tests after the source freeze. Review
   fresh results before a separate private-state dry-run/apply authorization.

No tests or commands in this plan were executed by this preparation. Actual
legacy/account readiness, clock proof, compiled installation, native migration,
cutover, forward Observe and Live activation remain unperformed here. Stop at
this report; no source changes, commit or installation is authorized by it.
