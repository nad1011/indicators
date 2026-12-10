# S1 resumption report - 2026-10-28

BASE: `3edad72`; task scope: native transport, local credentials and test integration only.
S1 implementation is ready for review. S2/S3 and operational activation remain pending.
No subagents or prohibited models selected. No actual credentials provisioned, real HTTP,
Telegram delivery, service activation, evaluation-terminal changes or live/test orders performed.
Synthetic credential tests used temporary APPDATA and nonce-scoped AZ03-Test Common Files.

## Changes and rulings

- Production HTTP requires explicit capability, a standalone service program outside Tester,
  and exact configured HTTPS authority. Harness preprocessing and Tester checks always refuse
  even explicit opt-in. GET/POST requests and accepted response bodies are capped at 1MiB;
  timeouts clamp to 1..3000ms (nonpositive defaults to3000). Oversize responses are refused,
  never truncated. Response headers have a64KiB acceptance limit. Errors contain no endpoint.
  WebRequest itself allocates its result before the acceptance check; this API has no streamed
  response limit. No claim of a hard1MiB process-memory cap or real-network runtime validation.
- Credentials require Configure(expected_binding), exact AZStorageDirectory Common Files home,
  matching complete binding, strict bounded UTF8, unique known fields, native token syntax.
  Load/Reload stage all data before replacing last good credentials. Failed reload never touches
  delivery files/cursors. Public outputs expose metadata/status only. S2 uses
  RequestTelegram(http,body,reply,error); there is no secret getter or public secret endpoint.
  Transport errors are replaced with static redacted errors; reflected response token text is redacted.
- Ruling: use owner-only Windows ACL plaintext for native loading, per parent's explicit instruction;
  no DLL/DPAPI decryption assumed. Provisioner accepts no token CLI parameter, uses hidden
  SecureString prompt, ACL-at-creation FileStream and exclusive handle until flush, atomic local
  replacement, validates exact binding-derived home and rejects reparses. Existing ciphertext
  must be re-entered locally. Home is an alias for ServiceHome to avoid PowerShell's protected HOME.
  Existing delivery state is untouched. MT5 HTTPS allowlist requirements are documented in script.
- Ruling: register services and recursively inventory/copy/hash all include/test headers while
  retaining subdirectories. All headers remain guard-required. Harness now includes ServiceCases,
  FakeTransport (via ServiceCases), and MigrationCases; Migration.mqh compiles through the last.
  Migration assertions/functionality remain Task14. Minimal Migration include-path correction only.
- Ruling: remove the Loop.mqh AZServiceSnapshot collision by naming its placeholder
  AZServiceLoopStatus. Core Types.mqh and ServiceInputs.mqh wire remain byte-exact.
  Use #property service/OnStart for a valid separately compiled service scaffold. OnStart only
  reports inactive and returns; no invented S2/S3 loop behavior. Placeholder comments corrected.
- Real native fake-transport assertions compare exact Vietnamese UTF8 bytes, credential binding,
  malformed/protected-token/invalidUTF8 reloads and cursor sentinel retention, private delivery
  redaction, adversarial authorities/query parsing, Tester isolation and oversize refusal.
  Python mirrors are explicitly not substituted for native evidence.

## Commands and observed RED/GREEN

Python commands use `C:/Dev/indicators/.venv/Scripts/python.exe` from this worktree.

1. `python -m pytest tests/test_az03_native_service_contracts.py -q`:
   registration RED:1failed11passed (services absent). After integration:12passed.
2. Native command template (no ExecutionTestTrading):
   `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_az03_mql5.ps1
   -Suite services -RunRoot C:/Dev/indicators/.worktrees/az03-native/.tmp/<root>
   -PrivateDemoBinding .superpowers/native-demo-binding.json`.
   All invocations serialized; all native sources frozen during each invocation.
   - resume-S1-red/d0e44d51a55b4e5aa20ca5cde91fcff9: compile-only integration failure,
     stale FakeTransport include path. Corrected before runtime RED.
   - resume-S1-red/2688e4cb384443109f27e733713ab189:11assertions5failures.
     One fixture string had been converted to '?' by PowerShell stdin. Replaced with actual
     Unicode/BOM source; no encoding workaround applied to transport.
   - resume-S1-red/b99bb1ea546642c5879c1b1b05efcfa2:11assertions4behavioral failures;
     exact Vietnamese bytes now correct. Tester explicit-optin guard and credential
     newline/metadata/last-good retention failed before implementation.
     Expected-zero runner rejected these RED summaries; no accepted-RED claim.
   - Earlier GREEN ebf286a3581f4852a098e17abc5721d8:33/0 accepted.
     Additional boundary/evidence cases expanded to36; intermediate f255e928... and088e2e4f...
     were accepted, then whitespace/comment cleanup changed closure. Final evidence below.
3. Provisioning RED test exposed original invalid PowerShell Home parameter; complete native
   plaintext/owner-only ACL sandbox assertions passed after implementation. Bad protected-token
   input and wrong home refuse without changing previous synthetic credentials/cursor.
4. Final scoped `python -m pytest tests/test_az03_native_service_contracts.py
   tests/test_az03_native_runner.py -q`:21passed2explicit-native-optin skips.
   Real native invocation runs are listed separately; skips are not passes.
5. `python -m ruff check src/az03_native/fixtures.py
   tests/test_az03_native_service_contracts.py`:passed. `git diff --check`:passed.
6. Whole-suite `PYTHONPATH=<worktree>/src python -m pytest -q`:
   2186passed19skipped1failed,56.59s, `.tmp/resume-S1-full-pytest-final.txt`.
   Failure: test_az03_native_h1.py::test_h1_export_uses_frozen_timeline_and_preserves_prefix
   expected old frozen hashes of pre-existing src/az03_mt5/execution.py, runtime.py and
   web_service.py operational changes. S1 did not alter these or frozen references. Parent
   subsequently reported its explicit operational-overlay assertion correction6pass1skip;
   that later result is a parent report, not a new whole-suite result claimed here.
   Initial whole-suite log retained `.tmp/resume-S1-full-pytest.txt`:2175passed19skipped6failed
   (compare subprocess PYTHONPATH; H1; two concurrent M2browser cases; monitor history151;
   telemetry fixture futuremtime). Compare passed with PYTHONPATH; parent's concurrent monitor
   fixes cleared its four failures in the subsequent whole-suite run.

## Exact final accepted native evidence

- Services36/0: `.tmp/resume-S1-final-services/34b1072e9590456ebbd27449ee282d2c/provenance.json`.
  Current complete source closure accepted; actual harness and standalone service compile0errors,
  0warnings, terminal6283. Summary includes actual UTF8 hex, loaded=false wrong binding and
  actual static HTTP failure text. No production HTTP during tests.
- Management403/0: `.tmp/resume-S1-final-management/ab0d036543d34bf0be99f0fdcdf58f1c/provenance.json`.
  Current complete closure accepted. No order capability requested; fake native broker only.
- Final execution197/0: `.tmp/resume-S1-final-execution/` current-source attempt REJECTED because
  installed Config/terminal.ini mtime changed during invocation. Read-only process list found
  independent installed terminal PID13792 running. Cause not proved; it was not stopped or edited.
  Rejection retained; no retry or guard relaxation. Task13 execution acceptance remains pending.
- Earlier execution197/0 accepted nonce68574527aec646c8804072e463642317 (before final source-comment
  cleanup) is archival/interim, not exact final-source evidence.
- Earlier management403/0 nonce883474d171554cacb89106b8a6964b44 was REJECTED because protected
  Bases/FivePercentOnline-Real/history/NAS100/cache/Daily.hc changed336098 to336254 bytes.
  Protected-metadata-delta and rejected journals retained; not counted as accepted evidence.

services protected metadata before/after: `5cbbccc6251cc2e16a13f94995802f9fcf965f04c2906e0a46a65cbde3b303cd` / `5cbbccc6251cc2e16a13f94995802f9fcf965f04c2906e0a46a65cbde3b303cd`; remaining private agents: `0`.

management protected metadata before/after: `1172c0f70793844afaafb925c09a3d70b15407d2f125f447d26f573846dd913f` / `1172c0f70793844afaafb925c09a3d70b15407d2f125f447d26f573846dd913f`; remaining private agents: `0`.

Final services artifacts SHA256:

- `service_compile_log`: `ee08c2f60e471109982b328bbba3a8fe4781b21272c9a425db00cee147e11d1c`
- `service_binary`: `e176d93ea890d2fa36dcf2ce34c7f1531ef44778ce641a5fb709f714da76d212`
- `compile_log`: `4a9ae42e95e3d4077b7a139979fe446d28c5ec48860852c72c1182442badc326`
- `binary`: `7dbcb5209073913a492656ca09b33e84a9d32942bee248f708de61dd3f06cab2`

## S2/S3 handoff and residual work

- S2 must integrate RequestTelegram without exporting token/endpoint, consume actual committed
  Telemetry outbox records, durable cursor/ack/quarantine/restart handling and honest Telegram
  ok/result/message_id parsing, backoff/uncertainty/fair ordering. Existing stubs are not delivery.
- S3 must build real fair bounded acquisition/scheduling, trustworthy independent clock/calendar
  validation, expiry, credentials reload, stop/checkpoint logic and core typed service.bin committed
  producer matching authoritative ServiceInputs.mqh. No HTTP runtime service support is claimed
  from compilation alone; real-network smoke needs separate authorization and credential setup.
- Parent's monitor now additionally consumes redacted display-only `service.status.json` and
  `service.status.json.commit` in same bound home: body schema1, positive integer sequence,
  binding exactly equal; marker schema1, same sequence, sha256 of exact body bytes. S3 must publish
  this display status alongside service.bin. It cannot substitute for financial readiness evidence.
- MigrationCases currently only forces compiler closure; Task14 assertions/migration/cutover
  remain unimplemented here. No service activation or trading eligibility inferred.
- Core wire exact hashes: Types.mqh `9cc53cc7a088054e8501d4fcbdbfed8bb7d023febcfa796752fe66c420028372`;
  ServiceInputs.mqh `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6`.
- Self-review performed; parent fresh review remains appropriate. No deployment/merge/push.

Scoped implementation commit: 8c1d441. Fourteen explicit S1 files only; parent M1/M2 changes left unstaged. Post-commit current-source verification of accepted services/management evidence returned accepted=true for both.

## S1 fix round 1 - review P2 retained evidence gate

Review: `resume-S1-review.md`. The omitted services membership in the verifier's existing
protection/artifact validation gate was reproduced against actual immutable retained provenance.
Original evidence accepted; replacing only protected_after or delivery.cursor SHA256 incorrectly
also accepted before the fix. No retained artifact or terminal state was mutated.

Tests first: refactored the existing synthetic evidence unit-test builder to support services;
added three independent parametrized negative cases (changed protection metadata, cursor hash,
missing retained summary). `python -m pytest tests/test_az03_native_runner.py -q` observed
3failed6passed2skipped RED. These tests intentionally use synthetic binary/log fixtures to test
validator rejection; they are not represented as real native execution evidence.

Narrow production fix: include services in the existing execution/execution_tester/management/
controller protection and artifact gate. This requires the retained native summary, equal
protected metadata and actual SHA256 verification for every retained artifact. No guard relaxation,
no native-source/runner/inventory change and no execution197/management403 rerun.

GREEN: scoped services+runner Python suite24passed2explicit-native-optin skips. Actual retained
services originals and management originals still accepted under corrected verifier; copied
services protected_after/hash/missing-summary negatives now reject. Ruff and diffcheck passed.

Fresh native invocation requested by parent:
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts/test_az03_mql5.ps1 -Suite services
-RunRoot C:/Dev/indicators/.worktrees/az03-native/.tmp/resume-S1-fixround1
-PrivateDemoBinding .superpowers/native-demo-binding.json`

Accepted new provenance: `.tmp/resume-S1-fixround1/0a0f7edeb0e042b2997a0b01cbb958f8/provenance.json`. Actual native assertions `36`, failures `0`, build `6283`; harness and standalone service compile0errors0warnings. Protected metadata before/after `b1f7e2e16f3872438c2b0fcadf79509a1d37f90e4d502cbd9ea060799da06025` / `b1f7e2e16f3872438c2b0fcadf79509a1d37f90e4d502cbd9ea060799da06025`; remaining private agents `0`. Native sources frozen for invocation.

Task13 execution remains pending exactly as previously recorded; its rejection is not promoted.
S2/S3, inactive service entrypoint, credentials/network restrictions and display/wire handoff are
unchanged. Parent independently reported its pre-M3 full suite2187passed19skipped63.93s; no new
whole-suite claim in this fix round because parent expressly requested avoiding its concurrent
M3 RED work. Scoped gates above were executed here. Parent's final combined full-suite gate remains.

Self-review: one-line production membership change matches runner services artifact production;
three negative cases prove rejection while untouched evidence accepts. No new findings. Request
focused review of this fix round before S1 acceptance. No subagents, actual credentials, HTTP,
activation, account changes or orders.
Fix round1 scoped commit recorded in git; postcommit new services provenance verify returned accepted=true. Only fixtures.py and test_az03_native_runner.py staged; parent M3 files left unstaged.
