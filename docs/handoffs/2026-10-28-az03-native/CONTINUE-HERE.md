# AZ03 native — checkpoint WIP lần hai, 28/10/2026

Đây là điểm bắt đầu mới nhất. Tài liệu này thay thế trạng thái trong README cũ,
review `3edad72`, verification-summary.json và các đoạn STOP cũ của ledger.
Các tài liệu cũ vẫn được giữ làm lịch sử, không phải bằng chứng cho nguồn hiện tại.

Người dùng yêu cầu dừng triển khai, commit/push toàn bộ WIP và bàn giao để máy khác
hoàn thiện **toàn bộ ba plan**, sau đó review độc lập và sửa các bug còn lại.
Checkpoint này lưu code chưa hoàn tất; không phải release, không được bật Live.

## Chỉ dẫn dành cho agent tiếp tục

Đọc AGENTS.md, tài liệu này, spec và cả ba plan. Tiếp tục từ trạng thái thực tế bên
dưới, không triển khai lại Tasks 1–12. Dùng subagent implementer/reviewer theo yêu
cầu đã duyệt, tuần tự hóa thay đổi native dùng chung. Sau mỗi task: kiểm chứng thật,
review độc lập, fix findings và review lại. Hoàn thiện các task còn thiếu từ đầu
đến cuối; không dừng ở scaffold, helper Python, compile thành công hay một test
fixture. Cuối cùng review toàn nhánh và sửa bug có regression test.

Không chọn GPT-6 Astra / gpt-6-astra. Không tối ưu chiến lược hay chạy lại financial
research. Không tự cài/attach EA, dừng MT5 hiện tại, chuyển quyền giao dịch, gửi tin
Telegram thật, bật AlgoTrading/Live hay đặt lệnh trong quá trình khôi phục.
Thời gian Observe thực cần bằng chứng từ thị trường; không thể thay bằng dữ liệu giả.
Nếu thiếu điều kiện bên ngoài, hoàn tất phần code/kiểm thử độc lập còn làm được,
báo đúng điều kiện thiếu, giữ Observe và không tạo giấy chứng nhận giả.

## Nhánh và khôi phục

- Repository: https://github.com/nad1011/indicators.git
- Nhánh: `feature/az03-native-mql5`; xem `git log -1` để lấy commit WIP bàn giao.
- Trước commit WIP này: `359a626` (monitor bind trước khi mở browser).
- Máy cũ: `C:\Dev\indicators\.worktrees\az03-native` là linked worktree.
- Checkout gốc `C:\Dev\indicators` ở nhánh `feature/nas100-research-core`,
  commit `1752926`; sạch tại lúc bàn giao. Không nhầm checkout khi tiếp tục.

Trên máy mới có thể clone trực tiếp nhánh native, không bắt buộc tạo lại worktree:

```powershell
git clone --branch feature/az03-native-mql5 https://github.com/nad1011/indicators.git C:\Dev\indicators
Set-Location C:\Dev\indicators
py -3.13 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e '.[dev,bot,research]'
$env:PYTHONPATH='src;tests;scripts'
```

Nếu thư mục đã tồn tại, đối chiếu branch/status rồi fetch/pull; không reset dữ liệu
đang sửa. Không copy venv hay private binding từ máy cũ qua Git.
Khôi phục snapshot reference và ledger **chỉ nếu đích chưa tồn tại**:

```powershell
if (Test-Path .superpowers\sdd) { throw 'Đối chiếu ledger hiện có trước.' }
New-Item -ItemType Directory .superpowers\sdd -Force | Out-Null
Copy-Item docs\handoffs\2026-10-28-az03-native\sdd\* .superpowers\sdd -Recurse
if (Test-Path .tmp\az03-native-reference-final) { throw 'Kiểm hash reference hiện có trước.' }
New-Item -ItemType Directory .tmp -Force | Out-Null
Expand-Archive docs\handoffs\2026-10-28-az03-native\frozen-reference.zip .tmp\az03-native-reference-final
Get-FileHash .tmp\az03-native-reference-final\manifest.json -Algorithm SHA256
```

Reference manifest SHA256 bắt buộc:
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.
Archive có 121 file reference; kiểm từng hash, không tạo manifest mới theo code mới.
Python hỗ trợ >=3.12,<3.14; máy cũ dùng 3.13.0. Dùng venv và PYTHONPATH rõ ràng
vì pytest pythonpath không tự truyền sang subprocess comparator.

`package-manifest.json` kiểm bytes/size các file trong handoff, trừ chính manifest.
`.gitattributes` giữ nguyên bytes qua clone. Native artifacts, demo binding, token,
account state, dữ liệu thị trường và credential không được chuyển trong gói này.
Report có đường dẫn `.tmp` là lịch sử máy cũ; đường dẫn không thay thế raw proof.

## Spec, plan và tiến độ thực

- [Thiết kế](../../superpowers/specs/2026-10-24-az03-mql5-ea-design.md)
- [Core plan](../../superpowers/plans/2026-10-24-az03-mql5-ea.md)
- [Services plan](../../superpowers/plans/2026-10-24-az03-mql5-services.md)
- [Monitoring plan](../../superpowers/plans/2026-10-24-az03-mql5-monitoring.md)
- [Operator docs](../../az03-mql5-ea.md)
- Progress/brief/report/review đã export trong `sdd/` cho cả ba plan.
- Original review đã export tại `continuation/az03-3edad72-review.md`; đọc cùng bảng
  hiện tại, nhiều finding đã sửa một phần từ lúc review.

| Task | Trạng thái ở checkpoint này |
| --- | --- |
| Core 1–12 | Đã hoàn tất/review trước đây; giữ nguyên, không giao lại từ đầu |
| Core 13 | Tích hợp controller có proof trước; exact-source execution acceptance còn thiếu |
| S1 | Hoàn tất scoped implementation/review, commits 8c1d441 + 42253b4 |
| S2 | e785c82 có native proof; review yêu cầu sửa 2 lỗi; fix đang WIP chưa GREEN/re-review |
| S3 | Chưa triển khai loop/calendar/clock runtime đầy đủ |
| M1–M3 | Đã triển khai và scoped review; 8656edc, eeea52a, c17b9fd, 359a626 |
| Core 14 | Python migration/installer/ownership WIP; native importer/shared guard/receipts chưa làm |
| Core 15 | a762bde verifier nghiêm ngặt; producer/adapters/Observe/activation và final review còn thiếu |

Như vậy 16/21 task có scoped implementation/review hoàn tất; 5 task còn mở:
13, S2, S3, 14, 15. Đây là số task, không phải phần trăm công sức; tích hợp và
Observe còn đáng kể. Acceptance nguồn hiện tại phải kiểm lại sau các native sửa mới.

## Những phần đã kiểm chứng trước checkpoint (lịch sử, không phải full current-tree pass)

- S1 native: 36 assertions / 0 failures; harness và service compile 0 errors/warnings.
  Proof `.tmp/resume-S1-fixround1/0a0f7edeb0e042b2997a0b01cbb958f8/provenance.json`.
- M1/M2: strict committed telemetry, identity/generation/stale/reparse checks;
  read-only UI/HTTP, multi-ticket BE/account/deals/missed-entry reasons; actual Edge
  desktop/mobile. Combined historical tests 33 pass; pre-M3 full suite 2187 pass,
  19 skip. Không coi là kết quả full suite cho WIP hiện tại.
- M3 actual PowerShell installer thử với temp files; preview không ghi, occupied
  port từ chối, không stop process. Cutover cần native Observe receipt có thật.
  Browser startup fix 359a626 được review PASS; 17 tests pass.
- Task15 verifier: 61 tests pass; certificate+comparator 79 pass với PYTHONPATH=src.
  Kiểm chứng retained artifacts/closures, JUnit, source/binary/reference hashes,
  spec 1–12 coverage; không nhận các Boolean tự khai làm bằng chứng. Chưa review
  độc lập phần verifier mới; live hard false khi chưa có producer/adapters thật.
- S2 accepted **trước fix**: 117/0, compile 0/0, nguồn 75-file closure được đối chiếu;
  `.tmp/resume-S2-final/c3045a4440cc4399bfdf341c4325f6eb/provenance.json`.
  Python scoped 72 pass/3 skip. Proof này không phủ WIP sửa Execution/Telegram.
- S2 fix-round RED: nonce `66ac338ead1c41cfbb20b2da65e89028`, 138 assertions / 12
  failures. Sau đó hai timestamp + Unicode sửa đã nằm trong WIP; chưa native GREEN.

Installed MT5 máy cũ vẫn mở theo yêu cầu người dùng; terminal.ini tự đổi metadata
làm một số native run bị guard từ chối dù assertion đạt. Execution 197/0 bị reject
không được gọi accepted. Không nới guard, không tắt terminal, không retry nguyên
trạng chỉ để lấy một lượt may mắn. Máy mới cần private demo Tester lane được xác
minh; không dùng evaluation làm tài khoản test hay gửi credentials qua chat.

## Kiểm tra mới khi đóng WIP: có lỗi, chưa hoàn tất

Lệnh chỉ chạy offline/temp fixtures (không compile/run MT5):

```powershell
$env:PYTHONPATH='src;tests;scripts'
& .\.venv\Scripts\python.exe -m pytest -q tests/test_az03_native_control_pack.py tests/test_az03_native_migration.py tests/test_az03_native_migration_strict.py tests/test_az03_native_migration_receipt.py tests/test_az03_native_legacy_ownership.py tests/test_az03_native_send_exclusion.py tests/test_az03_native_installer.py
```

Kết quả: **77 passed, 5 failed, 8 errors, 14.63s**. Không sửa dưới yêu cầu STOP;
đưa nguyên regression tests vào commit để worker tiếp tục tái hiện:

1. `test_nested_wrong_account_and_unhashable_action_refuse_cleanly`: list action
   gây TypeError ở `control_pack.py:89` vì membership trước type check; phải từ chối
   ValueError có kiểm soát. Cũng xem non-string hash, giới hạn bộ nhớ trước encode,
   cấm UNC/network/reparse output. Chưa có CLI `prepare_az03_native_input.py`.
2. Bốn parametrization `test_unknown_broker_envelope_fields_are_not_silently_accepted`
   root/clock/daily/binding: `verify_migration` vẫn nhận unknown fields. Cần strict
   typed schema và negative tests, không xóa assertion để xanh.
3. Tám receipt tests lỗi setup trước verifier: `record()` dùng `*BINDING.values()`
   chứa bool, `.encode()` lỗi. Sửa fixture đúng binding wire explicit; sau đó mới
   đánh giá implementation/finalization, không coi các test này đã kiểm receipt.

Scoped Ruff trên 15 file Python mới/sửa và `git diff --check` đạt ở lượt đóng WIP.
Đây không phải full-suite pass. [wip-verification.json](wip-verification.json) lưu
tóm tắt kiểm tra mới; verification-summary.json cũ chỉ là lịch sử checkpoint trước.

## WIP S2 cần làm tiếp trước native source freeze

Review `sdd/2026-10-24-az03-mql5-services/resume-S2-review.md` có 2 Important:
execution request/unknown events thiếu server_msc nên outbox loại vĩnh viễn; nhãn
tiếng Việt trong renderer và fixture bị ASCII `?` nên Unicode test giả xanh.

WIP đã thêm `intent.created_server*1000`, `amendment_close*1000` vào producer,
sửa nhãn UTF-8 và thêm real CAZExecutor/Telemetry/outbox/mock-Telegram tests.
Registry services hiện 138 assertions. Cần kiểm bytes Unicode với codepoint/hex
độc lập, test unknown không resend, không false fill/BE confirmation, expiry15min,
native services GREEN + execution regression vì Execution.mqh đổi, report và review
lại. Không sửa clock mapping hoặc nới tuổi event để vượt test.

## WIP Task14: Python, lock, installer, native hợp đồng

Các file migration.py, migrate CLI, install_az03_native.ps1, ownership.py và ba
send sites/startup/web gates đang WIP. Strict byte archive/hash, typed projection,
CreateFileW deny-sharing lock và actual temp installer có tests; crash/write-ahead,
finalization và native integration chưa hoàn tất. Production `native_cutover_guard`
chủ động từ chối đến khi native shared guard tồn tại. Mock adapter positive chỉ là
fixture. Không bỏ production refusal chỉ để bật được.

Projection `projection.bin` theo CAZBinaryIO little endian:

1. Text `az03-migration-projection-v1`; binding Text server/login/symbol/magic;
   Text canonical source_home/reference_sha256/source_archive_sha256.
2. Int consumed count; mỗi row Text region_id/setup_id/evidence_id/structure_id,
   Bool original_structure_null, Double low/high, Long entered_utc,
   Text entered_utc_text. Không rewrite IDs hoặc làm mất extension raw archive.
3. Int attempts count; mỗi row Text id/setup_id/utc/status (`legacy_recorded`).
   setup_id phải giữ đúng original attempt string để fence retries.
4. Bool has_last_close; Text original typed-wrapper canonical JSON và UTC text;
   Long UTC epoch/server epoch; Text clock_map_id/hash. Absent: false, `null`,
   empty string, 0, 0, empty string, empty string.

Native migration metadata đã thống nhất nhưng **chưa triển khai**:

- AZMigrationCheckpoint là field cuối AZState. Checkpoint codec Text
  `az03-migration-checkpoint-v1`; Text source_home/artifact_hash/reference_sha256/
  source_archive_sha256/projection_sha256/phase; Long imported_sequence/
  import_generation/commit_sequence/commit_generation; Bool has_last_close;
  Text original_last_close_json/last_close_utc_text; Long last_close_utc/server;
  Text clock_map_id/hash.
- Whole-state journal schema2 rõ ràng; giữ nguyên/từ chối v1 không silent reset.
  `migration.checkpoint.bin` là exact checkpoint bytes.
- Receipt `migration.commit.json`: schema `az03.migration.commit.v1`, state
  committed_native, mode Observe, binding, artifact_hash, positive owner_generation;
  source_home/reference/source_archive/projection hashes, build_hash,
  journal_sequence, original commit_sequence/commit_generation,
  journal_payload_sha256/checkpoint_sha256. Marker `.json.commit` schema1 exact SHA,
  sequence/current generation. Native restart append current-generation record
  giữ nguyên original commit identity trước publish receipt mới.
- Python finalizer kiểm journal header/footer/SHA/sequence/generation, v2 prefix/
  binding và exact checkpoint suffix; không tin receipt JSON tự khai.
- `finalize-observe` chỉ phản chiếu **MT5 Commit migration đã được người vận hành
  xác nhận** vào legacy config/handoff dưới locks. Không tự tạo native receipt hay
  cấp quyền Live. Fresh `snapshot.json`/`snapshot.commit.json` qua telemetry reader,
  age<=10s, Observe, matching binding/build/reference/generation, snapshot sequence
  >= receipt, complete/connected/flat inventory/no unresolved intent/digest.
- AZAccountSnapshot field là **complete**, không phải history_complete; Telemetry
  cần export complete. Dùng owner.bin hiện hữu (session-exclusive), không bịa owner.json.
- Shared cross-home native/Python execution guard còn thiếu. Finalize không lấy
  session-held execution lock; không gửi lệnh, source đã fenced; giữ home/bot locks
  và kiểm committed proof. `native_cutover_guard` nên yield verified bound CommonFiles
  root, stage artifact/projection tại đó; handoff native_root; finalize receipt root
  phải đúng staged root. Đây là đề xuất chưa được triển khai/kiểm chứng hoàn chỉnh.

Offline control pack `src/az03_native/control_pack.py` có encoder theo Types.mqh,
exact az03-control-v1 wrapper/payload length/hex/SHA/COMMITTED và create-new output.
Mục đích một lần tạo proposal cho panel, không dependency Python trong trading loop.
Hoàn thiện strict bounded JSON CLI (duplicate/nonfinite reject), preview default,
explicit --write, clean errors; native round-trip test trước tài liệu hóa sử dụng.

## S3 và Task15 chưa có producer thật

S3 phải thay scaffold Calendar.mqh/ClockEvidence.mqh/Loop.mqh/OnStart bằng native
runtime hoàn chỉnh: calendar/dual-source clock, fair one bounded request/iteration,
durable scheduling/config/credentials reload/status, service.bin đúng ServiceInputs.mqh.
Không WebRequest trong EA, không Python notification/calendar runtime. Align/retire
service_contracts.py prototypes rõ ràng. Không tự suy offset broker từ UTC máy.

Task15 cần Observe producer có interval/heartbeat/start-stop/restart/gap, binding/
build/config/reference/migration/clock evidence, 2 complete same-broker server trading
days, rollover và accepted setup; extend nếu không có setup, không bù coverage giả.
Verifier cần genuine adapters clock/calendar/migration/monitor/final review. Xem
`sdd/2026-10-24-az03-mql5-ea/resume-task15-certificate-report.md`.

Controller `EffectiveLive()` hiện yêu cầu MQL_TESTER + AZ03-Test root;
`InstallActivationEvidence()` production từ chối `release_producer_unavailable`.
Do đó production Live **chưa chạy được**, không phải chỉ thiếu command/operator.
Task15 phải làm bound capability producer/consumer thật với current binary/config/
reference/binding/generation/expiry và separate explicit activation. Không xóa guard
Tester-only trước khi evidence path thay thế đã kiểm chứng; thiếu evidence => Observe.

## Thứ tự tiếp tục và điều kiện hoàn tất

1. Reproduce offline RED trên; sửa strict validation/receipt fixtures và crash
   recovery của migration, hoàn thiện control pack. Review các phần mới chưa review.
2. Chốt S2 fix GREEN, scoped native execution regression và độc lập re-review;
   chốt exact-source acceptance Task13, không dùng rejected proof.
3. Hoàn thiện/review S3, đóng băng wire contracts trước native migration integration.
4. Hoàn thiện Task14 native importer/versioned journal/import-once/Panel explicit
   commit/shared exclusion/receipt/restart/finalizer và operator provisioning.
   Test nonempty legacy locks/attempts/last-close, unknown outcome, cross-home,
   crash stages/rollback, wrong account/build/map và exact preserved source bytes.
5. Task15 producer/adapters, independent review certificate; compile exact current
   EA/service/harness, run native suites/parity fixtures và actual desktop/mobile
   integration. Không gọi Python mirror tests là native proof.
6. Full Python + scoped Ruff + native evidence audits sau source freeze; independent
   whole-branch spec/quality review, RED/GREEN fixes rồi review lại findings.
7. Ghi bằng chứng Observe thật khi môi trường/operator sẵn sàng. Chỉ kết luận ready
   khi tất cả gate thật đạt; báo giới hạn ngoài tầm kiểm soát rõ ràng. Live riêng.

Quy tắc bất biến: NAS100 AZ03 nhiều vị thế theo account risk, TP2.25R, structural SL
buffer max(tick,0.25 original ATR), liquidity sweep/rejection BE sau close >1R
riêng trước đó; price loss gần/không vượt planned100USD tại entry quote, phí/swap/
slippage tính riêng. Dashboard chỉ monitoring. Giữ frozen research/Pine/data,
không trial mới. Không trộn demo evidence và evaluation ownership/account state.

Khi người dùng gửi lại repo để review: đối chiếu commit/diff với tài liệu này và
ba plan, kiểm bằng chứng đúng source, review độc lập và sửa bug còn lại trước khi
khẳng định hoàn tất. Không mặc nhiên tin báo cáo từ agent trên thiết bị khác.
