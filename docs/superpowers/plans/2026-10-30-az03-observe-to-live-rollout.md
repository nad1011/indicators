# AZ03 Native — Observe thật và hoàn tất rollout

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Đưa EA NAS100 vào Observe thật với monitor hoạt động; sau đó hoàn tất các điều kiện cần cho người dùng chủ động bật Live.

**Architecture:** EA MQL5 tiếp tục sở hữu tín hiệu, sizing, giao dịch và BE; companion sở hữu clock/calendar/notifications; dashboard chỉ đọc. Thực hiện theo ba mốc: A — Observe/monitor chạy thật; B — hoàn tất code và trust cho release; C — thu bằng chứng trên đúng bản cuối rồi chứng nhận. Các thay đổi clock vận hành, delivery tùy chọn và activation cần thiết kế cụ thể được duyệt trước khi viết product code.

**Tech Stack:** MQL5, Python, PowerShell, MT5 build phù hợp provenance, native Strategy Tester, browser monitor.

**Checkpoint ROUND28 / ưu tiên mới của người dùng (2026-11-02):** Source
`3c916020a794dec55496530791fc8ed3b47bd499` đã compile EA/service/harness0/0,
full native22suites/3726cases không lỗi ngoài expected RED, proof24/24,
full Windows Python3014passed/22skipped. Đây là kiểm chứng phần mềm, chưa phải
production Live: `Controller::EffectiveLive()` vẫn bắt buộc Tester và
`InstallActivationEvidence()` từ chối production. Người dùng ưu tiên chạy Live
kèm monitoring khi chức năng cơ bản hoạt động; chuyển việc triển khai tiếp theo
sang đường activation production có chủ đích và monitor. Diagnostic callback
scratch bị lỗi compile ở E-1, để sau; không coi đó là điều kiện bắt buộc trước
khi làm activation. Không đánh dấu Observe/C1–C8/chứng nhận đã hoàn tất nếu chưa
thực hiện; chính sách acceptance cần được đối chiếu rõ với ưu tiên mới này.
Máy Windows giữ phạm vi review/test, máy kia sửa/implement. Bắt đầu từ
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND29.md`.

**Checkpoint ROUND14 (2026-10-30):** Xem
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND14.md` và
`docs/superpowers/plans/2026-10-30-az03-round14-cross-device-completion.md`.
Native Windows đã phát hiện và sửa các lỗi compile/journal/proof/hash; controller
còn2kiểm tra chưa đạt. Máy không có Windows/MT5 nhận phần triển khai C1b và
Tasks2–5của repair plan; máy Windows giữ native runtime/provisioning/operator.
Chưa code-complete, chưa release-ready; Live/Telegram vẫn tắt. Các số ROUND11
dưới đây là mốc lịch sử, không chứng nhận source ROUND14.

**Checkpoint ROUND15 / phạm vi mới (2026-10-31):** Bắt đầu từ
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND16.md` và ledger
`continuation/round15-windows-validation.md` trong cùng thư mục handoff.
Theo yêu cầu mới của người dùng, máy Windows chỉ review và chạy kiểm thử
Windows/MT5; máy kia phụ trách toàn bộ sửa lỗi/implementation tiếp theo.
Native integration49kiểm tra còn5lỗi; controller332kiểm tra còn7lỗi trên
source đã chạy. Đã xác định lỗi tên artifact bị cắt tại biên đường dẫn và
digest coalesce dựng lại sau commit; chưa áp dụng các sửa lỗi này ở native.
Ceremony/export, replay có giới hạn, restart và các gate release vẫn mở.
Trạng thái `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`; Live/Telegram tắt.
Các sửa đổi trước lúc đổi phạm vi được giữ nguyên và liệt kê trong handoff;
Python path258/native path259 hiện là WIP, chưa phải hợp đồng đã hoàn tất.

**Checkpoint ROUND17 / Windows review-only (2026-10-31):** Đã nhận đúng
`9d3a5981a22439051d4f5dc54710bd4ffc6dd1f5`. Full Python2958passed/22skipped,
scoped Ruff đạt; EA và service compile riêng trên6230 đều0errors/0warnings.
Harness bị chặn ngay compile bởi3errors/0warnings trong2dòng fixture;
không có assertion native nào được chạy trên closure này,3650vẫn là số dự kiến.
Candidate ceremony và restore coverage sau restart vẫn thiếu caller production;
export repair, candidate artifact boundary và các quyết định source/spec vẫn mở.
Không sửa product/test/runner/config trên máy Windows. Máy kia tiếp tục từ
`docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND18.md`; ledger chi tiết
ở `continuation/round17-windows-validation.md`. Chưa installer/monitor/Observe
mới, chưa release; Live/Telegram tắt. Các số ROUND15 phía trên là lịch sử.

**Spec:**
- `docs/superpowers/specs/2026-10-24-az03-mql5-ea-design.md` — kiến trúc, migration, parity, release.
- `docs/superpowers/specs/2026-10-30-az03-observe-provisioning-design.md` — risk và historical clock maintenance đã triển khai.
- `docs/az03-mql5-ea.md` — P0–P9, C1–C8 và activation DESIGN-ONLY; các phần này là ràng buộc, không phải bằng chứng đã thực hiện.

## Global Constraints

- Risk giá tối đa theo ngân sách **USD100000 × 1% = USD1000/lệnh**, độc lập equity hiện tại; phí/swap/slippage tính thêm. Không chuyển lại sang 1% equity.
- TP2.25R, structural SL, sweep/rejection BE, regional locks và nhiều vị thế giữ nguyên. Daily3%, floor90000, buffer200 và aggregate risk/margin giữ nguyên.
- Giữ nguyên archive, ledger, vùng đã dùng, attempts và watermark. Không xóa halt/state để ép chạy; không tạo receipt/attestation/lịch sử Observe giả.
- Không tối ưu chiến lược, chạy lại financial research hay sửa Pine/frozen data.
- Không tự gắn EA/service, đổi AlgoTrading, native Import/Commit hay bật Live. Chuẩn bị đầy đủ trước; operator thực hiện các thao tác MT5 theo guide.
- Telegram thật cần phép riêng. Clock/calendar phải có đường vận hành không tự gửi Telegram nếu chưa có phép.
- Account evaluation The5ers không trở thành tài khoản thử nghiệm thông thường vì MT5 báo DEMO. Không gửi test trade vào evaluation.
- Không chọn GPT-6 Astra/`gpt-6-astra`. Reviewer độc lập không được tự lập danh tính/khóa ký thay người dùng.
- Đổi source/binary/schema phải đánh giá lại provenance và các collection bị ảnh hưởng. Không sửa provenance cũ để hợp thức hóa mã mới.

## Review Focus

1. Clock hết hạn trong lúc chuẩn bị: proposal phải thực sự còn dùng được khi Review/Confirm; quote+1second không phải giải pháp vận hành.
2. Offset/DST thay đổi hoặc repeated wall time: không suy ra broker rule từ NY; timestamp cũ không được remap.
3. Chưa có token/phép Telegram: companion vẫn phải thu clock/calendar, không gửi HTTP đến Telegram hoặc claim outbox.
4. Mất điện/restart giữa attach, fence và commit: giữ một execution owner; resume đúng trạng thái, không làm mới migration để bỏ qua dấu vết.
5. Bản code thay đổi sau Observe hoặc chứng nhận: bằng chứng phải khớp bản cuối; không dùng một collection cũ để chứng nhận build mới.

## Điểm xuất phát đã kiểm chứng — không làm lại vô điều kiện

ROUND11 đã cài50/50file đúng hash. Native8suites/1452assertions0failures; Python2673passed/22skipped. Đây là bằng chứng của closure ROUND11, không phải release.

Build source: `4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`.
Reference: `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Runtime6230: `b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`.

Cấu hình private ROUND11 hết hạn tại2026-10-30T06:55:08Z, chưa nằm trong native inputs và chưa confirm. Native chưa attach; migration chưa `committed_native`; legacy Observe/Live authorization false. Source ROUND11 hiện chưa commit.

Đọc checkpoint: `docs/handoffs/2026-10-28-az03-native/continuation/round11-risk-clock-provisioning.md`.

## Mốc A — có thể kiểm tra Observe và monitor thật

### Task 1: Chốt baseline và cơ chế clock vận hành

**Files:** Đọc `mt5/Include/AZ03/{Clock,ClockMaintenance,Feed,Controller}.mqh`, `mt5/Include/AZ03/Services/{ClockEvidence,Loop}.mqh`; lưu quyết định vào `docs/superpowers/specs/2026-10-30-az03-operating-clock-design.md` và bằng chứng private trong `%LOCALAPPDATA%/AZ03-Native-Setup/`.

**Interfaces:** giữ `AZClockMap`, `AZClockAppend` và `AZServiceClock`; không coi fresh service proof là quyền tự kéo dài historical map. Đầu ra là thiết kế clock vận hành có nguồn, khoảng hiệu lực và quy trình renewal cụ thể.

- [x] Đọc git diff và ledger ROUND11; đối chiếu binding/build/runtime,50file cài đặt, migration hash và projection. Giữ backup; secret check đạt; commit hẹp `740935c`, không push. Đây là retained-proof/hash check, không chạy lại1452assertions.
- [x] Thu read-only diagnostic snapshot đúng MT5 lúc08:35:46UTC:0positions/1order,2UTCsources,M5/H1,economics/history. Quote đổi trong lần đọc; không gọi đây là synchronized feed/startup hoặc ledger attestation. Không đổi/cancel order.
- [x] Kiểm tra nguồn broker chính thức và giữ raw evidence. Chỉ tìm được GMT+2winter/+3summer, không có **dated operating intervals**; future/DST/coverage vẫn blocker. Không kéo+3h từ correlation lịch sử.
- [ ] Nếu có đủ dated evidence: thiết kế các khoảng hữu hạn bao phủ warmup, thời điểm Confirm và cửa sổ vận hành; renewal trước expiry, giữ prefix và không đổi timestamp đã tiêu thụ.
- [ ] Nếu không có dated evidence: ghi rõ blocker và thiết kế riêng phương án tách historical mapping bất biến khỏi **operational clock lease** dựa trên hai nguồn UTC/quote mới. Thiết kế phải giải quyết bar open/close, restart, lost samples, offset change, lease expiry, chi phí, trạng thái còn vị thế và renewal; không chỉ tăng TTL hoặc đặt `verified=true`. Cần review thiết kế trước implementation.
- [ ] Thiết kế phải có các test: proposal còn hiệu lực khi Confirm; expired lease chặn; đổi offset không remap lịch sử; gap/repeated wall time bị từ chối; restart giữ watermark; renewal với exposure không lén bỏ guard flat hiện có.
- [ ] Thực hiện code/test của phương án đã duyệt theo một plan con xác định API/wire cụ thể. Nếu không chứng minh được operating coverage thì dừng mốc A ở blocker này, không phát hành proposal hết hạn như bản có thể chạy.

**Done:** Clock có mô hình vận hành được duyệt, test hành vi đạt, coverage đủ khi cấu hình được xác nhận; không có giả định DST ngầm. Không đặt ngày hoàn thành rollout khi gate này chưa đóng.

### Task 2: Cho companion chạy clock/calendar khi Telegram chưa được bật

**Files:** `mt5/Services/AZ03Network.mq5`, `mt5/Include/AZ03/Services/Loop.mqh`, native Services cases; `tests/test_az03_native_service_s3.py`, `docs/az03-mql5-ea.md`.

**Interfaces:** Thiết kế được người dùng duyệt2026-10-30: enum `AZDeliveryMode`, input `InpDeliveryMode=AZ_DELIVERY_DISABLED`, mode là tham số đầu `CAZServiceLoop.Configure`. Service snapshot wire không đổi; status thêm `delivery_mode` và `outbox=disabled`. Đã implement trong `1fc2e3f`; Telegram vẫn tắt. Clock proposal Task1 chưa được duyệt.

- [x] Short design đã duyệt: mặc định tắt delivery, không cần credentials cho clock/calendar, không configure Telegram/claim/ack khi tắt; enabled giữ guards.
- [x] Native cases bao phủ thiếu/sai token,pending outbox,zero HTTP/claim/ack,restart/reload,invalid mode và enabled binding. Native RED ban đầu bị environment guard từ chối, không tính behavioral RED. Sensitivity mutation sau implementation đạt324assertions/2failures, sau restore đạt324/0.
- [x] Implement explicit mode trong entry point/loop/callers, shared startup helper và native counters; commit `1fc2e3f`, không có Telegram thật.
- [x] Native final324/0, provenance khớp86current sources; Python67passed/3skipped; scoped Ruff/diff đạt. Bound requests, sequence và publication recovery giữ nguyên. Independent final review Approved cả spec và quality.

**Status:** Task2 code/test/review hoàn tất. Chưa attach/start companion production; bước đó thuộc Task3 với clock khả dụng. Notification cần phép riêng; Telegram vẫn tắt.

### Task 3: Hoàn thiện configuration và kiểm tra startup thật

**Files:** `scripts/prepare_az03_native_input.py`, `src/az03_native/control_pack.py`, `scripts/install_az03_native.ps1`; private proposal/manifest/preset; `docs/az03-mql5-ea.md`.

**Interfaces:** `write_control_proposal(document, types_source, output, write=False)`; `AZLocalConfiguration.confirmed=false`; startup procedure P0–P6.

- [ ] Sau Task1–2, chạy các native gates của changed closure, validator, Python tests phù hợp. Nếu native bytes đổi, dùng accepted controller/services proofs cùng runtime để installer preview/apply; độc lập kiểm tra mọi file hash. Chỉ yêu cầu đóng production MT5 nếu guarded lane cần; không tự đóng.
- [ ] Tạo proposal immutable phiên bản mới từ snapshot mới, clock operating coverage đã duyệt, economics có hạn, ledger anchor, BE reserve, exact build/reference. Không ghi đè bản ROUND11 hết hạn.
- [ ] Kiểm tra tất cả completed M5/H1 và successors native cung cấp; minimum200/100 rows. Giải mã độc lập bytes, kiểm checksum và binding. Đối chiếu clock, economics và thời điểm Confirm đều nằm trong hiệu lực.
- [ ] Chuẩn bị đầy đủ file inputs/service config/clock map và lệnh theo đúng binding; chạy encoder preview trước explicit write. Không tự confirm.
- [ ] Operator gắn EA NAS100 với preset chính xác, xác nhận cấu hình bằng Review/Confirm và khởi động companion với Telegram tắt. Các URL và quyền terminal được hướng dẫn cụ thể trước thao tác.
- [ ] Đọc startup/Experts/Journal và publications mới: init thành công, requested/effective Observe, Timer/server epochs tiến, clock/calendar đúng config/map, không order/SLTP request. Chỉ sau các kiểm tra này mới lập attestation đúng loại và timestamp.

**Done:** EA/companion Observe thật, service sequence tiến và clock còn hiệu lực. Attestation là khai báo operator có bằng chứng đi kèm, không tự thay thế liveness.

### Task 4: Commit migration trong MT5 và cài monitor chỉ đọc

**Files:** `scripts/migrate_az03_native.py`, `src/az03_native/migration.py`, `scripts/install_az03_native_monitor.ps1`, `src/az03_native/{monitor_service,monitor_web}.py`; private receipt/config và checkpoint rollout.

**Interfaces:** CLI `inspect`, `apply-observe --observe-startup`, `finalize-observe --receipt-root`; `AZImportMigration`; native `ImportMigration`/`CommitMigration`. Monitor CLI nhận `--root`, `--binding`, `--port`.

- [ ] Đối chiếu lại artifact/hash/binding và nguyên vẹn projection ngay trước fence. Native đã chạy Observe; legacy runner dừng theo đúng quy trình và locks không còn chủ cũ. Có orders/unknown execution thì migration pending.
- [ ] Chạy `apply-observe` với broker envelope và startup attestation mới. Nếu đã fenced, resume theo `running_ea_migration`; không xóa handoff hoặc giả fresh install.
- [ ] Operator thực hiện Import rồi Commit trong MT5. Đọc receipt/checkpoint/journal gốc, xác minh phase `committed_native`, owner generation, artifact/build/reference và nguyên vẹn2consumed/2attempts/watermark; không dựng receipt bằng Python.
- [ ] Chạy `finalize-observe` chỉ sau receipt hợp lệ; kiểm tra legacy entry/amend paths bị chặn bởi native ownership.
- [ ] Monitor installer preview/apply với `-OwnershipHome` và receipt đúng; xác minh shortcut mới, launcher và port. Dashboard hiển thị heartbeat, mode, clock/calendar, setup/rejection, positions, SL/TP/BE, aggregate risk/headroom, events và stale/disconnected.
- [ ] Kiểm tra route chỉ đọc, ID dạng string, snapshot/marker hợp lệ. Đóng tab/dừng monitor không được dừng EA/companion. Ghi một restart thực an toàn; giữ nguyên journal/locks và đánh dấu gap đúng.

**Done:** Native ownership đã commit và monitor thật theo dõi đúng tài khoản. Đây là mốc người dùng bắt đầu kiểm tra Observe; chưa phải cho phép gửi lệnh.

## Mốc B — hoàn tất code còn thiếu trước khi đóng băng release

### Task 5: Chẩn đoán tín hiệu thật và đóng follow-up kỹ thuật

**Files:** `mt5/Tests/AZ03/{ExecutionCases,BrokerSessionsDriverCases}.mqh`, `mt5/Tests/AZ03/suites.json`, `tests/test_az03_native_execution.py`; `scripts/compare_az03_native.py`, source/telemetry bị lỗi thực tế nếu có.

- [ ] Thu journal tín hiệu thật trên một cửa sổ nguyên vẹn được khai báo trước. Với từng setup, đối chiếu H1/sweep/protection/source/merge/SL/TP và lý do admission: Observe, clock/calendar, risk/margin, region lock hay startup cutoff. Không đòi số entry bằng TradingView khi feed khác nhau.
- [ ] Nếu nghi port sai: tạo common input pack có hash và quality flags; so native/Python journals toàn cửa sổ bằng lệnh `C:/Dev/indicators/.venv/Scripts/python.exe scripts/compare_az03_native.py --pack reports/native-az03/rollout/pack.json --native reports/native-az03/rollout/native.json --report reports/native-az03/rollout/comparison.json`. Các file là artifacts private của cửa sổ đã khai báo. Gate: zero unexplained discrepancy; không chạy financial optimization.
- [ ] Bổ sung direct native O1 assertion cho `be_position_changed` sau lỗi journal ở TP correction; kiểm receipt/state không đổi sai, không thêm SLTP send, restart/reconcile đúng. Test phải RED nếu bỏ guard tương ứng. Nếu nhận định torn-write còn mở, tái hiện riêng hoặc ghi disposition chính xác; refused write không chứng minh torn-write recovery.
- [ ] Bổ sung G3 native boundaries: quote15s đúng biên/vượt biên, active-day boundary và rollover `quote_ready=false`; cập nhật exact case count và summary validator.
- [ ] Chỉ sửa lỗi đã tái hiện, chạy tests liên quan; ghi lý do và phạm vi mỗi thay đổi. Đóng follow-up bằng bằng chứng hoặc disposition review rõ ràng, không gọi informational là đã sửa.

**Done:** Có giải thích được việc không có entry; các điểm thiếu test O1/G3 được xử lý. Preliminary Observe trên build cũ không tự trở thành bằng chứng release của build mới.

### Task 6: Native activation và trust — plan con riêng, không bật Live

**Files:** `mt5/Include/AZ03/Controller.mqh`, `src/az03_native/{observe,certificate,trust_record}.py`, `contracts/az03-verifier-dependencies.json`; specs/plans activation mới và signed review evidence.

- [ ] Viết/review thiết kế và implementation plan riêng cho production activation: hiện `InstallActivationEvidence` trả `release_producer_unavailable`, `EffectiveLive()` là Tester-only. Certificate passed một mình chưa thể bật EA trade.
- [ ] Thiết kế phải ràng buộc certificate/trust/signed review vào binding/build/config/reference, source closure, generation và expiry; chống replay/substitution/revoked key/None review age; thiếu bất kỳ gate nào giữ Observe. Chọn rõ signature verification/transport native và trust boundary trước code, không dựa trên Python boolean tự khai.
- [ ] Thiết kế activation phải giải quyết vòng phụ thuộc certificate/build: ưu tiên reader dormant nằm trong build cuối trước khi thu release Observe, còn capability/chứng nhận cấp ngoài source sau đó. Đây là đề xuất cần approval cụ thể, chưa thay thế yêu cầu/guard trong guide hiện tại; certificate của build cũ không cấp quyền cho build mới.
- [ ] Triển khai đường activation dormant/default-off theo thiết kế được duyệt; giữ guard hiện tại cho tới khi replacement path chứng minh đủ điều kiện. Test positive capability bằng fixture và mọi nhánh refusal; không đặt test trade trên evaluation.
- [ ] Thực hiện C1–C8 đúng vai trò: operator/reviewer thật, fingerprint qua kênh độc lập, private key ngoài repo, production pin không dùng fixture key, dependency/import audit, revocation/stale-copy refusal. Không tự bịa signed review hoặc approved trust record.
- [ ] Đóng băng source sau code/pin ổn định; record tree hash và binaries. Signed final review chỉ ký closure/target cuối; sau thay đổi phải đánh giá hiệu lực và ký lại theo policy.

**Done:** Đường activation có implementation đã review/test nhưng production vẫn Observe, chưa cấp quyền Live. Nếu chưa có reviewer/key độc lập, ghi release pending; vẫn có thể dùng mốc A để kiểm tra vận hành.

## Mốc C — bằng chứng release trên đúng bản cuối

### Task 7: Final Windows gates và forward Observe đủ điều kiện

**Files:** `scripts/test_az03_mql5.ps1`, `scripts/export_az03_native_reference.py`, native suites registry, final manifests; `src/az03_native/{observe,broker_sessions,certificate}.py`; private collections.

- [ ] Lập coverage matrix cho toàn bộ main spec. Giữ các accepted proofs còn khớp source/runtime; chạy mới các lane bị invalidated. Release closure mới phải có native core/services/replay và full Python/monitor/browser phù hợp, không chỉ tám suite ROUND11.
- [ ] Run `python -m pytest -q`, scoped Ruff và `git diff --check`; lưu exit codes, pass/skip/failure và zero compiler errors/warnings. Không dùng provenance rejected hoặc sửa nonces/source hashes.
- [ ] Cài final binaries bằng đúng current proofs, rebind config và xác minh lại migration/Observe identity theo procedure. Nếu đổi identity/build, không nối collection cũ như thể cùng bản.
- [ ] Thu tối thiểu **hai ngày server trading trọn vẹn + rollover + một accepted_setup** từ driver/Observe thực cùng broker. Giữ gaps/partial days; không tính cuối tuần theo lịch máy, không backfill, không nới freshness. Không có setup thì kéo dài.
- [ ] Kiểm tra nguồn `accepted_setup` thật từ pipeline Observe; không cần fill và không tự sửa record để đạt gate. Gắn journal canonical inputs để kiểm tra setup.
- [ ] Chạy evaluators `evaluate_observe`, `evaluate_broker_sessions`, `evaluate_clock`, `evaluate_calendar`, `evaluate_migration`, `evaluate_monitor`; expected status từng gate là passed hoặc pending có lý do thật.

**Done:** Bằng chứng coverage và identity trên bản cuối đầy đủ; thời gian thực tối thiểu hai ngày giao dịch không được thay bằng test synthetic.

### Task 8: Chứng nhận, handoff và quyền bật Live riêng

**Files:** `scripts/verify_az03_native_release.py`, `src/az03_native/{certificate,trust_record}.py`, final manifests/review/validation report, `docs/az03-mql5-ea.md`.

- [ ] Reviewer cuối kiểm cả parity, risk1000/cost reserve, SL/TP/BE, owner/migration, installer/monitor thực, clock/DST, observations, rollback và Telegram permission/result disposition. Không còn unresolved Important/Critical.
- [ ] Chạy verify CLI với `--manifest`, `--results`, `--observation` và trust options trỏ approved record qua kênh độc lập. Expected: exit0, certificate passed, `live_activation_allowed=true` và `activation_trust` passed; exit2 là pending, exit1 là failed. Không bỏ trust options để biến exit0 thành release.
- [ ] Telegram thật chỉ khi được phép riêng: provision locally, một connectivity test có receipt, rồi kiểm outbox/dedup khi bật. Không có phép thì ghi chưa test/disabled; reviewer xác nhận disposition, không tuyên bố đã gửi.
- [ ] Viết báo cáo ready/pending/failed và runbook bật/dừng/rollback đúng bản. Giữ backup; rollback sang Python phải reconcile locks/fills native trước, không bật hai execution owner.
- [ ] Chỉ khi mọi gate đã đạt mới trình capability và thao tác MT5 cụ thể cho người dùng. Bật Live là hành động xác nhận riêng của người dùng; kế hoạch này không tự bật hoặc vào lệnh.

## Thứ tự và trách nhiệm

`Task1 → Task2 → Task3 → Task4` tạo mốc A. `Task5 → Task6` tạo mốc B; phần lập thiết kế activation có thể làm trong lúc quan sát sơ bộ. `Task7 → Task8` chỉ dùng closure cuối của mốc B.

Agent: chuẩn bị, code/tests, read-only checks, artifact validation, installer/monitor trong phạm vi cho phép và báo cáo. Operator: MT5 attach/Review/Confirm/Import/Commit, quyền terminal và quyết định Live. Reviewer/owner khóa: nhận diện, trust approval, signing/revocation theo C1–C8.

**Checkpoint Windows 01/11 — ROUND19:** source `9e73bf2` đã compile EA/service/harness0/0;
Python2988 passed/22 skipped/0 failed. Đã gọi đủ22 native suites:14 PASS,
1 expected RED verified,4 FAIL,3 timeout;19 summaries tổng2930 cases,
42 failures ngoài expected RED. P4 standalone14/14 và sáu management-phase
assertions trong full Controller đều đạt; full Controller vẫn36 failures.
Replay13/13 đạt. Không mở installer/monitor/Observe thật vì native chưa đạt.
Chi tiết và việc sửa trên máy implement:
[ROUND20](../../handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND20.md).
Máy Windows chỉ review/test; không sửa product/fixture/runner. Live/Telegram tắt.

Thời gian A phụ thuộc giải quyết clock và operator MT5; không hứa ngày Live trước khi các gate đóng. C cần ít nhất hai ngày giao dịch trọn vẹn trên bản cuối, lâu hơn nếu thiếu setup/gap/restart. Ngày thứ Sáu30/10 theo Asia/Bangkok không tự tính là một ngày Observe đầy đủ; broker DST vẫn phải được chứng minh độc lập.

## Execution handoff

Kế hoạch này là continuation của main plan và ROUND11, không chứng nhận triển khai. Thực hiện inline theo context hiện tại; review độc lập ở các thay đổi trọng yếu/final closure, giữ restriction không Astra. Mốc triển khai trước mắt là **Task1–4, Observe + monitor**; các thiết kế clock mới, delivery mode và activation phải được review trước code. Dừng tại một gate với blocker cụ thể khi bằng chứng chưa đủ, không lặp lại toàn bộ plan hoặc mở thêm research.
