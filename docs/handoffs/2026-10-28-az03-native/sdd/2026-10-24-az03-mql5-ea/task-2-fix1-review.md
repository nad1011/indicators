### Finding Verdicts

- **UTC labels accepted missing converted timestamps — ADDRESSED.** `contracts/az03-native-v1.schema.json:428` now uses allOf/if/then/else: UTC bars require nonnull UTC envelope/open/close timestamps; broker bars require null converted timestamps. Corresponding constraints cover the other nullable envelopes. `src/az03_native/contracts.py:15` evaluates allOf and the selected conditional branch, then continues ordinary record validation. `tests/test_az03_native_contracts.py:50` supplies independent literal contradictions, including missing/partial converted evidence and broker labels carrying converted timestamps. Existing valid broker/null and converted UTC records remain covered.
- **Schema, Python and native lexical rules disagreed — ADDRESSED.** `contracts/az03-native-v1.schema.json:83` anchors decimal strings, including an absolute-end guard against final-newline matches under substring-search engines. Every timestamp declaration now carries the same explicit UTC lexical pattern, e.g. event UTC at `contracts/az03-native-v1.schema.json:270`. `src/az03_native/contracts.py:60` applies the schema pattern before calendar parsing. Independent malformed-separator, offset, fraction, newline and decimal-ID cases assert both schema-pattern rejection and validator rejection. `mt5/Tests/AZ03/ContractCases.mqh:88` pins the corresponding actual native wire behavior and valid six-digit microseconds.
- **Negative-zero datetime offset produced non-Python identity bytes — ADDRESSED.** `mt5/Include/AZ03/Identity.mqh:130` explicitly returns unsupported_datetime for -00:00. `mt5/Tests/AZ03/ContractCases.mqh:47` verifies failure, cleared output and the error code; the result JSON carries the actual accepted/error observations. Retained native RED observes accepted=true/error=""; retained GREEN observes accepted=false/error="unsupported_datetime". The adjacent all-zero explicit microsecond regression at `mt5/Tests/AZ03/ContractCases.mqh:52` also rejects; its behavior was already present and the fix does not widen accepted identity forms.
- **Schema-derived examples lacked independent negative fixtures — ADDRESSED.** `tests/test_az03_native_contracts.py:30` adds a literal broker-bar fixture, valid converted counterpart and direct contradictory-record cases. Independent UTC/digit lexical fixtures assert expected rejection without deriving expected behavior from the schema. The existing generated all-record structural smoke remains and now supplies required UTC recursively for nested records.

### New Breakage in the Fix Diff

- None found. Conditional constraints inspect only declared fields, the offline validator selects the same then/else branch, and parent validation still enforces required fields/enums/additional-property restrictions. The shared UTC grammar permits Z/+00:00 and canonical nonzero six-digit microseconds while rejecting the native-unsupported forms. Six scoped files changed; no trading/reference behavior was changed by this fix.

### Evidence Checks

- Read the supplied fix diff once, in two sequential chunks. No changed-source reread, suite rerun, terminal launch, account API, credentials, cleanup, source mutation or subagent dispatch occurred. Only this requested report was written.
- `.tmp/task-2-fix1-python-red.txt` retains 25 failed, 21 passed, 1 skipped in 0.99s with failures covering the original clock/grammar defects. `.tmp/task-2-fix1-native-red.txt` retains accepted=false.
- `.tmp/task-2-fix1-focused-green.txt:2` records 55 passed in 45.97s with no warning output. `.tmp/task-2-fix1-ruff.txt:1` records All checks passed. No broad suite was repeated or inferred to have rerun.
- Native RED nonce e5ba299fd88140e1a8b8ee0541bb2f57 retains 93/1 and the formerly successful negative-zero identity. Retained artifact/compiled-input hashes match; current evidence validation rejects it.
- Native GREEN nonce a5b512bf1c904bd3bf63d5c137ae9682 retains 93/0, compiler 6230/runtime 6283 and the corrected actual identity rejection. All retained artifact/compiled-input hashes match, and complete current-source evidence validation accepts. All 49 observed identity texts and IDs match independently regenerated frozen vectors.
- Smoke nonce 417fe5e344ee4f8da38336f172e96ffc retains 1/0; deliberate smoke-red nonce b7f7cb363dde4386b889a6da22114078 retains 1/1. Retained artifact/compiled-input hashes match and both pass complete current-source validation with their declared expected failure counts.

### Out-of-Scope Observations

- None.

### Verdict

- **Fix round:** All findings addressed, no new Critical/Important breakage.
- **Spec compliance:** Approved within Task 2 scope and the previously disclosed explicit unsupported boundaries.
- **Task quality:** Approved.

