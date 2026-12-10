# ROUND5 — review và kiểm chứng Windows

Base: ee1bcd294d2644d1650d9fd897e362a2e9e996ee.
Phạm vi: review ROUND4, sửa defect, kiểm native trên Windows, handoff phần code
máy kia có thể tiếp tục. Không phải release approval hay live authorization.

## Review độc lập

Reviewer dùng gpt-6.1-sol, không dùng Astra. Đã review diff bd34aee..ee1bcd2
cho broker_sessions/Observe/certificate và provisioning docs; sau đó review
phần mới ROUND5 (native suite/harness/runner/artifact validator/tests/docs).
Không thay signed reviewer-key provisioning bằng review agent này.

| Finding | Disposition | Bằng chứng |
| --- | --- | --- |
| P1 cùng ngày BASE và BASE+60 được đếm hai trading day | Fixed | Python chain rehash regression RED→GREEN; native shifted-day refusal |
| P2 query im lặng truncate phiên thứ 9 | Fixed | Native API custom symbol chín phiên RED→GREEN |
| Writer chưa configure / tick đi ngược vẫn được nhận | Fixed | Native lifecycle assertions RED→GREEN |
| Validator không đối chiếu macro broker suite | Fixed | Missing/extra macro regression cả hai RED→GREEN |
| Bảy test dùng sibling HEAD checkout | Fixed | Baseline 7 fail/34 pass; checkout-local 41 pass |
| Docs giả định Telegram là certificate gate | Fixed | Explicit installer/Telegram out-of-band, exit0 không cover |
| Thiếu prerequisite EA đang chạy cho migration | Clarified | Stop trước apply-observe khi chưa có separately authorized Observe startup |
| Verifier trust scope và lane chưa rõ | Design documented, implementation pending | Scope/map/aggregate/checking lane; explicit no current schema/CLI support |

Native initial RED: 35 assertion, 15 fail gồm cascade do accepted invalid
lifecycle/day state. Initial GREEN: 35 assertion, zero fail. Không mô tả mọi
fail cascade như một defect riêng. Native compiler thực xử lý parser loop
không lỗi: 0 errors/0 warnings; không sửa speculative missing-return bug.

Final Python: 2493 passed/22 skipped/0 failed, 179.67s. Scoped Ruff và diff
whitespace check pass. Kết quả native cuối, source hashes, nonce và compile
logs ở round5-windows-results.json. Từng provenance cuối được validate lại
với fixtures.py cuối, gồm macro check mới; native source đóng băng giữa các
invocation và không thay để phù hợp kết quả.

## Giới hạn / ruling

- Native fixture chứng minh producer wire/lifecycle/API handling trong private
  demo/Tester, không chứng minh broker production/account/holiday truth.
- Production driver cùng Gate Observe chưa có; để máy kia tiếp tục code.
  Nếu phạm vi này thiếu, cần thêm Windows integration, không tự bật live.
- Mô tả Telegram gate được regrade thành lỗi tài liệu cần sửa vì dễ khiến
  người vận hành hiểu nhầm exit0 là end-to-end notification acceptance.
- Minor deferred: bootstrap setters thiếu diagnostic riêng cho từng return;
  subsequent API assertions vẫn xác nhận trạng thái thực và refuse khi sai.
- Full release signed review, activation integration và genuine account
  Observe chưa xong. Giữ O1 informational như checkpoint trước.

## Đính chính handoff máy kia

18 compile logs ROUND3 là regular Git100644 files, không có symlink; bốn
expected-vector header hiện hữu và khớp hash ROUND3. Sai lệch fetch-scope
trên Linux không phải missing source của full checkout Windows. Số services/
migration chính xác là272/33. Báo cáo cũ được giữ nguyên, không sửa lịch sử.

## Native và parity cuối

19 suite accepted cùng source closure: 18 GREEN và smoke-red expected1
assertion failure được runner truyền thành nonzero exit. Tổng2964 assertion.
Không gọi deliberate RED là lỗi ngoài dự kiến. Mọi compile0errors/0warnings,
protected metadata bằng nhau, EA và companion compile thực ở private lane.

Fresh accepted replay:129092closes,0unexplained mismatches,29synthetic cases/
694closes, incremental và checkpoint200/64546/120000. Step max15589us,
p95 743us, eligible fixture max2451us; empty historical queue assumption
không chứng minh latency feed thật hay market truth. Native/comparison
provenance bị từ chối vì metadata ở Task8 lịch sử không được tái sử dụng;
ROUND5 là invocation mới với đầy đủ current-source/isolation acceptance.
