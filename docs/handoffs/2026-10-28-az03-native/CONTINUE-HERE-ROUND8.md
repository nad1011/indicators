# AZ03 native — bàn giao ROUND8 (code-review level only)

Tiếp tục từ file này, không làm lại Tasks 1–12 hoặc đọc lại handoff gốc.
Base vòng này: `448dcb2c3352ffcc5b78669ec408926ad37cf142`, nhánh
`feature/az03-native-mql5`. Commit chứa file này sẽ là checkpoint ROUND8;
lấy SHA bằng `git log -1` sau khi push, không nhầm SHA base với commit mới.

**Chưa có chứng nhận release. Live production vẫn tắt. Task 15 chưa hoàn tất
đầy đủ.** Vòng này chỉ làm review, triage, sửa lỗi Python/docs/scripts và
kiểm chứng trên Linux. Không attach/cài production, không đổi AlgoTrading,
không auto-commit migration, không gửi Telegram thật, không đặt lệnh
evaluation, không chạy native suite trên Linux (và không gọi native nào là
PASS từ Linux).

## (f) — CLOSED, không còn deferred (đọc trước)

**Item (f) — non-dict startup wording — đã CLOSED trong ROUND8.**
Stage 5 từng ghi (f) là deferred cho migrate-script owner (EA guide P6,
checklist P6, Stage 5 report §3). Cách ghi đó **đã lỗi thời và bị văn bản
này thay thế (supersede)**: worker sửa song song đã nối CLI
`scripts/migrate_az03_native.py` qua `migration.parse_observe_startup()`
(chỉ option `--observe-startup`; artifact/broker vẫn dùng `_document`),
Stage 6 đã kiểm chứng từ code, từ test, và bằng chạy CLI trực tiếp
(list/str/number đều exit 1 với procedure message, không có
`migration object required`, không tạo file trong home). Khi một vòng sau
sửa docs, hãy sửa hai đoạn Stage 5 kia cho khớp (chỉ sửa docs, không đổi
source); cho tới lúc đó, **handoff này và fix report là căn cứ, không phải
cách ghi deferred của Stage 5**. Đừng trích Stage 5 §3 / checklist P6 như
trạng thái hiện tại của (f).

## ROUND8 đã làm gì (theo stage, code-review level only)

### Stage 1 — pull / verify (không đổi source)

- Xác nhận remote head `448dcb2` (parent `a4ec73e`), fetch 952 OK, và
  kiểm chứng 82-file native closure: 78 MATCH từ local bytes, 4 MATCH từ
  remote (4 vector header oversize >300 KB), 0 MISMATCH.
- `scripts/StateLockHelper.ps1` đã có local và MATCH (ROUND6 F1 đã đóng).
- Giới hạn đã ghi rõ: 40 compile log local chỉ là fetcher placeholder
  127-byte (không chứng minh lại compile 0/0); manifest frozen chỉ là hằng
  số đã ghi, không tính lại được vì thiếu `.tmp/`; 3 ZIP hash chỉ là
  recorded-only; replay/fence-demo là bằng chứng Tester/synthetic.

### Stage 2 — triage 6 follow-up ROUND6 (đổi Python + test)

Tất cả 6 item đều đã đóng bằng code (không đổi policy chỉ vì fixture pass):

- **(a) Activation reader với `review_max_age_days=None`: REFUSE.**
  `trust_record.py` yêu cầu stamp là `int` trong [0, 90]; `None`, thiếu,
  boolean, chuỗi, float, 91, 365, âm đều refuse; 90/30/0 pass.
  `certify()` vẫn stamp `None` được cho test caller, nhưng certificate đó
  không bao giờ qua activation gate. CLI production vẫn stamp đúng 90.
- **(b) Bare-string revoked IDs: FIX fail-closed.**
  `observe.py:evaluate_review` yêu cầu `revoked_key_ids` là
  list/tuple/set/frozenset các chuỗi không rỗng, trước mọi check khác
  (trừ review-object check); bare string refuse vì sai kiểu, không revoke
  theo substring nữa. CLI không đổi (nó đã truyền tuple).
- **(c) Pin parser `AnnAssign`: FIX.**
  `trust_record.py:parse_review_key_ids_from_source` thu thập cả `Assign`
  và `AnnAssign` có value cho `TRUSTED_REVIEW_KEYS`, cùng luật fail-closed;
  annotation-only (không value) trả `None`, không bịa pin. Production pin
  vẫn là plain assignment rỗng, parse ra `[]`.
- **(d) Lock-vs-import audit: AUDIT DONE, không cần đổi lock.**
  `trust_record.py:verifier_third_party_imports` (AST-only) + 
  `audit_verifier_dependencies`: cây thật chỉ import `cryptography`,
  lock đúng `cryptography ==50.0.2` (declared `cryptography>=43`).
  Audit là check lúc reviewed-change, KHÔNG nối vào
  `check_activation_inputs()` (fixture tree cố tình không có import thật).
  Giới hạn còn lại, nói rõ: đây là process control, không phải runtime
  gate — record được approve mà không chạy audit test thì activation gate
  không tự phát hiện import chưa pin. Đề xuất (không bắt buộc): chạy audit
  trong production verify-CLI trust path (chỉ checkout thật).
- **(e) Startup-kind vs fenced state: FIX, asymmetry đã định nghĩa.**
  `migration.py:_is_fenced_legacy_home` (handoff/transaction/backups/
  config `handoff_pending`/`native`; config không parse được tính là
  fenced) và `_check_startup_kind_against_fenced_state`: chỉ refuse đúng
  một mismatch chứng minh được — `fresh_install_self_attach` trên home đã
  fenced. `running_ea_migration` được phép ở cả hai trạng thái (resume
  fence dở dang, và first fence cho EA đang chạy mà home chưa fenced),
  vì fence state không phân biệt được hai trường hợp đó; các gate
  binding/freshness/artifact/broker vẫn áp dụng cho cả hai kind.
  `apply_observe` là caller enforce (luôn truyền `home=`), check chạy
  cuối validation, trước mọi fencing.
- **(f) Non-dict startup wording: FIX ở owned code + CLOSED ở fix stage.**
  `migration.py:parse_observe_startup` (parse strict, refuse duplicate
  key, refuse mọi non-object kèm tên kiểu thực) và
  `_validate_observe_startup` (procedure prefix + kiểu thực). Xem mục
  (f) ở đầu file này về phần CLI wiring đã đóng.
- Test mới: `tests/test_az03_native_stage2_followups.py` (40 tests, NEW);
  helper `_passed_certificate()` trong trust-record test giờ mang stamp 90
  (không phải nới lỏng test — fixture mà reader refuse thì không phải
  fixture pass). Pin production vẫn EMPTY. Không thêm field vào strict
  release schema. Nits còn lại (không blocker): chưa có test cho stamp
  `-1` và cho `frozenset` revocation.

### Stage 3 — P1 quote-activity deep verification (đổi Python mirror + test)

- Xác nhận lại ROUND7 P1 từ code: native `SampleQuote` là điểm sample duy
  nhất trên cả 4 Pump path, yêu cầu `quote_ready`, đúng binding,
  `AZQuoteValid` (mới ≤15 s, không tương lai), thuộc active day, ID khác
  quote vừa đếm; ghi thời điểm quote, không dùng Timer time; thiếu quote
  vẫn chốt ngày 0 tick; quote hôm trước không lấp ngày mới. Không OnTick
  wiring, không đổi logic giao dịch. **Không đổi file native nào.**
- Gap G1 đã FIX: Python `broker_driver.py:sample_quote` trước đây dựa vào
  `gated_pump` pre-filter; nay tự check `quote_ready` trong sampler
  (cả flag và dict-level `False`), `pump` truyền flag qua cả 4 path,
  `gated_pump` truyền quote + flag thay vì pre-filter về `None`. Thay đổi
  duy nhất so với pre-filter là chặt hơn (account flag True nhưng dict
  flag False nay refuse). Test discriminator ROUND6 đã chứng minh bug cũ
  thật sự hết (sequence Timer trên mirror ROUND6 cho tick 1,2,3,4,5).
- Both-bundle verification đã xác nhận: runner giữ đủ 3 file × 2 bundle,
  validator check fixed path + hash + chain + canonical bytes cho cả hai
  + cả hai summary marker. Test mới phủ driver tamper/missing với writer
  còn valid; fix stage bổ sung tiếp 2 cell đối xứng (commit-tamper với
  hash đã cập nhật, manifest deletion) cho cả hai bundle.
- Registry không đổi: broker_sessions **110 = 34 + 75 + 1** (đếm lại trực
  tiếp). **G3 chưa đóng:** boundary 15 s chính xác, quote tại đúng
  `active_day`, rollover Pump với `quote_ready=false` chỉ có test ở Python
  mirror, vẫn gắn nhãn NOT RUN natively — Windows lane phải adopt thì mới
  được lặp lại số native ROUND7 cho các nhánh này (xem Việc còn lại #3).
- G4 đã ghi nhận: `last_quote_id` global, không reset theo ngày
  (fail-closed, mirror khớp native, đã lock bằng test).

### Stage 4 — O1 verification (INFORMATIONAL, không đổi code)

- Receipt publication KHÔNG dời: `Execution.mqh:536` là increment duy nhất,
  sau durable commit (`:531`), trước post-commit returns và TP-correction
  loop (`:539-542`). ROUND7 cũng không dời nó (Execution/Journal/
  Management/Readiness/ExecutionCases đều không nằm trong change list
  ROUND7).
- 17 native TP-correction journal-failure regression asserts còn nguyên
  trong `ExecutionCases.mqh:315-359`, execution **214 = 197 + 17**.
- Cơ chế đúng đã xác nhận lại: commit-before-amend + journal poison +
  management exact-target guard. KHÔNG phải `manual_receipt` false, KHÔNG
  phải bot gate đơn lẻ, KHÔNG phải "settled" (không có trong Drive gate);
  `fresh_receipt` nghĩa là sample đã receipted, không nghĩa là
  reconciliation thành công. O1 chứng minh refused write, KHÔNG phải
  torn partial write (đường `journal_corrupt` ở Load là riêng).
- Đề xuất chưa làm (không blocker, không được nhét lén vào vòng verify):
  P1 — siết Python pin (vắng `settled` trong gate, `fresh_receipt`
  set-on-failure, RefreshReadiness không check poison); P2 — chưa có
  native assert nào check trực tiếp `be_position_changed` sau lỗi O1.
  P2 chỉ làm trong vòng nào regenerate Windows execution evidence.

### Stage 5 — ceremony + Observe preparation (PREPARE, không thực hiện;
đổi docs only)

- Chỉ đổi `docs/az03-mql5-ea.md` (thêm 3 section Stage 5 + 3 insertion theo
  Stage 2 §8: asymmetry (e), note (a) về `None` stamp, note (d) về
  lock-vs-import audit) và 2 docs mới (report + checklists C1–C8, P0–P9,
  DESIGN-ONLY activation). Không ceremony thật, không attach EA, không
  commit migration, không tạo/pin key, không đổi guard.
- Activation reader/integration vẫn DESIGN-ONLY: production refusal
  `release_producer_unavailable` và Tester-only `EffectiveLive` KHÔNG
  được thay trong vòng này. Không activation evidence nào được cài.
- **Ngoại lệ duy nhất:** các đoạn deferred về (f) trong Stage 5 (guide P6,
  checklist P6, report §3) đã lỗi thời — xem mục (f) ở đầu file này.

### Fix stage — (f) CLI wiring + validator symmetry (đổi script + test)

- `scripts/migrate_az03_native.py`: `--observe-startup` nay load qua
  `migration.parse_observe_startup(_bytes(...))` (chỉ option này);
  artifact/broker/clock vẫn `_document`; `migration.py` không đổi dòng nào.
  Non-dict/malformed/duplicate-key startup file đều refuse với procedure
  message, exit 1, không fence gì. (Cosmetic: JSON `null` vẫn báo
  `got NoneType` thay vì `null`.)
- Test mới: 4 CLI test trong `test_az03_native_observe_startup.py`
  (3 non-dict parametrized + 1 valid gate-pass) và 1 runner symmetry test
  (cả hai bundle × 2 cell). Scope note trung thực: valid test trên Linux
  chỉ chứng minh qua startup gate rồi refuse ở artifact gate sau đó
  (thiếu frozen reference), KHÔNG chứng minh staged handoff — Windows
  lane phải chạy full staging check khi đã provision reference.

### Stage 6 — whole-branch final review (vòng này, review only)

- Verdict: **PASS at code-review level only.** Kiểm chứng lại từng stage
  từ code (file:line), so sánh blob với remote `448dcb2`, chạy lại test
  lane trên Linux, audit guard/tham số. Chi tiết đầy đủ ở
  `continuation/round8-stage6-whole-branch-final-review-report.md`.
- Stage 6 không sửa source nào (chỉ viết report này + Stage 6 report),
  không push, không chạy native, không sửa hai đoạn Stage 5 lỗi thời
  (để lại cho docs-only change, và handoff này đã supersede chúng).

## Thay đổi so với 448dcb2 — danh sách file chính xác

**Đổi (11 file):**

| File | Thay đổi |
| --- | --- |
| `src/az03_native/trust_record.py` | Stage 2 (a) reader age policy, (c) `AnnAssign`, (d) audit |
| `src/az03_native/observe.py` | Stage 2 (b) revoked collection-type tightening (review parts only) |
| `src/az03_native/migration.py` | Stage 2 (e) fence cross-check, (f) parser + procedure refusal |
| `tests/test_az03_native_stage2_followups.py` | NEW, 40 tests (a)–(f) |
| `tests/test_az03_native_trust_record.py` | Helper mang stamp 90 (hệ quả của (a)) |
| `src/az03_native/broker_driver.py` | Stage 3 G1: `quote_ready` trong sampler |
| `tests/test_az03_native_broker_driver.py` | Stage 3: 7 tests appended |
| `scripts/migrate_az03_native.py` | Fix stage: (f) CLI wiring (chỉ `--observe-startup`) |
| `tests/test_az03_native_observe_startup.py` | Fix stage: 4 CLI tests (25 → 29) |
| `tests/test_az03_native_runner.py` | Fix stage: 1 validator-symmetry test |
| `docs/az03-mql5-ea.md` | Stage 5: 3 section mới + 3 insertion (docs only) |

**Mới (docs bàn giao, chưa có ở `448dcb2`):**
`continuation/round8-stage1-pull-verify-report.md`,
`round8-stage2-followups-report.md`, `round8-stage2-followups-review.md`,
`round8-stage2-fix-report.md`, `round8-stage3-quote-activity-report.md`,
`round8-stage3-quote-activity-review.md`, `round8-stage4-o1-report.md`,
`round8-stage5-ceremony-observe-report.md`,
`round8-stage5-ceremony-observe-checklists.md`,
`round8-stage6-whole-branch-final-review-report.md`,
và handoff này `CONTINUE-HERE-ROUND8.md`.

**Không đổi (đã kiểm bằng blob MATCH với remote `448dcb2`, mẫu 16 file):**
mọi file `.mqh`/`.mq5`, `suites.json`, runner `test_az03_mql5.ps1`,
`certificate.py`, `broker_sessions.py`, `fixtures.py`,
`verify_az03_native_release.py`, `compare_az03_native.py`, lock
`az03-verifier-dependencies.json`. Không file nào trong danh sách đổi bị
trùng blob với `448dcb2` (tức không có file nào "được claim đổi nhưng thực
ra giống hệt"). Blob đầy đủ xem Stage 6 report §3.

**Lưu ý cho pushing agent:** cây này không có `.git`, nên Stage 6 chỉ làm
blob comparison, không phải `git diff`. Trước khi push, bắt buộc chạy
`git diff` thật với `448dcb2` trên checkout có git để xác nhận footprint
cuối cùng. Đừng tin local command mà không verify remote như các vòng
trước đã làm.

## ROUND7 evidence nào còn valid, cái nào mất hiệu lực (nói chính xác)

- **Mất hiệu lực cho closure mới — full Python phải chạy lại trên Windows
  với frozen source.** ROUND7: 2611 passed / 22 skipped / 0 failed trên
  closure `448dcb2`. ROUND8 đổi `trust_record.py`, `observe.py`,
  `migration.py`, `broker_driver.py`, `migrate_az03_native.py` và 5 test
  file, nên con số đó không chứng minh gì cho closure ROUND8. Số Linux
  của Stage 6 (xem dưới) là số phạm vi môi trường, không thay thế.
- **Native evidence KHÔNG mất hiệu lực vì thay đổi của ROUND8:**
  Stage 3 không đổi file native nào; Stage 2/4/5/fix chỉ đổi
  Python/docs/scripts. Vì vậy 19 suites, 3056 assertions,
  broker_sessions 110, execution 214, compile 0/0, build 6283, replay
  129092/0 vẫn mô tả đúng native closure hiện tại — với hai điều kiện:
  (a) đây là blob-match + marker evidence từ cây không `.git`, pushing
  agent phải xác nhận bằng `git diff`; (b) lane Windows nào hash cả
  verifier scope / frozen source tổng thể phải dùng hash MỚI của Stage 6
  report §3, không dùng hash ROUND7.
- **Số Linux của Stage 6 (để tham chiếu, không phải evidence release):**
  không PYTHONPATH: collection interrupted (shared venv: 12 errors,
  2 skipped; `/tmp/az03-venv`: 16 errors, 2 skipped) do thiếu module
  research `test_h1_m5_structure`/`test_h1_m5_account` không được fetch
  — không phải lỗi code ROUND8. Với `PYTHONPATH=src:tests:scripts`,
  shared venv, loại 16 file không collect được: **98 failed, 635 passed,
  33 skipped, 17 errors**; mọi failure đều thuộc 4 nhóm môi trường cũ
  (thiếu frozen reference `.tmp/`, thiếu `powershell`, thiếu module
  research/state-vector, fetch-scope gap), không failure nào chạm line
  code ROUND8 đổi, và 0 failure trong file test thuộc ROUND8. Owned scope
  ROUND8: **197 passed, 2 failed (cả hai đều môi trường cũ: frozen-
  reference certify case + `powershell`), 1 skipped.** Scoped Ruff pass
  trên 10 file Python đổi. Whitespace: không trailing whitespace; file
  `.mqh`/`.ps1`/`suites.json` blob MATCH nên trạng thái CRLF ROUND7 giữ
  nguyên; `broker_driver.py` CRLF đã có từ ROUND7, không phải do Stage 3.
- **Fence demo, replay, fixture bundles vẫn là synthetic/Tester:**
  không phải real Observe, không phải MT5 liveness, không phải
  `committed_native`. ROUND8 không nâng cấp chúng.

## Việc vẫn cần Windows / user / thời gian thị trường

1. **Windows lane trên closure MỚI:** full Python trên frozen source;
   trust/review/startup test files; verify-CLI trust path (gồm certificate
   stamp `None` qua `--trust-record` exit 1 với review-age reason);
   CLI run với non-dict startup file, assert procedure message + không
   tạo handoff; và (khi đã provision reference) full valid apply-observe
   CLI staging check — claim mạnh hơn gate-pass test của fix stage.
2. **Windows fence demo với valid staging** trên closure mới (demo ROUND7
   chỉ chứng minh closure cũ).
3. **Broker_sessions 110 recount NẾU thêm native assert:** nếu Windows lane
   adopt G3 boundary asserts (quote 15 s-old đếm được, ví dụ server
   `tuesday + 3620`, quote epoch `tuesday + 3605`, ID mới, Tuesday tick
   tăng đúng 1; và rollover Pump với `quote_ready=false` vẫn finalize
   ngày 0-tick), đếm lại `BrokerSessionsDriverCases.mqh`, cập nhật
   `suites.json` `broker_sessions` `case_count` đúng bằng số assert thêm
   (110 + số thêm), rồi chạy lại broker_sessions suite trên Windows.
   Cho tới lúc đó các nhánh này chỉ có Python mirror, NOT RUN natively.
4. **Execution 214 confirmation trên Windows:** compile + Tester run,
   `case_count` **214**, 0 failed — phải xác nhận count, không chỉ vắng
   failure (do early-return `:352`); watch asserts 16–17 (recovered
   session boundary re-samples).
5. **Observe thật cùng broker, production driver:** **ít nhất 2 ngày giao
   dịch server đầy đủ, 1 rollover, 1 accepted setup**, cùng Observe
   identity/server epoch. Thiếu setup thì kéo dài. Tick fixture không
   chứng minh coverage. Gap/thiếu tick giữ refusal, không nới adapter
   1800 s, không backfill.
6. **Trust ceremony + activation reader:** identity reviewer qua kênh độc
   lập, fingerprint kênh thứ hai, decision ngoài bundle, pin vào reviewed
   source, trust record mới trên cây FINAL FROZEN duy nhất,
   `cryptography ==50.0.2` + lock-vs-import audit chạy trên cây đó trước
   khi approve, stale-copy refusal demo khi revoke. **Pin vẫn EMPTY.**
   Native activation integration vẫn DESIGN-ONLY; thay
   `release_producer_unavailable` hay qualify Tester-only `EffectiveLive`
   là change riêng cần review + Windows verification riêng.
7. **User tự kiểm tra import và xác nhận `committed_native` trong MT5.**
   Attestation chỉ là khai báo operator, không tự chứng minh MT5 liveness;
   import/commit/Panel gates vẫn áp dụng. Có lệnh mở, pending, unknown
   hoặc halt thì giữ pending; không xóa ledger/đóng lệnh để ép pass.
8. **Real monitor, installer preview/apply đúng binding, actual
   clock/calendar endpoint evidence.** Telegram thật chỉ khi có phép
   riêng. Không cái nào được chứng minh bằng `certify()` exit 0.
9. **Evidence manifest thực, signed final review của reviewer được tin
   cậy, trust ceremony/approved hash độc lập và chứng nhận mới.**
10. **Docs-only corrections (không đổi source):** sửa 2 đoạn Stage 5 lỗi
    thời về (f) (guide `:1418-1428`, checklist P6) thành CLOSED; tùy chọn
    thêm test `-1` stamp, `frozenset` revocation, P1 Python pin hardenings
    (chỉ Python), và wording TEST FIXTURE cho runner symmetry test.
    P2 (native `be_position_changed` assert) chỉ làm trong vòng nào
    regenerate Windows execution evidence.
11. **Pushing agent chạy `git diff` với `448dcb2`** trước mọi push (xem
    trên). Chỉ sau các gate đầy đủ và thay đổi activation được review,
    user mới có thể quyết định Live rõ ràng trong MT5.

## Lệnh kiểm chứng local — không bật Live

```powershell
Set-Location C:\Dev\indicators\.worktrees\az03-native
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q
& .\scripts\test_az03_mql5.ps1 -Suite broker_sessions `
  -RunRoot "$PWD\.tmp\broker-sessions-next-check" `
  -PrivateDemoBinding .superpowers/native-demo-binding.json
```

Private binding không có trong Git, không gửi credential qua chat. Giữ
terminal production mở theo yêu cầu user; không nới protected-metadata
isolation guard. Native suites phải chạy tuần tự, source đóng băng trong
suốt invocation. Trên Linux, full suite cần checkout đầy đủ (gồm module
research `test_h1_m5_structure`) và `.tmp/` reference đã provision, nếu
không sẽ gặp đúng các lỗi môi trường Stage 6 đã ghi; đừng "sửa" chúng
bằng cách fake reference hay skip test.

**Nhắc lại, nói thẳng: Task 15 chưa hoàn tất đầy đủ. Release certification
vẫn pending. Live vẫn tắt. O1 vẫn INFORMATIONAL.**
