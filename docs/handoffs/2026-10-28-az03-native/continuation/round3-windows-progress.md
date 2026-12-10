# Vòng 3 — kiểm tra thực trên Windows

Base `cb4d27f`, fast-forward từ GitHub sau yêu cầu tiếp tục ROUND2.
Không đọc lại handoff gốc để lặp việc. Scope diff vòng2 đã đối chiếu 50 file
với các report mới; không phát hiện file runtime/credential hoặc thay đổi research.

Live vẫn tắt. Không đặt lệnh evaluation, tự cài/attach EA, cutover, tự xác nhận
committed_native hay gửi Telegram thật. Private demo/Test-only harness dùng cho
native verification, không phải forward Observe cùng broker.

## Trạng thái khi đang thực hiện

- State oracle: module gốc thực tế vẫn có trong Git. Lỗi là fixture tạm đã dùng
  default migration checkpoint trong khi generator độc lập dùng sentinel đủ field.
  Đã tái sinh qua generator gốc, không thay oracle bằng production serializer.
  Header SHA256 `e0031894fa1c7e0ffa7e2bc5e1c6e5d93e9a1979d300952b4c76c45ed0fa25a9`.
- Windows offline/install/browser scope: **84 passed, 1 native opt-in skip**, 34.67s.
  Actual PowerShell scripts chạy trong temp fixtures; trình duyệt Edge trên HTTP
  thật. Đây chưa phải production install hoặc monitor tài khoản đang hoạt động.
- Observe Python fixes đầu: gap reopen, raw calendar parse, Ed25519 với key pin
  độc lập. Native recorder đang bổ sung; không dùng Python producer làm runtime.
- Review độc lập phát hiện thêm ba P1: cross-identity certificate, stale calendar
  override và gap reopen/direct heartbeat coverage. Đang sửa bằng regression tests.
- O1: review riêng xác nhận receipt đánh dấu durable reconciliation, không đánh dấu
  thành công mọi post-commit action. Các consumer vẫn kiểm readiness, exact sample,
  pending intents và commit-before-send. Không dời sequence xuống cuối vì sẽ phá
  late-readiness recovery contract. Báo cáo riêng được giữ; native controller gate
  vẫn cần chạy trên closure cuối.

## Native evidence đã quan sát (không giấu RED)

| Run | Kết quả thật | Trạng thái |
| --- | --- | --- |
| services `524f47c2be714735b10b43ef9ec1c2e8` | compile 6 errors/1 warning | RED: Migration control flow, ClockEvidence output argument, test const references/sign mismatch |
| services `78a9d4c987fc418782f440251ce0b180` | compile0/0, 264 assertions/26 failures, guards equal | RED: checkpoint envelope, calendar day conversion, clock fixtures, NULL strings |
| services `5c958daa04614afe8f76800eef1b7843` | compile0/0, 264/6 failures, guards equal | RED: 20 lỗi trước đã sửa; còn optional NULL strings và checkpoint byte equality |
| observe stub `65ed7b3a89a9465194309b45db909f65` | compile0/0, 36/19 failures, guards equal | Genuine RED trước implementation native recorder |
| services `cb1cdd2ea65c45668869520f596de005` | compile0/0, 269/4 failures | Original264 đã qua; 2 HTTP header case + 2 canonical status publication mới RED. Registry lúc capture còn266 nên run này cũng bị count mismatch; không accepted proof |

Các raw artifacts ở `.tmp/round3-*`, không commit credentials/account/private
binding. Journal retained có cả lịch sử chạy cũ: chỉ summary của đúng nonce và
đoạn journal tương ứng mới là kết quả của run hiện tại. Compiler/run RED vẫn được
giữ; không gọi là PASS vì Python mirrors qua.

## Rulings khi tích hợp

1. Chữ ký review dùng `cryptography` Ed25519; không tự viết mật mã. Key trust
   production mặc định rỗng, chưa có người review độc lập/pin key thì từ chối.
   Chi phí nếu sai: phải điều chỉnh quy trình ký/pinning, không cấp Live mặc định.
2. Migration receipt hiện tại tiếp tục phản ánh current generation/journal.
   Observe lưu original receipt bytes riêng, đối chiếu stable commit identity với
   current owned checkpoint, không làm mất continuity chỉ vì receipt được publish
   lại sau restart. Chi phí nếu sai: ghi lại Observe bundle; không sửa ledger cũ.
3. Giữ service.bin financial input; status display phải khớp committed wire của M1.
   Không sửa monitor để nhận file không marker hoặc bỏ checksum. Chi phí nếu sai:
   bổ sung versioned display adapter, không nới trading readiness.
4. Release target identity file chỉ là khai báo mục tiêu đã hash; phải đối chiếu
   với native source/build/account provenance, current committed monitor/config,
   migration journal/receipt và Observe manifest. Không được coi khai báo là proof.

## Còn phải hoàn thành trước khi kết luận

Chốt native recorder/services/migration parser, chạy suite MQL5 closure cuối,
cross-language retained native output và monitor integration, full pytest/Ruff,
review độc lập/fix findings. Bổ sung operator docs đúng code và báo cáo kết quả cuối.
Observe thật ít nhất2 ngày giao dịch server + rollover + setup cùng broker,
explicit committed_native trong MT5, production monitor/install và Telegram thật
(chỉ khi có phép riêng) vẫn là các bước ngoài fixture. Chưa có release certificate.

## Kết thúc scope Windows theo yêu cầu người dùng — 29/10/2026

Phần “đang thực hiện” phía trên giữ làm lịch sử. Các P1 Observe đã sửa bằng
regressions; code/kiểm chứng cuối được checkpoint và bàn giao cho máy kia,
không tiếp tục các tính năng release trong vòng này.

| Suite native cuối | Assertions | Failed |
| --- | ---: | ---: |
| services | 272 | 0 |
| migration | 33 | 0 |
| observe | 50 | 0 |
| state | 75 | 0 |
| execution | 197 | 0 |
| management | 403 | 0 |
| controller | 165 | 0 |
| execution_tester | 64 | 0 |
| Tổng | 1259 | 0 |

Tất cả8 invocation được validator đầy đủ chấp nhận lại trên cùng native source
closure cuối; compile0errors/0warnings, protected metadata trước/sau bằng nhau.
Controller còn compile EA production thật; services compile companion thật.
`execution_tester` chạy actual API trong Tester/private demo, không giao dịch
evaluation hoặc gửi lệnh thật ngoài Tester. Toolchain6283. Nonce, source hashes,
compiler logs và summaries chính xác ở `round3-windows-results.json` cùng thư
mục `round3-windows-evidence/`.

Full Python cuối: **2448 passed /21 skipped /0 failed,113.77s**. Native opt-in
skips không tính vào PASS Python; tám native suite đã chạy riêng như trên.
Scoped Ruff và `git diff --check` qua. Các lần full trước giữ nguyên trong report:
H1 hash-check omission đã sửa; một WinError10053 ở legacy dashboard đã qua
recheck7/7 nhưng không tuyên bố sửa legacy; một WinError10053 ở native monitor
được tái hiện bằng regression64 request rồi sửa bounded body-drain. Monitor
HTTP + actual Edge browser scoped:7/7. Không retry để xóa lịch sử RED.

Actual MQL5 canonical Observe bytes được Python production verifier kiểm; actual
native service status+marker được production reader chấp nhận và báo stale đúng.
Actual Controller snapshot/outbox được NativeMonitorService phục vụ qua HTTP thật
cho Edge1280px/390px: mode Observe, stale hiển thị, chỉ GET, không page error.
Đây vẫn là **synthetic account/epoch fixtures**, không phải forward Observe.
`round3-cross-language-results.json` giữ kết quả; `round3-native-fixtures.zip`
và manifest giữ94 file synthetic exact-byte để kiểm lại ở máy kia. ZIP không
chứa credentials/private binding/terminal/account journals hay Live evidence.

Full provenance/binaries/Tester journals vẫn chỉ local trong `.tmp/round3-final2-*`.
Bản summary/compile logs/fixtures portable không thay thế full native provenance
để tạo release certificate. Không tự sửa provenance path/hash cho qua validator.

Status plan: Core13 native gates đã kiểm chứng trong scope; Core14 native importer
đã qua33 assertions nhưng operator import/commit/cutover **chưa làm**. S1–S3 native
đã qua272 nhưng real endpoints/Telegram chưa test. M1–M3 actual PowerShell temp
targets/browser đã test; production install/account monitor chưa làm. Core15
còn broker trading-day producer/adapter, activation evidence integration, trusted
final review, final evidence matrix và Observe thật. Live vẫn tắt, không release.
O1 được review informational như report riêng, không thay đổi receipt semantics.

Điểm bắt đầu máy kia: **`../CONTINUE-HERE-ROUND3.md`**. Không làm lại Tasks1–12,
không tối ưu chiến lược, không tự commit migration/bật Live/gửi Telegram thật.
