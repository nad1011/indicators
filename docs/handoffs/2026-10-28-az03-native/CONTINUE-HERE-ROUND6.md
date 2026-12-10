# AZ03 native — bàn giao sau ROUND6 (tiếp tục từ ROUND5 Windows)

Đọc file này trước. Không làm lại Tasks 1–12, không quay về handoff gốc.
Base vòng này là `d226a27e1a5978f381e1af2803358462c8fe24cc` trên nhánh
`feature/az03-native-mql5` (ROUND5 Windows, sau ROUND4 push `ee1bcd2`).
Commit chứa file này là checkpoint tiếp theo; lấy SHA bằng `git log -1`
(trong snapshot này không có `.git` nên SHA của commit mới không nằm trong file).

## Kết luận và giới hạn — đọc kỹ, không nhận nhầm là đã xong

**Chưa có release certificate. Live vẫn bị khóa ở production. Task 15 chưa
hoàn tất đầy đủ.** ROUND6 chỉ đạt PASS ở mức code-review trên Linux, sau
review độc lập toàn nhánh. Không tự bật AlgoTrading, attach/cài production,
commit migration, cutover, gửi Telegram thật hoặc đặt lệnh evaluation.
Strategy Tester chỉ dùng private demo riêng đã cấp trước đó và
`AZ03-Test/<nonce>/`. Không sao chép fixture vào production.

Guard giữ nguyên, đã kiểm bằng grep ở vòng này: `EffectiveLive` Tester-only
(`Controller.mqh:127-138`); `InstallActivationEvidence` production vẫn từ chối
`release_producer_unavailable` (`:388-391`); `live_activation_allowed` đúng
`status == "passed"` (`certificate.py:1073`); trust pin production vẫn rỗng
(`observe.py:154`, `MappingProxyType({})`); không có Telegram/installer gate
trong `certificate.py`; không thêm field vào strict schema; TP 2.25R, SL
structural `max(tick, 0.25 original ATR)`, price risk gần/không vượt 100 USD
tại entry quote (phí/swap/slippage tính riêng), regional locks, liquidity BE,
manual SLTP-only giữ nguyên.

**ROUND5 proofs không còn chứng minh source mới.** ROUND6 đổi 7 file native
closure: `BrokerSessions.mqh`, `AZ03Harness.mq5`, `Controller.mqh`,
`ExecutionCases.mqh`, `suites.json` (đổi so với ROUND5) cộng 2 file mới
`BrokerSessionsDriver.mqh`, `BrokerSessionsDriverCases.mqh`. Vì harness /
Controller / registry mang tính closure-wide, toàn bộ lane native phải chạy
lại trên Windows — không chỉ broker_sessions / controller / execution.
Tổng suite hiện tại: **3038 assertions** (ROUND5 2964 + 55 driver + 2
stage-3/4 + 17 O1); broker_sessions **92** = 34 writer + 57 driver + 1 harness
version assert (không phải 35 writer như báo cáo stage 3 viết nhầm);
execution **214** = 197 + 17. Replay ROUND5 (129092 closes, 0 unexplained
mismatch) cũng không chứng minh source mới.

## Những gì ROUND6 đã làm (code-review only, chưa chạy native trên Linux)

### 1. Pull/verify — `continuation/round6-stage1-pull-verify-report.md`
- 80/80 source hash ROUND5 được xác minh: 75 từ bytes local + 5 remote tại
  `d226a27` (4 expected-vector header quá khổ + `scripts/StateLockHelper.ps1`,
  file này thiếu ở local chỉ do fetcher allowlist, không phải repo thiếu).
- Frozen manifest `84796537…` chỉ là giá trị đã ghi (constant trong
  `certificate.py`, `fixtures.py`, `migration.py` cho file provisioned
  `.tmp/az03-native-reference-final/manifest.json`), không recompute được
  khi `.tmp/` vắng mặt. Checkpoint replay 200/64546/120000 không có trong
  artifact portable — chỉ là constant trong code và một câu trong review doc.
- Đính chính ROUND4 được xác nhận: services/migration 272/33; 18 compile log
  ROUND3 là file thường (type file, có size thật) — nhưng mode `100644`
  không xác minh được qua MCP (không có git-trees call).
- Fetch-scope: `contracts/az03-native-v1.schema.json` đã có; zero tham chiếu
  `.worktrees` và zero schema-path monkeypatch trong test native; nhưng
  `.tmp/` vẫn vắng nên các test phụ thuộc nó không chạy được ở Linux.
- 58 compile log trong cây local là placeholder 127-byte của fetcher
  ("failed to inspect repository file"), không phải log thật — compile 0/0
  không kiểm lại được từ log ở đây.

### 2. Production driver BrokerSessions — stage 2 report + review, PASS
- Mới: `mt5/Include/AZ03/BrokerSessionsDriver.mqh` (`CAZBrokerSessionsDriver`,
  dùng `CAZOwnership`/`CAZMutableState` của EA, không hệ ownership song song)
  + `src/az03_native/broker_driver.py` (mirror Python, không phải producer,
  không bao giờ ghi bundle) + `BrokerSessionsDriverCases.mqh` (55 asserts).
- Gate theo thứ tự trên mọi action (Gate → Identity → Recover, như Observe):
  ownership → binding snapshot → confirmed config/build/reference →
  committed migration identity (receipt pair + Observe original-receipt
  archive; thiếu archive thì refuse) → fresh service clock (không UTC máy,
  không cache cũ). Gate fail thì suspend/freeze: không ghi, không finalize,
  không backfill. Writer thêm `CollectDiag` (diagnostic từng session setter,
  deferred minor của ROUND5) và `DiscardUncommittedDay`, không sửa hàm cũ.
- Lifecycle: Pump sau Observe Pump trong Controller Timer; finalize ngày cũ
  bằng clock hiện tại, kể cả overnight session (chỉ sau khi session kết
  thúc); ngày stale ≥2 ngày bị discard không ghi; ngày không session qua
  empty-array path (adapter không tính là trading day); 9th session refuse
  tại index 8, không truncate; off-midnight/backward refuse; gap Observe
  (`broker_driver_observe_gap_pending`) thì refuse finalize, gap ở lại chain
  để adapter fail ngày đó. Controller wiring: Configure sau Observe ở Init,
  health `broker_sessions` ở Timer là waiting chứ không poison khi gate vắng.
- Không cần lane certificate mới: evidence driver đi qua gate
  `broker_trading_days` hiện có (≥2 ngày verified + setup trong ngày verified).
- Python: driver file 41 passed (34 + 7 ở stage 3/4); touched scope 56 passed
  / 1 skipped / 1 failed (failed duy nhất là `.tmp/` reference thiếu, đã biết).
- Split session-less qua driver API là SOUND (review độc lập xác nhận):
  harness provision trade session cả 7 weekday nên không có ngày trống qua
  broker API; làm giả một ngày trống sẽ là backdoor bỏ qua broker API.
  Path empty-day đã có ở writer-level cases + Python tracker/adapter tests.

### 3. Verifier-source trust record — stage 3 report + review, PASS
- Mới: `src/az03_native/trust_record.py` + `contracts/az03-verifier-dependencies.json`.
  Trust record `az03-verifier-trust-record-v1`: hash byte-exact mọi `.py`
  dưới `src/az03_native/` + verify script + schema + dependency lock +
  `pyproject.toml` (rows `path=sha256` sort, LF-join, không trailing LF,
  không normalize bytes); refuse khi thiếu/thừa/sai hash/sai size/sai
  aggregate/sai key-id/field lạ (kể cả field key/flag inject). Không có
  bundle/env/flag nào cấp trust. Không ship committed record — record chỉ có
  nghĩa trên cây frozen cuối, operator build tại ceremony bước 5.
- Dependency pinning là REFUSE, không warning: `cryptography ==50.0.2`
  (import third-party duy nhất của verifier, đã quét AST); lock nằm trong
  verifier scope nên đổi lock đổi luôn verifier hash.
- Review max-age 90 ngày FAIL (không pending): đúng 90 passes, 91 fails;
  revoked key FAIL trước cả verify signature, kể cả khi key vẫn pinned;
  pin removal là revocation bền. Không thêm field vào strict review schema.
- Activation reader `check_activation_inputs()`: chỉ chấp nhận output
  `certify()` passed với `live_activation_allowed is True` + trust record
  pass + dependency lock pass (thiếu lock refuse); verify script: trust fail
  → exit 1 với `activation_trust` trong output, không record → báo rõ
  `activation_trust: not_checked`. Qua gate này vẫn KHÔNG activate Live —
  vẫn cần `request_activation()` và change native guard duyệt riêng.
- Đính chính doc Telegram gate (rõ ràng, không gate/schema mới): EA guide
  bước 7 + docstring `certificate.py` nay ghi rõ không có Telegram/installer
  gate trong `certificate.py`, exit 0 không chứng minh Telegram send hay
  installer run — hai cái đó là out-of-band release-record checks.
- Ceremony provisioning key (USER ceremony, không phải code): 7 bước + stop
  conditions trong EA guide (identity qua kênh độc lập, fingerprint qua kênh
  độc lập thứ hai, trust decision ghi ngoài bundle, pin vào verifier source
  đã review, verify pin + fresh trust record trên cây frozen, chỉ certify
  mới, revocation kèm demo stale-copy refusal). **Pin production vẫn RỖNG
  cho tới khi ceremony xong.**
- Giới hạn trung thực: cặp old-record + old-verifier pass pairwise (chỉ
  ceremony + `--approved-verifier-source-sha256` độc lập mới làm nó thành
  approval hiện tại); "chỉ chấp nhận output của `certify()`" là caller
  contract, không phải tính chất mật mã của dict (dict tự làm vẫn qua leg
  cert — an toàn production nhờ verify script tự generate cert nội bộ).

### 4. Observe startup — stage 4 report + review, PASS
- Fence audit: trước vòng này KHÔNG có fence — `apply-observe` chỉ kiểm
  artifact/broker envelope/legacy binding/legacy owner; installer chỉ copy.
  Fence mới trong `migration.py` (`_validate_observe_startup`, chạy đầu tiên
  trong `apply_observe`, trước verify/fencing/import chain, trên mọi call kể
  cả resume): attestation `az03-observe-startup-v1` đúng 7 field, mode đúng
  `Observe`, `observe_running is True` (truthy `1` refuse), chỉ hai kind
  `fresh_install_self_attach` / `running_ea_migration`, binding bằng artifact
  binding, `procedure_ref` đúng procedure đã review, `confirmed_utc` trong
  1 giờ (đúng 1 giờ pass, +1s refuse). Mọi refusal đều nêu procedure.
  CLI `--observe-startup` cố ý KHÔNG bắt buộc ở argparse để thiếu attestation
  vẫn ra refusal đầy đủ, exit 1.
- Giới hạn trung thực: script offline không query được MT5 nên fence chứng
  minh attestation tươi + đúng binding đã được cung cấp, KHÔNG chứng minh
  MT5 liveness — cùng trust model như broker envelope; các gate import /
  user-only Panel `committed_native` vẫn áp dụng sau đó.
- Procedure "Observe startup self-attach procedure (fresh install)" trong EA
  guide (`docs/az03-mql5-ea.md:426-560`, cross-ref từ Step 5/6/Task 14):
  prerequisites, stop point (legacy home chưa fence), self-attach thủ công
  duy nhất trong MT5 (NAS100 chart, `BoundServer`/`BoundLogin`/`AZ03Magic`
  đúng `AZ03.mq5`), checks sau attach (không INIT_FAILED, Panel effective
  Observe, owner held, snapshot connected/complete, không position/order/
  amendment/halt, phân biệt "running, not collecting" — writer waiting cho
  tới `committed_native`), chỉ sau đó mới viết attestation, rồi
  `apply-observe`, import MT5-only, user-only `committed_native`. Stop
  conditions đầy đủ. Không script nào attach thay operator.
- H1: `review_max_age_days` nay được stamp vào certificate output (default
  90, verify script stamp 90; `None` stamp `None`, không bị nhầm là 90).
  Reader không refuse stamped `None` — deliberate, cần quyết định ở vòng sau
  (xem mục hardening).
- H2: AST parse key ids từ chính `observe.py` của verifier-root tree
  (dict literal hoặc MappingProxyType, fail-closed) và cross-check với
  record + imported pin; build refuse khi tree/import lệch, verify refuse
  khi record bị sửa theo imported pin đã đổi nhưng không theo tree pin.
  Cây thật parse ra `[]`, khớp pin production rỗng.
- Python: fence file 25 passed, hardening file 16 passed; touched scopes
  127 passed / 1 skipped / 3 failed (3 failed đều environmental đã biết).

### 5. O1 TP-correction journal-failure regression — stage 5 report + review, PASS
- Kết quả: REGRESSION-ONLY, không cần sửa production. Code hiện tại đã đúng:
  reconciliation commit (`Execution.mqh:531`) → receipt increment (`:536`,
  duy nhất trong file) → TP loop (`:539-542`); `SubmitAmend` commit intent
  trước send; journal append header/payload/flush/commit-marker/flush, fail
  thì poison + `journal_write`, cursor chỉ advance sau flush; không intent
  nào được persist khi commit fail; target divergence (durable 1112.60 vs
  live 1112.5) bị management exact-target guard chặn send.
- **ĐÍNH CHÍNH QUAN TRỌNG (review stage 5 đã tự trace và xác nhận, vòng
  sau không được lặp lại nhận định sai của implementer):** claim "poisoned
  retry thì `manual_receipt` false nên không vào manual phase" là SAI.
  Retry poisoned vẫn advance receipt (no-commit path + between-reconcile
  advance trước khi TP loop fail `journal_unavailable`), và
  `RefreshReadiness` không kiểm journal poison nên `manual_ready` có thể
  true — manual phase CÓ THỂ được vào. Bảo vệ thực sự là commit-before-amend
  + journal poison + management exact-target guard (`Management.mqh:168`,
  `be_position_changed`), KHÔNG phải "`manual_receipt` false" và KHÔNG
  phải bot gate (`settled` không nằm trong bot gate `Controller.mqh:322`).
  `fresh_receipt` nghĩa là "sample receipted", không phải "reconciliation
  succeeded" — semantic looseness, consumer tương lai không được nhầm là
  success. Đây không phải code blocker.
- Thêm: `ExecutionCases.mqh` hàm mới 17 asserts (seam `write_index` /
  `fail_write_index` fail đúng write 4 — TP-intent header — sau writes 1–3
  của reconciliation commit; fixture magic 9700, plan TP 1112.5, actual-fill
  1112.60), execution 197 → 214, tổng 3021 → 3038; Python 3 tests mới pin
  các ordering trong source. Native 17 asserts gắn nhãn NOT RUN trên Linux.
  Fault model trung thực: refused write, không phải torn partial write
  (torn record đã bị `Load` reject ở case khác).

### 6. Whole-branch final review — stage 6 report, PASS (code-review only)
- Reviewer chạy union riêng của mình, không sửa source: 15 file, **207
  passed / 74 failed / 2 skipped / 51 errors (334 collected)**. ROUND6-new
  files pass toàn bộ (driver 41, trust 22, startup 25, hardening 16).
  Mọi failure/error đều environmental đã biết, không dòng nào nhắc code
  ROUND6: thiếu `.tmp/` reference, thiếu `StateLockHelper.ps1` local,
  thiếu PowerShell, thiếu `numpy`. Không test nào bị sửa để né gap.
- Hash tự recompute: **70 MATCH / 5 MISMATCH / 5 MISSING** so với 80 hash
  ROUND5 — 5 mismatch đúng là 5 file ROUND6 đổi (xem đầu file), 5 missing
  đúng 5 file stage 1 đã remote-verify (reviewer không re-run remote check).
- Ruff trên 15 file Python đổi ở ROUND6: `ruff check` pass; `ruff format
  --check` 10 formatted / 5 would-be-reformatted (migrate script,
  `migration.py`, `trust_record.py`, migration_receipt, migration_strict) —
  style drift, non-blocker, review không sửa source nên chưa fix.
- Private-content scan: không binding/credential/journal/terminal trong file
  ROUND6 đổi (chỉ một citation path `.superpowers` đã có trong EA guide);
  `fixture-key-1` chỉ trong warning/test fixture, không phải production pin.

## Máy tiếp theo làm gì — không nhận nhầm là đã xong

1. **Windows native lane trên closure mới:** compile 0/0; broker_sessions
   92/0 với cả hai retained fixture byte-valid; controller vẫn pass;
   execution 214/0 với đủ 17 O1 asserts (xác nhận summary count — early-return
   khi recovery-load fail sẽ under-count chứ không fail, chú ý asserts
   recovery 16–17); 16 suite còn lại chạy lại (tổng 3038, smoke-red vẫn là
   deliberate failure duy nhất); replay mới với checkpoint outcomes ghi
   thành field riêng (không phải live-latency/market truth).
2. **Full Python lane trên frozen source cuối:** full suite với counts chính
   xác; migration scopes chạy lại khi đã provision `.tmp/` reference
   (crash-after-fence resume và mọi owner-interruption đều cần fresh
   attestation trên mỗi resumed call); lỗi 90-day chỉ sửa bằng fresh signed
   review, không disable rule; production certificates stamp 90.
3. **Fence demo trên Windows:** fresh install `apply-observe` không
   `--observe-startup` refuse trước fencing, rồi có attestation thì stage,
   stale (>1h) refuse, Step 6 import + user `committed_native` không đổi.
4. **Real Observe-first driver run (real broker):** ≥2 full server trading
   days + 1 rollover + 1 accepted setup; driver bundle migration identity
   bằng Observe; overnight finalization vs adapter 1800s edge (fail thì báo,
   không nới edge); gap/restart check (ngày chưa đóng không có record,
   Observe mang `restart_unclosed`, resume chỉ từ ngày hiện tại; nếu gặp F5
   freeze thì theo procedure); Timer-cadence tick-span check, mọi OnTick
   wiring là change duyệt riêng kèm F2 server-epoch bound.
5. **Activation + ceremony (chỉ user/reviewer):** trust record trên cây frozen
   cuối, second-channel verification, `cryptography==50.0.2`,
   `--trust-record` + `--approved-verifier-source-sha256` lấy độc lập →
   exit 0 / `activation_trust: passed`, stale-copy → exit 1, certificate-only
   → `not_checked`, cộng demo end-to-end passed-cert + failed-trust CLI
   (hiện mới ở mức unit test/code path) và H2 check trên cây pinned thật;
   ceremony bước 1–7, chỉ certify mới, revocation kèm demo stale-copy refusal;
   committed trust record chỉ tại thời điểm freeze; chưa có registry /
   distributed revocation (nếu muốn thì là design decision mới).
6. **Chỉ user làm trong MT5:** reviewed Observe import + user tự xác nhận
   `committed_native` (position/unknown/halt giữ pending; không xóa ledger,
   không đóng lệnh để ép pass; không script auto-commit).
7. **Acceptance khác:** real monitor run, installer preview/apply đúng
   binding, actual clock/calendar endpoint checks; Telegram thật chỉ khi có
   phép riêng; native activation reader vẫn DESIGN-ONLY (change duyệt riêng
   + Windows verification, không nới guard); rồi reviewer độc lập khác
   review lại toàn bộ evidence Windows trước mọi claim Task 15 / release.

## Hardening còn treo (không được đánh rơi)

- Activation reader vs stamped `None` decision (hiện reader không refuse
  stamped `None` — deliberate, cần quyết định).
- `revoked_key_ids` bare-string tightening; lock-vs-imports audit;
  H2 `AnnAssign` coverage; kind-vs-fenced-state cross-check; EA guide
  whole-sequence stop wording qualifier ("beyond the one approved Observe
  attach"); non-dict startup message; test pin `fresh_receipt` true với
  `Reconcile` false; EA guide Step 8 driver wording.
- O1 vẫn INFORMATIONAL, kèm đính chính §5 ở trên (manual protection =
  commit-before-amend + poison + exact-target guard).
- Tài liệu: lỗi "Telegram certificate gate" cũ đã sửa ở EA guide bước 7 +
  docstring `certificate.py`; đừng tái diễn nó ở doc mới.

## Files changed in ROUND6 (local only, no push)

- Native mới: `mt5/Include/AZ03/BrokerSessionsDriver.mqh`,
  `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh`; native sửa:
  `BrokerSessions.mqh` (Diag + Discard, additive), `Controller.mqh`
  (wiring + comments), `AZ03Harness.mq5`, `ExecutionCases.mqh` (O1 seam +
  17 asserts, test-only), `suites.json` (broker_sessions 92, execution 214,
  tổng 3038).
- Python mới: `src/az03_native/broker_driver.py`,
  `src/az03_native/trust_record.py`, `contracts/az03-verifier-dependencies.json`;
  Python sửa: `observe.py` (max-age/revocation), `certificate.py` (trust wiring
  + stamp `review_max_age_days`), `migration.py` +
  `scripts/migrate_az03_native.py` (fence + attestation),
  `scripts/verify_az03_native_release.py` (trust flags); xem stage 2/3/4
  reports cho danh sách sửa đầy đủ từng stage.
- Tests mới: `test_az03_native_broker_driver.py` (41),
  `test_az03_native_trust_record.py` (22),
  `test_az03_native_observe_startup.py` (25),
  `test_az03_native_stage4_hardening.py` (16),
  `test_az03_native_execution.py` (+3 O1), migration tests cập nhật theo
  fence (startup calls).
- Docs: `docs/az03-mql5-ea.md` (provisioning, trust ceremony, Observe
  startup procedure, Telegram-gate correction, driver wording).
- Reports: `continuation/round6-stage{1,2,3,4,5,6}-*.md` (10 files) + handoff
  này. Không sửa report vòng trước, trừ note đính chính F1 có ghi ngày
  trong stage 2 report (giữ nguyên wording gốc).
