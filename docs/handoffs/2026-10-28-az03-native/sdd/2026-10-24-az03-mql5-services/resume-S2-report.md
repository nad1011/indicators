# S2 resumption report ? 2026-10-28

BASE: `42253b4`; parent M3 commit `c17b9fd` remained outside this task's staged files.
S2 durable notification implementation is ready for independent review. S3 runtime
integration and Task13 exact-source execution acceptance remain pending. No subagents,
prohibited models, real HTTP/Telegram, real credentials, service activation, installed
terminal changes, account actions or orders. The installed terminal remained open.

## Implemented scope

- Native `CAZOutbox` reads the producer's actual immutable `Telemetry.Record()` /
  `Committed()` files. Verifies outer body commit SHA256, inner event-json SHA256,
  schema/sequence/journal sequence, build/reference digest syntax, exact binding and
  strict existing event schema. `Next()` returns the full actual AZEvent, including
  version/binding/name/string identifiers/proof/linkage/details, rather than only ID.
- Strict bounded pure JSON/file/UTF8/hash primitives; service closure imports no
  Telemetry/Execution/Broker or trading APIs. Only the **native test producer** imports
  Telemetry, commits a real journal and invokes real publication methods. Parser rejects
  duplicate keys at every level, malformed/trailing JSON, bad surrogate pairs and wrong
  field types. Signed64 Telegram IDs retain exact decimal lexemes without double conversion.
- Durable bound baseline and per-event receipts use exact UTF8 SHA256 envelopes plus
  atomic replacement/flush. A native exclusive file handle serializes read/modify/write
  across consumer instances. Missing/corrupt baselines with retained receipts cannot reset
  and replay. State is in the nonce test home or exact bound production namespace only.
- Before any transport call, `Begin()` writes an uncertain attempt and immutable audit,
  including attempt count and broker attempt time. Unknown acceptance remains held;
  automatic retry does not resend uncertainty. Successful Telegram proof is durably saved
  before caller Ack. Ack verifies a receipt and cannot invent success. Immutable transition
  audits preserve earlier uncertainty after later expiry. New objects read actual disk state.
- Private `CAZCredentials.RequestTelegram()` remains the only Telegram endpoint interface.
  Production transport remains Tester-hard-blocked and opt-in. Config requires exact matching
  outbox/credential binding. Token/chat reload retains baseline/receipts. Public diagnostics
  contain static redacted errors and durable pending/sent/rejected/uncertain counts.
- Telegram success requires structured boolean `ok=true`, object result and positive exact
  signed64 integer `message_id`; HTTP200 alone, duplicate ok and malformed bodies remain
  uncertain. Structured known400 is rejected; known500 retries with capped1..60s exponential
  backoff; known429 honors positive retry_after as a minimum, including values over60s.
- Notifications use escaped Vietnamese text and event/setup/position/order/deal/source/attempt
  linkage, cap text to4096 UTF16 units without splitting a surrogate pair, retain full local
  events, and require native_deal/native_sltp_observed proof for confirmed entry/protection/exit.
  Request/rejection records cannot claim an entry fill. SL/TP/external close reason stays exact.
- Initial enable establishes a durable existing-history baseline. Recovered pending/uncertain
  records older than15minutes expire with audit evidence. A rotating128-record scan window
  skips deferred, corrupt and expired entries, allowing a later urgent event to progress.
  Quarantine retains original immutable source and separate audit; a publication whose marker
  later completes can be accepted. Corrupt delivery receipts fail closed without replay.
- Central Types adds only AZDelivery (8lines). Existing core event wire encoder/schema fields
  and ServiceInputs wire are unchanged. Shared schema adds a strict nested delivery definition.
  The standalone service now compiles Telegram too; OnStart remains inactive for S3.
- Python S2 helpers are explicitly reference/wire checks, never native persistence evidence.
  Corrected429 minimum and structured result/message_id parsing after two Python RED failures;
  calendar/clock placeholders remain S3 scope. Legacy in-memory Outbox is explicitly documented
  as nondurable and is not used by native service runtime.

## Rulings and practical limits

1. Uncertain attempts are held until expiry, never automatically retried. Exactly-once remote
   delivery is not promised; this prefers a retained uncertain notification over duplicate sends.
2. A raw UTC request timestamp cannot be compared to broker now without S3 clock evidence.
   Request diagnostics missing server_msc are retained locally as rejected/unattempted; no UTC
   offset is invented. Confirmed deal/protection and controller operational events have broker
   timestamps. Current EA state/snapshot remains independently available.
3. Exponential backoff caps at60s; Telegram retry_after is a minimum and is not capped downward.
4. Quarantine filename uses160bits of the content identity to stay below MT5 absolute path
   limits. Its SHA256 envelope retains a full256-bit payload digest; original files remain.
   Initial long quarantine filenames actually failed native evidence retention; corrected below.
5. Native consumer scans a bounded128-record selected window per call. S3 must keep invoking
   Next even after an empty/deferred window and publish scan/acquisition state alongside durable
   receipt counts; a single empty call is not a certified absence of all unscanned backlog.
6. `DeliverAt(event, broker_now, ...)` accepts the explicit fresh broker clock from S3;
   convenience Deliver uses TimeCurrent and must not replace S3 freshness validation.

## Actual RED/GREEN evidence

All native invocations serialized through:
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_az03_mql5.ps1
-Suite services -RunRoot <worktree>/.tmp/<root>
-PrivateDemoBinding .superpowers/native-demo-binding.json`.
No ExecutionTestTrading capability requested. Native sources frozen during each invocation.

- `.tmp/resume-S2-red/6ac3797f102b403c93314ee4125fb06f`: actual40assertions,
  4behavioral failures against placeholders (missing result, exact message ID, duplicate ok,
  known429 handling). Expected-zero evidence rejected. Genuine native runtime RED.
- `.tmp/resume-S2-green1/3dd3998c88644a969e53a1b71e6ceb87`: actual105assertions,
  0failures; both builds0errors0warnings. **Rejected** protected installed Config/terminal.ini
  mtime changed, size21554 unchanged,639287679272665579?639287679872594985. Kept rejected
  journals/metadata delta; no unchanged retry or guard change. Not final-source acceptance.
- `.tmp/resume-S2-lock-red/dedd12d900144096b442b870d4fda280`: actual106assertions,
  1failure for independent-writer contention before serialization implementation. Genuine RED;
  runner correctly rejected. New file-handle serialization fixed it.
- `.tmp/resume-S2-green2/0a22d0c6a37d464c94cdfafe5d07f290`: actual117assertions,
  2failures. Quarantine audit path exceeded MT5 absolute path limits; shortened bounded path.
  Other failure was fixture stopping on an earlier due event before discovering the undated
  request; fixture now scans until its target receipt exists. No weakened business assertion.
- **Final accepted** `.tmp/resume-S2-final/c3045a4440cc4399bfdf341c4325f6eb/provenance.json`:
  actual117assertions0failures, terminal6283, runnerEXIT0 accepted=true; actual harness and
  standalone service compile0errors0warnings. Installed terminal PID13792 stayed open. Source
  closure remains frozen exactly at this invocation. No optional strengthening rerun.
- Final retained evidence contains81 immutable transition audits and5 quarantine audits.
  Independently inspected exact SHA256 envelopes and receipts: unknown attempts later expired
  retain attempt1; known500 retry reached attempt2 with now+3; rotated credential delivery is
  sent with proven ID. Sources were never deleted. Cases include actual producer, disk restarts,
  before-Ack success crash, after-acceptance uncertainty,429/400/500/malformed200, poison?urgent,
  wrongbinding, corrupt/truncated records/receipts/cursor, partial commit completion, Unicode,
  large payload, token/chat rotation and operation with no dashboard process dependency.
- Python wire-helper RED: `.tmp/resume-S2-python-wire-red.txt`:2failed14passed;
  GREEN `.tmp/resume-S2-python-wire-green.txt`:16passed1.26s.
- Final scoped `PYTHONPATH=<worktree>/src python -m pytest
  tests/test_az03_native_service_contracts.py tests/test_az03_native_contracts.py
  tests/test_az03_native_runner.py -q`: **72passed3explicit-native-opt-in skips**,6.01s,
  `.tmp/resume-S2-scoped-final.txt`. Skips are not claimed as native passes.
- Scoped Ruff on service_contracts.py and service contract tests passed; git diff --check passed.
  Parent owns final combined whole-suite pytest after parallel certificate/migration work;
  no broad-suite success claimed here.

## Final hashes and protection

Protected before/after: `d0c8851a7a37621a4354aa63ee8715141992784bc28cd0539795e17903ab9f22` / `d0c8851a7a37621a4354aa63ee8715141992784bc28cd0539795e17903ab9f22`; remaining private agents: `0`.

- `compile_log`: `e676b51fb5e0e5fe3d370a9f668fe6ae90a639ff8c4f8fdaad82fbf7631ca3bc`.
- `binary`: `cd34b476f48557d8c65e3799126150c74e532fd051eedda347a5c20da74a5dcc`.
- `service_compile_log`: `807e5f41af824c719b59920cba3275d67716c1ee74790a40ce5939567fa5a823`.
- `service_binary`: `555d126585210fc4d7851f872d3845113fd80e794f92a26d2d05082c0cfe9af2`.
- `summary`: `a2ad5477c270fde57ce20855cc39ef58919b73e3ef531921b081e85109503ad3`.

Final source hashes:

- `mt5/Include/AZ03/Types.mqh`: `b7de4ddca715937974885d6b405e45036e0e065bb589c8e7cfa7067ec41b10ad`.
- `mt5/Include/AZ03/ServiceInputs.mqh`: `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6`.
- `mt5/Include/AZ03/Services/Outbox.mqh`: `ea1a5ae42e65b36a2d2a6dedc9eac1a006a222d617b920aa3e17956576a02a5b`.
- `mt5/Include/AZ03/Services/Telegram.mqh`: `5ba17737459d33ea4cc5787cee8fc639d3e7d350934ffe38eedd9c31f9f99bb8`.
- `mt5/Include/AZ03/Services/Json.mqh`: `d682f7c342d1408ba87ee75b51a4ec057e17331293935fec33fe2d97e1c30bef`.
- `contracts/az03-native-v1.schema.json`: `8eb76a8ef8dd81ff4631c7c41eb0574026d05c3ce1ba0eaf794634976130737a`.

## Review and S3 handoff

Author self-review checked include closure, strict event proof/rendering, before-transport
persistence, lock acquisition, failed-result persistence, uncertain restart behavior, both
wrapper hashes, pending expiry, commit repair, path bounds and scoped diff. Fresh independent
S2 review is still required; parent will dispatch it. No subagents were spawned here.

S3 must implement fair bounded runtime scheduling, authoritative clock/calendar validation,
credential reload, stop/checkpoint handling and typed committed service.bin + redacted
service.status.json publication in the bound home. It must pass a fresh broker clock into
DeliverAt, keep consuming scan windows, honor next-retry times and avoid busy resend of
uncertain attempts. Service OnStart/Loop remain inactive placeholders; no end-to-end running
service, production WebRequest success, activation or deployment is claimed by S2 compile.
Task13 execution197 assertion acceptance remains pending exactly as before (installed config
metadata rejection); accepted services evidence does not promote that execution evidence.

Scoped S2 implementation commit: `e785c82` (11 explicitly named files only).
Parent certificate/migration edits remain unstaged. Exact retained native provenance
was independently revalidated accepted=true immediately before commit.
Review diff: `review-c17b9fd..e785c82.diff`; no merge/push/deploy.
