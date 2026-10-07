# Follow-up: causal entry quality without loosening account rules

Execution: native, continuing the user's `continue` and autonomous research request.
No Astra models; workspace AGENTS.md applies. Existing funded study remains frozen.

The previous40signal/78account paths did not meet the user's goals. Faster H1
structure creates enough average opportunities but frequency disappears when
the stressed account approaches its fixedfloor. Additional TP/support/trailing
only reduced loss, and does not constitute a viable method.

## Question and declared changes

Keep existing H1/M5 source and structural stop regions. Compare a small family
of entry policies, with known-at metadata and identical floor/risk/TP/management:

1. Cost-aware controls: side-specific entry/exit spread +2fillslippage+
   commission divided by grossstructuralSL ≤10% or20%. Actualswap is additional;
   reserve7days remains entrysizing assumption, not realizedcost orholdingdeadline.
2. Displacement: directional inversion/retest body≥0,25 or0,5ATR, computed only
   from the completed decision candle. No selecting outcomes or fittedtier.
3. Sweep/reclaim quality: actualsweep before/currentinversion plus strongentry
   body or close in favorablequarter of candle. Includes opposite-sidedambiguity
   already rejected by source. Do not forceentry when signalmissing.

Step1 is a shadow diagnostic over all unique decisions rather than only accepted
trades from the account that later ran out of floorrisk. Freeze6entrypolicies:
none; cost≤10%; cost≤20%; body≥0,25ATR; body≥0,5ATR; sweep+favorableclose.
Evaluate each over common dates, knownstructuralregions and hist/stress hypothetical
full-position episodes. At most1 hypotheticalepisode per actualdecisiontime per
stopmode, deterministicprioritybyID. This stage gives opportunity/cost/expectancy,
not fundedcash/frequency; overlapping hypotheticaltrades cannot be combined.

Use v2 H1width1,age24h,FVGage30 source; testall3SLanchors. KeepgrossTP2,25,
supportnone and BEOR.36shadowpaths are diagnostic, not a giantaccountgrid.
No bootstrapthresholds or newdailypass tolerances. Daily counts including0 and
partialendpoints remain visible. To continue to funded comparison, select
declaredpolicies by positive stressedshadowexpectancy and capacitycoverage, and
report rejectedfamilies; no promise of freshholdout from alreadyviewedhistory.

## Implementation and verification

- Add typed `EntryQuality` and causalfeature/permits helper in newmodule; old
  detector/account/source/hashchains unchanged.
- TDD: directionalbody, closedcandleavailability, long/shortfeequotes,
  costdenominatorfromactualfill+outwardstructuralstop, missingregion rejection,
  futurebarperturbation unchanged policy decisions.
- ReadimmutableSQLite, declarepolicies/configcount/hashes before outcomes.
- Separate rawsignals, policyeligible uniqueclocks, executableepisodes and
  unresolvedendcases. Never countinvalidSLs as filled opportunities.
- Save perdecision reasons/features and allhypotheticaltrades for audit.
- Runcapacity/shadow diagnostic, then a bounded fundedcomparison if evidence
  justifies it; goal remains unachieved until actual usercriteria validated.

Ruling: `continue` authorizes the next bounded research test and the user
explicitly permits relaxing/adjusting entryconditions. No newpermissionloop;
keep hypotheses labeled and coreaccountconstraints unchanged. Costifwrong:
entrypolicy remains research-only and must be revised before selecting forlive.

Ruling: diagnosticfriction must include side-specific entry/exitspread and2slippagefills;
`budget_points-risk-reserve` only describes exitfriction and undercounts
roundtripcost. Long pays spread onentry, short onexit; each roundtrip incurs
one quotedspread, not two. Use spreadknownatentry as futureexit estimate,
not actualfutureexitspread. Actualfinancing is reported separately from reserve.
