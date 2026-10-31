# ROUND15 uncommitted mechanical patch review

Base: dcab4df. Reviewed current 16-file diff by source reading. No native/test execution, source changes, subagents or production actions. Guarded native suite was left undisturbed.

Verdict: no newly introduced correctness regression identified in this patch. This is a mechanical-patch review, not code-complete, native-pass or release certification.

## Compile fixes and wire preservation

- Controller.mqh:686 moves the process marker into the enclosing adoption scope so marker-after can compare it. It is assigned before successful operating adoption; pending_adoption remains false on missing checkpoint/marker/Accept failure. Guard order and journal operations are unchanged.
- OperatingClock.mqh:1235–1237 changes private counts/array offsets from long to int. These are ArraySize-derived in-memory indices (uses :1615–1643,1673–1674,1720–1745), not encoded proof sequences or wire fields. Existing retained-record bound is 1048576 (:1589), fitting int. This does not fix pre-existing unbounded replay or malformed-chain resource limits.
- ClockEvidence.mqh:322–323 uses AZBinaryDigest's actual string-output signature (BinaryIO.mqh:106–112), including its fixed SHA256(empty) branch. Assigning the already hexadecimal string replaces the invalid uchar[] call; no alternate hashing/preimage is introduced.
- ClockProducer.mqh:265–267,316,337,362,394,421 passes payloads[i].bytes to the existing uchar[] encoder. The wrapper struct and CommitBatch preimages/order are unchanged.
- Native tests rename colliding local variables, pass the existing required error argument to AZOperatingProofHeadDigest, and explicitly cast ASCII fixture codes to ushort for StringInit. No assertions removed, expected wire digests altered or guard weakened.

## Runner and count honesty

- scripts/test_az03_mql5.ps1:3 adds the three clock suites to ValidateSet. Existing compile defines at :248–250 already dispatch those suites; filesystem/production/process guards are untouched.
- tests/test_az03_native_runner.py:50–64 parametrizes the existing missing-terminal refusal test over those selectors. It verifies selectors reach prerequisite refusal; it does not pretend to compile/run the suite or establish native acceptance.
- tests/test_az03_native_activation.py:313–326 retains the 289 baseline, pins the 40 activation assertions, and accounts explicitly for three named ClockMaintenance assertions present once each (:202,205,206). Arithmetic is 289+40+3=332, matching unchanged controller registry. This is source-accounting validation, not observed runtime count.
- suites.json still has clock_producer=57 and clock_integration=48. Previously documented likely runtime discrepancies remain untouched; actual guarded native results must decide corrections. No count correction is certified by this review.

## Python/Ruff edits

clock_producer.py removes unused imports/locals, reorders imports, makes zip(strict=False) explicit, and changes datetime.timezone.utc to the identical datetime.UTC singleton. pyproject.toml requires Python >=3.12, so no supported-version regression. Existing percent-format preimages remain literal via noqa rather than being rewritten. service_contracts.py changes only wrapping/whitespace. Tests remove unused names, preserve calls with effects, reorder imports, and use the same UTC alias. No algorithm, serialization layout or digest input changes identified.

## Existing findings remain separate and open

The seven findings in clock-authority-audit.md are not fixed by this patch: service missing-authority acceptance; incomplete native initial candidate Confirm/export; unbounded Timer prefix replay; incomplete Python Confirm evidence; missing producer view restoration; lease identity contract gap; pre-existing absent-optional encoding mismatch. None should be marked resolved by a successful compile or green mechanical tests.

Review limitation: static assessment only. Root owns actual guarded native/Python execution and reports observed results. Source/config identities change with this patch and require appropriate final evidence assessment.
