# AZ03 native — handoff vòng 2, sau checkpoint d769dc3

Đây là điểm bắt đầu mới nhất sau vòng làm việc từ `d769dc3`.
File này KHÔNG thay thế `CONTINUE-HERE.md` gốc (trạng thái checkpoint
`d769dc3` vẫn giữ làm lịch sử); nó ghi trạng thái sau vòng 2 để agent
tiếp theo không phải làm lại, không tin nhầm báo cáo cũ.

- Repository: `nad1011/indicators`
- Nhánh: `feature/az03-native-mql5`
- Base của vòng 2: `d769dc331f2e90d63d9028a2d8dcdec4e329816e`
  (commit WIP "checkpoint native migration and notification fixes
  with portable handoff", 2026-10-28T11:42:20Z)
- Commit của vòng 2: xem `git log -1` trên nhánh sau khi push vòng 2
  (file này nằm trong chính commit đó, nên không tự ghi SHA của nó).
- Vòng 2 làm việc LOCAL trên máy Linux, KHÔNG push trong lúc làm,
  KHÔNG bật Live, KHÔNG cài/attach EA, KHÔNG gửi Telegram thật,
  KHÔNG đặt lệnh, KHÔNG cutover. Push chỉ thực hiện khi người dùng
  yêu cầu riêng, kèm toàn bộ report trong vòng 2.

## Vòng 2 đã xong ở mức nào — nói thẳng

- **PASS ở mức code-review, KHÔNG phải chứng nhận release.**
  Whole-branch review độc lập: không có finding BLOCKING ở mức code,
  nhưng native/Windows/Observe vẫn chưa có bằng chứng thật.
- Union các scope Python đã chạy (không phải full-tree pytest):
  **267 passed / 11 skipped / 1 failed**. Failed duy nhất là test
  PowerShell thiếu trên máy Linux, có từ trước, không phải regression.
- `certify()` vẫn pending, `live_activation_allowed` vẫn chỉ bằng
  `status == "passed"` (`src/az03_native/certificate.py:783`).
  Live vẫn DISABLED. Không được gọi vòng 2 là "ready" hay "hoàn tất".

## Từng task sau vòng 2

- **RED ban đầu — xong, review PASS.** Từ 69 passed / 5 failed /
  8 errors (7 file) lên 108 passed / 8 skipped / 0 failed.
  Sửa: `control_pack.py` TypeError thành ValueError có kiểm soát,
  `verify_migration` từ chối field lạ trong broker envelope,
  fixture receipt sửa đúng binding wire (không xóa assertion).
  Mới: `scripts/prepare_az03_native_input.py` (mặc định preview,
  chỉ ghi khi `--write`).
- **S2 — xong ở mức code, review PASS.** Outbox từ chối có kiểm
  chứng với `server_msc`, nhãn tiếng Việt kiểm bằng codepoint/hex.
  Native execution trên Windows vẫn chưa chạy.
- **Core 13 — CHƯA hoàn tất đầy đủ.** Chỉ PASS parity Python.
  Native acceptance (controller 165, execution 197, management 403)
  CHỜ Windows, và phải chạy trên bảng hash SAU Task 14, không phải
  bảng hash trong report Task 13:
  Controller `c67b9848…`, Types `fd5d6a13…`, StateCodec `fe664ec1…`,
  Journal `15199d72…`, Telemetry `aba1e297…`, Harness `f1033d66…`,
  `suites.json` `990f1525…`, runner `821448c1…`.
  Không đổi và vẫn khớp Task 13: Execution `c9e084dd…`,
  Management `c423fb23…`, ManualBE `67159a7d…`.
  Observation **O1 vẫn mở**: reconciliation sequence tăng sau
  durable commit nhưng trước khi post-commit trả về.
- **S3 — xong ở mức code, review lại PASS.** Runtime đầy đủ
  (Calendar/ClockEvidence/Loop/AZ03Network), wire contracts đóng băng.
  Services 264 assert (141 S2 + 123 runtime). Native services
  suite + compile CHỜ Windows.
- **Core 14 — xong ở mức code, review lại PASS, Observe-only.**
  Native importer, journal schema2, import-once, Panel commit hai
  cửa sổ 60s, shared guard, receipt/restart, Python finalizer.
  Migration registry 28 = 27 MIG native + 1 harness bootstrap
  assertion (không nhầm 27 với 28 khi đọc summary).
  KHÔNG cutover, KHÔNG xóa halt/ledger, KHÔNG đóng lệnh.
  `committed_native` vẫn cần người dùng tự làm trong MT5 sau khi
  import ở Observe. File `docs/az03-mql5-ea.md` KHÔNG tồn tại
  trong cây này, nên bước operator của Task 14 mới chỉ ở mức report.
- **Core 15 — code xong, review lại PASS, KHÔNG có Observe thật.**
  Mới: `src/az03_native/observe.py` — producer `az03-observe-v1`
  (manifest + chain SHA-256, start/heartbeat/stop/gap/rollover/
  accepted_setup), 5 adapter thật (clock, calendar, migration,
  monitor, final review, không nhận Boolean tự khai),
  `certificate.py` wiring + `observe.request_activation()`.
  Observe + certificate: 84 passed; full scope Task 15:
  119 passed / 7 skipped.
  Native MT5 writer phát `az03-observe-v1` byte-for-byte CHƯA có;
  Python producer chỉ là hợp đồng định dạng tham chiếu.

## Report của vòng 2 (đọc các file này, không đọc file cũ cùng tên)

Tất cả trong `docs/handoffs/2026-10-28-az03-native/continuation/`:

- `red-fix-report.md`
- `s2-green-report.md`
- `task-13-acceptance-report.md` (§6: "NOT accepted unqualified")
- `s3-runtime-report.md` (bản gốc + fix-round)
- `task-14-native-report.md` (bản gốc + fix-round + micro-fix)
- `task-15-producer-report.md` (bản gốc + fix-round + documentation-only)

CẢNH BÁO NHẦM FILE: `task-15-final-review.md` (mtime 2026-10-28
12:37 UTC) là review toàn nhánh thời `3edad72`, KHÔNG phải review
Task 15 producer. `task-14-report.md` cũ cũng đã bị
`task-14-native-report.md` thay thế. Trích dẫn Task 15 thì trích
producer report, không trích final-review.

## Những việc còn lại, theo thứ tự ưu tiên cho agent tiếp theo

1. **Đối chiếu push:** kiểm tra commit vòng 2 so với `d769dc3`
   bằng diff thật (vòng 2 trên máy Linux không có `.git` nên
   scope lúc đó chỉ xác lập bằng mtime + grep + hash, chưa có
   bằng chứng diff-level). Nếu diff có file ngoài danh sách
   report, dừng và đối chiếu trước khi làm tiếp.
2. **Native suites trên Windows/MetaEditor:** controller 165,
   execution 197, management 403, services 264, migration 28
   (27 + bootstrap), state 75, `execution_tester` 64 (cần
   `-ExecutionTestTrading` + private demo binding, KHÔNG dùng
   evaluation làm tài khoản test).
3. **Task 14 trên MT5:** import handoff ở Observe bằng
   `AZImportMigration`, kiểm tra `journal.owner_generation`
   tăng, `journal.sequence` reset, file thiếu/sai schema/
   không staged/halt-marker bị từ chối; sau đó người dùng tự
   làm `committed_native` trong MT5. Không script nào làm bước đó.
4. **Observe thật:** tối thiểu 2 ngày giao dịch server đầy đủ
   cùng broker + 1 rollover + 1 accepted setup, cùng một
   binding/build/config/reference/migration identity. Ngày lẻ,
   gap restart, ngày thưa, dữ liệu giả đều KHÔNG tính; nếu
   chưa có setup thì kéo dài cửa sổ, không bù coverage giả.
5. **Chạy monitor thật + tích hợp trình duyệt** (desktop/mobile),
   **chạy PowerShell installer thật** (mặc định preview, chỉ
   đường dẫn đã verify), **gửi Telegram thật chỉ khi có phép
   riêng** của người dùng (vòng 2 mới chỉ dùng mock).
6. **Sửa code cho 3 điểm Task 15 hiện mới chỉ ghi trong tài liệu:**
   (a) `open()` của producer khi load chain kết thúc bằng gap
   (hiện dead-end, nhánh `gap_pending` không tới được);
   (b) `evaluate_calendar` tự parse raw feed bằng `parse_calendar`
   thay vì tin input đã parse (hiện một id `ff-usd-high-…` tự
   đúc với window ±120s khớp vẫn qua được);
   (c) xác minh chữ ký mật mã cho final review (hiện chỉ kiểm
   presence, không verify key).
   Ngoài ra: `evaluate_clock(now_server=None)` theo thiết kế vẫn
   bỏ qua expiry — chỉ `certify()` và `request_activation()` mới
   bắt buộc `now_server`; không được dùng nó độc lập làm gate.
7. **Khôi phục generator gốc `az03_native_state_vectors`:**
   state test hiện vẫn fail import (`ModuleNotFoundError:
   az03_native_state_vectors`); `StateVectors.mqh` hiện tại
   (38877 bytes, SHA `b306384e…`) là oracle tạm từ script tái
   tạo trong cây, chưa được tái tạo byte-identical độc lập.
8. **Chỉ khi tất cả bằng chứng thật ở trên đủ:** chạy full pytest
   trên source đóng băng cuối, review độc lập toàn nhánh lần
   cuối, rồi mới kết luận về release. Cho tới lúc đó
   `certify()` vẫn pending và Live vẫn tắt. Việc bật Live là
   quyết định riêng, không nằm trong vòng này.

## Quy tắc bất biến (không được nới)

- NAS100 AZ03, TP 2.25R, structural SL buffer
  max(tick, 0.25 original ATR), price risk gần/không vượt
  planned 100 USD tại entry quote, phí/swap/slippage tính riêng,
  không cap số lượng bằng số, lock regional one-fill/new-structure.
- BE chỉ sau một close riêng >1R trước đó, rồi sweep/rejection
  6 nến liên tiếp, body >= 0.25 original ATR.
- Manual order: explicit consent, chỉ SLTP, giữ TP/volume,
  không entry/close/partial.
- Core 1–12 không làm lại. Không tối ưu chiến lược, không chạy
  lại financial research, không chọn GPT-6 Astra / gpt-6-astra.
- Không trộn demo evidence với evaluation ownership/account state.
- Guard Tester-only của Controller (`EffectiveLive()` yêu cầu
  MQL_TESTER + root `AZ03-Test/`, `InstallActivationEvidence`
  production từ chối `release_producer_unavailable`) CHỈ được
  nới khi đường dẫn evidence thay thế đã được kiểm chứng bằng
  producer thật từ MT5; thiếu evidence thì ở Observe.

## Môi trường chạy test

- Linux: venv `~/workspace/az03/.venv` (pytest 9.1.1, ruff 0.17.3),
  `PYTHONPATH=src:tests:scripts` (Linux dùng `:` thay `;`).
- Không có PowerShell/MT5/MetaEditor trên máy Linux: các test
  liên quan sẽ skip/fail vì thiếu PowerShell, đó là giới hạn
  môi trường, không phải regression — nhưng phải ghi rõ khi báo cáo.
- `/tmp` trên máy Linux là tmpfs 512 MiB: pytest có thể làm đầy
  `/tmp/pytest-of-root` và tạo failure giả. Dọn
  `/tmp/pytest-of-root` giữa các lần chạy, không trình bày
  lần chạy đầy đĩa như kết quả code.
- Khi người dùng gửi lại repo để review: đối chiếu commit/diff
  với handoff này và ba plan, kiểm bằng chứng đúng source,
  review độc lập và sửa bug còn lại trước khi khẳng định hoàn tất.
  Không mặc nhiên tin báo cáo từ agent trên thiết bị khác.
