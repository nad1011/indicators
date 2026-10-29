# AZ03 native — tiếp tục sau ROUND5 Windows

Nhánh `feature/az03-native-mql5`; base nhận từ máy kia là
`ee1bcd294d2644d1650d9fd897e362a2e9e996ee` (ROUND4).
Lấy commit chứa handoff này bằng `git log -1`. Đọc file này trước,
không làm lại Tasks 1–12. Plan/spec và các báo cáo cũ giữ nguyên.

**Release chưa được chứng nhận. Live vẫn tắt. Chưa cài/attach production,
chưa import/commit migration, chưa gửi Telegram thật.**

## Kết quả Windows

- Bốn Git blob ROUND4 đúng như người dùng cung cấp. Bốn expected-vector
  header đều tồn tại, SHA256 khớp ROUND3. Frozen manifest vẫn
  `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
- Đính chính ROUND4: 18 compile log ROUND3 là file thường mode `100644`,
  không phải dangling symlink. Services/migration hiện 272/33 assertion,
  không phải 264/28. Không sửa báo cáo lịch sử.
- Sửa 7 test phụ thuộc `.worktrees/HEAD`: dùng checkout hiện tại và frozen
  reference đã provision, bỏ schema-path monkeypatch. Baseline 7 fail/34
  pass; sau sửa 41 pass.
- Suite MQL5 thường trực mới `broker_sessions`: 35 assertion; API native
  custom symbol trong demo/Tester; retained files có fixed path/hash,
  chain/canonical bytes/summary/source closure và đúng suite macro.
- 19 native suite được validator chấp nhận: 18 GREEN và smoke-red cố ý
  fail đúng một assertion. Tổng 2964 assertion, compile 0 errors/0 warnings,
  cùng source closure, protected metadata không đổi.
- Replay được chấp nhận trên source hiện tại: 129092 closes, 0 unexplained
  mismatch, 29 synthetic cases/694 closes; incremental và restore checkpoint
  200/64546/120000 khớp. Step max 15,589 ms, p95 0,743 ms; max eligible delay
  fixture 2,451 ms. Đây là lịch sử/empty queue, không chứng minh live latency
  hay market-data truth. [Kết quả](continuation/round5-replay-comparison.json).
- Native kết quả, nonce và compiler logs hiện tại:
  [round5-windows-results.json](continuation/round5-windows-results.json).
- Full Python cuối: **2493 passed, 22 skipped, 0 failed**. Native opt-in skip
  được chạy riêng bằng runner, không đổi skip thành PASS.

Raw provenance/binaries/journals nằm tại `.tmp/round5-native-final/` trên
máy Windows này. Portable JSON/compile logs không thay thế chúng trong
certificate. Không chuyển private binding, credentials hay account journals.
Guard metadata isolation giữ nguyên dù terminal đang mở.

## Bug đã tái hiện và sửa

1. Ngày BASE và BASE+60 trước đây có thể được tính thành hai trading day.
   Python regression dùng chain đã rehash hợp lệ tái hiện trước sửa. Nay
   yêu cầu midnight nhãn server (`%86400 == 0`) trong adapter và native
   canonicalizer/BeginDay/AppendDay/Recover. Không áp UTC offset cho broker.
2. Query trước đây im lặng bỏ phiên thứ 9. Nay probe index 8 và refuse nếu
   còn phiên. Native suite kiểm bằng custom symbol có chín phiên thực.
3. BeginDay trước Configure, day lệch midnight và tick đi ngược trước đây
   được nhận; nay refuse. Native RED có 15 assertion fail gồm cascade,
   GREEN 35/35. Ngày không có phiên vẫn recover được qua empty-array parser.
4. Validator thiếu kiểm tra `AZ03_BROKER_SESSIONS_SUITE`; regression thiếu
   và thừa macro đều RED trước sửa, GREEN sau sửa. Mọi evidence cuối được
   revalidate bằng validator cuối trước export.

Literal native fixture: [ZIP](continuation/round5-native-broker-fixture.zip),
[manifest](continuation/round5-native-broker-fixture.json). Đây là synthetic
Tester bytes: hai ngày có phiên và một ngày trống; không phải Observe thật.

## Review và ruling

Review độc lập dùng `gpt-6.1-sol`, không dùng Astra. Review ROUND4 và phần
mới ROUND5 tìm các bug trên. Không phải signed final-review được production
verifier tin cậy; trusted review-key pins production vẫn rỗng.

Ruling: vòng này đóng phần Windows/native cần máy này; production driver
là code máy kia có thể tiếp tục. Không nới activation để đạt certificate.
Nếu ruling sai, cần thêm vòng Windows integration; không có lệnh thật.

Ruling: mô tả Telegram certificate gate cũ là lỗi tài liệu cần sửa.
Installer/Telegram là out-of-band release-record checks; `certify()` exit 0
không kiểm chứng hai phần đó.

Minor deferred: bootstrap chưa ghi riêng return/error từng session setter;
assertion API sau đó kiểm tra kết quả thực. Thiếu diagnostic, không bỏ qua
failure.

## Máy kia có thể tiếp tục ngay

1. **Production driver BrokerSessions.mqh vẫn chưa có.** Tích hợp cùng
   ownership, confirmed config, committed migration identity, build/reference
   và fresh service clock Gate của Observe. Gọi raw writer từ Timer không
   đủ chứng minh evidence. Kiểm tick/restart, finalize ngày cũ bằng clock
   hiện tại và phiên overnight; mất binding/gap thì fail-closed, không backfill.
2. Thêm driver regression native/Python; cập nhật certificate evidence matrix
   nếu cần acceptance lane mới. Không đánh Task15 complete từ fixture PASS.
3. Verifier-source trust record trong [hướng dẫn EA](../../az03-mql5-ea.md)
   vẫn DESIGN ONLY. Scope/hash/record/checking lane đã mô tả; independent
   pin, dependency pinning, review max-age/revocation và activation reader
   vẫn chưa implement/duyệt. Không thêm field lạ vào strict current schema.
4. Hoàn tất startup Observe: installer chỉ copy. Với cài mới chưa có EA
   chạy, dừng trước apply-observe fence legacy; cần operator tự attach Observe
   theo procedure duyệt riêng trước import. Không auto-attach/AlgoTrading/commit.
5. Provision reviewer/key qua kênh độc lập; không pin fixture key. Signed
   release review cần đúng source closure, target artifact và verifier tin cậy.
6. Giữ O1 INFORMATIONAL như ROUND3/4: receipt là durable reconciliation,
   không bảo đảm mọi post-receipt work xong. Optional regression TP-correction
   journal failure vẫn có thể thêm; không chuyển publication sang cuối.

## Việc cần Windows / user

- Sau driver sửa: compile 0/0, native suites và full replay/checkpoint/performance
  lại trên final closure. Không dùng evidence ROUND5 cho source đã đổi. Xem
  JSON ROUND5 để phân biệt current accepted invocation và diagnostic cũ.
- User tự xác nhận committed_native trong MT5 sau reviewed Observe import.
  Có position/unknown/halt thì giữ pending; không xóa ledger hay đóng lệnh
  để ép migration pass. Không script auto-commit.
- Observe thật cùng broker: ít nhất hai ngày giao dịch server đầy đủ, một
  rollover, một accepted setup với verified sessions. Thiếu setup thì kéo
  dài. Fixture/calendar heartbeat/ngày lẻ không thay được coverage.
- Actual account monitor, installer preview/apply đúng binding và actual
  clock/calendar endpoint là acceptance riêng; temp target/browser fixture
  không phải production acceptance. Telegram thật chỉ khi có phép riêng.
- Evidence đủ mới certify, review activation riêng và user quyết định Live.
  EffectiveLive vẫn Tester-only; production InstallActivationEvidence vẫn
  release_producer_unavailable. Không bật Live từ kết quả của vòng này.

## Lệnh kiểm thử local — không bật Live

```powershell
Set-Location C:\Dev\indicators\.worktrees\az03-native
$env:PYTHONPATH='src;tests;scripts'
& C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q
& .\scripts\test_az03_mql5.ps1 -Suite broker_sessions `
  -RunRoot "$PWD\.tmp\broker-sessions-check" `
  -PrivateDemoBinding .superpowers/native-demo-binding.json
```

Private demo binding không nằm trong Git; không gửi credentials qua chat.
Runner dùng custom symbol/Tester cách ly; không dùng evaluation để test.
Không tối ưu strategy/TP/BE/SL/risk, sửa Pine/frozen research/cache hay chọn
GPT-6 Astra. Plan/spec giữ tại docs/superpowers/{plans,specs}/.

Windows PowerShell pipe Unicode vào Python cần OutputEncoding UTF-8 hoặc
công cụ patch UTF-8, tránh biến tiếng Việt trong tài liệu thành dấu hỏi.
