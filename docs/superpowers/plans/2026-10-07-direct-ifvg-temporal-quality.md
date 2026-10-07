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
- [x] Declare540configs+12allrawcontrols andsource chain before results. Construct
      stressopportunitylabels andquarterlymodels withtrainingIDs, forecasts even
      whenlaterlabelunavailable, separatelylabeledresearchtiers; evaluate48months
      inclzero-daydenominator andfullbothcostgates. Auditno-thresholdcontrols.
- [x] Independent non-Astra numerical/causal/tier/source audit. Freeze/punish only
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

Temporal driver complete:540configs/12rawcontrols/918models,48months/1,034days.
51frequencypassers;zerobasic/combinedpassers. HighestmodelR0.521/month only116trades;
lowestDD amongfrequencypassers46.199%. Exactfinancingreservetolerance enforced.
216tests/Ruffpass; Edge1440/390report5tables/interactivechart/servedlinks/dashboard pass.
IndependentSol auditPASS:918fits/550,368forecasts/1,104accounts/12,825trades,
noImportant/Criticalfindings. No candidatepromotion/robustnesspackage warranted.
Results: `../2026-10-07-nas100-direct-ifvg-temporal-results.md`. Goal remainsactive.
