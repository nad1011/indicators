### Spec Compliance

- Issues found. Task 2 files/interfaces, frozen identity vectors, native SHA256, checked decimal primitives, native registration and evidence closure are implemented. Three contract strictness issues below prevent approval.
- Cannot verify from this task: future trading/admission/BE behavior, account operation and live activation. These are later tasks; no claim of their implementation is warranted. The focused `22 passed in 48.51s` and initial Python RED counts are report-only console observations; their raw console output was not supplied. The retained fresh native invocations and full-suite output are independently inspectable.

### Strengths

- `mt5/Include/AZ03/Identity.mqh:222` and `:230`: identity serialization is separate from JSON, recursive tuple/dictionary/dataclass forms preserve insertion/field order, and hashing uses native SHA256 over the actual UTF8 pipe-joined text. `mt5/Tests/AZ03/ContractCases.mqh:17` computes serializer/hash observations before comparison; it does not copy expected outputs into results.
- `tests/az03_native_contract_vectors.py:15`: expectations are regenerated in a separate process from hash-verified immutable Python snapshot files. All 49 final native texts and IDs exactly match independently regenerated frozen results, including all eight declared rule classes and both protection modes. The snapshot manifest hash is `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`; all snapshot files match it. The sole current-file mismatch is the explicitly authorized runner.
- `mt5/Include/AZ03/Numeric.mqh:64` and `:80`: checked comparisons/rounding align decimal coefficients, check arithmetic overflow and propagate AZError; compatibility wrappers disclose their failure behavior. Native observations confirm exact/just-below crossing `[true,false]`, upward `100.01` and downward `100.0`. Negative outward rounding, overflow, invalid tick/sign and scale limits have native assertions.
- `mt5/Include/AZ03/Types.mqh:8`: explicit optional presence bits avoid substituting zero evidence for absence. State holds arrays of positions, consumed regions, attempts and intents, and has no numeric position limit. `tests/test_az03_native_contracts.py:56` exercises all 16 schema record kinds and a 20-position state.
- `src/az03_native/fixtures.py:96`: compiler include closure requires bound inputs and rejects an unbound rehashed include; the same complete current-source validation covers smoke and deliberate RED. The runner/suite/harness extensions are necessary shared-contract registration, within the controller's authorized scope.

### Issues

#### Critical (Must Fix)

- None found.

#### Important (Should Fix)

1. `contracts/az03-native-v1.schema.json:312` and `:323`: UTC labels do not require UTC evidence. A bar with `time_basis="utc"`, `utc=null`, `utc_open=null`, `utc_close=null` and only server epochs passes `validate_record`. This contradicts the shared contract that unknown broker epochs retain `time_basis="broker"` and permits unresolved broker-clock data to enter persisted records under a UTC declaration. Add explicit consistency rules for UTC/broker basis and available converted timestamps, in both the published schema and offline validator. Cover the contradictory bar as a negative fixture while retaining the existing valid broker/null case. Direct read-only probe confirmed acceptance.

2. `contracts/az03-native-v1.schema.json:83` and `src/az03_native/contracts.py:49`: the published schema and Python/native validation disagree on lexical validity. JSON Schema `pattern` searches a substring, so the unanchored `[0-9]+` accepts login `wrong123account`, unlike Python `re.fullmatch` and native `AZDigits`. Separately, `src/az03_native/contracts.py:51` uses permissive `datetime.fromisoformat`; event UTC `2026-01-01X00:00:00+00:00` passes even though it violates the schema date-time form and native datetime syntax. Anchor decimal-string patterns everywhere and enforce an explicit shared UTC timestamp grammar before parsing; represent the same grammar/UTC restriction in the portable schema. Add parity rejection cases. Direct read-only probes confirmed both mismatches.

3. `mt5/Include/AZ03/Identity.mqh:153`: datetime identity accepts a noncanonical zero-offset representation and emits bytes Python cannot produce for that datetime. For token value `2026-01-02T00:00:00-00:00`, the top-level branch copies `-00:00` into the identity text, while Python's zero-offset datetime string is `2026-01-02 00:00:00+00:00`. The range/syntax checks accept the input, so it returns success and a different hash instead of rejecting the undeclared representation. Reject negative-zero offset tokens, or normalize them according to an explicitly declared Python conversion contract. Add an exact text/hash or explicit-error native fixture. This follows directly from the accepted offset checks and copy branch; no additional terminal run was performed.

#### Minor (Nice to Have)

- `tests/test_az03_native_contracts.py:56`: the all-record sample generator derives valid examples from the schema itself. Useful as a structural smoke check, but it cannot expose inconsistent clock declarations or schema/native grammar drift; the concrete negative cases above should be independent fixtures.

### Evidence and scope checks

- Read the supplied complete diff once in sequential chunks. Only changed source reread: `src/az03_native/fixtures.py:211` through the end of `validate_native_evidence`, because the diff cut off this function before the bootstrap checks/return/exception handler.
- Named outside-diff risks checked: manually enumerated rule coverage/zero-part reachability against frozen strategy composition and relevant rule call sites; Decimal comparison/rounding semantics against frozen reference helper definitions; claimed native evidence against retained provenance/artifacts; preservation of frozen reference bytes against its manifest. No suite rerun, terminal launch, account API, credentials, source edit, cleanup or agent delegation occurred.
- Final native contracts nonce `0d89e3922f4e40629683a86d45ad9f9a`: case_count80, failed0, compiler6230/runtime6283; all retained artifact/compiled-input hashes match, clean compiler log, current full evidence validator accepts.
- Fresh smoke nonce `3d0f2ea0dbb043ffacc7813cdaa07109`: 1/0; deliberate smoke-red nonce `739411968b8f4298abfd8935b7e33dc8`: 1/1. All retained hashes match; both pass complete current-source evidence validation with their declared expected failure counts.
- Historical ordinary contracts RED nonces `8c8746e7993c45018770cd9824497a2f`, `c8cbd725895d48a0a57f2fbcf6fcaf3c`, `2efef46a2db14059bc004a6a9bb846f0`: retained counts54/46,80/5,80/1; retained artifacts match their hashes; current validator rejects each. They are not promoted to accepted contracts results.
- `.tmp/task-2-full-pytest.txt` ends `1977 passed, 6 skipped in 42.06s`. No full suite was rerun.
- Zero-part/empty-hash IDs and non-ASCII nested repr remain explicit errors rather than substitute identities. These disclosed limits do not block the frozen demonstrated AZ03 forms. Signed64/scale18 arithmetic limits likewise fail explicitly and are acceptable within the checked-helper contract; future consumers must propagate checked failures.

### Assessment

- Spec compliance: Issues found; needs fixes.
- Task quality: Needs fixes.
- Reasoning: Native observations, immutable-reference comparison and proof retention are strong and the authorized scope is preserved. The wire/schema clock and grammar gaps, plus the accepted noncanonical datetime identity, need focused corrections before these boundary contracts are trusted by later tasks.
