# Task 2 implementation report

Status: DONE_WITH_CONCERNS (explicit unsupported boundaries below). Base commit `4f4687350f9de1ab507ec5d32ccae95d4fe8c708`; worktree `C:/Dev/indicators/.worktrees/az03-native`, branch `feature/az03-native-mql5`.

## Scope and implementation

Added the v1 JSON schema and offline `validate_record(record, kind)` validator with no third-party dependency. All sixteen future record kinds have required fields, explicit optional nulls, string IDs, full account/server/symbol/magic binding, finite monetary values and UTC timestamps. Unknown broker epochs retain broker basis and nullable UTC fields. State has position arrays and no numeric position cap; a 20-position schema/native fixture verifies this.

Added native shared types and constructors with explicit optional presence bits, typed structural evidence, position/region/attempt/intent arrays. Later tasks can extend their internals additively. Event JSON encoding is separate from identity representation; it preserves large decimal string tickets/login/magic, escapes transport strings, rejects missing bindings/undeclared versions/nonfinite money and supports both UTC +00:00 and Z transport forms.

Identity uses flat typed token streams, recursively interpreted with maximum depth32. Python str and nested repr contexts differ for strings and datetime. Tuple singleton commas, dict insertion order, fixed-offset datetime repr, finite shortest-roundtrip doubles and strict dataclass field/type/order registry are included. Every reachable frozen rule class is covered: DeliveryRule, SignalRule, BlockRule, RegionalRule (runtime import), RangeRule, BookRule, M5ProtectionRule (both required and optional variants) and TrendGateRule. SHA256 uses CryptEncode and returns the first24 lowercase hex characters of UTF8 bytes of the pipe-joined Python strings. Fixture generation runs a separate Python process against verified immutable snapshot files; native observations come from actual serializer/hash/primitives, never from expected outputs.

Numeric checked primary helpers parse decimal coefficient/scale representations with signed64 overflow checks, maximum scale18, checked alignment/subtraction/rounding and no epsilon. AZBeyondChecked/AZOutwardChecked return bool and AZError. Compatibility AZOutward returns EMPTY_VALUE on failure, and AZBeyond returns false on failed comparison; later consumers must use checked helpers or explicitly reject wrapper failure. Valid numeric prices cannot collide with EMPTY_VALUE because decimal bounds reject that magnitude. Finite maximum double remains supported in identity/event encoding.

Controller-authorized extensions: suite registry, harness case registration, runner copy/hash binding of all native headers, evidence validation and runner tests. Both smoke and deliberate smoke-red use identical complete-source/include-closure checks. Compiler include log entries must refer only to bound compiled inputs and must contain the required includes. No OrderSend or evaluation-account transactions were introduced. No Python strategy/indicator/Pine/research/database/third-party EA changes.

## TDD and verification

Initial Python RED command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_contracts.py -q
```
Observed: `11 failed, 1 skipped in 0.13s`; missing contracts module and vector exporter. This established the requested interface before implementation.

Genuine native RED command (ordinary contracts expectation stayed failed0):
```powershell
& ./scripts/test_az03_mql5.ps1 -Suite contracts -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json
```
Native nonce `8c8746e7993c45018770cd9824497a2f`:54 assertions,46 actual failures (missing serializers/hash/numeric primitives), runtime6283. Runner printed `{"accepted": false}` and exited1 with `Native evidence failed complete current-source validation`. Failed contracts were never registered as an accepted result. Immutable summary, journal, compiled inputs/binaries and provenance remain under `.tmp/az03-native-tests/8c8746e7993c45018770cd9824497a2f/` (the raw summary path and hashes are in provenance). Historical RED sources naturally differ from current GREEN sources.

First required native GREEN:54/54, nonce `828c24112dc649a7baa19984d04dc769`, accepted true. Subsequent expanded tests exposed finite DBL_MAX exclusion, missing ISO Z transport, empty-input hash availability and an unsafe nested Unicode repr. Expanded RED nonce `c8cbd725895d48a0a57f2fbcf6fcaf3c` had80 assertions/5 failures. The explicit rejection test for U+200B nested repr failed at nonce `2efef46a2db14059bc004a6a9bb846f0` with80 assertions/1 failure before its conservative guard was added.

Include-closure Python RED command `.venv/Scripts/python.exe -m pytest tests/test_az03_native_runner.py -k evidence -q` produced `2 failed, 6 deselected in 0.30s`: a rehashed compile log with an unbound `C:\unbound\Hidden.mqh` was wrongly accepted. After closure validation, the same command passed `2 passed, 6 deselected in 0.48s`.

Final focused GREEN command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q
```
Observed: `22 passed in 48.51s`. This launches fresh contracts, smoke and smoke-red runs. Contracts compares native texts/IDs with independently regenerated frozen Python vectors, validates the emitted wire record and checks large ticket and tick decisions exactly.

Full suite (run once after final implementation):
```powershell
$env:PYTHONPATH='src;tests;scripts'
Remove-Item Env:AZ03_NATIVE_INTEGRATION -ErrorAction SilentlyContinue
.venv/Scripts/python.exe -m pytest -q *> .tmp/task-2-full-pytest.txt
```
Observed: `1977 passed, 6 skipped in 42.06s`. Opt-in integration tests already ran freshly in the focused gate. Full output retained at `.tmp/task-2-full-pytest.txt`.

Scoped Ruff: `.venv/Scripts/python.exe -m ruff check src/az03_native/contracts.py src/az03_native/fixtures.py tests/test_az03_native_contracts.py tests/az03_native_contract_vectors.py tests/test_az03_native_runner.py` => `All checks passed!`. `git diff --check` passed.

## Final native evidence

### contracts

Nonce `0d89e3922f4e40629683a86d45ad9f9a`; actual case_count80, failed0; compiler `5.0.0.6230`, runtime `5.0.0.6283`.
Provenance `.tmp/az03-native-tests/0d89e3922f4e40629683a86d45ad9f9a/provenance.json`; complete per-source/current and per-compiled-input hashes are included there.

- summary: `d44558f4c39dc2de775e99a20babd716b556dbed7f6005b14883c10608df011d`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\0d89e3922f4e40629683a86d45ad9f9a\native_summary.json`
- journal: `25d3ae06c5338815ac0219a0332cc16be265651d6cb3a2bbfbb566db8e8c1507`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\native-journal.log`
- compile_log: `2fb9e69cf4401a79ae0460e1aacfb6679056fff8e4f224d0575768837757ea1f`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\compile.log`
- binary: `f2022dd9364dbc95a20cdb58d83d2f4ad4aa46c32be86f12b582896d8a72e212`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\compile-portable\MetaEditor64.exe`
- bootstrap_binary: `ff8229286f4ca0580a8e756e8907ecfb8e70cffdf85d0cd17011356b81bf7b6a`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\compile-portable\MQL5\Scripts\AZ03FixtureBootstrap.ex5`
- bootstrap_compile_log: `9eec438124fc7acd61a84ff846084062a4917ad308ac4b60b731f66aa3474c9f`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\0d89e3922f4e40629683a86d45ad9f9a\bootstrap-compile.log`

### smoke

Nonce `3d0f2ea0dbb043ffacc7813cdaa07109`; actual case_count1, failed0; compiler `5.0.0.6230`, runtime `5.0.0.6283`.
Provenance `.tmp/az03-native-tests/3d0f2ea0dbb043ffacc7813cdaa07109/provenance.json`; complete per-source/current and per-compiled-input hashes are included there.

- summary: `64636fb755931eef7de9508376517bd3ea343dcad91da4c1550b27a09e6fedab`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\3d0f2ea0dbb043ffacc7813cdaa07109\native_summary.json`
- journal: `2e735522478acc18f2332e14929513cce2f492569afe8e966aa062eb3cc065a6`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\native-journal.log`
- compile_log: `ab029194934beb0aa543655269ecdf6fcb99363857f31dea76cfc5ce91d26788`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\compile.log`
- binary: `a77afff87fca8898abc5d1159f8893a684695bc587a72c172cb3398e30bfb78c`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\compile-portable\MetaEditor64.exe`
- bootstrap_binary: `a9935a7cc045e71327f54ea802c5a7a448d325e69eeee18ef691cc9241aeeb0a`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\compile-portable\MQL5\Scripts\AZ03FixtureBootstrap.ex5`
- bootstrap_compile_log: `a8d452e6a7641c14bd3855289f2405194d55b5eff19c8f989afc397fdb882dd7`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\3d0f2ea0dbb043ffacc7813cdaa07109\bootstrap-compile.log`

### smoke-red

Nonce `739411968b8f4298abfd8935b7e33dc8`; actual case_count1, failed1; compiler `5.0.0.6230`, runtime `5.0.0.6283`.
Provenance `.tmp/az03-native-tests/739411968b8f4298abfd8935b7e33dc8/provenance.json`; complete per-source/current and per-compiled-input hashes are included there.

- summary: `f3b176adff316c9dff7c09dd466ea86628db28060626caa0b4ad207498484790`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\739411968b8f4298abfd8935b7e33dc8\native_summary.json`
- journal: `94768dad6c339c4ae305ae91c39da4405e4d51c3de8b1f593c60bb79d11129b8`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\native-journal.log`
- compile_log: `becdcbedcf19b9a53afeadb7687b013075585ac6255f9acba60023f96733cbf1`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\compile.log`
- binary: `ae9eacd67b03bf5ec418fbab87803b81a1004638f22194b1616e9c012f6938ab`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\compile-portable\MetaEditor64.exe`
- bootstrap_binary: `d5baa591a3ff1a2a6f60da9e14068b6587425fd4577aca50449f9518b26089e1`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\compile-portable\MQL5\Scripts\AZ03FixtureBootstrap.ex5`
- bootstrap_compile_log: `fa034b651a68bddd076770359075d5233362322f18bba9ca65806f04939f51b6`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\739411968b8f4298abfd8935b7e33dc8\bootstrap-compile.log`

## Frozen reference preservation

Frozen manifest SHA256 `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`. Every snapshot file matches the original manifest exactly. Every current file in the frozen manifest also matches except `scripts/test_az03_mql5.ps1`, whose suite/include binding extension the controller explicitly authorized. That historical snapshot runner file and manifest were not rewritten. No current strategy/reference decision file differs.

## Changed source SHA256

- `contracts/az03-native-v1.schema.json`: `124d83d9be8151332d2c078f1ac864221b4e289296c0c65ca5aaa626a2195aeb`
- `src/az03_native/contracts.py`: `971de222be29e4b4ede738f21fb1928a035a47a841239f09f285c9c2426c301c`
- `mt5/Include/AZ03/Types.mqh`: `ec3c494d58001594764da607cac20b6fd87b794ffe6aea4ba02e17a8f86fe703`
- `mt5/Include/AZ03/Wire.mqh`: `89f14efb2f3665c4311962fc68a325abe3c9384f33402d36cff342a21db5d6aa`
- `mt5/Include/AZ03/Identity.mqh`: `a356670e4d2d84b0a3a9701ce5dd8bc5e84098a68a4c65eb3ac14f0a86ae5b1b`
- `mt5/Include/AZ03/Numeric.mqh`: `8e2f34079a03059ec74d353e00aef9b0147d15a82f9414ad441b7fba782303b4`
- `mt5/Tests/AZ03/ContractCases.mqh`: `47aeceefd5a036f1940eadc0fbeac95cea1d840eb6ba19b7995821465d6105f3`
- `mt5/Tests/AZ03/ContractVectors.mqh`: `31d4b7c8fc5cd070d957591805b21cd9fa05622dd212b67d0d4a585ef0556eb7`
- `mt5/Tests/AZ03/suites.json`: `3ba5a9511075f8b0975c517ef8a5bdbf0b5bbb7b63e048b222e12bfa4da3e8ba`
- `tests/test_az03_native_contracts.py`: `75ef14d2c71898f98e2261d786977249d5ceedc78714f27416df3663ae843fd2`
- `tests/az03_native_contract_vectors.py`: `4edc7812c38f7e62acf28864b9f586042b18070cf0a3652c22299175f2950657`
- `mt5/Experts/AZ03Harness.mq5`: `e11439c00be706ed1237dd5c5fd7a52382932b906baec438e305e138d5f00904`
- `scripts/test_az03_mql5.ps1`: `fd9bb23d5faba1c697b6d41105c61f30fa7a2b36c10550928ab4ad2999a6347d`
- `src/az03_native/fixtures.py`: `e4802ffa3cc6213adca04dffb6792b7db32e5a99d38f83582fade0c6bc4d2c52`
- `tests/test_az03_native_runner.py`: `7a40500fce1390193600c597687ad3a50b63a35c61722aaf1d8dc7a4c32e1837`

## Self-review and explicit limitations

- Reviewed implementation/tests and staged-scope intent. Initial Unicode and empty-hash concerns were surfaced and resolved with explicit rejection, not substitute hashes or copied expectations. JSON fixture outputs are actual native observations. New headers are all copied, hashed, retained and required in contracts compiler include closure.
- Zero-part stable_id() (and empty joined SHA input) is unsupported: native CryptEncode rejects empty input. No frozen AZ03 identity call uses zero parts; it returns a nonempty AZError. Standard empty tuples/dicts and null parts remain supported.
- Nested Python string repr supports ASCII printable/control forms and rejects non-ASCII repr rather than guessing Python Unicode printability. Top-level UTF8 BMP strings, including Vietnamese, are tested and supported. Surrogate repr is rejected. Unlisted timezone/dataclass representations and malformed/depth-exceeding streams fail explicitly.
- Decimal arithmetic intentionally rejects coefficient/scale ranges beyond signed64/scale18. It must never be treated as successful empty data; future consumers must use checked primary helpers.
- Shortest double formatting is verified against49 frozen vectors overall, including subnormal, maximum finite, negative zero, precision/halfway-like cases,1e-5/1e-4 and1e15/1e16 thresholds. This does not claim exhaustive enumeration of every double.
- The offline schema validator implements only the keywords used by this checked-in v1 schema. It is not a general JSON Schema implementation and adds no external dependency.
- Shared structs/wire schema are boundary contracts; no future trading engine, calendar, BE, persistence, account admission or live activation behavior is implemented by this task.

## Commit

Commit: 791c1de feat: add AZ03 native contracts identity and numeric primitives. Exactly15 named Task2/necessary registration files committed; staged diff check passed. Post-commit git status is clean. Local report/evidence remain ignored and were not added to the source commit.

## Fix round 1 of 5 ? review Important 1?3

Base `791c1de`. All three Important findings were reproduced and corrected within the six Task2 contract/schema/test files listed below. The minor schema-generated-fixture coverage concern is addressed by independent literal broker/converted-bar fixtures and negative clock/lexical fixtures. No controller product fixes or additional scope changes were applied.

### Changes

1. Added standard JSON Schema allOf/if/then/else constraints to every envelope with nullable UTC: UTC basis requires a nonnull UTC timestamp, and broker basis requires null UTC. Bars additionally require both utc_open and utc_close under UTC basis, and require both to remain null under broker basis. Offline validation now enforces these schema keywords. The original explicit broker/null fixture remains valid; contradictory all-null UTC-labelled bars and partially converted/mixed broker records reject.

2. Every decimal-string schema pattern is anchored to the complete value, including an explicit absolute-end guard that rejects trailing newlines under substring-search JSON Schema engines. All wire UTC timestamp fields use a published explicit grammar before calendar parsing: four-digit nonzero year, calendar-shaped month/day, uppercase T, HH:MM:SS, optional exactly six nonzero-as-a-whole microsecond digits, and uppercase Z or +00:00. Negative-zero offsets, other offsets, arbitrary separators, lowercase forms, shortened fractions, all-zero fractional forms and trailing data reject. fromisoformat now serves calendar semantics only after the strict schema pattern succeeds. Native Wire already rejected those undeclared wire forms; new native fixtures pin that shared behavior without widening it.

3. AZPythonDatetime now explicitly rejects -00:00 before emitting identity text, with unsupported_datetime. Public AZPythonPart clears the failed output. Native result JSON records the actual accepted flag and error string. All-zero explicit identity microseconds were already rejected; a focused native regression now verifies that behavior too. The 49 frozen Python texts/hashes remain exact.

### RED evidence

Python command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_contracts.py -q *> .tmp/task-2-fix1-python-red.txt
```
Observed `25 failed, 21 passed, 1 skipped in 0.99s`, exit1. Failures include all-null/partial UTC evidence, broker declarations carrying converted timestamps, missing strict UTC schema grammar, and unanchored ID substring matches. Full raw output: `.tmp/task-2-fix1-python-red.txt`.

Native command:
```powershell
& ./scripts/test_az03_mql5.ps1 -Suite contracts -RunRoot .tmp/az03-native-tests -PrivateDemoBinding .superpowers/native-demo-binding.json *> .tmp/task-2-fix1-native-red.txt
```
Observed nonce `e5ba299fd88140e1a8b8ee0541bb2f57`, actual93 assertions/1 failure: `negative_zero_datetime_identity`. Actual result contained negative_zero_identity_accepted=true and an empty error string. Ordinary contracts still expected failed0, so the validator returned accepted=false and runner exited1. Raw runner output: `.tmp/task-2-fix1-native-red.txt`. Immutable native provenance/artifacts: `.tmp/az03-native-tests/e5ba299fd88140e1a8b8ee0541bb2f57/provenance.json`; native summary/journal/compiled sources all remain retained with artifact hashes.

An intermediate Python check after adding conditional consistency produced `1 failed, 45 passed, 1 skipped in 0.87s`: the old schema-generated structural smoke fixture nested plan.costs with time_basis=utc but utc=null. This newly invalid synthetic fixture was corrected to supply required UTC recursively. Raw intermediate output is retained at `.tmp/task-2-fix1-python-green.txt`; it is not the final GREEN evidence.

### GREEN evidence

Final focused command:
```powershell
$env:PYTHONPATH='src;tests;scripts'
$env:AZ03_NATIVE_INTEGRATION='1'
.venv/Scripts/python.exe -m pytest tests/test_az03_native_contracts.py tests/test_az03_native_runner.py -q *> .tmp/task-2-fix1-focused-green.txt
```
Observed `55 passed in 45.97s`, exit0. Raw full output: `.tmp/task-2-fix1-focused-green.txt`. This freshly invokes contracts, smoke and deliberate smoke-red; all use the unchanged strict complete current-source evidence validator. Contracts asserts actual negative_zero_identity_accepted=false/error=unsupported_datetime and still compares all frozen identity bytes/hashes plus original ticket/numeric cases.

Scoped Ruff command `.venv/Scripts/python.exe -m ruff check src/az03_native/contracts.py tests/test_az03_native_contracts.py tests/test_az03_native_runner.py *> .tmp/task-2-fix1-ruff.txt` returned `All checks passed!`, exit0. Raw output: `.tmp/task-2-fix1-ruff.txt`. `git diff --check` passed. No broad suite repeated, as instructed; the previous full-suite1977/6 result remains historical evidence.

### Fresh contracts proof

Nonce `a5b512bf1c904bd3bf63d5c137ae9682`; case_count93, failed0; compiler `5.0.0.6230`, runtime `5.0.0.6283`. Complete current-source validator independently rechecked accepted=true after the focused gate.
Provenance `.tmp/az03-native-tests/a5b512bf1c904bd3bf63d5c137ae9682/provenance.json`; every compiled input/current-source hash is included there.

- summary: `5e02863997080886a4e79df01f0958a371b2aa46ca360762e6c536c2bbf9d5b9`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\a5b512bf1c904bd3bf63d5c137ae9682\native_summary.json`
- journal: `a87dc10b2c13b1266f1e6a14b58eeda491ddd2d4ad8472b69dc1c5c08006f22d`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\a5b512bf1c904bd3bf63d5c137ae9682\native-journal.log`
- compile_log: `b3f0427ff2dc2f79b1fcb8ef78941be4a94dfe7c45ae964af5f98fa0a04eccb6`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\a5b512bf1c904bd3bf63d5c137ae9682\compile.log`
- binary: `acb5ebf7b67e3b9cedc6f0cc397017f7bc589ebe7cfe1a12b0f0e5aa8d08f61d`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\a5b512bf1c904bd3bf63d5c137ae9682\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\a5b512bf1c904bd3bf63d5c137ae9682\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\a5b512bf1c904bd3bf63d5c137ae9682\compile-portable\MetaEditor64.exe`

### Fresh smoke proof

Nonce `417fe5e344ee4f8da38336f172e96ffc`; case_count1, failed0; compiler `5.0.0.6230`, runtime `5.0.0.6283`. Complete current-source validator independently rechecked accepted=true after the focused gate.
Provenance `.tmp/az03-native-tests/417fe5e344ee4f8da38336f172e96ffc/provenance.json`; every compiled input/current-source hash is included there.

- summary: `a3be9b6aca7dc42dcb2fc41760e6b7879b01ff29bd599970ca57c82e00ca9df6`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\417fe5e344ee4f8da38336f172e96ffc\native_summary.json`
- journal: `52892ec03404080363e074ab4a85b13d48c1fdb4d2a2394a7338a4f2002de9ec`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\417fe5e344ee4f8da38336f172e96ffc\native-journal.log`
- compile_log: `6bcfeeec7de88433814f42314fd9f802b91aa4029b5c8c772c0b47149114db11`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\417fe5e344ee4f8da38336f172e96ffc\compile.log`
- binary: `476671042cee79144db078fc0a8fc0117afd77da7dc69215871ef9053bc19a9b`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\417fe5e344ee4f8da38336f172e96ffc\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\417fe5e344ee4f8da38336f172e96ffc\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\417fe5e344ee4f8da38336f172e96ffc\compile-portable\MetaEditor64.exe`

### Fresh smoke-red proof

Nonce `b7f7cb363dde4386b889a6da22114078`; case_count1, failed1; compiler `5.0.0.6230`, runtime `5.0.0.6283`. Complete current-source validator independently rechecked accepted=true after the focused gate.
Provenance `.tmp/az03-native-tests/b7f7cb363dde4386b889a6da22114078/provenance.json`; every compiled input/current-source hash is included there.

- summary: `f385cc8ab2eefa4eb32af48910c9a7a0bdf9365c51cf3681f28bffc5a83e9cf8`; `C:\Users\HaiDan\AppData\Roaming\MetaQuotes\Terminal\Common\Files\AZ03-Test\b7f7cb363dde4386b889a6da22114078\native_summary.json`
- journal: `c9734dacb73965d131bd50e0d25368674e59e08299ab9db8a845fcaf86000f93`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\b7f7cb363dde4386b889a6da22114078\native-journal.log`
- compile_log: `2a0bcdb2f71b94059cb4e896a72585397cd78510202edda4ff0b0fc8e1f0502b`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\b7f7cb363dde4386b889a6da22114078\compile.log`
- binary: `0ab96f0503595cb1954c7fbe6866fe2752cede681e4f4d349ee9130b32108c3e`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\b7f7cb363dde4386b889a6da22114078\compile-portable\MQL5\Experts\AZ03Harness.ex5`
- terminal_binary: `d29ac351c88fa15819cd3d8743060c867be5bb3a9db0c636b11310f72d57dff4`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\b7f7cb363dde4386b889a6da22114078\toolchain\terminal64.exe`
- compiler_binary: `cf2750bde55d98a1f3b4e56bcdd4f59300d0cff5caa6760985f7ef2c2cc12229`; `C:\Dev\indicators\.worktrees\az03-native\.tmp\az03-native-tests\b7f7cb363dde4386b889a6da22114078\compile-portable\MetaEditor64.exe`

### Scope, self-review and preservation

Changed files and current SHA256:

- `contracts/az03-native-v1.schema.json`: `d5e26771f9409fab0149dbf41d542dc3a389805f345d5b436db956efbe20e03a`
- `src/az03_native/contracts.py`: `0aeb8263a47abf466458cd06f23f80c0197ee42d0ea04b8b72e677b1e0a3bbba`
- `mt5/Include/AZ03/Identity.mqh`: `b379d5149330e565b41c4bb630d715959d3d4926d50586da09302e1633639509`
- `mt5/Tests/AZ03/ContractCases.mqh`: `e52966b92fcf8cee520ff7fa3422301e3f2acead5490c7470a8e5297fab55a55`
- `mt5/Tests/AZ03/suites.json`: `facfb7f8791a1ff8ad8f04b1dcd7a68c19b2a9ecce7d339e852668e5bb68f067`
- `tests/test_az03_native_contracts.py`: `e8864cd9607a323b08b1aedf889549001d9626de410704fb5b0aea2380d73cc9`

Self-review: checked both directions of clock-basis consistency, nested record validation, portable substring-search pattern semantics, exact uppercase/fraction/offset grammar, cleared failed identity outputs, actual native result observations and suite case_count93. Independent negatives directly exercise the review probes rather than deriving their expected behavior from the schema. Existing valid broker/null bars and canonical UTC +00:00/Z forms remain covered.

Frozen manifest SHA256 remains `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`. Every immutable snapshot file still matches. The sole current original-manifest mismatch remains the previously authorized runner extension from the original Task2 commit. No strategy/indicator/Pine/research/database/evaluation-account/live-order/credential changes.

Existing explicit numeric/identity unsupported-boundary concerns remain as recorded above. Clock field consistency is a representation check; it does not certify a historical broker conversion. No new unresolved concern from this fix round.

Fix round1 commit: recorded by git log as fix: enforce AZ03 native clock and lexical contracts. Exactly six scoped files committed; staged diff check passed and post-commit worktree is clean.
Commit SHA: c8a5528.
