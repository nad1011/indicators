# Round 3 — Observe priority 6 fixes

Base: `cb4d27f`, branch `feature/az03-native-mql5`. Phạm vi agent:
`src/az03_native/observe.py`, `src/az03_native/certificate.py`,
`tests/test_az03_native_observe.py`, report này. Sau independent review, root
mở rộng ownership cho certificate integration; không cần sửa test certificate.
Dependency `cryptography>=43` do root thêm trong `pyproject.toml`; shared
Windows venv đã cài `cryptography 50.0.2`. Không sửa certificate API, native
runtime, chiến lược, dữ liệu tài khoản hoặc điều kiện bật Live.

## Nguyên nhân và sửa

1. `_verify_chain()` luôn từ chối trailing gap nên `open()` không thể load
   trạng thái `gap_pending`. Nay chỉ đường recovery của `open()`/`resume()`
   được load trailing gap sau khi kiểm đầy đủ manifest, digest, binding,
   sequence và state machine. Validation cuối vẫn từ chối trailing gap.
   Khi resume sau gap đã persist, append một `start/restarted=true`, không
   sửa record cũ. Coverage kéo dài khoảng gap tới coverage record đầu tiên
   sau gap, kể cả hostile gap-to-heartbeat chain và annotation ở giữa;
   một ngày bị outage ở đầu ngày không được tính nhờ tolerance 1800 giây.
   Wire schema `az03-observe-v1` không đổi.
2. Calendar trước đây chỉ kiểm hình dạng parsed event, nên có thể tự đúc
   `ff-usd-high-…` dù feed thực tế là Medium. Nay evidence phải chứa chính
   kết quả `parse_calendar` cùng `raw_body` và integer `http_status`.
   Adapter gọi parser thật với raw body/status/verified time rồi so sánh
   toàn bộ parsed result, kể cả row index, impact filtering, số event và
   window; sau đó kiểm freshness. Caller cũ thiếu raw feed bị từ chối.
   Đây là consistency với raw response được cung cấp, không phải chứng
   nhận transport hay nguồn market độc lập.
3. Review trước đây chỉ cần signature không rỗng. Nay dùng Ed25519 của
   thư viện `cryptography`, không tự viết primitive. Strict schema mới là
   `az03-final-review-v1`; thiếu source closure đã kiểm độc lập, signature
   giả, untrusted key, đổi reviewer/date/scope/algorithm/key/signature hoặc
   evidence tự cung cấp public key/Boolean đều bị từ chối.

## Contract review và provisioning trust

Adapter review độc lập có chín field: `schema`, `reviewer`, `date`, `scope`, `verdict`,
`source_hashes`, `signature_algorithm`, `key_id`, `signature`.
Trong certificate còn bắt buộc field được ký `observation_identity_sha256`,
đúng SHA256 của retained target identity artifact trong release manifest.
`signature_algorithm` phải là `ed25519`; `signature` là canonical base64
của đúng 64 byte signature. Dữ liệu ký:

```python
b"az03-final-review-v1\n" + json.dumps(
    {k: v for k, v in review.items() if k != "signature"},
    sort_keys=True, separators=(",", ":"), ensure_ascii=True,
).encode("utf-8")
```

`source_hashes` phải đúng source closure hiện tại do sources gate của
certificate xác lập; không chấp nhận chỉ tự ký một danh sách file khác.
Chữ ký bao phủ toàn bộ nội dung review và key/algorithm được chọn.

`TRUSTED_REVIEW_KEYS` là immutable registry trong verifier source:
`key_id -> (reviewer identity, raw 32-byte Ed25519 public key)`.
Registry production **đang rỗng**, nên mọi review production hiện bị từ
chối. Chưa provision một reviewer thật và không tạo trust giả để làm gate
qua. Muốn provision: xác thực reviewer identity và fingerprint của public
key qua kênh độc lập với evidence bundle, ghi quyết định trust đó trong
code review riêng, rồi pin key/identity trong verifier source đã review.
Private key ở phía reviewer; không đưa vào repo hoặc observation bundle.
Thay/revoke pin cần cùng quy trình review, cập nhật source closure và ký
review mới sau khi source đóng băng. Không có API nhận trust từ caller,
environment, review JSON hoặc Boolean. Test fixture inject key chỉ trong
pytest; seed fixture công khai không phải key production.

`cryptography` chỉ là dependency của Python verifier/reference tooling;
native EA vẫn không phụ thuộc Python và không có producer MT5 thật mới
trong patch này.

## RED/GREEN đã chạy

Interpreter: `C:/Dev/indicators/.venv/Scripts/python.exe`; cwd:
`C:/Dev/indicators/.worktrees/az03-native`.

- RED: `-m pytest -q tests/test_az03_native_observe.py -k
  'gap_ended or requires_raw or noncryptographic'`:
  **3 failed, 23 deselected**. Đúng ba lỗi trước sửa: recovery raise tại
  trailing gap; parsed-only calendar qua; self-supplied trust/Boolean qua.
- Calendar/gap GREEN: `-k 'gap or calendar or producer or session'`:
  **13 passed, 13 deselected in 0.91s**.
- Crypto RED sau khi bổ sung fixture chữ ký thật: `-k review`:
  **8 failed, 1 passed, 24 deselected**. Tất cả signature mutation và
  thiếu independently checked source closure trước đây vẫn được chấp nhận.
- Scope GREEN: `-m pytest -q tests/test_az03_native_observe.py`:
  **33 passed in 6.81s**.
- Integration GREEN sau sửa docs:
  `-m pytest -q tests/test_az03_native_observe.py
  tests/test_az03_native_certificate.py`:
  **94 passed in 49.53s**.
- `-m ruff check src/az03_native/observe.py
  tests/test_az03_native_observe.py`: **All checks passed**.
- `git diff --check -- src/az03_native/observe.py
  tests/test_az03_native_observe.py`: **exit 0**.

Root chạy full-tree pytest sau khi toàn nhánh đóng băng; các số trên chỉ
là scope/integration, không được gọi là full suite hoặc release accepted.
Không chạy MT5/native, installer, Telegram hay account mutation trong task
này. Observe thật, clock proof binding từng record, native producer và các
bằng chứng release còn thiếu vẫn là giới hạn. Live giữ DISABLED; không có
financial research hoặc thay đổi chiến lược.

## Sau scoped independent review và yêu cầu trading-day của root

Review `.tmp/round3-observe-review.md` phát hiện ba thiếu sót integration.
Đã reproduce RED, sửa và bổ sung test theo yêu cầu root:

- Open lại trailing gap mà gọi trực tiếp heartbeat trước đây qua. Writer nay
  yêu cầu `resume()`; verifier kéo dài gap tới coverage record đầu tiên sau
  gap, kể cả chain tự đúc không dùng API và annotation rollover/setup ở giữa.
- Trước đây từng adapter chỉ tự khớp caller identity riêng; fixture wiring
  cũ đã vô tình chấp nhận ba account/build/reference không liên quan. Nay
  manifest phải giữ artifact descriptor `observation_identity` có đúng
  `{path, sha256, size}`. Nội dung artifact strict:

  ```json
  {"schema":"az03-certification-identity-v1","binding":{"server":"...","login":"...","symbol":"...","magic":"..."},"build_hash":"...","reference_hash":"...","config_id":"...","config_version":"..."}
  ```

  Artifact là **declared target**, không phải bằng chứng runtime. Adapter
  kiểm hash/size, release account server/login/symbol và source-closure build,
  cùng reference gate đã kiểm frozen artifact. Target phải khớp manifest và
  record chain Observe thực, current receipt đã `verify_native_commit`,
  snapshot monitor đã commit và còn fresh (binding/build/reference/config
  id/version/currency). Monitor phải cùng root và current owner generation
  với migration; sequence không được lùi so với current receipt. Caller
  `expected` chỉ dùng đối chiếu với dữ liệu thật, không làm root trust.
  Target hash còn bắt buộc nằm trong final review đã ký. Native source/binary
  và các gate còn lại vẫn bắt buộc; target artifact không thay thế chúng.
- `now_utc` trong bundle trước đây có thể chọn tuần lịch cũ. Nay freshness
  luôn dùng UTC của `certify(now=...)`; caller time khác hoặc sai type bị từ
  chối. `now_server` phải map qua chính verified clock-map segment về UTC đó
  trong tolerance 2 giây; clock observation sau certification cũng bị từ chối.

Archive phối hợp với native writer: `observe/migration.receipt.json` giữ
nguyên byte receipt gốc; marker `observe/migration.receipt.commit.json` đúng
`{"schema":1,"sha256":"..."}`. Manifest giữ SHA archive này mãi. Adapter
so static identity archive/current (schema/state/mode/binding/build/reference,
artifact/source/archive/projection/checkpoint hashes, original commit seq/gen)
và so archive publication seq/gen/payload với record journal đã giữ. Current
owner generation/journal sequence được tăng; không đòi SHA receipt rolling
hiện tại bằng SHA receipt gốc. Test generation 1/sequence 2 sang generation
2/sequence 3 vẫn qua common-identity/migration/monitor checks, giữ archive SHA.

Root còn xác nhận raw `BASE` fixture là Friday + Saturday: hai ngày epoch
heartbeat không chứng minh hai **broker trading days**. Không tự đoán Mon–Fri,
holiday hay symbol session. Đã thêm gate `broker_trading_days` luôn pending
khi chưa có native bounded broker/symbol/session evidence producer và adapter,
gắn vào spec sections 7/11. `observation` cũng giữ pending sau khi raw chain,
calendar-day coverage và common identity hợp lệ. Test thêm caller flag
`{"verified":true,"trading_days":[...]}` vẫn pending, không bật Live.
Raw diagnostics có `covered_calendar_days`/`covered_calendar_day_count`;
`complete_day_*` giữ làm compatibility alias cho **calendar days**, không phải
chứng nhận trading days. Clean stop/start tolerance trước đây được giữ theo
contract đã ghi; không tự sửa lịch hay wire protocol.

RED/GREEN bổ sung:

- Reopened-gap regression RED lần đầu vì API không raise; sau API fix lại
  RED ở hostile chain (`actual passed`); GREEN gap/session **8 passed**.
- Hai reviewer integration repro RED: **2 failed** do unrelated identity và
  stale caller calendar vẫn passed; sau sửa **2 passed**.
- Scope Observe sau common identity: **36 passed in 11.69s**.
- Observe + certificate trước bổ sung trading-day gate:
  **107 passed in 63.64s**.
- Tamper target/config/archive test tăng cường (gồm rechain self-consistent
  Observe và thay declared target được ký lại): **10 passed in 13.18s**.
- Trading-day regression RED (`observation actual passed`); GREEN cùng
  positive wiring + rolling archive: **3 passed in 4.24s**.
- Integration cuối cùng sau các sửa trên:
  `-m pytest -q tests/test_az03_native_observe.py tests/test_az03_native_certificate.py`:
  **109 passed in 66.67s**. Scoped Ruff bốn file Observe/certificate/test:
  **All checks passed**; `git diff --check` scope: **exit 0**.

Chỉ ghi số kiểm scoped tại đây; kết quả full-tree do root chạy sau freeze.
Các test fixture mới vẫn synthetic, không tạo bằng chứng Observe thật.
