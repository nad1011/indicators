> **Checkpoint mới nhất:** đọc [CONTINUE-HERE.md](CONTINUE-HERE.md) trước. Phần dưới là handoff lịch sử trước lượt triển khai tiếp theo; bảng tiến độ 12/9 và trạng thái services/monitoring ở đây đã cũ. WIP mới có test lỗi được ghi đầy đủ trong tài liệu mới.

# AZ03 MQL5 — handoff sang thiết bị khác

Ngày bàn giao: **28/10/2026, Asia/Bangkok**. Người dùng yêu cầu **dừng triển khai,
commit và push phần đang làm dở**. Không tự tiếp tục chạy test, sửa bot, cài EA hoặc
bật Live sau checkpoint này. Chờ chỉ dẫn tiếp tục ở thiết bị mới.

## 1. Nhánh và tài liệu cần đọc trước

- Nhánh tiếp tục: **`feature/az03-native-mql5`**.
- Nhánh lưu checkout Python cũ: `feature/nas100-research-core`, checkpoint
  **`1752926ccf8e01b218ecf763566dfc7f761f0f1d`**, 27 file. Không merge nhánh này vào
  native chỉ để lấy lại baseline: native đã lưu baseline tại `e06e4b3`.
- Base của fix round hiện tại: **`6e35b58ea28f9df563656921a655a5f392d1ea23`**.
- Checkpoint mới gồm toàn bộ 11 file mã/test/docs đang sửa và bộ handoff này.
  Dùng `git log -1` để lấy SHA checkpoint; tài liệu không tự tham chiếu SHA của nó.
- [Thiết kế đã duyệt](../../superpowers/specs/2026-10-24-az03-mql5-ea-design.md).
- [Plan chính](../../superpowers/plans/2026-10-24-az03-mql5-ea.md).
- [Plan dịch vụ](../../superpowers/plans/2026-10-24-az03-mql5-services.md).
- [Plan monitoring](../../superpowers/plans/2026-10-24-az03-mql5-monitoring.md).
- [Hướng dẫn EA hiện có](../../az03-mql5-ea.md).
- [Progress đầy đủ](sdd/2026-10-24-az03-mql5-ea/progress.md).
- [Review Task 13](sdd/2026-10-24-az03-mql5-ea/task-13-review.md).
- [Yêu cầu fix round 1](sdd/2026-10-24-az03-mql5-ea/task-13-fix1-brief.md).
- [Báo cáo triển khai và lịch sử test](sdd/2026-10-24-az03-mql5-ea/task-13-report.md).

Thư mục `sdd/` chứa bản sao nguyên byte các progress, brief, handoff, report,
review trong cả 5 thư mục làm việc của 3 plan. Nó được đưa vào Git vì `.superpowers/`
ở máy cũ bị ignore. Dòng **STOP CHECKPOINT** cuối ledger và tài liệu này thay thế
các trạng thái cũ còn ghi “agent running”, “pending session” hoặc “report pending”.

## 2. Tiến độ chính xác: 12 hoàn tất, 9 còn lại

| Phần | Trạng thái tại lúc dừng |
|---|---|
| Core Task 1–12 | Hoàn tất, đã review độc lập; không giao lại từ đầu |
| Core Task 13 | Đang fix round **1/5**, chưa review lại, **chưa hoàn tất** |
| Services S1, S2, S3 | Chưa triển khai; có brief và preflight |
| Monitoring M1, M2, M3 | Chưa triển khai; có brief và preflight |
| Core Task 14 | Chưa triển khai; có preflight nguồn và đề xuất 6 quyết định |
| Core Task 15 | Chưa triển khai; gồm review toàn nhánh, chứng nhận và Observe thực |

Thứ tự tiếp tục: **Task 13 fix/review → S1 → S2 → S3 → M1 → M2 → M3 → 14 → 15**.
Mỗi task có implementer riêng rồi review độc lập. Một implementer tại một thời điểm
trên cả ba plan. Không dùng lại ID subagent cũ: phiên cũ đã dừng, không còn agent hoạt động.

EA **chưa cài/attach/bật Live**. Adapter production vẫn DISARMED, mặc định Observe.
Yêu cầu Live trên panel không tự cấp capability. Dashboard hiện tại vẫn là bản cũ;
dashboard monitoring mới và migration chưa được triển khai.

## 3. Task 13 đang sửa gì

Review ban đầu có 3 Important và 1 Minor:

1. **I1:** cấu hình lỗi được commit trước khi consumer validate đầy đủ, có thể làm
   runtime/restart bị kẹt. Đã thêm preflight trên feed/strategy/economics/restore
   được stage riêng trước adoption; test cấu hình đầu và thay thế, sửa lại, restart.
2. **I2:** Timer ghi cả execution state mỗi giây dù không đổi, dự phóng từ fixture
   khoảng 11,41 GB/ngày. Đã tách snapshot heartbeat bằng `owner_generation`,
   `publication_sequence`, `published_uptime_msc`; loại riêng thay đổi observation
   epoch khỏi so sánh no-op feed. Giao dịch/control/event/ack vẫn journal đầy đủ.
3. **I3:** bot/manual BE nhận thời gian hoặc snapshot digest cũ giữa các phase.
   Đã thêm `ProcessReconciled`, `AdoptReconciled` và receipt helper xác minh chính
   snapshot được executor đối soát. Direct API cũ giữ kiểm tra caller time.
4. **M1:** schema checkpoint thiếu bốn service watermark field. Đã đồng bộ trong
   patch hiện tại; vẫn cần reviewer xác nhận.

Chi tiết I3 cần giữ khi tiếp tục:

- `Executor.Reconcile` có thể đối soát và commit đầy đủ rồi trả false vì readiness
  cũ của feed. Không được dùng `settled && ready` làm bằng chứng duy nhất.
- Biến volatile `ReconciliationSequence` chỉ tăng tại chỗ gán `m_reconciled` sau
  `OwnHistory`, đối soát toàn bộ và commit thành công. Nó không thuộc binary codec.
- Controller phải có receipt mới trong lần gọi hiện tại và readiness được refresh
  độc lập. Không lấy receipt cũ khi lần đối soát mới lỗi sớm/partial.
- Vẫn giữ lỗi executor, unknown send, quarantine thay đổi vật chất, owner/state
  sequence, clock expiry và kiểm tra native cuối cùng trước SLTP.
- Luồng nhận quản lý lệnh tay trên panel cũng dùng receipt này; consent 60 giây,
  tuple vị thế, ATR, policy và original risk không được nới lỏng.

11 file đang sửa được checkpoint: schema; docs EA; Controller, Execution,
Management, ManualBE, Telemetry; ControllerCases; suites.json; contracts.py;
test_az03_native_controller.py. Không có thay đổi Pine, database hay nghiên cứu.

## 4. Kết quả test và phần CHƯA làm

Kết quả native gần nhất **đã được kiểm tra lại từ bằng chứng lưu**, không chạy test
mới khi đóng checkpoint:

- Controller nonce **`8dbb335ddfac434fb60fc71c31a6ab50`**: **165 assertion, 0 lỗi**;
  runner accepted; validator kiểm đủ **61 hash nguồn hiện tại**, binary/artifact
  hashes và bộ guard. Compiler/harness/EA không lỗi/cảnh báo.
- Max Tick đo được 9.958,288 ms; max startup Timer 8.501,457 ms;
  journal restart 2,155 ms. Đây là fixture hữu hạn, **không chứng nhận độ trễ live**.
- Bản tổng hợp có thể mang sang máy mới: [verification-summary.json](verification-summary.json).
  Hash/bản tóm tắt không thay thế full raw artifact validation trên máy mới.
- Offline hiện có trong report: **58 pass, 3 skip** controller/contracts/management;
  scoped Ruff và diff check qua. Đây là kết quả đã lưu, không phải chạy mới hôm bàn giao.

**Còn thiếu:** native execution 197 và management 403 trên đúng nguồn của fix hiện
tại; báo cáo fix chốt; scoped re-review I1–I3 + M1 nếu đã sửa; phê duyệt Task 13.
Không dùng management/execution proof cũ tại `6e35b58` thay cho hai regression này.

Lịch sử phải giữ đúng:

- `f1b0016b378f4032b9001e676534c4d2`: 144/14, guard rejected; I3 có lỗi fixture
  thiếu nến developing kế tiếp, không phải genuine I3 RED.
- `7056e77a77bd48e4a3d96b4421dcadc1`: 150/4, genuine I3 RED, I1/I2 qua; guard rejected.
- `669ebe7bfe5e40c3ae75198797d4106e`: 158/6, gate settled mới gây starvation;
  guard rejected. Không gọi đây là bản sửa thành công.
- Bản cuối `8dbb...`: 165/0 **accepted**. Không áp nhãn accepted cho ba lần trước.

Các lần rejected có thay đổi timestamp của terminal.ini/Position Sizer trên
terminal đang dùng. Không suy ra harness là nguyên nhân; không tắt terminal của
người dùng, sửa guard, hoặc retry nguyên trạng để che lỗi. Máy mới cần private
demo Tester lane đúng guard và môi trường không gây thay đổi protected metadata.

## 5. Khôi phục trên máy Windows khác

```powershell
git clone --branch feature/nas100-research-core https://github.com/nad1011/indicators.git C:\Dev\indicators
Set-Location C:\Dev\indicators
git worktree add -b feature/az03-native-mql5 .worktrees/az03-native origin/feature/az03-native-mql5
Set-Location C:\Dev\indicators\.worktrees\az03-native
```

Đọc handoff trước, rồi khôi phục scratch **chỉ trong clone/worktree mới**:

```powershell
if (Test-Path .superpowers\sdd) { throw 'SDD đã tồn tại; đối chiếu trước, không ghi đè progress mới.' }
New-Item -ItemType Directory -Path .superpowers\sdd -Force | Out-Null
Copy-Item docs\handoffs\2026-10-28-az03-native\sdd\* .superpowers\sdd -Recurse
if (Test-Path .tmp\az03-native-reference-final) { throw 'Reference đã tồn tại; kiểm hash trước.' }
New-Item -ItemType Directory -Path .tmp -Force | Out-Null
Expand-Archive docs\handoffs\2026-10-28-az03-native\frozen-reference.zip .tmp\az03-native-reference-final
Get-FileHash .tmp\az03-native-reference-final\manifest.json -Algorithm SHA256
```

Manifest SHA256 phải là
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Archive chứa manifest và **121 file reference nguyên byte**, không có credential.
`package-manifest.json` kiểm hash/size toàn bộ file của bộ handoff; tự nó không nằm
trong danh sách để tránh vòng hash. Không sửa các byte reference khi đổi máy.
`.gitattributes` trong bộ handoff tắt chuyển đổi newline để các hash của ledger và
archive không đổi khi clone bằng cấu hình Git khác.

Python đã dùng: **3.13.0**, repo hỗ trợ >=3.12,<3.14. Tạo venv cục bộ, cài dependency
từ pyproject.toml (`.[dev,bot,research]` nếu cần đủ công cụ); không commit venv.
Lệnh runner dưới đây giả định venv tại `C:\Dev\indicators\.venv` như máy cũ.

```powershell
$env:PYTHONPATH='src;tests;scripts'
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest tests/test_az03_native_controller.py tests/test_az03_native_contracts.py tests/test_az03_native_management.py -q
```

Lệnh trên là hướng dẫn tiếp tục sau khi được yêu cầu, không tự chạy native/Live.
Native regression chỉ khi MT5/private demo mới đã setup và runner xác nhận binding:

```powershell
& .\scripts\test_az03_mql5.ps1 -Suite execution -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
& .\scripts\test_az03_mql5.ps1 -Suite management -RunRoot .tmp\az03-native-tests -PrivateDemoBinding .superpowers\native-demo-binding.json
```

Build cũ compiler 6230/runtime 6283 chỉ là lịch sử. Build/path/account thay đổi phải
có provenance mới. Không copy login/password qua chat; tạo/đăng nhập demo riêng
trực tiếp trong terminal thử nghiệm và cấu hình binding theo runner/docs.

## 6. Những thứ không chuyển qua Git

- Token Telegram, DPAPI blobs, password, `.env`, private demo binding, account
  snapshots và live journal/state: giữ cục bộ. Chưa làm migration/cutover thực.
- Binaries MT5/MetaEditor, portable terminal và tài khoản đã đăng nhập.
- `.tmp` raw native journals/binaries/financial reports và input packs lớn.
  Handoff lưu hash/tóm tắt, không biến chúng thành bằng chứng mới có thể validate.
- Market databases/data raw/reports bị ignore. Nếu cần Task 15 full replay, chuyển
  riêng nguyên byte dữ liệu đã duyệt và manifest chất lượng; không tải lại rồi gọi
  đó là cùng dataset, không sửa DB để hợp hash.
- DB recent cần giữ SHA256
  `5852c208c23200f7351c5926bae682348307c65046eaac1fc2ff58561cd823e9` tại
  `data/processed/nas100-recent-minute-checked.sqlite`. Giữ 40 M5/958 H1 quality flags.
  Task 8 report mô tả pack `task8-pack-v2`; không tự chạy lại account research.

Full parity đã nghiệm thu ở Task 8: 129.092 M5 / 10.887 H1, 29 synthetic, không sai
khác chưa giải thích. Đây là implementation parity với frozen Python, không phải
chứng nhận market truth hay Pine/feed parity. Raw artifacts cũ vẫn ở máy cũ.

## 7. Checklist cho agent tiếp quản

1. Đọc AGENTS.md; tuyệt đối không chọn `gpt-6-astra`. Dùng skill SDD và worktree.
2. Xác nhận user muốn tiếp tục; checkpoint này là trạng thái dừng theo yêu cầu.
3. Khôi phục ledger; đọc STOP CHECKPOINT cuối file, không tin trạng thái agent cũ.
4. Đừng giao lại Task 1–12. Task 13 fix round 1 chưa review lại.
5. Chạy đúng regression còn thiếu khi môi trường được phép; không broad/full replay
   hoặc full pytest cho riêng Task 13. Full release suite thuộc Task 15.
6. Chốt append fix report; review diff từ **6e35b58 tới HEAD checkpoint**, không dùng
   HEAD~1 nếu có thêm commit handoff. Reviewer chỉ I1–I3, M1 đã chạm và new breakage.
7. Chỉ sau approval mới bắt đầu S1. Cập nhật S1 handoff với commit/review cuối Task 13.
8. Giữ Task 14 sáu đề xuất là advisory; phải ra ruling trước triển khai, không suy
   ra account/cutover đã sẵn sàng. Không xóa halt/ledger hay đóng lệnh để migration qua.
9. Task 15 cần **2 ngày giao dịch server đầy đủ, rollover và accepted setup thực**;
   partial day/restart gap/synthetic không tính. Nếu thiếu, để Live disabled.
10. Các Minor deferred Task 8 malformed JSON array/runner early-catch và Task 12
    empty diagnostic paths phải được triage khi final whole-branch review.

Giữ cố định: TP **2,25R**; structural SL buffer max(tick,0,25 ATR gốc); price risk
**<=100 USD**, phí/swap/slippage thêm; **không numeric position cap**; regional
one-fill/new-structure locks; BE có separate earlier close >1R rồi sweep/rejection
6 nến contiguous, body >=0,25 original ATR. Lệnh tay phải consent rõ ràng và chỉ
SLTP, giữ TP/volume, không entry/close/partial. Không lệnh evaluation/demo để test.

Prompt tiếp quản gợi ý:

> Đọc docs/handoffs/2026-10-28-az03-native/README.md và progress trong sdd, khôi phục
> scratch vào worktree mới. Tiếp tục Task 13 fix round 1 từ checkpoint, hoàn tất
> regression còn thiếu rồi scoped review trước S1. Không chạy lại task đã hoàn tất,
> không bật Live/cutover, không đổi strat/risk/TP và không dùng gpt-6-astra.
