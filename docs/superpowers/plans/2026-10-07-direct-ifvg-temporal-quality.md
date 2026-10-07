# Direct IFVG temporal quality implementation plan

Execute inline under autonomous research authorization. Existing reviewer uses
GPT-6.1Sol; no Astra, orders or production scorer changes.

**Goal:** Causally estimate expectedR for direct IFVG and test full daytrade account goals.
**Architecture:** frozen annotations → closed direct geometry/regime features →
purged quarterly ridge models → outcome-independent forecasts → original accounts.
**Spec:** `../specs/2026-10-07-direct-ifvg-temporal-quality.md`.

- [x] TDD direct features: future intrabar/outcome invariance, signed geometry,
      missing/unknown context and exactprefix. Reuse proven temporal ridge tests
      for future-label exclusion/deadline/embargo and training-only standardization.
- [ ] Declare540configs+12allrawcontrols andsource chain before results. Construct
      stressopportunitylabels andquarterlymodels withtrainingIDs, forecasts even
      whenlaterlabelunavailable, separatelylabeledresearchtiers; evaluate48months
      inclzero-daydenominator andfullbothcostgates. Auditno-thresholdcontrols.
- [ ] Independent non-Astra numerical/causal/tier/source audit. Freeze/punish only
      fullcombinedpromisingpaths; reportwinrate/netR/tierconfidence andactualaccount
      frequency/monthlyR/DD. Tests/lint/browser/results/localcommit;goalactiveuntiltrue.

No prototype may use future labels, retrospectively remove gap dates, or claim
reused evaluation history is fresh independent validation.

Feature increment evidence: new `direct_ifvg_quality.entry_features` has18 closed/
executable-entry features. Missing-module RED→GREEN, futureopeningOHLC/spread and
prefix invariance, signedreflection, invalid/futurezone/unknown72gap guards.
AdditionalunannotatedH1status first failed andnow rejects; explicitunavailableH1
remainsonehot. Fullsuite212tests andRuffpass. GPT-6.1Sol independently matched
all36,222available vectors/537contextrejections across12,253signals×3stops.
Feature formulas documented in spec; no Important/Critical findings.

Temporal driver/model fitting, 540 configurations and12rawcontrols have NOT run yet;
remaining tasks stay open. Required training filter forfinancingreserve must use
`financing_points > financing_reserve_points + 1e-9` exactly like account code.
Evaluation gate:1,034observeddates,1,034–2,068trades,144Rminimum/240Rdesired/48months.
