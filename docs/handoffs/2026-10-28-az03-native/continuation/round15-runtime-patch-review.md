# ROUND15 runtime patch review

Read-only review of additional uncommitted changes relative to prior patch-review.md, with dcab4df as repository base. No native or Python tests run by reviewer; integration02 was left undisturbed. Root-reported runner25pass3skip and earlier fullPython2871pass22skip are reported context only, not independently verified here.

Verdict: no new production regression identified. Fixture changes correct contract setup/expectations rather than relaxing production guards. Native acceptance remains root-owned and pending actual results; seven authority/replay findings remain open.

## Legitimate corrections

- ClockIntegrationCases.mqh:188–190 now binds historical map and policy to the actual controller fixture binding before hashing the map; :212 also binds lineage coverage/head. This supplies inputs that existing Controller policy authorizability already requires. No production binding validation changed.
- Integration setup records Configure success, gates downstream polling/head access on established configuration/lease and preserves the explicit Configure, pair and poll assertions (:221–233). Failure cannot become a pass: setup/pair/poll assertions still require the corresponding prerequisites and outputs.
- ClockProducer.mqh:451–456 now sets stepped=false and refuses unconfigured PollFromSource before dereferencing m_source. Configure validates non-NULL source before setting m_configured=true (:159–174). This closes a real null-pointer crash without bypassing configured Poll's guards or changing serialization.
- ClockProducerCases.mqh:151–163 adds a failed-Configure negative case with empty nonce, checks producer_config error, false stepped, zero consumed quotes/HTTP and absent head. It exercises the newly guarded entry path rather than deleting the failing call.

## Orphan versus frozen-lineage fixture

ClockProducerCases.mqh:410–411 computes the successor policy digest instead of inserting an unrelated digest. At :430–449, the added quote and structurally valid step prove old-policy continuation after an orphan transition, checking original coverage retained, new row exact, original generation/history and no AcceptedCoverage authority. This replaces the old malformed step (quotes8->9 did not prove the claimed row) with evidence of the intended semantics.

The frozen test now supplies two retained lineages explicitly (:453–460). Replay RoleOf (OperatingClock.mqh:1310–1319) and transition handling (:1551–1576) distinguish old active lineage from a caller-retained successor; the orphan record alone installs no committed successor. The resulting old suffix is expected to fail operating_frozen_lineage. No replay production logic was changed to satisfy the test.

LIMITATION: `committed_lineages` is synthetic caller-supplied component input. This test does not obtain those records from a genuine committed Controller journal, prove transition authorization or exercise real recovery Confirm. In particular successor history is copied from the prior fixture while its claimed digest is changed; this is sufficient for the narrow role/refusal branch, not a valid complete successor checkpoint. The comment/name must not be quoted as evidence of actual journal authority. Missing native candidate/export/authority integration remains open. A later genuine recovery integration test must build and read the journal transaction and verify complete historical/policy/transition bindings.

## Counts and validator

Read-only source counting observed 60 literal provisioning assertions, 59 producer assertions and 48 integration assertions. Harness OnInit has one unconditional actual_native_version assertion. Therefore registry61/60/49 is honest source arithmetic. Producer adds two assertions (unconfigured refusal and orphan continuation); the remaining one-count changes account for the previously omitted harness assertion. This review does not substitute static counting for native runtime output.

fixtures.py:340–345 requires exactly the expected clock compile-selector presence and forbids the other clock selectors for every suite, following the existing selector checks. This tightens evidence acceptance; runner-generated defines already match. tests/test_az03_native_runner.py:177–201 adds six parameter cases (three suites x missing/smoke selector), each asserting a correct-selector positive then wrong-selector refusal after updating the retained header hash. :204–217 adds three registry arithmetic cases. The fake EX5/log/header evidence remains explicitly unit-test scaffolding, not native proof.

No existing guard, risk/clock threshold, serialized field, digest algorithm, financial strategy or production activation path changed in this second patch. Earlier mechanical review limitations still apply. Guarded runtime results, source freeze/evidence identity, and independent final review remain required; code is not complete.
