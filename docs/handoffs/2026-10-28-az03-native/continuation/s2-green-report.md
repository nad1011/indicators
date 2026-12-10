# AZ03 native — S2 fix stage report (local only, 2026-10-28)

Working tree only: `/home/hatch/workspace/az03/d769dc3/` (repo
`nad1011/indicators`, branch `feature/az03-native-mql5`, base commit
`d769dc331f2e90d63d9028a2d8dcdec4e329816e`). The old tree
`~/workspace/az03/HEAD/` was not modified. Nothing was pushed, no PR
was created, no merge was done, no Live/AlgoTrading/order/Telegram
action was taken, no MT5 was installed, attached or stopped, and no
synthetic data was presented as Observe evidence. All Telegram
delivery in the tests uses the mock transport only. The frozen
reference under `.tmp/az03-native-reference-final/` was read only
and is not listed as a changed file.

**Status: S2 fix work is complete as far as this Linux VM can prove
it. Native GREEN is NOT verified here and is NOT claimed.** MetaEditor
and MT5 do not exist on this VM, so the native services suite and the
native execution regression remain OUTSTANDING Windows evidence (see
"Outstanding" below), and an independent re-review of these fixes has
not been done. Python mirror/source checks below are explicitly not
native proof.

Fixed parameters were not changed: NAS100 AZ03, TP 2.25R, structural
SL buffer max(tick, 0.25 original ATR), price risk near/not over
planned 100 USD at entry quote (fees/swap/slippage separate), no
numeric position cap, regional one-fill/new-structure locks, BE only
after a separate earlier close >1R then sweep/rejection 6 contiguous
candles body >=0.25 original ATR, manual orders explicit consent and
SLTP only preserving TP/volume. Clock mapping was not changed and
event age was not loosened (see below).

## The two review findings and how each was fixed

Review source: `docs/handoffs/2026-10-28-az03-native/sdd/2026-10-24-az03-mql5-services/resume-S2-review.md`
(fetched from GitHub at ref `d769dc3`, nonce for the S2 fix-round RED
was `66ac338ead1c41cfbb20b2da65e89028`, 138 assertions / 12 failures
at that RED point).

### (a) Execution request / unknown events missing server_msc were permanently dropped by the outbox — FIXED

**What was already in WIP at checkpoint (verified, not re-done):**
real producer events now carry an observed broker timestamp:

- `mt5/Include/AZ03/Execution.mqh:54` —
  `event.server_msc=intent.created_server*1000` for `entry_intent`,
  `entry_result` (including `reason="unknown"`) and `BE_pending`.
- `mt5/Include/AZ03/Execution.mqh:75` —
  `event.server_msc=next.manual[i].amendment_close*1000` for manual
  `BE_pending` (observed source-bar broker close).
- `mt5/Include/AZ03/Execution.mqh:36` — protection-conflict
  `blocked` events carry `intent.created_server*1000`.
- Deal and SLTP-observation events already carried native times
  (`Execution.mqh:278` deal `server_msc`, `:293` SLTP-observed
  `a.server_epoch*1000`), so only the request/unknown path was broken.

**What this stage added — producer fail-closed guard:** a request
event whose observed broker time is zero must never be queued at all,
because the outbox would otherwise reject it with `server_msc 0`
(see below). The guard fails `Commit()` before journal commit; it
never invents a UTC offset or a server clock:

- `mt5/Include/AZ03/Execution.mqh:34` — protection-conflict event,
  `execution_request_time` if `intent.created_server<=0`.
- `mt5/Include/AZ03/Execution.mqh:50` — entry request events,
  `execution_request_time` if `intent.created_server<=0`.
- `mt5/Include/AZ03/Execution.mqh:72` — manual `BE_pending`,
  `execution_request_time` if `amendment_close<=0` (the journal
  already requires `amendment_close>0` for an unknown amendment, so
  this is defence in depth, not a behaviour change for valid states).

**Truly-undated branch — documented, audited, not silent:** a
synthetic or corrupt event that still arrives with `server_msc 0`
(e.g. the native fixture `request-without-broker-time`) is still
rejected by the outbox, because inventing its clock would be worse
than rejecting it. That rejection is now explicitly documented and
proven to be retained, not silently dropped:

- `mt5/Include/AZ03/Services/Outbox.mqh:156-167` — comment plus the
  unchanged rule `if(r.created<=0) r.status="rejected"`. `Save()`
  writes an immutable `-rejected.audit` record for the receipt, the
  original outbox source file is retained, and the receipt stays
  queryable via `Receipt()` / `Count("rejected")` /
  `StatusSummary()` (`failed=`). It is never resent, never given an
  invented clock, and never re-dated: `Begin()` accepts only
  `pending` receipts, so S3 cannot repair it. The only legitimate
  repair is a new, correctly timestamped producer event.
- `mt5/Include/AZ03/Services/Outbox.mqh:205` — `StatusSummary()` now
  also reports `expired=` (previously pending/sent/failed/uncertain
  only); no existing summary consumer compares the string exactly
  (existing native check uses `StringFind` for `uncertain=`).

**Native coverage (pre-existing, kept; plus 3 new assertions):**

- Real executor unknown path (pre-existing):
  `service_executor_actual_unknown_without_fill`,
  `service_executor_request_observed_broker_timestamp`,
  `service_executor_unknown_consumable_without_fill_identity`,
  `service_executor_unknown_delivery_attempt_held` (500/timeout
  after possible acceptance → `uncertain`, uncertainty persisted
  before HTTP), `service_executor_uncertain_restart_never_resends`,
  `service_executor_pending_and_uncertain_expire15minutes`.
- Real manual path (pre-existing):
  `service_manual_pending_observed_broker_timestamp`,
  `service_manual_pending_consumed_with_exact_ticket`,
  `service_manual_pending_notification_delivered`,
  `service_manual_request_never_claims_protection_or_fill`
  (no `BE_confirmed`, no `entry_filled`).
- New, in `mt5/Tests/AZ03/ServiceDeliveryCases.mqh:279` —
  `delivery_undated_rejection_audited_retained_not_sent`: no mock
  send for the undated event, `Count("rejected")` increases, the
  `-rejected.audit` count increases, the outbox source file still
  exists, and the summary contains `failed=` and `expired=`.
- New, `:281` —
  `delivery_undated_rejection_survives_restart`: a fresh `CAZOutbox`
  configured on the same home still reads the receipt as `rejected`
  with 0 attempts.
- New, `:308` —
  `delivery_undated_never_returned_after_expiry_window`: after
  scanning at `now+901`, the undated event is never returned and its
  receipt is still `rejected` with 0 attempts. (Placed after the
  corrupt-baseline block so the `now+901` scan cannot expire the
  `matrix-4` retry fixture used earlier.)
- Existing expiry/retry/retention coverage, kept unchanged:
  `delivery_retry_exponential_disk_attempts` (attempts 2, next retry
  `now+3`), `telegram_known_failure_retry_after` (429 → `now+120`),
  `telegram_500_backoff`, `delivery_uncertain_restart_no_automatic_resend`,
  `delivery_crash_after_acceptance_persisted_uncertain`,
  `delivery_timeout_after_acceptance_uncertain`,
  `delivery_rotation_preserves_cursor`,
  `delivery_commit_after_partial_not_permanently_discarded`,
  `delivery_recovered_uncertain_expiry15minutes`,
  `delivery_expiry_no_starvation`.

**Not changed, deliberately:** clock mapping
(`AZMapTime(intent.created_server, …)` and
`AZMapTime(amendment_close, …)` in `Execution.mqh`) is unchanged,
and the 15-minute rule is unchanged: `Outbox.mqh` still expires
pending/uncertain receipts when `now-r.created>900` (plus the
future-clock guard `r.created>now+30`). No event age was loosened
to pass a test.

### (b) Vietnamese labels rendered as ASCII '?' so the Unicode test was falsely green — FIXED AND INDEPENDENTLY VERIFIED

**What was already in WIP at checkpoint (verified byte by byte,
not assumed):** the renderer and fixture now contain genuine
Vietnamese UTF-8, not `'?'`:

- `mt5/Include/AZ03/Services/Telegram.mqh:11-17` — labels
  "Đã xác nhận mở vị thế", "Đã xác nhận đóng vị thế",
  "Đã xác nhận thay đổi khối lượng", "BE đã được xác nhận",
  "SL/TP đã được xác nhận", "Trạng thái AZ03", and the request
  label "Yêu cầu chưa xác nhận khớp lệnh"; field labels "Sự kiện: ",
  "Thiết lập: ", "Vị thế: " (`Telegram.mqh:20`).
- `mt5/Tests/AZ03/ServiceDeliveryCases.mqh:34-35` — fixture
  `setup_id` "thiết lập \"A\"" and `detail_json`
  `{"ghi_chú":"Việt Nam\nBE"}`.
- The native suite already asserts exact bytes for these
  (`delivery_independent_vietnamese_label_bytes`,
  `delivery_independent_vietnamese_fixture_bytes`,
  `service_executor_request_unicode_without_confirmed_fill`,
  `delivery_unicode_quotes_linkage` with first character U+0110).

**Independent verification done in this stage (Python, reading the
`.mqh` bytes, not "looks right"):** a fresh check decoded
`Telegram.mqh` and `ServiceDeliveryCases.mqh` as UTF-8 and, for each
label, compared the literal string, its code points and its UTF-8
hex against an independently written expected hex. All matched, and
none of the review's corrupted patterns (`"??`, `Tr?ng`, `S? ki?n`)
survives. This check is now a permanent test (see below), so a
future ASCII-corruption regression fails Python before any native
run is claimed.

| Label | First code points | UTF-8 hex |
| --- | --- | --- |
| Đã xác nhận mở vị thế | U+0110 U+00E3 … U+1EBF | `C490C3A32078C3A163206E68E1BAAD6E206DE1BB9F2076E1BB8B207468E1BABF` |
| Đã xác nhận đóng vị thế | U+0110 U+00E3 … U+1EBF | `C490C3A32078C3A163206E68E1BAAD6E20C491C3B36E672076E1BB8B207468E1BABF` |
| Đã xác nhận thay đổi khối lượng | U+0110 U+00E3 … U+1EE3 | `C490C3A32078C3A163206E68E1BAAD6E207468617920C491E1BB9569206B68E1BB9169206CC6B0E1BBA36E67` |
| BE đã được xác nhận | U+0042 U+0045 … U+1EAD | `424520C491C3A320C491C6B0E1BBA3632078C3A163206E68E1BAAD6E` |
| SL/TP đã được xác nhận | U+0053 U+004C … U+1EAD | `534C2F545020C491C3A320C491C6B0E1BBA3632078C3A163206E68E1BAAD6E` |
| Trạng thái AZ03 | U+0054 U+0072 U+1EA1 … | `5472E1BAA16E67207468C3A16920415A3033` |
| Yêu cầu chưa xác nhận khớp lệnh (request label) | U+0059 U+00EA … U+1EC7 | `59C3AA752063E1BAA775206368C6B0612078C3A163206E68E1BAAD6E206B68E1BB9B70206CE1BB876E68` |
| Sự kiện: / Thiết lập: / Vị thế: | U+1EF1 / U+1EBF / U+1ECB | `53E1BBB1206B69E1BB876E3A20` / `546869E1BABF74206CE1BAAD703A20` / `56E1BB8B207468E1BABF3A20` |
| Fixture setup "thiết lập \"A\"" | U+1EBF, U+1EAD | `746869E1BABF74206CE1BAAD7020224122` |
| Fixture detail `{"ghi_chú":"Việt Nam\nBE"}` | U+00FA, U+1EC7 | `7B226768695F6368C3BA223A225669E1BB8774204E616D5C6E4245227D` |

Note on the falsely-green test: the old assertion compared the
rendered result with the same corrupted ASCII label, so it passed
while testing nothing Vietnamese. It is superseded by the byte-exact
assertions above (native `delivery_independent_vietnamese_*` plus
the new Python test). No pre-existing assertion was deleted or
weakened; the old `delivery_no_invented_request_clock` assertion
itself is kept verbatim and is now joined by the three new
undated-rejection assertions.

**No false fill / no false BE confirmation:** the request label is
exactly "Yêu cầu chưa xác nhận khớp lệnh" — it contains neither
"Đã xác nhận mở vị thế" nor "BE đã được xác nhận" — and
`Telegram.mqh` still renders `BE_confirmed` only with
`native_sltp_observed` protection proof
(`event.name=="BE_confirmed" && protection`). The executor and
manual native cases assert the rendered text contains `entry_result`
/ `BE_pending` and not `entry_filled` / `BE_confirmed`.

## Test commands and counts (before and after)

All commands run from `/home/hatch/workspace/az03/d769dc3` with
`PYTHONPATH=src:tests:scripts` and
`/home/hatch/workspace/az03/.venv/bin/python -m pytest -q`.
"Before" is the tree as received at the start of this stage;
"after" is after this stage's changes only.

### Service contracts + new S2 Python checks + execution regression

Command:

```
PYTHONPATH=src:tests:scripts /home/hatch/workspace/az03/.venv/bin/python -m pytest -q \
  tests/test_az03_native_service_contracts.py \
  tests/test_az03_native_service_s2.py \
  tests/test_az03_native_execution.py \
  tests/test_az03_mt5_execution.py
```

- Before: service contracts 13 passed / 3 failed (PowerShell
  missing, see below); execution files 11 passed / 1 failed
  (PowerShell missing) / 1 skipped; new S2 file did not exist.
  Combined service-contracts + execution (without the new file):
  24 passed, 4 failed, 1 skipped.
- After: **31 passed, 4 failed, 1 skipped.**
  - `tests/test_az03_native_service_contracts.py`: 13 passed,
    3 failed (unchanged; PowerShell missing — see "Still failing").
  - `tests/test_az03_native_service_s2.py` (new): **7 passed**,
    0 failed.
  - `tests/test_az03_native_execution.py` +
    `tests/test_az03_mt5_execution.py`: 11 passed, 1 failed
    (unchanged; PowerShell missing), 1 skipped (explicit guarded
    native execution only).

No Python regression was introduced: every test that passed before
still passes, and the 4 failures are identical before and after.

### RED 7-file scope (must not regress — it did not)

Command:

```
PYTHONPATH=src:tests:scripts /home/hatch/workspace/az03/.venv/bin/python -m pytest -q \
  tests/test_az03_native_control_pack.py \
  tests/test_az03_native_migration.py \
  tests/test_az03_native_migration_strict.py \
  tests/test_az03_native_migration_receipt.py \
  tests/test_az03_native_legacy_ownership.py \
  tests/test_az03_native_send_exclusion.py \
  tests/test_az03_native_installer.py
```

- Before: **107 passed, 8 skipped, 0 failed, 0 errors.**
- After: **107 passed, 8 skipped, 0 failed, 0 errors** (unchanged).

Correction to the RED report's wording (noted, RED report itself
not rewritten): the 8 skips are **7 installer tests** (actual
Windows installer) **plus 1 legacy-ownership test** (Windows
sharing semantics), not 8 installer skips. Verified with `-rs`:
`SKIPPED [1] …/test_az03_native_legacy_ownership.py:73: Windows
sharing semantics` and `SKIPPED [7] …/test_az03_native_installer.py:106:
actual Windows installer`.

### Scoped Ruff (changed Python files only)

Changed Python files: only the new
`tests/test_az03_native_service_s2.py` (no pre-existing Python file
was edited).

```
.venv/bin/python -m ruff check tests/test_az03_native_service_s2.py
.venv/bin/python -m ruff format --check tests/test_az03_native_service_s2.py
```

Result after formatting: **ruff check passed, ruff format check
passed, 7/7 new tests passed.** (An initial `ruff check` run found
3 `E501` long-line errors in the hex table; they were fixed by
splitting the hex literals, not by ignoring the rule.)

## Tests still failing — exact reason and owner

All 4 failures in the scoped Python runs are environment failures
on this Linux VM, not S2 assertion failures, and they are identical
before and after this stage. Owner for all four: the **Windows
operator** (re-run on Windows with PowerShell present).

1. `tests/test_az03_native_service_contracts.py::test_provisioner_writes_native_plaintext_with_owner_only_acl`
   — `FileNotFoundError: [Errno 2] No such file or directory:
   'powershell'`. The test shells out to PowerShell to run
   `scripts/configure_az03_native_services.ps1` and check its ACL.
   No PowerShell exists on this VM; none was faked.
2. `tests/test_az03_native_service_contracts.py::test_provisioner_rejects_invalid_input_without_changing_existing_state[True-False]`
   — same PowerShell-missing error.
3. `tests/test_az03_native_service_contracts.py::test_provisioner_rejects_invalid_input_without_changing_existing_state[False-True]`
   — same PowerShell-missing error.
4. `tests/test_az03_native_execution.py::test_execution_tester_requires_explicit_capability_before_launch`
   — same PowerShell-missing error.

`scripts/configure_az03_native_services.ps1` was **not edited**:
no genuine bug in it was found in S2 scope, and it cannot be run
here. The Windows provisioner tests above are the outstanding
evidence for it (see "Outstanding").

No native test is reported as passing here: no MetaEditor run was
possible, so no native failure is hidden behind these Python counts.

## Files changed (this stage only)

1. `mt5/Include/AZ03/Execution.mqh` — producer fail-closed guards
   at lines 34, 50, 72 (see finding (a)). No other logic changed;
   no fixed parameter, clock map, or event age changed.
2. `mt5/Include/AZ03/Services/Outbox.mqh` — documented
   undated-rejection path at lines 156-167; `StatusSummary()`
   gains `expired=` at line 205. No delivery, expiry, backoff, or
   receipt logic changed.
3. `mt5/Tests/AZ03/ServiceDeliveryCases.mqh` — 3 new native
   assertions at lines 279, 281, 308 (see finding (a)). No
   pre-existing assertion deleted, weakened, or reworded; line
   endings (CRLF) preserved.
4. `mt5/Tests/AZ03/suites.json` — services `case_count` 138 → **141**
   (138 WIP RED baseline + 3 new assertions). This update is
   required, not cosmetic: the Windows runner validates the native
   summary with exact equality
   (`src/az03_native/fixtures.py: validate_native_summary`,
   `case_count == expected_cases`), so leaving 138 would make the
   Windows services run fail validation even with 0 assertion
   failures. Execution `case_count` stays 197 (no new execution
   assertions).
5. `tests/test_az03_native_service_s2.py` — NEW, 7 tests (see
   finding (b) and the coverage list above). Explicitly labelled in
   its docstring as source-consistency checks, not native proof.
6. This report:
   `docs/handoffs/2026-10-28-az03-native/continuation/s2-green-report.md`.

Not changed: `mt5/Include/AZ03/Services/Telegram.mqh` (labels
already genuine in WIP), `mt5/Tests/AZ03/ServiceCases.mqh`,
`mt5/Include/AZ03/Services/Loop.mqh`, `mt5/Services/AZ03Network.mq5`
(inactive S3 scaffold, compile-only entrypoint), the `.ps1`
provisioner, any fixed parameter, any clock mapping, and the frozen
reference.

Native preparation notes for the Windows operator: no new includes
were needed — the new native assertions use only
`FileFindFirst`/`FileFindNext`/`FileFindClose`/`FileIsExist`/
`StringFind`/`Count`/`StatusSummary`, all already used in
`ServiceDeliveryCases.mqh`; the guard uses `AZFail`, already used in
`Execution.mqh`. The services include closure is unchanged:
`ServiceCases.mqh` → `FakeTransport.mqh` → `Services/Transport.mqh`,
`Services/Credentials.mqh`, `Services/Telegram.mqh` →
`Services/Outbox.mqh`, `Services/Loop.mqh` →
`Services/Outbox.mqh`, and `ServiceDeliveryCases.mqh` → `Telemetry.mqh`
+ `Services/Telegram.mqh` + `FakeTransport.mqh`; the harness
dispatches them via `mt5/Experts/AZ03Harness.mq5:161`
(`AZ03_SERVICES_SUITE` → `AZServiceCases()`), and the standalone
service compile target is `mt5/Services/AZ03Network.mq5`.

## Outstanding (explicitly NOT claimed)

1. **Native services GREEN in MetaEditor — OUTSTANDING.**
   Expected: **141 assertions, 0 failures**, harness compile 0
   errors / 0 warnings, standalone service compile 0 errors /
   0 warnings. Windows command (from
   `docs/superpowers/plans/2026-10-24-az03-mql5-services.md:45`
   and `scripts/test_az03_mql5.ps1`):
   ```
   & .\scripts\test_az03_mql5.ps1 -Suite services -RunRoot .tmp\az03-native-tests
   ```
   (Suite name `services`, `mt5/Tests/AZ03/suites.json`
   `case_count` 141, `expected_failures` 0. MetaEditor/Terminal
   defaults in the script are
   `C:\Program Files\Five Percent Online MetaTrader 5\MetaEditor64.exe`
   and `…\terminal64.exe`; pass `-MetaEditor` / `-Terminal` if the
   operator's install differs. The run must also pass the script's
   full current-source validation
   `scripts/export_az03_native_reference.py verify`.)
2. **Scoped execution regression in MetaEditor — OUTSTANDING.**
   `Execution.mqh` changed in this stage (guards only, no new
   execution assertions, suite count still 197), so the execution
   suite must be re-run even though Python execution mirrors pass.
   Windows command (from
   `docs/handoffs/2026-10-28-az03-native/README.md:161`):
   ```
   & .\scripts\test_az03_mql5.ps1 -Suite execution -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
   ```
   Expected: **197 assertions, 0 failures** (plus the script's
   compile/source validation). `execution_tester` (64) is a
   separate, guarded suite and is not claimed here.
3. **Independent re-review of these S2 fixes — OUTSTANDING.**
   This report is the implementer's report; the review that
   originally raised findings (a) and (b) has not been re-run
   against the new guards/assertions.
4. **Real PowerShell provisioner run — OUTSTANDING** (the 3
   service-contract provisioner tests + 1 execution-tester test
   listed under "Still failing"). Windows command:
   ```
   .\.venv\Scripts\python.exe -m pytest tests/test_az03_native_service_contracts.py -q
   ```
   (the review's earlier Windows run of this file passed 16 tests;
   on this Linux VM the same file gives 13 passed / 3 PowerShell
   failures — the difference is the missing PowerShell binary,
   not a code change).
5. **Real Observe, real monitor run, real PowerShell installer run
   — OUTSTANDING** (unchanged from the checkpoint; out of S2 scope,
   and no synthetic or Observe-substitute evidence is offered here).
6. **S3 runtime** (Loop/OnStart scheduling, fresh broker clock
   acquisition, service snapshot publication, runtime activation)
   remains intentionally pending per the S2 review; the network
   service `AZ03Network.mq5` still prints "inactive: S3 runtime
   integration pending" and performs no trading or HTTP work.
