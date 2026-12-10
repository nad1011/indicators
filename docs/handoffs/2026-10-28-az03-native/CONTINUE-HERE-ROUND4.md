# AZ03 native — handoff vòng 4, sau checkpoint bd34aee

Đây là điểm bắt đầu mới nhất sau vòng 4 (ROUND4).
File này KHÔNG thay thế `CONTINUE-HERE-ROUND3.md` (trạng thái Windows
vòng 3 vẫn giữ làm lịch sử); nó ghi trạng thái sau vòng 4 để agent
tiếp theo không làm lại, không tin nhầm báo cáo cũ.

- Repository: `nad1011/indicators`
- Nhánh: `feature/az03-native-mql5`
- Base của vòng 4: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`
  ("fix: verify AZ03 native Windows runtime and hand off release gaps",
  head trước đó là `cb4d27f` của vòng 2)
- Commit của vòng 4: xem `git log -1` trên nhánh sau khi push vòng 4
  (file này nằm trong chính commit đó, nên không tự ghi SHA của nó).
- Vòng 4 làm việc LOCAL trên máy Linux, KHÔNG push trong lúc làm,
  KHÔNG bật Live, KHÔNG cài/attach EA production, KHÔNG commit
  migration trong MT5, KHÔNG gửi Telegram thật, KHÔNG đặt lệnh.
  Push chỉ thực hiện khi người dùng yêu cầu riêng.

## Vòng 4 đã xong ở mức nào — nói thẳng

- **PASS ở mức code-review, KHÔNG phải chứng nhận release,
  KHÔNG phải acceptance end-to-end của Stage 2/3/4, KHÔNG phải
  Live readiness.** Whole-branch final review độc lập (Stage 5):
  không có finding BLOCKING ở code/test đã review, nhưng không
  có code native nào được compile/chạy trên máy Linux này.
- **Task 15 CHƯA hoàn tất đầy đủ.** Ở mức code trên Linux thì
  broker/session producer, Python verifier và certificate wiring
  đã có và pass — nhưng chúng chưa được compile/chạy trên
  Windows, chưa có production driver, chưa có native suite case
  vĩnh viễn, và chưa có evidence thật. Chính EA doc cũng ghi
  "Task15 remains incomplete" với các lý do đó.
- `certify()` vẫn pending, `live_activation_allowed` vẫn chỉ bằng
  `status == "passed"`. Live vẫn DISABLED. Không được gọi vòng 4
  là "ready", "hoàn tất", hay "all tasks complete".

## Từng stage của vòng 4

### Stage 1 — Pull/verify (xong)
- Remote head đã xác minh: `bd34aee…`, head trước `cb4d27f`.
- Cây làm việc mới `~/workspace/az03/bd34aee/` (247 file);
  cây vòng 2 `d769dc3/` và snapshot `HEAD/` (3edad72) không bị động.
- Hash verification vs `round3-windows-results.json`
  (schema `az03-round3-windows-handoff-summary-v1`, SHA-256,
  source hashes có thẩm quyền hơn milestone cũ): **74 MATCH,
  0 MISMATCH, 4 MISSING**. 4 file thiếu chỉ vì vượt quy tắc
  fetch 300 KB, không phải vì vắng mặt trong repo:
  `H1ExpectedVectors.mqh`, `IfvgExpectedVectors.mqh`,
  `OrderBlockExpectedVectors.mqh`, `StrategyExpectedVectors.mqh`
  — vẫn chưa được xác minh bằng phương pháp khác ở bất kỳ stage
  nào sau đó. 8 native-suite summary của vòng 3 cũng khớp.
- 18 file `round3-windows-evidence/*compile_log.txt` đã commit
  là symlink treo (target presumably dưới `.tmp/` không commit),
  nên SHA của chúng không tái tạo được qua MCP và "compile
  0 errors/0 warnings" không kiểm lại được từ các log đó.
- Các sửa chữa của vòng 3 đã xác nhận trong cây:
  `docs/az03-mql5-ea.md` TỒN TẠI (nhận định vòng 2 là sai);
  StateVectors generator có trong Git và khớp hash vòng 3;
  O1 chỉ INFORMATIONAL (receipt chứng minh durable
  reconciliation, không chứng minh mọi post-commit action thành
  công; không dời increment xuống cuối); native Observe writer
  tồn tại; manual-BE wrapper đúng một import + một guard wrapper
  với frozen SHA vẫn yêu cầu đủ bytes gốc.
- Report: `continuation/round4-stage1-pull-verify-report.md`.

### Stage 2 — broker_trading_days (code-review PASS, chưa acceptance end-to-end)
- Đây là gap code chính của Task 15. Gate đã làm thành gate thật,
  không phải flag: native bounded producer
  `mt5/Include/AZ03/BrokerSessions.mqh` (mới, chỉ dùng
  `SymbolInfoSessionTrade`/`Quote`, `SymbolInfoTick`,
  `TimeTradeServer()`/`TimeToStruct` — không machine UTC, không
  trading API, không WebRequest) + Python adapter mới
  `src/az03_native/broker_sessions.py` (không ship Python
  producer, nên không bundle nào do Python tạo có thể giả làm
  evidence native) + wiring trong `certificate.py`
  (chỉ `broker_sessions_root` mới kích hoạt adapter;
  passed+absent → pending, passed+failed → failed; key flag cũ
  của caller bị bỏ qua và để gate pending).
- Evidence: session records chain SHA-256, canonical JSON,
  broker session windows (raw + canonical epochs recomputed,
  overnight-aware), tick first/last/count, capture server epoch
  với clock window 600 s, identity giống Observe
  (binding/build/config/reference/migration). Bounds:
  ≤31 ngày, ≤8 session/kind/ngày, ≤32-day span, ≤256 KiB records,
  finalize chỉ sau khi session kết thúc, certify trong 90 ngày
  kể từ capture mới nhất. Một ngày giao dịch cần: ≥1 trade
  session, quote-union phủ mọi trade session, Observe point
  phủ mọi trade session (1800 s edges, max gap
  `2*interval+60`, không gap Observe chồng lấn), tick span qua
  các session. Gate cần ≥2 ngày giao dịch đã verify + accepted
  setup nằm trong session của một ngày đã verify.
- Review độc lập ban đầu: FAIL hẹp, 1 blocker B1 — native
  `Recover` không parse được empty session array
  (`AZBrokerSessionsParse` line 144: `pos = at + len + 3` trỏ
  VÀO `[`, không phải sau nó, nên check empty chết code;
  writer vẫn tạo `"[]"` cho ngày không session). Đã sửa thành
  `+4` (đã verify số học độc lập, là parser array duy nhất
  trong file, phục vụ cả trade và quote sessions, writer không
  bị workaround). I1 (wording tamper) đã thu hẹp: chỉ tampering
  canonical-inconsistent mới fail khi chain recomputed; một
  re-write hoàn toàn consistent trong tolerance thì không phân
  biệt được với evidence thật dưới giới hạn authenticity đã ghi.
  I3: thêm 2 test (valid-manifest pending case;
  setup-outside-both-sessions case). I2: equal-endpoint
  promotion (`end <= start ⇒ end += 86400`) giữ nguyên, chưa
  thắt chặt vì chưa có xác nhận Windows.
- Re-review: PASS ở mức code-review, không còn blocker ở code/
  test. Nhưng Stage 2 CHƯA được gọi là accepted end-to-end:
  vẫn nợ Windows B1 Recover run (xem mục Còn lại).
- Test (Linux): broker file 20 passed; regression observe +
  certificate + observe_writer + broker 112 passed / 19 failed /
  1 skipped (19 failure là environmental có từ trước, không
  nhắc tới BrokerSessions). Ruff trên file Python đổi: đạt.
  Native KHÔNG compile/chạy, không PASS nào từ Linux.
- Report + review + re-review:
  `round4-stage2-broker-trading-days-report.md` (kèm fix-round),
  `round4-stage2-broker-trading-days-review.md`,
  `round4-stage2-broker-trading-days-rereview.md`.
- Giới hạn đã ghi, chấp nhận được ở mức tài liệu: adapter chỉ
  chứng minh integrity/consistency/coverage/tick-span, không
  chứng minh authenticity của bundle (dựa vào lane broker thật);
  holiday vẫn hiện session/tick/heartbeat bình thường thì
  không phân biệt được với ngày giao dịch bằng dữ liệu này;
  weekday/date chỉ là label; overnight tick tail chỉ kiểm tới
  day boundary; restart mất tick accumulation đang dở (fail closed).

### Stage 3 — Observe integration + common identity + provisioning (code-review PASS)
- So sánh `mt5/Include/AZ03/Observe.mqh` với
  `src/az03_native/observe.py` từng điểm: khớp canonical JSON/
  SHA chain, thứ tự manifest/marker, generation restart
  (unclosed → gap `restart_unclosed` anchored + restarted
  `start`; clean → restarted `start` only), trailing-gap recovery,
  gap shape/anchoring, rollover emission strict (native) nhưng
  gate count-only ở cả hai phía (xem I2 dưới), heartbeat 60 s
  vs coverage tolerance 180 s, accepted-setup commit/idempotency,
  stop semantics, immutable archived receipt identity,
  config/build/reference/provenance khớp TRƯỚC khi tạo file
  qua `Gate()` → `Identity()` → `Open()`, uncertain-append freeze
  không repair.
- **Fix F1:** Python verifier/producer từng chấp nhận duplicated
  `accepted_setup` id mà native writer (idempotent) và native
  `Recover()` từ chối — đã sửa trong `_verify_chain()` và
  `ObserveProducer` (kể cả across reopen).
- **Fix F2:** broker adapter trước đây chỉ kiểm identity của
  caller `expected`, nên bundle khớp `expected` nhưng khác
  retained release target vẫn để `broker_trading_days` =
  "passed" trong khi common-identity refusal fail certificate
  qua các leg khác. Nay `certificate.py` fail luôn broker gate
  khi có release target và broker identity khác target. Khi
  không có valid release manifest nào, broker adapter result
  đứng một mình (semantics Stage 2) và certificate tổng vẫn
  fail/pend. Giới hạn schema: target artifact không có field
  migration, nên broker migration vẫn adapter-bound theo caller
  `expected`, không target-bound.
- Common identity đã review: mọi leg đều giữ (sources bind build
  với full closure, frozen reference pinned, declared target
  kiểm với release binding/build/reference, Observe/migration/
  monitor actuals so với target kể cả monitor root = migration
  root, owner generation, sequence, currency, review bound qua
  Ed25519 + current closure + target-artifact hash, non-integer
  `now_server` bị từ chối, caller `now_utc` khác thì calendar
  fail, không leg nào thỏa bằng caller Boolean/list).
- Provisioning: thêm "Operator provisioning (Observe-only)" vào
  `docs/az03-mql5-ea.md`, Steps 0–9 (installer preview → apply,
  secure-prompt service credentials, monitor preview/install,
  proposal preview → `--write`, migrate inspect → prepare →
  apply-observe, user-only MT5 `committed_native` + mirroring
  `finalize-observe`, Observe collection + evidence checks,
  broker-evidence lane, read-only release verification), mỗi
  bước có verification check (file/marker/hash/sequence) và
  đầy đủ stop conditions (halt, unclear execution, open
  position/pending order/amendment, wrong account, expired
  evidence, changed hash, identity mismatch, bất cứ thứ gì cần
  chart attach/AlgoTrading/Live/Telegram/evaluation orders/
  ownership mixing → refuse, giữ nguyên mọi thứ, ở Observe).
  Không sửa `.ps1` nào. Đã sửa đoạn Task 15 stale trong EA doc
  (broker evidence nay đã có ở code, chờ Windows verification —
  không phải "absent") và thêm note sửa sai vòng 2 mà KHÔNG
  viết lại lịch sử: nhận định vòng 2 rằng file không tồn tại
  là sai; file tồn tại trong cây `bd34aee`. Các report vòng 2
  cũ không bị động.
- Review độc lập: PASS ở mức code-review, blocking: none.
  F1 và F2 đã verify lại từ code (kể cả across reopen cho F1).
  G1–G6: G1 audit verified (native `Append()` private, chỉ
  Open/Pump/AcceptedSetup/Stop gọi, không violation reachable);
  G2–G4 chấp nhận được ở mức tài liệu; G5 chấp nhận được cho
  scope Stage 3 nhưng freshness rationale là approximate
  (broker adapter bound `captured_server` age, không phải
  `day_start` age); G6 chấp nhận được (chỉ caller là Controller
  Shutdown, có guard và bỏ qua kết quả).
- Các finding không blocking về độ chính xác tài liệu, ĐÃ sửa
  bằng documentation-only fix sau review (appendix supersede,
  không viết lại lén các row gốc; EA doc Step 0/Step 3 sửa tại
  chỗ): I1 heartbeat "MATCH" chỉ đúng ở interval 60 (native
  hardcode 60; Python chấp nhận 60–3600, default 300; chain
  interval-900 verify ở Python nhưng native `Recover()` từ chối
  manifest); I2 rollover "native stricter" chỉ ở emission,
  gate là count-only (≥1 rollover) ở cả hai phía; I3 accepted-setup
  row phải tách Controller gates (committed event, 15 s window,
  startup cutoff `Controller.mqh:260–266`) khỏi những gì Python
  producer enforce; I4 Python producer không có `m_failed`
  freeze equivalent (đúng là "native freeze + verifier refusal");
  I6 Step 3 nay có block `-Apply` riêng (đã verify với installer
  thật: `-TelemetryRoot` và `-BindingConfig` mandatory,
  `-OwnershipHome` bắt buộc khi `-Apply`), Step 0 quote đã khôi
  phục đầy đủ (`Preview only: no files changed. Observe;
  ownership and AlgoTrading unchanged.`).
- Test (Linux): file Stage 3 mới 5 passed; regression observe +
  certificate + observe_writer + broker + stage3 117 passed /
  19 failed / 1 skipped (19 failure là environmental có từ
  trước, không nhắc tới code Stage 3). Ruff: đạt.
- Report + review:
  `round4-stage3-observe-identity-provisioning-report.md`
  (kèm appendix I1–I4),
  `round4-stage3-observe-identity-provisioning-review.md`.

### Stage 4 — Signed final review + release-evidence path (code-review PASS)
- **Ed25519 verify thật** (`observe.py:903`, qua `cryptography`
  50.0.2 đã có trong venv, không install thêm, không vendor):
  signature trên `b"az03-final-review-v1\n"` + canonical JSON
  của toàn bộ review trừ signature, nên reviewer/date/scope/
  verdict/source-hashes/algorithm/key-id/target-hash đều được
  ký. Presence-only, self-supplied-key, Boolean "reviews" bị
  từ chối ngay ở strict schema.
- **Pinned key only** (`observe.py:886–892`): `key_id` phải nằm
  trong `TRUSTED_REVIEW_KEYS` và reviewer phải bằng pinned
  identity. Không trust từ bundle, caller, flag, hay environment
  (grep-verified). Pin default EMPTY (`MappingProxyType({})`,
  `observe.py:151`), fail closed — mọi production review hiện
  vẫn refuse. Không private key material nào trong `src/`/
  `scripts/`/`mt5/`/EA doc; test keys chỉ trong test files.
- **Target-hash binding** (`certificate.py:771`): `certify()`
  truyền retained target hash của release manifest — không phải
  bundle `expected`, không phải giá trị review-supplied —
  và `evaluate_review` (`observe.py:843–848`) yêu cầu signed
  `observation_identity_sha256` bằng nó, `source_hashes` bằng
  sources-gate closure.
- **Certification time (rule chính xác):** `certify()` lấy
  `cert_utc` từ argument `now` của chính nó hoặc system UTC
  (`certificate.py:727–729`), không bao giờ từ bundle; bundle
  `now_utc` khác thì calendar gate fail (`:742–749`), bundle
  thiếu giá trị thì bị bỏ qua, không dùng. Verify script
  production không truyền `now`, nên production time là system
  UTC. Residual nói thẳng: `certify(now=X)` là verifier-controlled
  seam — production phải dùng script, output phải được audit.
- **Fix F1:** `final_review` gate nay cũng fail khi retained
  target artifact tự nó invalid (corrupted bytes / hash-size
  mismatch / unparsable target), không chỉ khi certificate tổng
  fail (`certificate.py:795–814`; negative control: tắt F1 thì
  test F1 mới fail). **Fix F2:** certificate output nay ghi
  `certification_utc` thực sự dùng (`:707,729,991`), nên run có
  `now` cũng auditable được. Docstring only trong `observe.py`:
  standalone `evaluate_review` không có
  `expected_identity_sha256` thì không target binding (giống
  pattern `evaluate_clock(now_server=None)` đã biết);
  certification path luôn supply nó, nên không phải bypass.
- **Design release-evidence path** (report §4 + EA doc section
  DESIGN-ONLY): bundle 9 mảnh (full pytest trên frozen source,
  native suites trên exact post-Task-14 hashes, Observe thật
  ≥2 full same-broker trading days + 1 rollover + 1 accepted
  setup với `broker_trading_days` verified, real monitor, real
  PowerShell installer, real Telegram chỉ với phép riêng,
  user-only MT5 `committed_native`, trusted signed review),
  verification per-piece (adapter/gate/hash/identity), ai ký cái
  gì (reviewer ký strict `az03-final-review-v1` doc; trust
  pinned chỉ trong reviewed verifier source), provisioning
  ceremony, rotation/revocation + 2 open limits, và điều kiện
  thay thế có thứ tự cho `InstallActivationEvidence`:
  (1) verify script exit 0 → (2) pure `request_activation()`
  pass → (3) chỉ lúc đó một native change riêng, đã review,
  đã verify trên Windows/MT5 mới được thay refusal và qualify
  `EffectiveLive`. Fail ở bước nào cũng giữ Observe.
- Review độc lập: PASS ở mức code-review, blocking: none.
  Đã verify lại Ed25519 thật, trust pin, target binding + F1
  (kèm probe descriptor-size-mismatch và negative control khôi
  phục byte-identical), certification time + F2, design không có
  bước nào activate Live/auto-commit/cutover/order. Guards
  untouched: `Controller.mqh:126` Tester-only `EffectiveLive`,
  `:386–389` refusal, `certificate.py:998`
  `live_activation_allowed == status == "passed"`.
- **Important, KHÔNG blocking Stage 4, PHẢI đóng trước bất kỳ
  activation nào:**
  - **I1 — Revocation × stale verifier compound:** pin-removal
    revocation bị đánh bại bởi stale verifier copy (verifier
    source ngoài native closure, `fixtures.py:91–97`), và old
    reviews vẫn pass (không max-age). Design yêu cầu verifier-
    source hash trong future activation record nhưng chưa chỉ
    rõ hash scope, record field, hay checking lane — cơ chế
    này phải được specify và verify trước activation.
  - **I2 — Telegram/installer không phải `certify()` gates:**
    không có Telegram/installer gate nào trong certificate, nên
    "exit 0" một mình không bao giờ cover chúng; chúng là
    out-of-band release-record checks và design nên nói rõ điều
    đó một cách explicit. (Stage 5 kiểm tra lại: design hiện
    vẫn CHƯA nói explicit điều này, và item 7 vẫn giữ wording
    không chính xác "pending on that leg only if the release
    record requires it" dù không có Telegram/installer gate
    trong `certificate.py` — đây là doc gap phải đóng trước
    activation, không phải blocker của code-review PASS.)
  - Minor: không có shipped signing tooling (fail-closed nếu
    canonical form sai); `certify(now=non-datetime)` raise thay
    vì fail closed (caller misuse only, bundle không set được);
    F1 reason-string scope; test certify của Stage 4 đọc HEAD
    snapshot cho schema/reference (workaround giống Stages 2–3).
  - Open gaps chấp nhận được ở mức tài liệu cho Stage 4: không
    review max-age, không revocation list, verifier-outside-
    closure, Stage 3 G3 unverified proof/map ids, standalone
    `evaluate_review` không target hash (probe xác nhận:
    signature-only pass; docstring warning only, không behaviour
    change — đúng, vì `certify()` luôn supply retained hash).
- Test (Linux): file Stage 4 mới 16 passed; regression observe +
  certificate + broker_sessions + stage3 + stage4 131 passed /
  19 failed (19 failure là fetch-scope gap có từ trước, không
  nhắc tới Stage 4/signing/`certification_utc`); narrow scope
  (broker + certificate + stage3 + stage4) 102 passed / 0 failed;
  + observe_writer: 133 passed / 19 failed / 1 skipped. Ruff:
  đạt. `cryptography` 50.0.2 đã có sẵn trong venv (verify bằng
  import); không install, không vendor. Native không chạy.
- Report + review:
  `round4-stage4-signed-review-release-path-report.md`,
  `round4-stage4-signed-review-release-path-review.md`.

### Stage 5 — Whole-branch final review (PASS ở mức code-review)
- Reviewer độc lập, không sửa source, đã chạy lại các scope.
- **Verdict: PASS — at code-review level only.** Không blocking
  finding ở code/test đã review. Đây KHÔNG phải release
  certification, KHÔNG phải acceptance end-to-end của Stage
  2/3/4, KHÔNG phải Live readiness — không code native nào
  được compile/chạy trên máy Linux này, và các §6 gate trong
  report vẫn block mọi release claim.
- **Test counts (Linux, deduplicated union, 38 file
  `test_az03_native_*.py`, mỗi file chạy một lần):
  274 passed, 224 failed, 29 skipped, 17 errors (544 total).**
  Core ROUND4 scope (observe, observe_writer, certificate,
  broker_sessions, stage3, stage4): **133 passed, 19 failed,
  1 skipped** — per-file: observe 29/19, observe_writer 2/1
  skipped, certificate 61/0, broker_sessions 20/0, stage3 5/0,
  stage4 16/0. Con số này tái tạo đúng figure của Stage 4 review
  khi cộng observe_writer.
  Triage failure (sampled, không assumed): toàn bộ 19 core failure
  raise `FileNotFoundError` cho
  `.tmp/az03-native-reference-final/manifest.json` (ngoài fetch
  scope của Stage 1); các scope khác fail vì thiếu
  `contracts/az03-native-v1.schema.json`, thiếu `.tmp/` reference,
  thiếu sibling modules ngoài scope, PowerShell-missing, và
  "missing or oversized migration input". Không failure nào nhắc
  tới code ROUND4 và không file test ROUND4 nào fail. Whole tree
  KHÔNG chạy (unrelated research/browser suites excluded, nói
  thẳng); browser files, `test_az03_mt5_*` files, và file
  `send_exclusion` không collect được đã excluded.
- **Scoped Ruff trên mọi file Python đổi trong ROUND4**
  (`broker_sessions.py`, `certificate.py`, `observe.py`, và các
  test file Stage 2/3/4): **all checks passed** (ruff 0.17.3).
  Không script nào đổi trong ROUND4.
- **Hash/closure (recomputed): 74 MATCH, 0 MISMATCH, 4 MISSING
  trên 78** của `round3-windows-results.json` — tái tạo đúng
  Stage 1. 4 file oversize vẫn chưa verify bằng phương pháp nào
  khác ở stage sau.
- **Files đổi trong ROUND4, mà proof vòng 3 không còn chứng
  minh source mới:** `mt5/Include/AZ03/BrokerSessions.mqh`
  (mới, kèm B1 `+4` fix), `src/az03_native/broker_sessions.py`
  (mới), `observe.py`, `certificate.py`, 3 test file ROUND4,
  và `docs/az03-mql5-ea.md`. Windows nợ cho chúng: compile
  (0/0), permanent native suite case, closure re-freeze
  (79 files + recomputed build hash), và Python re-verification
  trên evidence do Windows tạo.
- **Stage-by-stage verification (headline claims re-derived,
  không trust report):** Stage 1 74/78, 0 mismatch — verified.
  Stage 2 real gate (chỉ `broker_sessions_root` trigger,
  `certificate.py:780`), bounds như báo cáo, B1 fix arithmetic
  đúng (`+4`), I1 narrowed, cả 2 test I3 passing, I2 equal-
  endpoint promotion unchanged chờ Windows confirmation.
  Stage 3 F1 duplicate-setup refusal (verifier, producer, across
  reopen) và F2 broker-target anchoring (`certificate.py:886`)
  verified in code; provisioning Steps 0–9 checked safe (Step 0
  quote nay khớp `install_az03_native.ps1:150` đúng từng ký tự;
  Step 3 nay có block `-Apply` riêng); I1–I4 corrections có
  trong report appendix và I6 fixed trong EA doc; round-2
  file-existence correction đúng và non-revisionist.
  Stage 4 Ed25519 là real cryptographic verification với pinned
  key only; trust pin default empty
  (`TRUSTED_REVIEW_KEYS = MappingProxyType({})`); target-hash
  binding dùng retained manifest hash; F1 và F2 verified in
  code; DESIGN-ONLY release path không thêm activation path,
  điều kiện thay thế có thứ tự còn nguyên.
  Stage 4 I1 và I2 vẫn là open doc gaps (kiểm tra với design text):
  xem mục Còn lại bên dưới.
  Một minor record correction: Stage 3 ghi core 19 failures là
  17×`.tmp/` + 2×schema; re-derivation của Stage 5 thấy toàn bộ
  19 đều `.tmp/`-rooted (schema failures xảy ra ở scope khác).
  Cùng root-cause class, chỉ khác attribution.
- **Guards/parameters audit passed:** Tester-only `EffectiveLive`,
  `release_producer_unavailable` refusal, và
  `live_activation_allowed` đúng `status == "passed"` untouched;
  TP 2.25R, structural SL `max(tick, 0.25 original ATR)`, 100 USD
  price-risk cap với fees/swap/slippage separate, và các fixed
  parameters khác có mặt và không bị ROUND4 động tới; không
  private binding/credential/`.superpowers` content trong file
  đổi của ROUND4; mọi test evidence của ROUND4 labelled
  TEST FIXTURE.
- Report:
  `continuation/round4-stage5-whole-branch-final-review-report.md`.

## Files đổi trong vòng 4 (tổng hợp, local trong cây bd34aee)

Code/test mới/sửa:
- `src/az03_native/broker_sessions.py` (mới)
- `mt5/Include/AZ03/BrokerSessions.mqh` (mới, kèm B1 `+4`)
- `src/az03_native/certificate.py` (Stage 2 gate wiring,
  Stage 3 F2, Stage 4 F1+F2)
- `src/az03_native/observe.py` (Stage 2 docstrings, Stage 3 F1,
  Stage 4 docstring warning — không behaviour change ở Stage 4)
- `tests/test_az03_native_broker_sessions.py` (mới, 20 tests)
- `tests/test_az03_native_stage3_identity.py` (mới, 5 tests)
- `tests/test_az03_native_stage4_signed_review.py` (mới, 16 tests)
- `docs/az03-mql5-ea.md` (provisioning Steps 0–9, Task 15
  correction, round 2 correction note, DESIGN-ONLY release path,
  I6 Step 0/Step 3 fixes)

Reports/reviews (trong
`docs/handoffs/2026-10-28-az03-native/continuation/`):
- `round4-stage1-pull-verify-report.md`
- `round4-stage2-broker-trading-days-report.md`
- `round4-stage2-broker-trading-days-review.md`
- `round4-stage2-broker-trading-days-rereview.md`
- `round4-stage3-observe-identity-provisioning-report.md`
- `round4-stage3-observe-identity-provisioning-review.md`
- `round4-stage4-signed-review-release-path-report.md`
- `round4-stage4-signed-review-release-path-review.md`
- `round4-stage5-whole-branch-final-review-report.md`

Không đổi: `Controller.mqh` (guards), bất kỳ installer `.ps1`
nào, bất kỳ file strategy nào, bất kỳ report vòng trước nào,
cây `d769dc3/`, cây `HEAD/`.

## Còn lại — danh sách đầy đủ cho máy tiếp theo (không claim nào ở trên thay thế được)

1. **Windows native compile/run cho code mới của ROUND4:**
   compile BrokerSessions + Observe writer (0 errors/0 warnings),
   B1 Recover run trên collection chứa session-less day,
   xác nhận `SymbolInfoSession*` end-of-list convention,
   quyết định I2 equal-endpoint (broker có bao giờ trả equal
   endpoints cho session 24 h thật không — nếu không bao giờ,
   cả hai phía nên reject `raw_from == raw_to` outright),
   permanent native suite case cho broker writer, closure
   re-freeze (79 files + recomputed build hash), Python
   re-verification trên evidence do Windows tạo, literal-byte
   `_verify_chain` proof cho native Observe writer với closure
   hiện tại, production driver cho broker writer (Controller/
   service wiring với Observe-grade Gate discipline, hoặc
   documented harness-only path với authenticity limit của nó —
   hiện chỉ có temporary harness sketch), G1/G2 native hardening
   với compile check.
2. **Xác minh 4 file oversize bằng phương pháp khác** (git
   checkout/raw blob, không phải MCP fetch size rule):
   `H1ExpectedVectors.mqh`, `IfvgExpectedVectors.mqh`,
   `OrderBlockExpectedVectors.mqh`, `StrategyExpectedVectors.mqh`.
3. **Đóng fetch-scope gap của cây:** `contracts/az03-native-v1.schema.json`
   + `.tmp/az03-native-reference-final/` — các test Stage 2/3/4
   hiện đọc HEAD snapshot read-only + monkeypatch schema path
   cho test, workaround này KHÔNG viable trong clean checkout
   không có cây HEAD kề bên (test sẽ fail vì fetch scope dù code
   đúng). Đưa schema/reference vào fetch scope của cây trước khi
   coi suite là portable.
4. **Đóng 2 doc gap của Stage 4 TRƯỚC bất kỳ activation nào
   (không phải blocker của code-review PASS, nhưng là gate
   của activation):**
   - I1: specify và verify cơ chế verifier-source hash trong
     future activation record — hash scope là gì, record field
     nào, checking lane nào — cộng với quyết định về review
     validity window và revocation list (hiện: không max-age,
     revocation = pin removal + re-certification, nhưng stale
     verifier copy đánh bại pin-removal).
   - I2: nói explicit trong design rằng Telegram/installer là
     out-of-band release-record checks, KHÔNG phải `certify()`
     gates, và "exit 0" một mình không bao giờ cover chúng;
     sửa wording item 7 hiện giữ ("pending on that leg only if
     the release record requires it") dù không có gate đó trong
     `certificate.py`.
5. **Trusted review-key provisioning ceremony:** real reviewer
   identity + fingerprint qua independent channel, recorded
   trust decision, pin vào reviewed verifier source. Production
   pin hiện vẫn EMPTY theo thiết kế — mọi production review
   vẫn refuse cho tới khi ceremony này xong.
6. **Native change riêng thay refusal/qualify EffectiveLive:**
   chưa tồn tại. Chỉ được làm sau khi (1) verify script exit 0
   và (2) pure `request_activation()` pass, và phải được review
   riêng + verify trên Windows/MT5. Không nới guard để demo
   "chạy được".
7. **Task 13 native acceptance trên post-Task-14 hashes**
   (Controller `c67b9848…`, Types `fd5d6a13…`, v.v. — KHÔNG
   dùng bảng hash cũ trong Task 13 report), và O1 disposition
   INFORMATIONAL (không phải guarantee không có bug; optional
   regression cho TP-correction journal failure sau receipt
   vẫn có thể bổ sung).
8. **Windows lane tổng thể:** native suites trên exact hashes
   hiện tại (controller 165, execution 197, management 403,
   services 264, migration 28 = 27 + bootstrap, state 75,
   execution_tester 64 với `-ExecutionTestTrading` + private
   demo binding, KHÔNG dùng evaluation làm tài khoản test);
   full native differential replay/performance và reference/
   parity gates vẫn cần proof đúng invocation/source theo
   certificate (8 suite Windows vòng 3 không thay thế toàn bộ
   evidence matrix của Task 15).
9. **Bước user trên Windows/MT5:** preview installer với
   terminal/data/binding đã xác minh, reviewed Observe import;
   **người dùng tự xác nhận `committed_native` trong MT5**.
   Không script auto-commit, không trộn demo ownership với
   evaluation. Vị thế/unknown/halt thiếu evidence thì giữ
   pending, không xóa ledger.
10. **Observe thật cùng broker:** tối thiểu 2 ngày giao dịch
    server đầy đủ + 1 rollover + 1 accepted setup, cùng
    binding/build/config/reference/migration, với
    `broker_trading_days` verified. Không có setup thì kéo dài;
    gap/ngày lẻ/fixture không bù coverage. Chạy monitor thật
    trên đúng account và actual endpoint/calendar; real Telegram
    chỉ khi được phép riêng.
11. **Full pytest trên final frozen source** (không chỉ task
    scopes: union task scopes của Stage 5 là 274 passed /
    224 failed / 29 skipped / 17 errors trên 544, phần lớn do
    fetch-scope/environment, nhưng đó KHÔNG phải full-tree
    result), rồi independent whole-branch review cuối trên
    source đóng băng đó, trước khi kết luận release.
12. **Chỉ sau đủ bằng chứng thật ở trên:** certify, review
    release, và để người dùng quyết định Live riêng.
    TradingView compile/realtime và parity trên đúng feed/candle
    chưa được chứng nhận; native suite PASS không bảo đảm số
    lệnh khớp indicator khác feed.

## Quy tắc bất biến (không được nới)

- NAS100 AZ03, TP 2.25R, structural SL buffer
  max(tick, 0.25 original ATR), price risk gần/không vượt
  planned 100 USD tại entry quote, phí/swap/slippage tính riêng,
  không cap số lượng bằng số, lock regional one-fill/new-structure.
- BE chỉ sau một close riêng >1R trước đó, rồi sweep/rejection
  6 nến liên tiếp, body >= 0.25 original ATR.
- Manual order: explicit consent, chỉ SLTP, giữ TP/volume,
  không entry/close/partial.
- Core 1–12 không làm lại. Không tối ưu chiến lược, không chạy
  lại financial research, không chọn GPT-6 Astra / gpt-6-astra.
- Không trộn demo evidence với evaluation ownership/account state.
- Guard Tester-only của Controller (`EffectiveLive()` yêu cầu
  MQL_TESTER + root `AZ03-Test/`, `InstallActivationEvidence`
  production từ chối `release_producer_unavailable`) CHỈ được
  thay khi đường dẫn evidence thay thế đã được kiểm chứng bằng
  evidence thật; thiếu evidence thì ở Observe.

## Môi trường chạy test

- Linux: venv `~/workspace/az03/.venv` (pytest 9.1.1, ruff 0.17.3,
  cryptography 50.0.2), `PYTHONPATH=src:tests:scripts` (Linux
  dùng `:` thay `;`).
- Không có PowerShell/MT5/MetaEditor trên máy Linux: các test
  liên quan sẽ skip/fail vì thiếu PowerShell, đó là giới hạn
  môi trường, không phải regression — nhưng phải ghi rõ khi báo cáo.
- `/tmp` trên máy Linux là tmpfs 512 MiB: pytest có thể làm đầy
  `/tmp/pytest-of-root` và tạo failure giả. Dọn
  `/tmp/pytest-of-root` giữa các lần chạy, không trình bày
  lần chạy đầy đĩa như kết quả code.
- Khi người dùng gửi lại repo để review: đối chiếu commit/diff
  với handoff này và ba plan, kiểm bằng chứng đúng source,
  review độc lập và sửa bug còn lại trước khi khẳng định hoàn tất.
  Không mặc nhiên tin báo cáo từ agent trên thiết bị khác.
