# Entry-quality follow-up

Request: continue research; never use Astra6.0 in this chat or subagents.
Model restriction stored in `AGENTS.md`; activechat model is clientcontrolled.

## Completed bounded diagnostic

Six causalentrypolicies ×three structuralstopanchors ×two costscenarios:
36 independent-episode shadowpaths. Hypotheticaloverlappingepisodes are not
fundedtrades/accounts or a cashreturnpromise. Common1301observeddates retain
zero and partialendpointdays. GrossTP2,25; BEOR; no arbitrarytimeexit.

All18stresspaths have negative mean netR. Best−0,02182R/episode uses originSL
and estimatedroundtripfriction≤10%SL, but averages1,18opportunities/day and
only14,8%days≥3. SweepSL/cost≤20% gives−0,04029R,3,27opportunities/day and
55,5%days≥3. Filters change losses/opportunitycounts but provide no positive
stressedge; no fundedexpansion or livepromotion from this diagnostic.

The prior40signalconfigs/78fundedpaths remainunchanged. New36
are shadowdiagnostics, and must not be added to the78account passdenominator.

Source: `reports/nas100/h1-m5-entry-quality/scoreboard.json`.
Artifacts contain decisionfeatures/reasons, allshadowtrades and cached full
episodepaths/managementevents. Declarationsource/implementationhashes match
at completion. Arithmetic review36paths PASS: unique clocks, zero-day totals,
closedR/pnlarithmetic, metadata knownatentry. This review was performed by the
author; it is not fresh independent market validation.
Solreview independently replayed402.300policydecisions over36paths: causal
features/clockdedup/sourcehashes/Rarithmetic PASS, no materialfinding.
Fullsuite312passed. NoAstra model was selected for thisreview.

## Next falsifiable change

Next experiment should change entry timing rather than add another fitted
qualitythreshold: after H1-aligned M5inversion, compare pullbacklimit at near
edge or midpoint of knownIFVG with expiry6/12bars. Stops remain fixedbehind
knownregions; TPfull>2gross; BEOR andfixedfloor/risk remainunchanged.

Before using it, define executionconservatively: futurelow cannot choose a
limitprice; entryfill on currentbar cannot retroactively fund another order
earlierinbar; limit-and-stop samebar picksstop; targettouch before/after entry
unknown must be flagged and cannot invent sureprofit. H1TTL/oppositestructure,
missingbar and breachedstop cancelpendingorders. Pending and unfilledorders
do not count toward3fundedentries/day. Comparecapacity first with explicit
fillambiguity counts and no tolerance invented for nearlydailythree.

The user's method goal remains unachieved; no model is selected for trading.
