### Spec Compliance

- Issues found. Task 4 at `10e9e0a` against `f891ed32bd478d4c57de5be4e631e67c1f75e73d` implements the requested H1/calendar/trend files and interfaces, but valid restored UTC spelling can change continuity decisions, and the new decision schema cannot represent unavailable warmup ATR. Both require fixes before this task is approved.
- Cannot verify from this diff: native feed acquisition of 100 completed H1 observations, historical broker UTC mapping, durable checkpoint encoding, and live feed/execution parity. These belong to the feed/persistence/integration work; synthetic injected parity must not certify them. `mt5/Include/AZ03/H1Context.mqh:324` accepts injected closed observations; `mt5/Include/AZ03/H1Context.mqh:349` saves the typed checkpoint only.
- Scope check: the diff contains all three requested production files, additive `Types.mqh` context/checkpoint fields, `H1Cases.mqh`, frozen exporter support, and native suite wiring. No financial strategy, Pine, database, order execution, or parameter optimization changes appear in the reviewed diff.

### Strengths

- Reference ordering and causal state are explicit: closure handling precedes ATR and zone updates, first touch consumes pending state, and original formation/ATR lineage survives in typed state (`mt5/Include/AZ03/H1Context.mqh:165`, `mt5/Include/AZ03/H1Context.mqh:256`, `mt5/Include/AZ03/Types.mqh:77`). Checked arithmetic failures roll back state and emitted decisions (`mt5/Include/AZ03/H1Context.mqh:338`).
- Calendar recognition uses actual observations and a third-occurrence threshold; EMA seeds from the first close, persists across gaps, and becomes eligible at 100 observed hours (`mt5/Include/AZ03/ObservedCalendar.mqh:25`, `mt5/Include/AZ03/Trend.mqh:5`).
- Tests drive production `CAZH1` with independent inputs, compare full context/decision/trend streams, and destroy/recreate the restart engine at midpoint (`mt5/Tests/AZ03/H1Cases.mqh:183`, `mt5/Tests/AZ03/H1Cases.mqh:189`, `mt5/Tests/AZ03/H1Cases.mqh:214`). Frozen functions supply expected outputs through an isolated interpreter and manifest-bound imports (`src/az03_native/fixtures.py:291`).

### Issues

#### Critical (Must Fix)

- None identified in this task scope.

#### Important (Should Fix)

1. `mt5/Include/AZ03/H1Context.mqh:170`: continuity compares timestamp strings after Restore preserves a valid alternate UTC spelling. `AZH1SecondUTC` explicitly accepts both `Z` and `+00:00` (`:55`); Restore validates retained bars by epoch (`:376`) and assigns them unchanged (`:394`), while Step normalizes the incoming observation to `+00:00` (`:329`). Reproduction from the existing `continuity_long` fixture: save after input index 16 with a pending qualified FVG, spell the last retained `utc_close.value` with `Z`, restore, then supply the contiguous next input. Restore accepts it, but the unequal strings enter the closure branch even though start and end epochs are identical. Calendar Observe reports this zero-duration closure as recognized; `:176` clears pending state and resets the formation segment. The next first-touch decision therefore differs from uninterrupted execution. Compare instants or normalize every restored clock used in equality checks; inspect the analogous formation-bar string comparison at `:308`. Add a native restore regression with mixed valid UTC spellings and a pending zone. Existing midpoint tests at `mt5/Tests/AZ03/H1Cases.mqh:189` only restore engine-produced normalized strings, so their passing result does not cover this case.

2. `contracts/az03-native-v1.schema.json:2492`: `h1_zone.middle_prior_atr_exact` requires a numeric string even for a rejected warmup formation whose prior ATR is unavailable. Production constructs a present formation zone but assigns its exact ATR only when `prior_atr_ready` (`mt5/Include/AZ03/H1Context.mqh:254`, `:258`); the default is the empty string (`mt5/Include/AZ03/Types.mqh:83`). The frozen oracle and native test serializer preserve this absence as null (`mt5/Tests/AZ03/H1Cases.mqh:38`). Both null and the actual empty sentinel fail the new field schema. Thus the additive decision contract cannot encode a real emitted `atr_warmup` decision without rejecting it or inventing ATR evidence. Make absence explicit and representable, preserving the distinction from a genuine zero ATR. Add a contract test using a warmup formation decision; the current schema test exercises checkpoint integers and a missing field only (`tests/test_az03_native_h1.py:86`). Focused read-only calls to the actual `_validate` function confirmed `None: expected finite string` and `"": invalid declared string` for this property using the retained oracle warmup decision.

#### Minor (Nice to Have)

- None required beyond the focused regressions above.

### Checks and Evidence

- Reviewed the entire source projection once, including production logic, schema, exporter/generator, harness/runner changes, and test assertions. Used the controller-authorized generated-payload exception for `H1ExpectedVectors.mqh`; no changed source file was reread outside the projection. Generated header structure and every literal were checked through deterministic in-memory regeneration.
- Read-only regeneration validated all 121 frozen file hashes and 17 manifest-bound imports, producing 25 fixtures and 864 observations. Generated header bytes exactly match the committed 764543-byte header, SHA256 `7a489e1123636f080a42825a2fd6447f25aff6fb48b246ec4f1940ec16c72a03`. Regenerated JSON matches retained JSON after its Windows CRLF encoding is accounted for: LF hash `29c32ba7b831b0139c5e8c0b46a067bb12baa87cb469e95f428e2de789fc9530`; retained raw hash `920dd2fd28470740a96d29cd712fe7bd20932f1c335246f3366a740340b600b9`. Filesystem output methods were intercepted; no regeneration files were written.
- Independently checked `.tmp/task4-evidence-inventory.json`: all artifact and compiled-input hashes match for all five current suites; the actual evidence validator accepts each provenance record. Retained native summaries show H1 116/0, contracts 93/0, feed 72/0, smoke 1/0, and deliberate smoke-red 1/1 assertions/failures. No native suite was rerun.
- Independently compared all 25 retained actual native context/decision/trend timelines against frozen JSON: exact discrete and evidence equality, EMA diagnostics within the declared absolute `1e-12` tolerance. The two findings concern cases outside those passing vectors.
- Read retained focused/full results: 57 passed/4 skipped, scoped Ruff clean, full retry 2017 passed/8 skipped. The report discloses the original full-run host socket failure and its isolated pass/full retry; it is not hidden as an unqualified first-run pass. No package-wide tests or financial runs were repeated.
- Named checks outside the diff: inspected frozen H1/trend/calendar functions to assess operation-order/EMA/closure parity, and the unchanged wire validator to confirm that the warmup schema incompatibility is enforced by the actual consumer. No broader codebase crawl, terminal launch, order action, or product edit occurred. The only written artifact is this requested review report.

### Assessment

**Task quality: Needs fixes.**

**Reasoning:** The frozen parity and native evidence are strong for canonical injected observations. Restore must preserve decisions across all accepted UTC spellings, and the wire contract must preserve unavailable ATR evidence before the H1 task can pass its spec and quality gates.
