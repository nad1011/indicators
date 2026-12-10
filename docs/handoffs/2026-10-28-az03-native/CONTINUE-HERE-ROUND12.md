# AZ03 ROUND12 — hoàn tất plan ở máy tiếp nhận

Ngày 2026-10-30. Nhánh `feature/az03-native-mql5`.
Đọc file này trước; không bắt đầu lại ROUND1–11.

## Yêu cầu mới nhất và trạng thái chính xác

Người dùng yêu cầu dừng triển khai trên máy Windows hiện tại, commit/push toàn bộ
công việc cần thiết, rồi để máy tiếp nhận làm hết phần còn lại. Khi bàn giao về,
mục tiêu là chỉ còn nghiệm thu ngắn. **Không được thay mục tiêu này bằng một vòng
code-review PASS rồi gửi trả cùng các native/Observe/trust gate chưa làm.**

Rollout đã dừng theo yêu cầu. Live tắt; native EA/service chưa attach, migration
chưa `committed_native`, monitor native chưa cài/chạy thật. Không có release.
Task2 mới đã hoàn tất code/test nhưng **chưa cài vào production**. Terminal có
thể đã được người dùng mở lại; đừng suy từ lượt test rằng MT5 vẫn đang đóng.

| Commit | Nội dung |
|---|---|
| `e1d478c` | ROUND10 portable Observe installer và bằng chứng Windows |
| `740935c` | Giữ/commit ROUND11: risk USD1000 và bounded clock maintenance |
| `1fc2e3f` | Task2: Telegram delivery tùy chọn, mặc định disabled |
| `283c82a` | 5 spec/plan, gồm clock runtime/proof replay/recovery đã sửa review |

Commit chứa handoff này là checkpoint ROUND12. Lấy SHA thật từ Git; không dùng
`283c82a` làm SHA push cuối. Không force-push hay reset mất công việc máy khác.

## Đọc và thực hiện theo thứ tự

1. Plan điều phối nhận việc:
   `docs/superpowers/plans/2026-10-30-az03-cross-device-completion.md`.
2. Plan rollout, trạng thái đã cập nhật:
   `docs/superpowers/plans/2026-10-30-az03-observe-to-live-rollout.md`.
3. Spec clock mới:
   `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md`.
4. Subplan clock A–E:
   `docs/superpowers/plans/2026-10-30-az03-operating-clock-implementation.md`.
5. Main spec/plan `2026-10-24-az03-mql5-ea*`, guide
   `docs/az03-mql5-ea.md` cho P0–P9/C1–C8 và các guard thực tế.

Giữ phương thức người dùng đã chọn: subagent-driven, fresh implementer mỗi task,
reviewer độc lập, không implementation song song. Không dùng Astra. Ledger cũ
được xuất tại `continuation/round12-evidence/progress.md`; `.superpowers/` không
đi theo Git. Chỉ import các trạng thái đã xác minh vào ledger mới, không chạy
lại task hoàn tất chỉ vì checkout mới không có scratch workspace.

## Gate đầu tiên: môi trường và quyền thật

**Nếu máy kia không có Windows/MT5 hoặc quyền truy cập một Windows runner, nó
không thể tự hoàn tất plan này.** Linux/macOS có thể code/test Python nhưng không
thay MetaEditor, Strategy Tester, PowerShell installer, real Observe hay native
Import/Commit. Xác định khả năng này ngay đầu, không chờ cuối vòng rồi mới báo.

Để bàn giao về chỉ còn kiểm tra ngắn, ưu tiên máy kia điều phối code còn các gate
Windows chạy trên **máy Windows đích hiện tại**, qua quyền truy cập được người
dùng cấp hoặc thao tác operator. Như vậy final build/config/owner/Observe được
chứng minh ngay trên nơi sẽ vận hành. Không tự mở remote access, gửi credentials,
đăng nhập account hoặc bật trading để tạo khả năng đó.

Nếu chuyển runtime hẳn sang Windows khác: cần private state transfer, single
execution owner, runtime/provenance, config/clock restart và trust đúng đích.
Đó là một migration thật. Nếu mang runtime về lại làm đổi release identity hoặc
tạo clock gap chưa được xử lý, chứng nhận trước đó không tự mang sang. Khi còn
việc đó, **không được ghi RETURN_READY_FOR_LOCAL_ACCEPTANCE**.

## Đã hoàn tất, không làm lại vô điều kiện

### ROUND11 baseline

Retained evidence trước đổi Task2 đã được revalidate:8suites/1452assertions/0failures,
84source hashes,50/50file cài đặt, runtime6230; migration artifact/projection nguyên
vẹn. Full Python ROUND11:2673passed/22skipped. Đây là bằng chứng closure ROUND11,
không chứng nhận source Task2 hoặc source clock sẽ đổi tiếp.

Installed ROUND11 source build:
`4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`.
Reference:
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Runtime terminal6230:
`b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`.

### Task2 — COMPLETE tại commit `1fc2e3f`

`InpDeliveryMode=AZ_DELIVERY_DISABLED`; clock/calendar không cần token. Disabled
không configure Telegram, đọc/reload credentials, HTTP Telegram, probe/claim/ack
outbox. Enabled giữ binding validation. `service.bin`/checkpoint wire không đổi.

- Python focused: **67 passed,3 skipped**; skips là native opt-in, không coi là pass.
- Native final: **324 assertions,0 failures**, runtime6230,3compile logs đều
  **0 errors/0 warnings**; nonce `dda24d3077e74e11b069992d15f24b30`.
- Current-source validator accepted;86/86source hashes khớp. Reviewer và controller
  kiểm tra độc lập, không rerun tests để tạo lại cùng bằng chứng.
- Post-implementation sensitivity RED:324/2lỗi startup dự kiến; source khôi phục
  byte-exact rồi GREEN cuối. Native RED trước implementation đã bị environment
  guard từ chối. Tag `sensitivity-red-01` là duplicate GREEN do helper invocation
  lỗi PYTHONPATH, **không phải RED**. Chi tiết report giữ nguyên.
- Private demo binaries đã restore/hash-check; production không thay đổi. Không
  real Telegram/network delivery, test trade, cài đặt, attach hoặc Live.

`continuation/round12-evidence/` có reports/reviews/progress và portable hash
summary. Chúng là lịch sử có provenance tham chiếu, **không phải bộ raw native
proof portable đầy đủ**. Raw proofs/binaries vẫn local/ignored. Thiếu raw proof
thì nhận lại qua kênh riêng hoặc chạy fresh lane trên Windows đúng target;
không dựng provenance từ summary, không gọi pytest skips là native PASS.

### Task1 — PARTIAL, design re-review PASS nhưng chưa được duyệt implementation

Baseline/read-only capture/bounded official research đã làm. Spec fix I1/I2/I3/M1
đã qua independent scoped review: không còn Important/Critical trong phạm vi đó.
Đây là **design-contract PASS**, không phải clock code/native PASS.

Clock mới đề xuất: immutable historical map + separately confirmed operating
lease; EA monotonic runtime/process challenge; retained proof preimages/batches;
atomic full-flat cross-digest recovery. Same-offset refresh với exposure là
**quyền mới cần duyệt rõ**. User chỉ duyệt Task2; chưa duyệt clock option2/subplan.
Không tự kế thừa quyền clock từ yêu cầu “làm hết plan”.

Task3–8 chưa hoàn tất. Main native plan Tasks14/15 chưa đóng; production activation
reader/trust chưa hoàn tất, O1/G3 direct tests và actual signal diagnosis còn mở.

## Blocker thật phải xử lý

1. Official The5ers FAQ chỉ nói GMT+2winter/GMT+3summer, không xác định dated
   transition. Không chọn EU/NY DST hay kéo +3h từ lợi nhuận/correlation.
2. ROUND11 proposal đã hết hạn `2026-10-30T06:55:08Z`, chưa confirm. Không kéo TTL
   hoặc tạo quote+1second rồi gọi là usable. Bootstrap span tới actual Confirm
   cần independent finite coverage theo spec; quote mới không lấp gap cũ.
3. Snapshot diagnostic `2026-10-30T08:35:46Z` thấy0positions/1pending order.
   Đây không phải trạng thái hiện tại hoặc startup attestation. Full-flat initial
   configuration/maintenance gate không được bypass, không tự hủy order.
4. Economics/daily baseline/ledger phải fresh và đúng account. Không suy equity
   midnight quá khứ từ balance hiện tại; không bịa dashboard evidence.
5. Native activation hiện vẫn refuse `release_producer_unavailable`; EffectiveLive
   vẫn Tester-only. Có certificate exit0 chưa đủ để trade production.
6. Real reviewer/key, independent fingerprint, production pin/trust ceremony,
   tối thiểu2server trading days trọn vẹn+rollover+accepted_setup trên FINAL build
   không thể thay bằng fixture/code-review. Telegram vẫn disabled, chưa có phép
   real sends cho rollout này.

## Private state không được push

Nguồn Windows hiện tại:

- `%LOCALAPPDATA%/AZ03-Native-Setup/20261030/binding.private.json`.
- `migration-prepared.private.json` trong cùng thư mục; canonical content hash
  `eda83d8a1bbbcd924dccebb77637a5b1a3e58f707f1ba39ba98f1ff7d3959928`.
- Migration projection digest
  `98914bba459f4a39ce5d7e773109223640e979666cdb68fd69dd490fffeedc6a`:
 2consumed regions/2attempts/original close watermark2026-10-22T15:20Z.
- Legacy home `%LOCALAPPDATA%/AZ03-MT5`; state/ledger/locks/ownership origin là
  dữ liệu riêng. Không tạo empty home hoặc fresh migration thay chúng.
- `task1-readonly-083545/`, `task1-official-clock/`, expired ROUND11 proposals,
  install backup transaction `bea753090c87499ba0920b95ef6d2a54` giữ tại setup local.
- Raw `.tmp/round11-*`, Task2 GREEN/RED provenance, retained binaries/logs,
  `.superpowers/native-demo-binding.json` là local evidence/environment.

Raw JSON file hash của migration là
`9b2ae763bf3694e15ccc5f55f2db0e1d2c572fa56d23f41e91d1672ed79840a1`;
đừng so nhầm với canonical content hash ở trên. Native login/magic dùng decimal
strings, legacy dùng ints; chuyển exact text, không đổi account binding.

Nếu cần transfer, operator dùng kênh riêng được phép, kiểm checksum trước/sau;
không Git, chat, token dump hoặc public artifact. DPAPI/credentials không mặc
định portable; không cần Telegram credentials khi mode disabled. Không reset
history/halt/locks vì file private chưa được chuyển.

## Contract khi bàn giao lại

Máy kia phải xuất `RETURN-HANDOFF.md`, status JSON, source/build/config/runtime
hashes, gate matrix, raw evidence inventory và redacted reports theo plan nhận
việc. Chỉ được ghi `RETURN_READY_FOR_LOCAL_ACCEPTANCE` khi mọi gate kỹ thuật và
runtime đích đã thực sự đóng, production vẫn Observe, còn lại đúng các bước:

1. Kiểm exact commit/build/runtime/trust/evidence hashes.
2. Kiểm health Observe/owner/clock/calendar/headroom trên runtime đích đã chuẩn bị.
3. Người dùng tự quyết định hành động Live riêng trong MT5 sau nghiệm thu.

Nếu còn phải code, compile lại do đổi closure, chạy native thiếu, tạo migration,
thu2ngày Observe, dựng trust/certificate hoặc giải clock gap thì trạng thái là
`CODE_COMPLETE_EXTERNAL_GATES_PENDING`/`BLOCKED`, không phải return-ready.
Mục tiêu nghiệm thu ngắn là tiêu chí đầu ra, không phải cam kết vượt qua giới
hạn OS/quyền/account hay cho phép bịa evidence. Không bật Live để chứng minh xong.
