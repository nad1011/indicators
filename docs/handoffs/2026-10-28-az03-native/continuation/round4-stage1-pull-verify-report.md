# ROUND4 Stage 1 — pull / verify report (pull/verify only, no implementation changes)

Date: 2026-10-29. Stage: pull and verify the ROUND3 checkpoint for the next stage
(`broker_trading_days`). No code was written, changed, pushed, or merged in this stage.
No native suites were run. No Live, no MT5 commit, no Telegram send, no orders.

## Remote head verified

- Repository: `nad1011/indicators`, branch `feature/az03-native-mql5`.
- Branch head via GitHub MCP `list_commits`: `bd34aee8c06365e4c935d9dfe1a02cb148f9efbc`,
  message "fix: verify AZ03 native Windows runtime and hand off release gaps",
  author/committer `nad1011`, dated `2026-10-29T13:09:01Z`.
- Previous head confirmed as `cb4d27f64ed9beb533c9458a7178e41a25fdfe9c` (round 2).
  This matches the task base exactly; nothing newer was on the branch at fetch time.
- Authoritative handoff source: `docs/handoffs/2026-10-28-az03-native/CONTINUE-HERE-ROUND3.md`
  and `docs/handoffs/2026-10-28-az03-native/continuation/round3-windows-results.json`
  (schema `az03-round3-windows-handoff-summary-v1`, date 2026-10-29, base `cb4d27f…`).
  Where older milestone reports disagree with that JSON, the JSON wins (as instructed);
  one such case is noted below (services `ClockEvidence.mqh` milestone hash vs JSON hash).

## Working tree

- Fresh tree: `~/workspace/az03/bd34aee/` — 246 files fetched at verification time
  (247 including this report), 3.4 MB.
- Untouched by this stage: `~/workspace/az03/d769dc3/` (round 2 tree) and
  `~/workspace/az03/HEAD/` (3edad72 snapshot). The original round 2 fetcher
  `~/workspace/az03/fetch_d769_targeted.py` was not edited; this stage used a new
  adapted copy `~/workspace/az03/fetch_bd34_targeted.py` (same ref/base updated,
  plus a scripts allowlist, a tests pattern filter, and `.superpowers` skipping).
  Fetch log: `~/workspace/az03/fetch_bd34_targeted.log`.
- Fetch method: GitHub MCP `get_file_contents` at `bd34aee…`, text files only.

### Fetched (by area)

- `docs/handoffs/2026-10-28-az03-native/` — top level plus `continuation/` in full,
  including `CONTINUE-HERE-ROUND3.md`, `round3-windows-results.json`,
  `round3-windows-progress.md`, `round3-services-fixes.md`, `round3-state-vectors.md`,
  `round3-native-observe-writer.md`, `round3-observe-fixes.md`, `round3-observe-review.md`,
  `round3-o1-review.md`, and `round3-windows-evidence/` summaries and logs
  (logs affected by Finding F2 below).
- `docs/az03-mql5-ea.md` (present — see correction C1), `AGENTS.md`, `pyproject.toml`.
- `src/az03_native/` (21 files) and `src/az03_mt5/` (18 files) in full.
- `mt5/Include/AZ03/` (42 files), `mt5/Tests/AZ03/` (27 files, minus the 4 large
  skipped vectors), `mt5/Services/AZ03Network.mq5`, `mt5/Experts/AZ03.mq5` and
  `mt5/Experts/AZ03Harness.mq5`.
- `scripts/`: exactly the 11 named scripts (`prepare_az03_native_input.py`,
  `migrate_az03_native.py`, `test_az03_mql5.ps1`, `install_az03_native.ps1`,
  `configure_az03_native_services.ps1`, `verify_az03_native_release.py`,
  `az03_native_monitor.py`, `install_az03_native_monitor.ps1`, `compare_az03_native.py`,
  `export_az03_native_reference.py`, `regenerate_az03_state_vectors.py`) plus
  `scripts/StateLockHelper.ps1`, which is also in the native closure and was fetched
  separately after the first pass (it was not in the task's named-script list).
- `tests/`: all `test_az03_native_*.py` and `test_az03_mt5_*.py` files, plus
  `tests/az03_native_state_vectors.py` (the StateVectors generator, see C2) and
  two `tests/fixtures/` JSON files reached through the `tests/` recursion
  (`az03_native_full_state_fields.json`, `az03_native_pure_checkpoint_fields.json`).

### Deliberately skipped (not in this tree)

- `docs/handoffs/2026-10-28-az03-native/continuation/round3-native-fixtures.zip`
  and `docs/handoffs/2026-10-28-az03-native/frozen-reference.zip` — binary/zip skip;
  fixture contents were NOT pulled into any production path.
- `docs/handoffs/2026-10-28-az03-native/sdd/` — directory skip per task.
- 220 other `scripts/*.py`/`*.ps1` files outside the named list, and 194 other
  `tests/*.py` files outside the `test_az03_native_*` / `test_az03_mt5_*` patterns.
- 4 native-closure vector files over the 300,000-byte cap (see Finding F1):
  `mt5/Tests/AZ03/H1ExpectedVectors.mqh` (764,543 bytes),
  `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` (691,877 bytes),
  `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` (380,961 bytes),
  `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` (484,588 bytes).
- No private binding, credentials, account journal, terminal file, or
  `.superpowers/` content was fetched, copied, or committed. No
  `.superpowers/` path was encountered in the fetched areas.

## Hash-verification result (summary)

- Native closure (`source_hashes`, 78 files): **74 MATCH, 0 MISMATCH, 4 MISSING**
  (the 4 missing are the oversize vectors in Finding F1 — skipped by the task's
  size rule, not absent from the repo).
- Native-suite summaries (8 files): **8 MATCH, 0 MISMATCH**.
- Native-suite compile logs (18 files): **0 MATCH, 18 MISMATCH** — all 18 are the
  MCP symlink-placeholder artifact described in Finding F2, not source changes.
- Cross-checks outside the JSON that also matched exactly: the StateVectors
  generator `tests/az03_native_state_vectors.py` against `round3-state-vectors.md`
  (`afbe2452…`), and `tests/fixtures/az03_native_full_state_fields.json` against the
  same report (`c4c99870…`).
- Spot checks that matched the JSON: `mt5/Include/AZ03/Controller.mqh`
  (`03559781…`), `mt5/Include/AZ03/Types.mqh` (`fd5d6a13…`),
  `mt5/Tests/AZ03/StateVectors.mqh` (`e0031894…`), `scripts/test_az03_mql5.ps1`
  (`6fe0b3c5…`), `mt5/Include/AZ03/Observe.mqh` (`ab9b9732…`),
  `mt5/Include/AZ03/ManualBE.mqh` (`67159a7d…`), `scripts/StateLockHelper.ps1`
  (`13dafc9a…`).
- Full per-file tables follow. A MISMATCH row would have been reported as a
  finding, not a pass; there are no MISMATCH rows in the native closure table.

## Native closure hash verification (SHA-256, from round3-windows-results.json `source_hashes`)

Method: SHA-256 over the exact bytes stored in this tree after the GitHub MCP text fetch. All 78 digests in the JSON are 64 hex characters, i.e. SHA-256. No file was edited after fetching.

| File | Expected SHA-256 | Actual SHA-256 | Result |
|---|---|---|---|
| `mt5/Experts/AZ03.mq5` | `6ab11be2d05a51d846a00c4c9aadb7a55edddf19bd664e9ca2819a7ba0ea8b62` | `6ab11be2d05a51d846a00c4c9aadb7a55edddf19bd664e9ca2819a7ba0ea8b62` | MATCH |
| `mt5/Experts/AZ03Harness.mq5` | `1d0a15cb26f16328216594b4fad936f61dee7ec50a826ef9f1f93a8aaaaa082a` | `1d0a15cb26f16328216594b4fad936f61dee7ec50a826ef9f1f93a8aaaaa082a` | MATCH |
| `mt5/Include/AZ03/BinaryIO.mqh` | `336cb5c1065bbebdb001e79d6a97444a7328a08b4732f73def91d9e249ed6491` | `336cb5c1065bbebdb001e79d6a97444a7328a08b4732f73def91d9e249ed6491` | MATCH |
| `mt5/Include/AZ03/Broker.mqh` | `53bd2bf09f4086b33d8f3fd058ad4de7e7ccc96996d2857b87cb613504db5051` | `53bd2bf09f4086b33d8f3fd058ad4de7e7ccc96996d2857b87cb613504db5051` | MATCH |
| `mt5/Include/AZ03/Clock.mqh` | `027310ef2cf3e15314ed9608667dea458d1ee4c158e16d229acc9eb4c3d6628a` | `027310ef2cf3e15314ed9608667dea458d1ee4c158e16d229acc9eb4c3d6628a` | MATCH |
| `mt5/Include/AZ03/Controller.mqh` | `0355978156f0be07b9c2b9c500e7d7722a819a4d01636964aeaa42c4537005e0` | `0355978156f0be07b9c2b9c500e7d7722a819a4d01636964aeaa42c4537005e0` | MATCH |
| `mt5/Include/AZ03/DailyLimits.mqh` | `ca10241110a52e80d52a8cd13d540e53e25abdaf1fb3faab76d857f9ad7d8a87` | `ca10241110a52e80d52a8cd13d540e53e25abdaf1fb3faab76d857f9ad7d8a87` | MATCH |
| `mt5/Include/AZ03/Execution.mqh` | `c9e084ddb5f8dd9a2d3545c01f6299981a58c544832e678a7a222b9ef0bb1238` | `c9e084ddb5f8dd9a2d3545c01f6299981a58c544832e678a7a222b9ef0bb1238` | MATCH |
| `mt5/Include/AZ03/Feed.mqh` | `0bbfab4b9c1873679ef58eee41f337ae4272b7f127bcd7e4c8f2d01924e20ce7` | `0bbfab4b9c1873679ef58eee41f337ae4272b7f127bcd7e4c8f2d01924e20ce7` | MATCH |
| `mt5/Include/AZ03/H1Context.mqh` | `84feae76bc1ddd7a0b30221e4b88655f46b144bbbe8abf53ef6d7e916cca150d` | `84feae76bc1ddd7a0b30221e4b88655f46b144bbbe8abf53ef6d7e916cca150d` | MATCH |
| `mt5/Include/AZ03/Identity.mqh` | `b379d5149330e565b41c4bb630d715959d3d4926d50586da09302e1633639509` | `b379d5149330e565b41c4bb630d715959d3d4926d50586da09302e1633639509` | MATCH |
| `mt5/Include/AZ03/Ifvg.mqh` | `5c1ecad1b607b3369b974900854a7a2968fa50b1744d2cd63bed586eade5aaf3` | `5c1ecad1b607b3369b974900854a7a2968fa50b1744d2cd63bed586eade5aaf3` | MATCH |
| `mt5/Include/AZ03/Journal.mqh` | `15199d72e8a538fe53334714da635e70fc8f8377f57722bc1ae4056ad05aa359` | `15199d72e8a538fe53334714da635e70fc8f8377f57722bc1ae4056ad05aa359` | MATCH |
| `mt5/Include/AZ03/Liquidity.mqh` | `14204b4d3461b49197b0b9b496562a2976cb039381b2d82c0b1d3986df2338c3` | `14204b4d3461b49197b0b9b496562a2976cb039381b2d82c0b1d3986df2338c3` | MATCH |
| `mt5/Include/AZ03/M5Protection.mqh` | `56dff3bfcc75f61d6484a076b562f521330cafde2df0638c801b326be6599d29` | `56dff3bfcc75f61d6484a076b562f521330cafde2df0638c801b326be6599d29` | MATCH |
| `mt5/Include/AZ03/Management.mqh` | `c423fb2343c6f7390b17628bca304d45b12d959008d9fed7a54784cf545772d6` | `c423fb2343c6f7390b17628bca304d45b12d959008d9fed7a54784cf545772d6` | MATCH |
| `mt5/Include/AZ03/ManualBE.mqh` | `67159a7d5b9b4415a313287f88d8a0297c5fc8c7ee301559b4dd663eb8dc0253` | `67159a7d5b9b4415a313287f88d8a0297c5fc8c7ee301559b4dd663eb8dc0253` | MATCH |
| `mt5/Include/AZ03/Migration.mqh` | `92e046abb480cbd5507143c371b13c47a1f559bb7b6c0754dff33f09436cd2f9` | `92e046abb480cbd5507143c371b13c47a1f559bb7b6c0754dff33f09436cd2f9` | MATCH |
| `mt5/Include/AZ03/Numeric.mqh` | `8e2f34079a03059ec74d353e00aef9b0147d15a82f9414ad441b7fba782303b4` | `8e2f34079a03059ec74d353e00aef9b0147d15a82f9414ad441b7fba782303b4` | MATCH |
| `mt5/Include/AZ03/Observe.mqh` | `ab9b9732fda897632489b8f577f2782ba94ff895018a4e44cc075cd066c18110` | `ab9b9732fda897632489b8f577f2782ba94ff895018a4e44cc075cd066c18110` | MATCH |
| `mt5/Include/AZ03/ObservedCalendar.mqh` | `373614a0dfd8505f27b4b5e84671077cce012674f248771b8bac591a1a86cc8f` | `373614a0dfd8505f27b4b5e84671077cce012674f248771b8bac591a1a86cc8f` | MATCH |
| `mt5/Include/AZ03/Opening.mqh` | `c92e9eb7ecf9b9cb5379422e9822100439d112e6987416b13c6c3a33bc3e57d0` | `c92e9eb7ecf9b9cb5379422e9822100439d112e6987416b13c6c3a33bc3e57d0` | MATCH |
| `mt5/Include/AZ03/OrderBlock.mqh` | `63fa7ef487c5fad8e914f0614a9c84da46cfe8c47ca8fbf4bed2fed6cf10754c` | `63fa7ef487c5fad8e914f0614a9c84da46cfe8c47ca8fbf4bed2fed6cf10754c` | MATCH |
| `mt5/Include/AZ03/Ownership.mqh` | `418b1bb27ec36235e8e3895caaee081aec39a189cc0723b3ac0b46201675b821` | `418b1bb27ec36235e8e3895caaee081aec39a189cc0723b3ac0b46201675b821` | MATCH |
| `mt5/Include/AZ03/Panel.mqh` | `63f77ad252578faf7d63913b3e42750c4908131c790bc26d6231bc97d71f929f` | `63f77ad252578faf7d63913b3e42750c4908131c790bc26d6231bc97d71f929f` | MATCH |
| `mt5/Include/AZ03/Readiness.mqh` | `a7e94f1f288edb88b1f09ff21ff6b6d0c0b4f09f529e24195a916a963405d287` | `a7e94f1f288edb88b1f09ff21ff6b6d0c0b4f09f529e24195a916a963405d287` | MATCH |
| `mt5/Include/AZ03/Regions.mqh` | `6bd38637954a8172b71594e4659baa4469420d74782ca18c1f21c4052ab27b63` | `6bd38637954a8172b71594e4659baa4469420d74782ca18c1f21c4052ab27b63` | MATCH |
| `mt5/Include/AZ03/Risk.mqh` | `e5912ab63dc1b8cb35b4b4177d1c69880896b84a8bf4ee62451857d2dd6eef88` | `e5912ab63dc1b8cb35b4b4177d1c69880896b84a8bf4ee62451857d2dd6eef88` | MATCH |
| `mt5/Include/AZ03/S04Regions.mqh` | `5d93850001ee7ee75a87b92f8b2b27a255cd5617175e189fc8c351fbe696d030` | `5d93850001ee7ee75a87b92f8b2b27a255cd5617175e189fc8c351fbe696d030` | MATCH |
| `mt5/Include/AZ03/ServiceInputs.mqh` | `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6` | `eda6b6b3145eab0c36b9a4be580afb7fa671c3f5a6a640554e86cfab1e4fb6c6` | MATCH |
| `mt5/Include/AZ03/Services/Calendar.mqh` | `739712ac5b575b9ccbd9df9df9c3cadd563281a2170b7ac8986d47dd6f5bceb5` | `739712ac5b575b9ccbd9df9df9c3cadd563281a2170b7ac8986d47dd6f5bceb5` | MATCH |
| `mt5/Include/AZ03/Services/ClockEvidence.mqh` | `d1660ab3b370f599244fdc195196f0e306928f2dce149cb17b8dd6e5bd98eca1` | `d1660ab3b370f599244fdc195196f0e306928f2dce149cb17b8dd6e5bd98eca1` | MATCH |
| `mt5/Include/AZ03/Services/Credentials.mqh` | `c64c3f41bf92001b31b38a2277d46e08654f64356ea8ce045fcc36318d6472f7` | `c64c3f41bf92001b31b38a2277d46e08654f64356ea8ce045fcc36318d6472f7` | MATCH |
| `mt5/Include/AZ03/Services/Json.mqh` | `72930a51e844fc16cc5ce9b118ef785f0886b73b51edbcf4734efcaa7d863ebb` | `72930a51e844fc16cc5ce9b118ef785f0886b73b51edbcf4734efcaa7d863ebb` | MATCH |
| `mt5/Include/AZ03/Services/Loop.mqh` | `8065b2f2e99a97705c77d5d2226893f2f433418c565c4816f0b3d7184332df07` | `8065b2f2e99a97705c77d5d2226893f2f433418c565c4816f0b3d7184332df07` | MATCH |
| `mt5/Include/AZ03/Services/Outbox.mqh` | `9e83cee3a19ca6c7e1d17ea0bb34e7b96fa2e381ea5eadca9286afa69fd7b01f` | `9e83cee3a19ca6c7e1d17ea0bb34e7b96fa2e381ea5eadca9286afa69fd7b01f` | MATCH |
| `mt5/Include/AZ03/Services/Telegram.mqh` | `895dc963d73427160517ac3c472a265f604a97d5de69cfcfe5e8efd3422cf344` | `895dc963d73427160517ac3c472a265f604a97d5de69cfcfe5e8efd3422cf344` | MATCH |
| `mt5/Include/AZ03/Services/Transport.mqh` | `c4c30a0f9644fce8a575b7e0d81c3c5d835bf479a0db7d53ac9b30d650ee771e` | `c4c30a0f9644fce8a575b7e0d81c3c5d835bf479a0db7d53ac9b30d650ee771e` | MATCH |
| `mt5/Include/AZ03/StateCodec.mqh` | `fe664ec1ff9cc5d86f6308305e0abfd01ca746cba73f0be04a4e988b30fad77c` | `fe664ec1ff9cc5d86f6308305e0abfd01ca746cba73f0be04a4e988b30fad77c` | MATCH |
| `mt5/Include/AZ03/Strategy.mqh` | `7a0d7a3cf10019782bd15475d272034559c959f1397889dfdd4ef9e4023fb16e` | `7a0d7a3cf10019782bd15475d272034559c959f1397889dfdd4ef9e4023fb16e` | MATCH |
| `mt5/Include/AZ03/Telemetry.mqh` | `178762b0f69d96eac1b74e47a482f36db7641e1198b5580e03f1ad2411c84517` | `178762b0f69d96eac1b74e47a482f36db7641e1198b5580e03f1ad2411c84517` | MATCH |
| `mt5/Include/AZ03/Trend.mqh` | `90daf4248c0b665a514d9b294116cd2e68798f8c2733c86ec0612898c3dfb571` | `90daf4248c0b665a514d9b294116cd2e68798f8c2733c86ec0612898c3dfb571` | MATCH |
| `mt5/Include/AZ03/Types.mqh` | `fd5d6a13638bb1779d80a84a6bbf4fc012a44911aa5dad832a68d102f4c637d0` | `fd5d6a13638bb1779d80a84a6bbf4fc012a44911aa5dad832a68d102f4c637d0` | MATCH |
| `mt5/Include/AZ03/Wire.mqh` | `27d85732db05780e2997a079507f94e1e9de01be8832972ff1691e6898a15cfb` | `27d85732db05780e2997a079507f94e1e9de01be8832972ff1691e6898a15cfb` | MATCH |
| `mt5/Services/AZ03Network.mq5` | `696f586eface0dce3380dca629b048e491b941ea429afb6f7a93748f1cf13637` | `696f586eface0dce3380dca629b048e491b941ea429afb6f7a93748f1cf13637` | MATCH |
| `mt5/Tests/AZ03/Assert.mqh` | `22e30ebbecc8f64cd9e9e9547fc0b30d0644b0e03fc2f508cc0dbd1974ee0e57` | `22e30ebbecc8f64cd9e9e9547fc0b30d0644b0e03fc2f508cc0dbd1974ee0e57` | MATCH |
| `mt5/Tests/AZ03/ContractCases.mqh` | `e52966b92fcf8cee520ff7fa3422301e3f2acead5490c7470a8e5297fab55a55` | `e52966b92fcf8cee520ff7fa3422301e3f2acead5490c7470a8e5297fab55a55` | MATCH |
| `mt5/Tests/AZ03/ContractVectors.mqh` | `31d4b7c8fc5cd070d957591805b21cd9fa05622dd212b67d0d4a585ef0556eb7` | `31d4b7c8fc5cd070d957591805b21cd9fa05622dd212b67d0d4a585ef0556eb7` | MATCH |
| `mt5/Tests/AZ03/ControllerCases.mqh` | `94639928acfcf1d9eba2f3b33cf9a55eb792073d8e3bbbf7fa0289cd7844b719` | `94639928acfcf1d9eba2f3b33cf9a55eb792073d8e3bbbf7fa0289cd7844b719` | MATCH |
| `mt5/Tests/AZ03/ExecutionCases.mqh` | `3b72eb63775f79acbcc632aab6ee1fba797584bc1009f426aebf668ff7bb1efb` | `3b72eb63775f79acbcc632aab6ee1fba797584bc1009f426aebf668ff7bb1efb` | MATCH |
| `mt5/Tests/AZ03/FakeBroker.mqh` | `4c90e93c7683f1f2b3bb22d8cebecea4c740f1da38ab4ada4f75d01c2ae31f47` | `4c90e93c7683f1f2b3bb22d8cebecea4c740f1da38ab4ada4f75d01c2ae31f47` | MATCH |
| `mt5/Tests/AZ03/FakeTransport.mqh` | `e518d094ccd87217c2c0e9a87cec0db5f3ea21e57b4f0f2a083c2f31f649d997` | `e518d094ccd87217c2c0e9a87cec0db5f3ea21e57b4f0f2a083c2f31f649d997` | MATCH |
| `mt5/Tests/AZ03/FeedCases.mqh` | `ed35357825e977e6f297d18c11214df74176788d3b8c0251ba6953f4c70a914d` | `ed35357825e977e6f297d18c11214df74176788d3b8c0251ba6953f4c70a914d` | MATCH |
| `mt5/Tests/AZ03/H1Cases.mqh` | `863a7e45599b5b758de9277190da757d30eecc5457a4986b4a5a9619b15deb2d` | `863a7e45599b5b758de9277190da757d30eecc5457a4986b4a5a9619b15deb2d` | MATCH |
| `mt5/Tests/AZ03/H1ExpectedVectors.mqh` | `7a489e1123636f080a42825a2fd6447f25aff6fb48b246ec4f1940ec16c72a03` | — (not in tree) | MISSING |
| `mt5/Tests/AZ03/IfvgCases.mqh` | `735125d6ce63051739b691ecefc7d63377511d0954e9c97d32e4a798b81b8d56` | `735125d6ce63051739b691ecefc7d63377511d0954e9c97d32e4a798b81b8d56` | MATCH |
| `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` | `e635722bde9999df10b0db25b40fcb59633a6b66525dd3fefe2377c5da8671fb` | — (not in tree) | MISSING |
| `mt5/Tests/AZ03/ManagementCases.mqh` | `8401f11386875c337e395c65d49df0f5620192db94336aa8f22a577cba271b59` | `8401f11386875c337e395c65d49df0f5620192db94336aa8f22a577cba271b59` | MATCH |
| `mt5/Tests/AZ03/ManagementExpectedVectors.mqh` | `c70868a0c283f5a9c9f9f5b4c82bc29c5ac05ad175be7abc24a406df76fb394d` | `c70868a0c283f5a9c9f9f5b4c82bc29c5ac05ad175be7abc24a406df76fb394d` | MATCH |
| `mt5/Tests/AZ03/MigrationCases.mqh` | `70b1d25780e2bb39b220619c7e7246b75120892e74efd8805737021191462e47` | `70b1d25780e2bb39b220619c7e7246b75120892e74efd8805737021191462e47` | MATCH |
| `mt5/Tests/AZ03/ObserveCases.mqh` | `1c0f5fa1a55873a4b43361a74f10fbeb81d90bd23fecc414fb445489c820f700` | `1c0f5fa1a55873a4b43361a74f10fbeb81d90bd23fecc414fb445489c820f700` | MATCH |
| `mt5/Tests/AZ03/OrderBlockCases.mqh` | `8807e9e74a279f97d9557d4c8e8cb8564814647a712c07c168befb26f1890d6b` | `8807e9e74a279f97d9557d4c8e8cb8564814647a712c07c168befb26f1890d6b` | MATCH |
| `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` | `bc10791fcbc6d7a6a7bb00a853b39fac51ff7ded16902143442bf243d2be6ff0` | — (not in tree) | MISSING |
| `mt5/Tests/AZ03/ReplayCases.mqh` | `c61da4d9c97e8245a1ee5570126090ed19a70a6b08c6d15dbaab2a2c9cd3ec30` | `c61da4d9c97e8245a1ee5570126090ed19a70a6b08c6d15dbaab2a2c9cd3ec30` | MATCH |
| `mt5/Tests/AZ03/ReplayCodec.mqh` | `711fcd5ea0994cf67af151d5d0b6f9a14ed403ad43ac3cad7538ddc002f54cea` | `711fcd5ea0994cf67af151d5d0b6f9a14ed403ad43ac3cad7538ddc002f54cea` | MATCH |
| `mt5/Tests/AZ03/ReplayIO.mqh` | `09b152a23a35ec27284b9a837d4b9d159d6f6a3dedfdd6a318b58da296b4cf0d` | `09b152a23a35ec27284b9a837d4b9d159d6f6a3dedfdd6a318b58da296b4cf0d` | MATCH |
| `mt5/Tests/AZ03/ReplayStream.mqh` | `5ec4e5f33060801b0070aa340f47bc8e1bfa2b94ca0c4a262698eb88f2893782` | `5ec4e5f33060801b0070aa340f47bc8e1bfa2b94ca0c4a262698eb88f2893782` | MATCH |
| `mt5/Tests/AZ03/RiskCases.mqh` | `83728bbdae8fabaa7508c655c1c722852bbbe938c96dce4c1de8caa364a32882` | `83728bbdae8fabaa7508c655c1c722852bbbe938c96dce4c1de8caa364a32882` | MATCH |
| `mt5/Tests/AZ03/ServiceCases.mqh` | `dc682f4bbc37f82b790ba1812271321a579d34eb85d4e74c8a320bcf6412b295` | `dc682f4bbc37f82b790ba1812271321a579d34eb85d4e74c8a320bcf6412b295` | MATCH |
| `mt5/Tests/AZ03/ServiceDeliveryCases.mqh` | `cf9814de0e4c37580759e1f12220795cb17dfacd9c08f00ac452ae6063ea8610` | `cf9814de0e4c37580759e1f12220795cb17dfacd9c08f00ac452ae6063ea8610` | MATCH |
| `mt5/Tests/AZ03/ServiceRuntimeCases.mqh` | `22b6f1a7e0a48132d0a6e7df5ec8065434cf5c4918ac795878f58ed3824f240e` | `22b6f1a7e0a48132d0a6e7df5ec8065434cf5c4918ac795878f58ed3824f240e` | MATCH |
| `mt5/Tests/AZ03/StateCases.mqh` | `21f806ce5fee1b688eb7f5baec0c1b5e0dfdf4078d8ae0c8d8ea879c0a42bb9f` | `21f806ce5fee1b688eb7f5baec0c1b5e0dfdf4078d8ae0c8d8ea879c0a42bb9f` | MATCH |
| `mt5/Tests/AZ03/StateVectors.mqh` | `e0031894fa1c7e0ffa7e2bc5e1c6e5d93e9a1979d300952b4c76c45ed0fa25a9` | `e0031894fa1c7e0ffa7e2bc5e1c6e5d93e9a1979d300952b4c76c45ed0fa25a9` | MATCH |
| `mt5/Tests/AZ03/StrategyCases.mqh` | `d039733fb8a982cd618cc75f622aa79809c6d585e4fe4cee888b61846299bc5e` | `d039733fb8a982cd618cc75f622aa79809c6d585e4fe4cee888b61846299bc5e` | MATCH |
| `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` | `3211cd76cb47f2100973f5bd7b250f5149e82e4ff6de9a9c9744ff5ca4088e18` | — (not in tree) | MISSING |
| `mt5/Tests/AZ03/suites.json` | `473b555541436106550d188345110e89d45924342c8b6b6557a82b808ca77ce6` | `473b555541436106550d188345110e89d45924342c8b6b6557a82b808ca77ce6` | MATCH |
| `scripts/StateLockHelper.ps1` | `13dafc9aa9657233784b995f12981d86f336efd5e902ccbe81f87baf1b59297c` | `13dafc9aa9657233784b995f12981d86f336efd5e902ccbe81f87baf1b59297c` | MATCH |
| `scripts/test_az03_mql5.ps1` | `6fe0b3c53268c45530fe6904ae66396411f075060385725d42705908ffceaa3b` | `6fe0b3c53268c45530fe6904ae66396411f075060385725d42705908ffceaa3b` | MATCH |

**Closure totals: 74 MATCH, 0 MISMATCH, 4 MISSING, of 78 listed.**

## Native-suite summaries and compile logs (secondary check, same JSON)

Summaries are real committed files; compile logs are committed symlinks whose targets are not in the repo, so the GitHub MCP returns an error placeholder instead of log bytes (see Finding F2).

| Suite | Item | Expected SHA-256 | Actual SHA-256 | Result |
|---|---|---|---|---|
| services | summary `round3-windows-evidence/services-native-summary.json` | `0f8b12150534a573256a1b807743b63c393558d002bf4b8fb57f0e61feaa1e9f` | `0f8b12150534a573256a1b807743b63c393558d002bf4b8fb57f0e61feaa1e9f` | MATCH |
| services | log:compile_log `round3-windows-evidence/services-compile_log.txt` | `9fd3eb5050ec2f0695da692374ac8f62e34e3419be44c5ccfa0212174f82ba0d` | `e6a60b12655d8f9b25752a6ff5392c4e966b6097a99218a937fb8738f7a5b841` | MISMATCH (symlink placeholder) |
| services | log:service_compile_log `round3-windows-evidence/services-service_compile_log.txt` | `061743aa85919b3920f8ae1ff86ae5294dd8e17fff5a711e323f9c59e0bd45eb` | `6ef149a7f07b19083872ab4f0c33daad68c3d602079df8b11f343e1de1c29648` | MISMATCH (symlink placeholder) |
| services | log:bootstrap_compile_log `round3-windows-evidence/services-bootstrap_compile_log.txt` | `3bbb0f10d1acffc540a64b4b0cecdcacbaafe9d8ddda27fdcf718745956c4a23` | `46077cdf7f01fa66d2de963b5ec25d33815a35d3fca613f2c245df4b19ad2c0a` | MISMATCH (symlink placeholder) |
| migration | summary `round3-windows-evidence/migration-native-summary.json` | `f3f573ce723d8542f4b5fd789192485dd5c4af16d03d8bf32f60be4041c58420` | `f3f573ce723d8542f4b5fd789192485dd5c4af16d03d8bf32f60be4041c58420` | MATCH |
| migration | log:compile_log `round3-windows-evidence/migration-compile_log.txt` | `265c55b5a02bdfc97f9f659323a4e8a8dff642eab341d8f30a42ac68bfd330be` | `1af96c7f2d6d9fae64a0e803b26174ef5a89d97ac5d6d8e4a725bbaabf81a619` | MISMATCH (symlink placeholder) |
| migration | log:bootstrap_compile_log `round3-windows-evidence/migration-bootstrap_compile_log.txt` | `a25e35622f7edd369c1593893c909d5720664823ffd4710232151b1ef07453cf` | `ad4d27b04cc14910817af4ff108e343e38c04838e349e385d2db83c59fb9f140` | MISMATCH (symlink placeholder) |
| observe | summary `round3-windows-evidence/observe-native-summary.json` | `746a7b1de5cdc7009f2bb663dcad778b72faf0843694a8c02bee6220d8bdc620` | `746a7b1de5cdc7009f2bb663dcad778b72faf0843694a8c02bee6220d8bdc620` | MATCH |
| observe | log:compile_log `round3-windows-evidence/observe-compile_log.txt` | `fdb27ad37dee81c8a5ea07a1f43e7294ea1ae64ceccd3286d456499dee9b5547` | `b73206e0d65bc455bdae33daeee150e5e981b34eb120e0307cf6e67052051909` | MISMATCH (symlink placeholder) |
| observe | log:bootstrap_compile_log `round3-windows-evidence/observe-bootstrap_compile_log.txt` | `421566943db4b2517f152b0ddad31c935400ef98bdc11d02d50615b0bba9ab59` | `382a9eb624bcf58fa22bf8628f4a89c0bb2922c6127989cddd65d63c8c1376ac` | MISMATCH (symlink placeholder) |
| state | summary `round3-windows-evidence/state-native-summary.json` | `3eb22eb9e1c6ce48c07534b407c3c78d78aa65bcede05314c36fc07b3cbac909` | `3eb22eb9e1c6ce48c07534b407c3c78d78aa65bcede05314c36fc07b3cbac909` | MATCH |
| state | log:compile_log `round3-windows-evidence/state-compile_log.txt` | `e3cf782695acc4cdfc48bba1424b6e5787e06739057f01b97ed823a6d7665d31` | `52943902d25db55b68e97cdfbed53e18a3a85b9fe0f6b1b389b6b9968ab47d81` | MISMATCH (symlink placeholder) |
| state | log:bootstrap_compile_log `round3-windows-evidence/state-bootstrap_compile_log.txt` | `eb15046df4989f25ae2e979b85e2135ccdc5089f2c5966128a8f61c2e9ca5a4e` | `a23ea0fdc745c0d56ff3e0a4275d50a50a898d936f48a2da14a4450b3527395f` | MISMATCH (symlink placeholder) |
| execution | summary `round3-windows-evidence/execution-native-summary.json` | `08882568ebdc674d9e7ac980debd90cdd8afe126320e77d065c7c8ecba9844f7` | `08882568ebdc674d9e7ac980debd90cdd8afe126320e77d065c7c8ecba9844f7` | MATCH |
| execution | log:compile_log `round3-windows-evidence/execution-compile_log.txt` | `0061525317d4fdb25cae3b38ff5b279c9d3d253178ecd71f93267cebe5a2efee` | `5f227863c46c8e94dfa6cda7a93e361aa3eff2d79f8bc746698f3d50c73dbe33` | MISMATCH (symlink placeholder) |
| execution | log:bootstrap_compile_log `round3-windows-evidence/execution-bootstrap_compile_log.txt` | `5f3575397fc23a37d418c30709d66917e275fe45c2d19ef28c5e2eb60eadca65` | `0361de95a324ed68f193ac43bf651d8f1b537b6063daa94baefbdf1723458a03` | MISMATCH (symlink placeholder) |
| management | summary `round3-windows-evidence/management-native-summary.json` | `45d1669bd881a4a867215c1a7992058609c691ad68b629e3081800d1f7c270c0` | `45d1669bd881a4a867215c1a7992058609c691ad68b629e3081800d1f7c270c0` | MATCH |
| management | log:compile_log `round3-windows-evidence/management-compile_log.txt` | `eab39e8dd04f1edaeed7e2ca6d1abe914a489bfee329832f768b4d7a080c9cdb` | `89e7201f858dd1649f582fb9a0b564dbf2a48aeaf28d82967a9664bb81540fcf` | MISMATCH (symlink placeholder) |
| management | log:bootstrap_compile_log `round3-windows-evidence/management-bootstrap_compile_log.txt` | `4af8893284ca11c52d24b2d1fa04b6f198f114ea52371549a3bfb0af75a74660` | `dc906650a7d5e02aabbf37d625ac59b8ecec7d042d28f3880b1e95a5ef4e497c` | MISMATCH (symlink placeholder) |
| controller | summary `round3-windows-evidence/controller-native-summary.json` | `1446a24f0e84d5109d1477f5cd89d11d458b76c22beef48c64d05e7a82143f0f` | `1446a24f0e84d5109d1477f5cd89d11d458b76c22beef48c64d05e7a82143f0f` | MATCH |
| controller | log:compile_log `round3-windows-evidence/controller-compile_log.txt` | `723077bf293f9e5842e2a242df615115b0193541f5eae01b2cf2fd40be6e82b5` | `0f12a118dbe92f2596dea976450643a6313b37d6ad6bcde8486ad5a19d80f6d4` | MISMATCH (symlink placeholder) |
| controller | log:ea_compile_log `round3-windows-evidence/controller-ea_compile_log.txt` | `5b9f754d9c96f4aa5b448629d55a2a26137b5c53194dedf30374ee5f1f60c34f` | `f58e45d86d745a9b31679386e1cc8500d1cce6f05b67ad9247e7ae17346ce7ef` | MISMATCH (symlink placeholder) |
| controller | log:bootstrap_compile_log `round3-windows-evidence/controller-bootstrap_compile_log.txt` | `769e986ca63532373eed551250b8f69b0de44dffb70dbd8aff3ae3834f1d40e7` | `3e20851d79c148a866b8cf85d650da7764dbba36aa569643d2d12ff787b8f25f` | MISMATCH (symlink placeholder) |
| execution_tester | summary `round3-windows-evidence/execution_tester-native-summary.json` | `130c486c0273a09d5467006b34b40723cce485ee03d611a8f8cd7d22ccb58f47` | `130c486c0273a09d5467006b34b40723cce485ee03d611a8f8cd7d22ccb58f47` | MATCH |
| execution_tester | log:compile_log `round3-windows-evidence/execution_tester-compile_log.txt` | `c467be0f57574cf2bbbd9b202e427068609dfa76a5c1b89cbc914bef6dc2da43` | `f460e886b9ae3692a1af90719bce97316ee6a11f18f68f5b927ed9595f3be44b` | MISMATCH (symlink placeholder) |
| execution_tester | log:bootstrap_compile_log `round3-windows-evidence/execution_tester-bootstrap_compile_log.txt` | `1c38d7afddde4a27433d5ed4d92107c680e67773e58e010793c9e246c32e336c` | `42a36b29fd5fc59de7cc377b9141246d5caa8ec59dd76de3be33a5c56d82bdb4` | MISMATCH (symlink placeholder) |

## Findings

### F1 — BLOCKING for full closure proof: 4 oversize vector files unverified in this tree

The following native-closure files are missing from this tree only because the
task's fetch rule skips files over 300,000 bytes. They are present in the repo
(the directory listing reported their sizes); their digests were NOT verified here:

| File | Repo size (bytes) | Expected SHA-256 |
|---|---|---|
| `mt5/Tests/AZ03/H1ExpectedVectors.mqh` | 764,543 | `7a489e1123636f080a42825a2fd6447f25aff6fb48b246ec4f1940ec16c72a03` |
| `mt5/Tests/AZ03/IfvgExpectedVectors.mqh` | 691,877 | `e635722bde9999df10b0db25b40fcb59633a6b66525dd3fefe2377c5da8671fb` |
| `mt5/Tests/AZ03/OrderBlockExpectedVectors.mqh` | 380,961 | `bc10791fcbc6d7a6a7bb00a853b39fac51ff7ded16902143442bf243d2be6ff0` |
| `mt5/Tests/AZ03/StrategyExpectedVectors.mqh` | 484,588 | `3211cd76cb47f2100973f5bd7b250f5149e82e4ff6de9a9c9744ff5ca4088e18` |

Next stage must verify these four by a method outside this stage's size cap
(e.g. a git checkout or raw blob read) before claiming the closure is fully
verified. Until then the honest statement is: 74 of 78 closure files verified,
0 mismatched, 4 unverified-by-size-rule. Note that the H1 export test
(`tests/test_az03_native_h1.py`) reads `H1ExpectedVectors.mqh` directly, so it
cannot run completely on this tree as fetched.

### F2 — NOT a source failure: committed compile logs are dangling symlinks

All 18 `round3-windows-evidence/*compile_log.txt` files fetched via MCP contain
only the placeholder text `failed to inspect repository file: blob "<40-hex>"
is not a valid internal symbolic link target` (one distinct blob id per file).
That means those committed paths are symlinks whose targets are not resolvable
inside the repo (consistent with targets under a local `.tmp/` directory that was
never committed). Consequences:

- Their recorded SHA-256 values in `round3-windows-results.json` cannot be
  reproduced through the GitHub MCP text fetch, and the 18 log MISMATCH rows
  above are this retrieval artifact, not evidence that the Windows logs changed.
- The "compile 0 errors / 0 warnings" claim therefore cannot be re-checked from
  the committed evidence logs by this method; the 8 native summaries (which are
  real files) did verify exactly. Full native provenance remains, per the ROUND3
  handoff itself, local-only under `.tmp/round3-final2-*/` on the Windows machine
  and is not portable evidence for a release certificate.
- Next stage: if compile-log re-checking is needed, obtain the logs from the
  Windows machine or resolve the symlinks from a real git checkout; do not treat
  the placeholder bytes as log content.

### F3 — Milestone hash superseded (informational, not a mismatch)

`round3-services-fixes.md` lists an older milestone SHA-256 for
`mt5/Include/AZ03/Services/ClockEvidence.mqh` (`b977c36e…`). The authoritative
`round3-windows-results.json` lists `d1660ab3…`, and this tree's file hashes to
`d1660ab3…` — MATCH against the JSON. The milestone table is historical; the
JSON wins, as instructed.

## Round 3 corrections confirmed in this tree (no Windows work redone)

- **C1 — `docs/az03-mql5-ea.md` exists.** Present in the tree (15,049 chars).
  It describes the Task 13 EA as an Observe runtime with production in effective
  Observe and no trusted cutover/release producer. The round 2 claim that this
  file did not exist is wrong and is not repeated here.
- **C2 — StateVectors generator exists in the tree.** `tests/az03_native_state_vectors.py`
  is present and hashes exactly to the value in `round3-state-vectors.md`
  (`afbe2452b153b7416dd31816e73fde03161928be711eba4138856ef4e3e80ac7`).
  The round 2 "generator missing" claim is wrong; the report attributes the
  earlier Linux import failure to environment/snapshot causes. The regenerated
  `mt5/Tests/AZ03/StateVectors.mqh` also matches the JSON closure (`e0031894…`).
  `scripts/regenerate_az03_state_vectors.py` is present as the thin invocation
  wrapper described in that report.
- **C3 — O1 review is INFORMATIONAL only, and the increment was not moved.**
  `round3-o1-review.md` dispositions O1 as informational: the receipt proves
  durable reconciliation, not that every post-commit action succeeded. In this
  tree's `mt5/Include/AZ03/Execution.mqh` (hash-matched to the frozen closure),
  the volatile receipt advance `m_reconciliation_sequence++` still sits after the
  durable `Commit` and before the later `Unresolved()` / `Rebind()` /
  `SubmitAmend()` work, with the comment "Volatile receipt progress is separate
  from later readiness/target work." Moving it to the end would break the
  late-readiness recovery contract asserted in `ControllerCases.mqh:597–600`
  (per the review). No change was made here.
- **C4 — Native Observe writer exists in MT5.** `mt5/Include/AZ03/Observe.mqh`
  is present and hash-matches the JSON closure (`ab9b9732…`). It writes
  `manifest.json` / `manifest.commit.json` / `records.jsonl` plus the archived
  `migration.receipt.json` / `migration.receipt.commit.json`, as described in
  `round3-native-observe-writer.md`. This is writer code, not genuine forward
  observation: the ROUND3 handoff states the synthetic fixture chain correctly
  fails real coverage requirements.
- **C5 — Manual-BE ownership wrapper is exactly one import + one guard.**
  In `tests/test_az03_native_h1.py` (for `src/az03_mt5/manual_be.py` only), the
  test asserts `current.count(overlay) == current.count(wrapper) == 1`, where
  overlay is `from .ownership import python_write_guard` and wrapper is
  `with python_write_guard(self.home):`. After stripping exactly that import
  and dedenting the guarded block, the test still requires the full frozen
  SHA-256 of the remaining bytes. The wrapper count was verified by reading
  the test; nothing was changed. (The wrapper overlay itself lives in
  `src/az03_mt5/manual_be.py`, which is in this tree as part of `src/az03_mt5/`.)

## Tests in this stage: none run (stated plainly)

- No native suites were run: this Linux VM has no PowerShell and no MT5/MetaEditor.
  No skipped native test is marked PASS anywhere in this report.
- One Python import sanity check was attempted with `PYTHONDONTWRITEBYTECODE=1`
  (so the tree was not modified; no `__pycache__` was created):
  `import az03_native.observe` failed with `ModuleNotFoundError: No module named
  'cryptography'`. Round 3 notes record `cryptography` (50.0.2) installed in the
  Windows venv; it is absent in this VM. This is an environment gap, not a tree
  defect, and nothing was installed to work around it in this pull/verify stage.
  No pytest, lint, or other test run was performed.

## What the next stage (broker_trading_days) builds on

- Starting point: this verified tree at `bd34aee…` (74/78 closure files
  hash-verified, 0 mismatched; F1's 4 oversize vectors still to verify by another
  method). Any edit to a native closure file invalidates the ROUND3 proofs for
  that file — the next stage must re-freeze and re-verify before claiming coverage.
- The gate itself: `round3-windows-results.json` lists `broker_trading_days
  producer/adapter` first among pending items, and `CONTINUE-HERE-ROUND3.md`
  step 2 makes it the next implementation item. Current code state confirmed here:
  - `src/az03_native/certificate.py` lists `broker_trading_days` among pending
    gates with the description "bound native broker/symbol trading-day/session
    evidence producer …" (i.e. intentionally pending, not implemented).
  - `src/az03_native/observe.py` notes that `broker_trading_days` gates remain
    pending even if raw calendar coverage passes.
  - `round3-observe-fixes.md` records the contract: a calendar-day heartbeat does
    NOT prove a broker trading day; Mon–Fri/holiday must not be guessed; a caller
    Boolean/list (`{"verified": true, "trading_days": [...]}`) must NOT pass the
    gate. Raw diagnostics keep `covered_calendar_days` /
    `covered_calendar_day_count` as calendar-day values only, with `complete_day_*`
    as compatibility aliases for calendar days, not trading-day certification.
- Required shape (from the ROUND3 handoff, not invented here): a native bounded
  broker/symbol/session evidence producer plus a verification adapter. The
  producer must supply bounded, broker-observed session evidence; the adapter
  must verify it rather than trusting caller assertions.
- Still pending after that (unchanged from ROUND3): production activation
  evidence integration, operator `committed_native` (user action in MT5 only),
  genuine same-broker two full trading days + rollover + accepted setup, production
  monitor/installation, trusted final review and whole-branch independent review,
  and a real Telegram test only with separate permission.
- Fixed parameters unchanged: TP 2.25R; structural SL buffer
  max(tick, 0.25 original ATR); price risk near/not over planned 100 USD at entry
  quote with fees/swap/slippage separate; regional one-fill/new-structure locks;
  liquidity BE only after a separate earlier close >1R then sweep/rejection over
  6 contiguous candles with body >= 0.25 original ATR; manual orders only with
  explicit consent and SLTP only, preserving TP/volume.

## Stage status (plain statements)

- This stage is pull/verify only. No implementation, push, PR, merge, Live
  enablement, MT5 migration commit, cutover, Telegram send, or evaluation order
  was performed or authorized by this stage.
- Release certification is still pending.
- Live stays disabled.
