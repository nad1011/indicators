# AZ03 native — bàn giao ROUND7 Windows

Tiếp tục từ file này, không làm lại Tasks 1–12 hoặc đọc lại handoff gốc.
Base vòng này: `a4ec73e7e83b172a68e53aaea8ba5dc15d13e005`, nhánh
`feature/az03-native-mql5`. Commit chứa file này là checkpoint ROUND7;
lấy SHA bằng `git log -1`, không nhầm SHA base với commit mới.

**Chưa có chứng nhận release. Live production vẫn tắt. Task 15 chưa hoàn tất.**
Vòng này làm review, sửa lỗi và kiểm chứng Windows trên private demo/Strategy
Tester cách ly. Không attach/cài production, không đổi AlgoTrading, không
auto-commit migration, không gửi Telegram thật, không đặt lệnh evaluation.

## Kết quả chốt vòng này

- **19/19 native suites được chấp nhận**, 3056 assertions; chỉ `smoke-red` có
  1 fail cố ý đúng registry, các suite còn lại 0 fail. Compiler đều 0 errors /
  0 warnings, runtime build 6283, protected metadata bằng nhau trong mỗi run.
- **Full Python: 2611 passed, 22 skipped, 0 failed, 136,08 giây**, chạy không
  thêm PYTHONPATH. Scoped Ruff và diff whitespace check pass.
- **Replay mới: 129092 closes, 0 unexplained mismatch**, 29 synthetic cases /
  694 closes. Incremental pass; checkpoint200/64546/120000 pass, lần lượt so
  128892/64546/9092 closes sau restart. Từng outcome/hash có field riêng.
- Production EA và companion được compile qua native controller/services
  lanes trên source cuối. Điều này không có nghĩa đã cài hoặc attach production.
- Windows migration CLI demo pass trong thư mục tạm; thiếu/stale attestation
  không fence, fresh stage, không có receipt MT5 thì finalize bị từ chối.
- **Task 15/release vẫn pending** vì chưa có coverage Observe/account thực,
  reviewer trust ceremony, native activation integration và các acceptance
  vận hành được liệt kê bên dưới.

## Đọc kết quả ở đâu

- `continuation/round7-windows-results.json`: 19 native suites, 3056 assertions,
  nonce, hash source cuối, compile/isolation và full Python.
- `continuation/round7-replay-comparison.json`: replay mới và kết quả riêng của
  incremental/checkpoint; không dùng kết quả ROUND5 cho closure mới.
- `continuation/round7-windows-fence-demo.json`: CLI Windows chạy với nguồn và
  ProgramData cách ly, không phải bằng chứng MT5 thật đang chạy.
- `continuation/round7-review-and-fixes.md`: nguyên nhân lỗi, RED→GREEN,
  review độc lập và giới hạn còn lại.
- `continuation/round7-windows-evidence/`: summary native và log compile thật;
  `round7-windows-evidence.zip` là bản nén cùng nội dung để chuyển máy.
- Hai `round7-native-broker-*-fixture.zip/json`: literal bytes của writer và
  driver. Đây là fixture tổng hợp, không phải ngày giao dịch thật.

Các JSON và log ở trên là bản bàn giao, **không phải full release provenance**.
Provenance gốc, binaries, compiled inputs và trace lớn vẫn ở máy Windows dưới
`.tmp/round7-native-final/<suite>/<nonce>/`. Không đổi đường dẫn rồi nhận là
chứng cứ gốc portable. Không đưa private demo binding/account state vào Git.

## ROUND7 đã xử lý

1. **Sửa P1 broker-day evidence:** driver ROUND6 đếm lần Timer chạy thành tick.
   Bây giờ chỉ ghi quote có thật trong snapshot: `quote_ready`, đúng binding,
   hợp lệ và mới không quá 15 giây, không ở tương lai, thuộc ngày đang active,
   ID khác quote vừa đếm. Ghi thời điểm quote, không dùng thời gian Timer.
   Thiếu quote vẫn chốt ngày với 0 tick; quote hôm trước không lấp ngày mới.
   Không thêm OnTick wiring, không đổi logic giao dịch.
2. **Bắt buộc kiểm chứng cả hai bundle:** runner giữ và xác minh ba file của
   writer lẫn driver, fixed path + hash + canonical chain + summary marker.
   Bản ROUND6 mới chỉ kiểm chứng riêng writer dù đã copy driver fixture.
3. **Trust CLI:** `--verifier-root` khác checkout đang thực thi bị từ chối trước
   certify/trust. Không dùng cây approved khác để chứng minh code đang chạy.
   Pin production vẫn rỗng; không pin key fixture.
4. **Khả năng chạy độc lập:** test CLI mới nạp module qua absolute file spec;
   comparator CLI tự nạp `src`, không chết import trước khi tạo report khi
   không có PYTHONPATH. Test regression loại PYTHONPATH rõ ràng.
5. Sửa hai test hardcode số assertion của suite khác; gate số assertion thực
   tế trên native runner giữ nguyên. Cập nhật EA guide Step 8 theo driver đã
   có, phân biệt triển khai với coverage thật còn thiếu.

Registry hiện tại: broker_sessions **110** (34 writer + 75 driver + 1 harness),
execution **214** (197 + 17 O1), toàn bộ **3056**. `smoke-red` cố ý có đúng một
assertion fail và runner exit khác 0; provenance validator phải chấp nhận
expected failure đó. Không được gọi nó là lỗi runtime chưa sửa hoặc bỏ suite.

## Source và dữ liệu phải giữ nguyên

- Plan: `docs/superpowers/plans/2026-10-24-az03-mql5-ea.md` và các companion.
- Spec: `docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md`.
- Progress portable vòng này: `continuation/round7-progress.md`. Bản journal
  local `.superpowers/sdd/2026-10-24-az03-mql5-ea/progress.md` bị Git ignore;
  đoạn ROUND7 đã được chép ra file portable, không phụ thuộc nó để tiếp tục.
- EA/operator guide: `docs/az03-mql5-ea.md`.
- Native closure cuối gồm **82 files**; map hash đầy đủ trong Windows JSON.
  Hash dùng byte thật: đừng normalize line endings sau khi freeze rồi gọi
  là cùng closure. Đổi source/registry/runner thì native evidence phải chạy lại.
- Frozen reference local: `.tmp/az03-native-reference-final/manifest.json`,
  SHA256 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
  Giữ nguyên; máy thiếu `.tmp` cần provision reference theo hướng dẫn đã có.
- Replay input local: `.tmp/task8-pack-final`, 129092 M5 closes / 10887 H1.
  Không sửa manifest/input/quality flags để ép parity. Run Task8 từng bị từ
  chối là diagnostic cũ, không dùng làm evidence được chấp nhận.
  Replay đối chiếu reference Python đã đóng băng, không chứng nhận dữ liệu
  thị trường hoặc feed/candle TradingView. Pine realtime/feed parity vẫn cần
  kiểm chứng riêng; timing replay không phải độ trễ feed live.
- Không đổi strategy/Pine/research/cache; TP 2,25R, structural SL, sweep/rejection
  BE, vùng một fill, nhiều vị thế và price risk gần/không vượt 100 USD tại quote
  giữ nguyên; phí/swap/slippage vẫn tính riêng.
- Không chọn GPT-6 Astra hoặc `gpt-6-astra`, kể cả reviewer/subagent.

## Việc máy tiếp theo làm được bằng code

1. Đọc review/fix report và xác minh source của checkpoint mới, cùng hash của
   artifact portable. Không chạy lại optimization, không làm lại core1–12.
2. Triage rõ các follow-up ROUND6: activation reader với stamped
   `review_max_age_days=None`; bare-string revoked IDs; pin parser `AnnAssign`;
   lock-vs-import audit; startup-kind vs actual fenced state; non-dict startup
   wording. Không tự đổi policy chỉ vì test fixture có thể pass.
   CLI production vẫn stamp 90 ngày. Mọi thay đổi source cần evidence mới
   tương ứng; không nối bằng chứng ROUND7 vào một closure khác.
3. O1 vẫn INFORMATIONAL, không đổi receipt publication sang cuối. Receipt mới
   chỉ chứng minh sample reconciliation đã được commit, không chứng minh mọi
   việc sau đó thành công. Commit-before-amend + journal poison + exact-target
   matching là các guard. 17 regression native đã nằm trong execution214.
4. Chuẩn bị ceremony và bước Observe theo guide, nhưng production trust record
   chỉ lập trên cây frozen cuối với key của reviewer thật, được đối chiếu qua
   kênh độc lập. Không tạo/pin fixture key để vượt gate. Dependency hiện yêu cầu
   `cryptography==50.0.2`; phiên bản Windows vòng này khớp.
5. Native activation reader/integration vẫn DESIGN-ONLY. `EffectiveLive()` vẫn
   Tester-only; `InstallActivationEvidence` vẫn từ chối
   `release_producer_unavailable`. Việc thay guard production là thay đổi riêng
   cần review và Windows verification, không nằm trong quyền của kết quả test.

## Việc vẫn cần Windows / user / thời gian thị trường

1. User/reviewer thống nhất binding, provisioning và startup Observe theo guide.
   Attestation chỉ là khai báo operator, không tự chứng minh MT5 liveness.
   Demo CLI ROUND7 không thay việc này.
2. User tự kiểm tra import và xác nhận `committed_native` trong MT5. Có lệnh mở,
   pending, unknown hoặc halt thì giữ pending; không xóa ledger/đóng lệnh để ép
   pass. Python `finalize-observe` chỉ phản ánh receipt đã có, không tạo commit.
3. Chạy Observe thật cùng broker: **ít nhất 2 ngày giao dịch server đầy đủ,
   1 rollover, 1 accepted setup**, cùng broker-session bundle đúng migration
   identity. Thiếu setup thì kéo dài. Tick samples/heartbeat fixture không
   chứng minh coverage. Overnight finalization, edge thiếu tick hoặc gap phải
   giữ refusal, không nới adapter 1800 giây hay backfill.
4. Real monitor, installer preview/apply đúng binding, actual clock/calendar
   endpoint evidence vẫn chưa hoàn tất. Test Windows với thư mục tạm không
   phải acceptance production. Telegram thật chỉ khi có phép riêng.
5. Tạo evidence manifest thực, signed final review của reviewer được tin cậy,
   trust ceremony/approved hash độc lập và chứng nhận mới. Những việc đó còn
   pending; code review của vòng này không thay chữ ký hoặc release approval.
6. Chỉ sau các gate đầy đủ và thay đổi activation được review, user mới có thể
   quyết định Live rõ ràng trong MT5. Không bật Live từ handoff này.

## Lệnh kiểm chứng local — không bật Live

```powershell
Set-Location C:\Dev\indicators\.worktrees\az03-native
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q
& .\scripts\test_az03_mql5.ps1 -Suite broker_sessions `
  -RunRoot "$PWD\.tmp\broker-sessions-next-check" `
  -PrivateDemoBinding .superpowers/native-demo-binding.json
```

Private binding không có trong Git, không gửi credential qua chat. Giữ terminal
production mở theo yêu cầu user; không nới protected-metadata isolation guard.
Native suites phải chạy tuần tự, source đóng băng trong suốt invocation.
