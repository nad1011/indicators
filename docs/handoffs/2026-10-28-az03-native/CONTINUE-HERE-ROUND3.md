# AZ03 native — bàn giao sau kiểm tra Windows, 29/10/2026

Đọc file này trước. Không làm lại Tasks1–12 hoặc quay về handoff gốc.
Base vòng này là `cb4d27f64ed9beb533c9458a7178e41a25fdfe9c` trên nhánh
`feature/az03-native-mql5`; commit chứa file này là checkpoint tiếp theo.
Người dùng thu hẹp scope: review và những kiểm chứng cần Windows/MT5 tại máy này,
sau đó bàn giao cho máy kia tiếp tục hoàn thiện. Không mở rộng nghiên cứu.

## Kết luận và giới hạn

Chưa có release certificate. Live vẫn bị khóa ở production. Không tự bật
AlgoTrading, attach/cài production, commit migration, cutover, gửi Telegram thật
hoặc đặt lệnh evaluation. Strategy Tester chỉ dùng private demo riêng đã cấp
trước đó và `AZ03-Test/<nonce>/`. Không sao chép fixture vào production.

Kết quả Windows cuối, nonce, source closure, compile và guard được lưu trong
`continuation/round3-windows-results.json` và `round3-windows-progress.md`.
Phải phân biệt native fixture, actual script/browser execution với vận hành thật
trên tài khoản. Coverage giả trong fixture không phải Observe thật.

## Những sửa chữa đã thực hiện ở Windows

- Native compile: sửa bool control flow, output argument, const reference và
  signed comparison; không bỏ warning gate.
- Services: calendar week chuyển epoch seconds sang civil days đúng đơn vị;
  checkpoint writer khớp envelope reader; optional MQL NULL được chuẩn hóa tại
  producer để digest không đổi sau restart. Không thêm fallback bỏ checksum.
- HTTP header name không phân biệt hoa/thường, vẫn line-anchored. Google endpoint
  trả204 được xử lý đúng riêng nguồn; Cloudflare chỉ nhận200, nguồn lạ bị từ chối.
- Status native dùng `service.status.json` + commit marker đúng reader M1,
  schema1, sequence dương, exact binding và SHA256; marker publish sau body.
  `service.bin` financial input không đổi contract.
- Migration JSON dùng parser thực, decode Windows path và quoted escapes,
  root/binding scope tách rõ, duplicate keys/fractional sequence bị từ chối.
- StateVectors tái sinh từ **generator độc lập gốc có sẵn trong Git**, không
  dùng production serializer làm oracle. ROUND2 nhận định thiếu generator sai.
- Native Observe writer mới tạo canonical manifest/record SHA chain thực trong
  MT5, xử lý generation restart, gap/rollover/setup/stop và archive original
  migration receipt. Configuration/build/reference/provenance phải khớp trước
  khi tạo file; restart không thay immutable receipt identity.
- Python Observe/certificate: gap reopen, parse lại raw calendar, Ed25519 qua
  `cryptography>=43`, trust key pin độc lập mặc định rỗng. Common identity giữa
  release/source/Observe/migration/current monitor được bắt buộc; caller historical
  `now_utc` không thể thay certification time. Review signature gắn target hash.
- Full-suite H1 hash check phát hiện omission từ checkpoint trước: manual BE cũng
  có ownership wrapper. Test nay gỡ **chính xác một import + một guard wrapper**
  rồi vẫn yêu cầu toàn bộ bytes gốc bằng frozen SHA. Không bỏ file khỏi oracle,
  không sửa reference hay logic BE.
- Execution Tester fixture thiếu `live_clock_id` và expiry sau khi Task13 thêm
  clock acquisition guard. Diagnostic native xác nhận `clock_live_missing`;
  fixture nay khai báo simulation-only acquisition với expiry hữu hạn. Không
  dùng clock giả trong production, không bỏ guard; margin và actual native
  execution được kiểm tiếp thay vì dừng nhầm trước admission.
- Monitor native trên Windows: POST bị từ chối có body chưa đọc gây TCP reset
  `WinError10053` thay vì trả405 ổn định. Regression64 request đã tái hiện RED;
  handler nay tiêu thụ body thường tối đa1024bytes, timeout1s, không parse/dispatch
  nội dung, rồi vẫn trả405. Scoped monitor + actual Edge browser:7 pass.
  Không thêm endpoint điều khiển, không sửa dashboard legacy trong fix này.

Report chi tiết: `continuation/round3-services-fixes.md`,
`round3-state-vectors.md`, `round3-native-observe-writer.md`,
`round3-observe-fixes.md`. Các count/hashes cuối trong results JSON được ưu tiên
so với milestone cũ trong report. Genuine REDs vẫn được ghi, không biến thành PASS.

## O1 và review

Review O1 độc lập được giữ tại `continuation/round3-o1-review.md`:
receipt chứng minh durable reconciliation, không chứng minh mọi post-commit action
thành công. Các consumer còn kiểm readiness/exact sample/pending intent/commit
before send. Không dời increment xuống cuối làm hỏng late-readiness recovery.
Đây là disposition **informational**, không phải lời đảm bảo không thể có bug.
Optional regression cho TP-correction journal failure sau receipt còn có thể bổ sung.

Review Observe độc lập ban đầu (`round3-observe-review.md`) đã tái hiện3 P1;
regressions/fixes được mô tả trong report Observe. Chưa có independent whole-branch
final review sau toàn bộ ROUND3; máy tiếp theo phải làm bước đó. Không dùng
GPT-6 Astra / `gpt-6-astra` cho main hoặc sub-agent.

## Máy tiếp theo làm gì — không nhận nhầm là đã xong

1. Pull đúng nhánh/checkpoint, giữ nguyên changes vòng3 và đối chiếu native source
   hashes trong results JSON. Đừng chạy lại native trên Linux hay tự đánh dấu skip
   là PASS. Nếu sửa native closure, các proof cũ không còn chứng minh source mới.
2. Hoàn thiện **broker_trading_days** native bounded symbol/session evidence
   producer + verification adapter. Hiện gate này cố ý pending: calendar-day
   heartbeat không chứng minh ngày giao dịch; không đoán Mon–Fri/holiday, không
   dùng caller Boolean/list làm evidence. Task15 chưa hoàn tất về code.
3. Review native Observe integration và common-identity certificate. Hoàn thiện
   tài liệu/operator provisioning thực dùng `prepare_az03_native_input.py`,
   `migrate_az03_native.py`, installer/service config/monitor. Có tài liệu
   `docs/az03-mql5-ea.md`; ROUND2 nói file không tồn tại là sai.
4. Hoàn thiện trusted signed final-review workflow và đường nạp release evidence
   production theo design. `InstallActivationEvidence` production vẫn từ chối
   `release_producer_unavailable`, `EffectiveLive` vẫn Tester-only. Không nới
   guard để demo "chạy được"; thay thế chỉ khi evidence path đã đủ kiểm chứng.
5. Chạy scoped/full Python, lint, independent review/fix. Phải ghi cả failure và
   limitation, không ghi “all tasks complete” khi chỉ code-review đạt.
   Tám suite Windows trong vòng3 không tự thay thế toàn bộ evidence matrix của
   Task15: full native differential replay/performance và các reference/parity
   gates vẫn cần proof đúng invocation/source theo certificate. Không làm lại
   implementation Tasks1–12 hoặc rerun financial research để lấp chỗ thiếu proof.
6. Khi code/operator package cụ thể đã đủ review, quay lại Windows cho bước user:
   preview installer với terminal/data/binding đã xác minh, reviewed Observe
   import; **người dùng tự xác nhận `committed_native` trong MT5**. Không script
   auto-commit, không trộn demo ownership với evaluation. Vị thế/unknown/halt thiếu
   evidence thì giữ pending, không xóa ledger.
7. Thu Observe thật cùng broker tối thiểu2 ngày giao dịch server đầy đủ,1 rollover,
   1 accepted setup, cùng binding/build/config/reference/migration. Không có setup
   thì kéo dài; gap/ngày lẻ/fixture không bù coverage. Chạy monitor thực trên đúng
   account và actual endpoint/calendar; real Telegram chỉ khi được phép riêng.
8. Sau đủ bằng chứng mới certify, review release và để người dùng quyết định Live
   riêng. TP2.25R/structural SL/liquidity BE/regional locks/multiple positions giữ
   nguyên; planned price-loss gần/không vượt100USD, phí/swap/slippage tính riêng.
   TradingView compile/realtime và parity trên đúng feed/candle chưa được chứng
   nhận; native suite PASS không bảo đảm số lệnh khớp indicator khác feed.

## Lệnh Windows đã dùng

Trong worktree, PYTHONPATH Windows dùng dấu `;`:

```powershell
$env:PYTHONPATH='src;tests;scripts'
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q
& .\scripts\test_az03_mql5.ps1 -Suite controller `
  -RunRoot "$PWD\.tmp\new-controller-check" `
  -PrivateDemoBinding .superpowers/native-demo-binding.json
```

Các suite cần Windows đã chạy lần lượt, không song song cùng private terminal:
services, migration, observe, state, controller, execution, management,
execution_tester. Suite cuối cần thêm `-ExecutionTestTrading`, chỉ private demo.
Không commit/copy private binding, credentials, account journals hoặc terminal.

Full native artifacts giữ local `.tmp/round3-accepted-<suite>/<nonce>/`;
JSON bàn giao là kết quả/hash summary đã chọn lọc, **không thay thế full native
provenance** để tạo release certificate ở máy khác. Không sửa path trong provenance
để làm như binary/compiler/journal không chuyển vẫn tồn tại. Nếu cần chứng nhận
portable, chuyển evidence đúng giao thức và kiểm lại, hoặc chạy Windows fresh.
