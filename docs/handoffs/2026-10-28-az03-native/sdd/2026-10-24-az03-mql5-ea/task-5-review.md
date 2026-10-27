### Spec Compliance

- ❌ Issues found: restored IFVG H1 evidence and liquidity daily extrema bypass required input invariants; the new source entry quote cannot be represented by the setup schema. See Important findings below.
- ✅ Task scope and source behavior are otherwise consistent with the brief: original raw .05 ATR stage, fixed 2.25 target, original source identity/ATR/clocks, observed NY17 extrema, strict pivots, source-specific sweep views, ordered ambiguity consumption, gap reset and rejection decisions are implemented in `mt5/Include/AZ03/Ifvg.mqh:25`, `mt5/Include/AZ03/Ifvg.mqh:49`, `mt5/Include/AZ03/Ifvg.mqh:67`, `mt5/Include/AZ03/Liquidity.mqh:52`, `mt5/Include/AZ03/Liquidity.mqh:134`, and `mt5/Include/AZ03/Liquidity.mqh:164`.
- ⚠️ Cannot verify from this task: historical broker UTC evidence, acquired real H1 coverage, durable checkpoint encoding/writing, later regional .25 ATR transformation/source composition, full AZ03 replay or execution parity. These are explicitly later/external scope; this review does not approve live/evaluation use.

### Strengths

- `mt5/Include/AZ03/Liquidity.mqh:134`: IFVG last-pivot and OB first-pivot precedence remain distinct, including daily-level precedence and consuming both sides on ambiguous bars. Focused comparison with frozen `ob_pdh_ifvg_scan.scan` and `ob_pdh_ifvg.sweep_events` confirms the named shared-source semantic risk is handled.
- `mt5/Include/AZ03/Ifvg.mqh:31`: gap resets clear ranges/zones and prevent repeated pre-gap H1 snapshots from restoring direction, while permitting an observation exactly at reopening. This matches the frozen scanner pointer's `< reopen` skip and `<= close` publication semantics.
- `src/az03_native/ifvg_vectors.py:104` and `src/az03_native/ifvg_vectors.py:161`: the exporter verifies frozen-file bytes, isolates imports and samples the actual frozen scanner after sweep consumption. It does not reproduce expected strategy logic. The separate 268-line exporter has a coherent offline responsibility.
- `mt5/Tests/AZ03/IfvgCases.mqh:44`, `mt5/Tests/AZ03/IfvgCases.mqh:85`, and `mt5/Tests/AZ03/IfvgCases.mqh:153`: native observation serializers read production outputs; every vector checks complete source parents, decisions, daily evidence and both sweep views, plus deletion/fresh-instance midpoint restore. The existing `ifvg_guards` output is only a case marker; its 18 actual assertions contribute to the 208-assertion gate.
- `mt5/Include/AZ03/Ifvg.mqh:123` and `mt5/Include/AZ03/Liquidity.mqh:198`: Step computes on copied state and commits only after success. Restore also assigns only after its current guards; the problem is incomplete validation, not partial assignment on rejection.

### Issues

#### Critical (Must Fix)

- None identified.

#### Important (Should Fix)

1. `mt5/Include/AZ03/Ifvg.mqh:147`: Restore does not validate the retained active H1 structure's causality, although Step rejects `respect_known_at > observed_at` and `formation_known_at > respect_known_at` at lines 120–121. Concrete source-level reproduction: save a valid checkpoint immediately before an inversion, change only `state.ifvg.context.active.respect_known_at` to a future time, then Restore. All Restore predicates still pass. On the next valid bar, the ordinary same-clock context cannot replace this state because replacement requires strictly newer `observed_at` at line 35. The alignment gate at lines 54–55 accepts a negative age, so a parent can carry future H1 respect evidence. Share the context validity predicate between Step and Restore, check retained structure causality/presence, and add a native rejection/unchanged-state/valid-continuation guard. This path was established from the actual predicates; no new native run was launched for this review.

2. `mt5/Include/AZ03/Liquidity.mqh:220`: Restore validates day counts and boundary order but never validates retained `day_low`/`day_high`. Concrete reproduction: save a valid checkpoint before NY17, change only `state.liquidity.day_low=-1`, and Restore. It passes every current guard. Later valid observations preserve `MathMin(-1,bar.low)` at line 104; Publish at line 69 emits a negative previous-day low and can admit a sweep impossible from the accepted positive-price input. Reject nonfinite/nonpositive or inverted day extrema whenever the day is present, validate relevant day/last-observation consistency, and add a native corruption guard that confirms rejection is transactional. This is an impossible state, not a request to detect arbitrary plausible checkpoint tampering.

3. `mt5/Include/AZ03/Types.mqh:117` and `contracts/az03-native-v1.schema.json:960`: the new `AZSetup.entry` holds the original source quote (`Ifvg.mqh:66`) and is used by the actual-output serializer (`IfvgCases.mqh:53`), but the setup schema contains no `entry` property and forbids additional properties at schema line 988. A faithful raw source setup therefore loses its entry quote or fails contract validation. Add the numeric property and an appropriate required-field rule, and verify a representative source setup including the quote. Focused use of the repository validator with the setup's exact property/extra-field rules returned `$.setup: undeclared fields` for `entry`. Durable writing can remain Task9 scope; representability of this new typed evidence belongs here.

#### Minor (Nice to Have)

- None beyond the blocking fixes.

### Checks and Evidence

- Reviewed the entire source projection diff once, including all generator/schema/test hunks. The generated literal body was reviewed through the expressly authorized deterministic regeneration/hash route plus its representative header/input/expected structure. No changed source function required a second full-file read.
- Named outside-diff checks: frozen daily/sweep/IFVG/pivot functions for exact source precedence and gap semantics; existing Clock/Numeric/H1 bar predicates for mapping/tick/input validation dependencies; existing setup schema and repository validator for the new quote's wire representability; saved proof validator for current compiled-source binding. No broader repository review.
- Read-only regeneration in a temporary directory outside the checkout matched committed `IfvgExpectedVectors.mqh` byte-for-byte: 691877 bytes, SHA256 `e635722bde9999df10b0db25b40fcb59633a6b66525dd3fefe2377c5da8671fb`; 27 cases, 2407 observed M5 bars, 7 parents, 15 source decisions; all 121 frozen files checked and loaded indicator modules bound to the frozen source.
- Checked every source hash in `.tmp/task5-evidence/final-current-proof.json` against current files: no mismatch. Independently revalidated the six existing immutable native proofs with `validate_native_evidence`: smoke 1/0, deliberate RED 1/1 (expected 1), contracts 93/0, feed 72/0, H1 118/0, IFVG 208/0; all accepted, no terminal launched. Native proof validates compiler/runtime snapshots and compiler 0 errors/0 warnings.
- Read `.tmp/task5-evidence/full-final.txt`: 2026 passed, 3 skipped, 156.01 seconds. No suite rerun. Ordinary expected-zero feature/guard RED evidence remains separately recorded in the implementation report; the deliberate expected-one smoke RED is not substituted for those.
- The optional standalone `jsonschema` package probe was unavailable (`ModuleNotFoundError`); the focused schema check above used the repository's actual validator successfully. This does not affect the recorded full-suite evidence.

### Assessment

**Task quality:** Needs fixes.

**Reasoning:** Normal incremental source parity and native differential evidence are strong. Restore must reject impossible retained evidence, and the source quote must remain representable in the versioned contract before this task is trusted as an integration boundary.
