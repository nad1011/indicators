# AZ03 native — ROUND9 Windows verification and handoff

Tiếp tục từ file này. Không làm lại Tasks 1–12 hoặc các vòng review đã đóng.
Base: `265e3426d0e996c8076ba6683b76789e3279c0a3` (ROUND8), nhánh
`feature/az03-native-mql5`. Commit chứa file này là checkpoint ROUND9;
lấy SHA thật bằng `git log -1`, không dùng base làm SHA kết quả.

**Windows verification của vòng này đã đạt. Task 15 chưa hoàn tất, release
chưa được chứng nhận, Live vẫn tắt. Chưa có Observe thật hay committed_native.**

## Kết quả và thay đổi đã đóng

| Hạng mục | Kết quả / giới hạn |
| --- | --- |
| ROUND8 remote identity | Đã fast-forward về đúng base; 4 blob SHA user cung cấp khớp; footprint ROUND7→ROUND8 được kiểm bằng Git thật |
| Full Python Windows, không PYTHONPATH | **2667 passed / 22 skipped / 0 failed**, 145.81 s, trên source cuối cùng |
| Ruff / whitespace | Scoped 4 file Python đổi: pass; `git diff --check`: pass |
| Native closure | **82/82 hash khớp ROUND7**, không đổi MQL5/registry/runner/StateLockHelper |
| 19 native suites | **Proof gốc ROUND7 được revalidate** bằng validator hiện tại, không phải 19 invocation mới; 3056 assertions theo registry, có smoke-red cố ý 1 failure được chấp nhận |
| Execution mới ROUND9 | Actual isolated Windows compile + Tester **214/0**, compile **0 errors / 0 warnings**, runtime 6283; nonce `c26b424498f0407a925fa368fce513ee` |
| Frozen reference | Tính lại SHA256 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`, khớp |
| Replay | Proof replay ROUND7 được revalidate trong 19 suite; không chạy lại account research hoặc differential comparison trong vòng này. Kết quả comparison ROUND7 vẫn là historical unchanged-native evidence |
| Fence CLI Windows | 10 bước fixture cách ly: prepare, missing, 3 non-dict, stale, fresh staging, fresh-on-fenced refusal, running resume, missing-MT5-receipt refusal. Không phải MT5 liveness |
| Trust CLI Windows | Harness TEST FIXTURE chỉ thay `certify()` bằng certificate giả passed có age stamp None; CLI thực + activation reader thực trả exit 1 vì review-age policy. Không phải production certification |
| Dependency audit | Cây thật chỉ import `cryptography`; lock audit pass; installed `50.0.2`; production review pin vẫn rỗng |

Baseline full Windows ROUND8 phát hiện **4 failed / 2659 passed / 22 skipped**.
Cả bốn failure là crash/resume fixture dùng `fresh_install_self_attach` sau
khi home đã bị fence. Chỉ sửa các lần resume thành `running_ea_migration`;
lần fence đầu vẫn fresh, assertion giữ nguyên. Production fence đúng và không
bị nới lỏng. Actual CLI demo cũng chứng minh fresh-on-fenced refusal và resume
idempotent bằng running kind.

Review độc lập tìm thêm một regression nhỏ có thật: parser mới
`parse_observe_startup()` mất `parse_constant` refusal của loader cũ, nên
nhận JSON `NaN`/`Infinity` (ví dụ extra binding metadata). Đã khôi phục
nonfinite refusal, giữ procedure message. **4 regression RED→GREEN**
(3 direct parser + 1 actual CLI); scoped final **116 passed / 1 skipped**.
Không có bằng chứng activation bypass hoặc production trading defect từ lỗi này.

Hai đoạn docs Stage5 lỗi thời về item (f) đã sửa thành CLOSED: EA guide P6
và ROUND8 checklist P6. Historical Stage5 report giữ nguyên; hướng dẫn mới
supersede wording deferred của report đó. Reviewer không thấy Important/Critical
production runtime defect trong scope đã review; đây không phải signed release review.

## File và bằng chứng portable

- `continuation/round9-windows-results.json`: source maps, counts, hashes,
  provenance, remaining gates và danh sách bằng chứng.
- `continuation/round9-review-and-fixes.md`: baseline, diagnosis, review limits.
- `continuation/round9-progress.md`: bản xuất progress để máy khác đọc được
  (file `.superpowers/sdd/.../progress.md` là ignored, không dựa vào nó qua Git).
- `continuation/round9-evidence/`: full/scoped/RED test logs, Ruff, native
  revalidation map, fresh execution summary/compile logs, fence/trust fixture
  results, exact harness text. Không có private binding, token, binary hay ledger.

Raw native provenance vẫn ở ignored `.tmp/round7-native-final/` và
`.tmp/round9-native-execution/<nonce>/provenance.json`, dùng absolute paths
và retained binaries/fixtures, **không portable hoàn toàn**. Portable summaries
không thay thế full provenance. Máy khác thiếu chúng không được gọi local
validation là native PASS; Windows có thể revalidate hoặc chạy lại khi cần.
Harness `.py.txt` chỉ là bản lưu: muốn tái hiện hãy copy vào `<checkout>/.tmp/`
với tên `.py` tương ứng, dùng venv có src/tests đầy đủ và frozen reference.
Fence harness cần thư mục output chưa tồn tại; dùng run directory mới khi lặp lại.

## Trạng thái plan và việc tiếp theo

Tasks1–12 giữ nguyên implementation. Task13 native regressions có bằng chứng
trên closure hiện tại; actual operational acceptance vẫn tách riêng. Task14
staging/import code được test, nhưng import và **user-only committed_native
trong MT5 chưa làm**. Task15 còn các việc dưới đây, không gọi hoàn tất chỉ vì
Python/native synthetic tests đạt.

1. **Chuẩn bị Observe thật theo EA guide P0–P9 / provisioning Steps0–9.**
   Windows verification vòng này không còn là blocker cũ. Xác định đúng terminal,
   binding, manifest, artifact và reference. Preview installer rồi thực hiện
   trong đúng phạm vi được phép. Tất cả attach/import/commit trong MT5 phải giữ
   quy trình user/operator, không auto-commit. Attestation là khai báo operator,
   không phải bằng chứng EA đang chạy. Home đã fenced chỉ resume bằng running kind.
2. **Observe thật cùng broker bằng production BrokerSessionsDriver:** ít nhất
   2 ngày server trading đầy đủ + rollover + accepted setup, cùng Observe identity
   và server epoch. Nếu thiếu setup thì kéo dài. Không fixture tick/backfill,
   không xóa halt/ledger để ép pass, không nới freshness hay session guard.
3. **Actual monitor / PowerShell installer / clock/calendar endpoints:** thu
   bằng chứng từ đúng installed binding và runtime. Kết quả synthetic/local tests
   không thay thế các record này. Telegram thật chỉ khi có phép riêng.
4. **Trust ceremony C1–C8:** reviewer identity và fingerprint qua kênh độc lập,
   pin khóa thật trong reviewed source, approved verifier trust record từ cây
   FINAL FROZEN, audit lock/import/version trước approval, revocation + stale-copy
   refusal demonstration. Pin hiện tại EMPTY; không pin fixture key. Record
   harness ROUND9 chỉ là checksum fixture không được approve, không là trust anchor.
5. **Native activation integration vẫn DESIGN-ONLY:**
   `InstallActivationEvidence` vẫn refuse `release_producer_unavailable`;
   `EffectiveLive()` vẫn Tester-only. Thay đổi integration là work riêng cần
   review + Windows compile/native verification riêng, không gỡ guard để ép Live.
6. **Real evidence manifest + trusted signed final review + fresh certificate**
   sau các bước trên. Certificate không tự bật Live; user quyết định trong MT5
   sau khi integration và release gates thật sự hoàn tất.

Follow-up kỹ thuật nhỏ chưa đóng, không phải lý do lặp lại toàn bộ vòng này:

- **G3 native edge assertions NOT RUN:** exact 15-second quote boundary,
  exact active-day boundary, rollover `quote_ready=false` mới có Python mirror.
  Nếu thêm native assertions, cập nhật suite count và tạo Windows evidence mới
  cho changed closure; không gán 110 asserts ROUND7 cho các case chưa có.
- **O1 INFORMATIONAL:** current execution214 includes 17 TP-correction
  journal-failure assertions và đã chạy lại. Chưa có direct native assertion
  cho `be_position_changed` sau lỗi O1; refused write khác torn partial write.
- Import audit là process control, không runtime gate. AST audit chưa nhận
  diện dynamic `__import__('requests')`; import thực hiện tại không có dependency
  chưa pin. Không dùng audit hiện tại làm chứng minh mọi dynamic import đều bị bắt.

## Giới hạn giữ nguyên

Không đổi strategy/Pine/dữ liệu frozen, không tối ưu hay rerun financial research.
TP2.25R, structural SL, sweep/rejection BE, regional locks và multiple positions
giữ nguyên. Price-stop risk100USD, phí/swap/slippage budget riêng.
Vòng này không attach/install production, không đổi AlgoTrading, không chuyển
ownership thật, không committed_native, không gửi Telegram thật, không đặt lệnh
account demo/evaluation. Terminal production giữ mở; metadata isolation guard
không bị nới. Các run Tester dùng terminal cách ly và fixture execution.
Không chọn Astra dưới bất kỳ hình thức nào.

**Bắt đầu vòng sau từ việc chuẩn bị Observe/provisioning và các gate còn thiếu;
đừng review lại Tasks1–12 hoặc sửa thêm native chỉ để tăng số test. Chưa cho phép
Live và chưa tuyên bố sẵn sàng giao dịch trên tài khoản evaluation.**
