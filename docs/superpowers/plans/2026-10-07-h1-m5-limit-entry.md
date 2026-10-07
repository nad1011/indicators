# Limit-entry experiment after unprofitable entry-quality filters

Continue native research under user's `continue` request. AGENTS.md bansAstra.
Core goals/risk/fees unchanged. Prior studies/frozenhashes remain intact.

## Falsifiable hypothesis

Immediate entry chases displacement after H1-aligned M5IFVG. A limit order at
the nearIFVGedge ormidpoint may improve entryprice while reducing fills.
Operationaltest uses market-on-touch with declaredadverseslippage, not a strict
brokerlimitorder. The knownprice is atriggerlevel; actualfill maybeworse.
Test expiry6/12M5bars, fixedstopregion IFVG/sweep/origin.12policies×2costs=24
shadowpaths. No accountfrequency/cashclaim, no automaticpromotion frommeanR.

## Execution rules

- Order price and regionstop are fixed at original completedinversion, not
  chosen from futurebarlows. Stopbuffer max(tick,.05priorATR), outwardticks.
- At each futurebaropen require latestclosed H1direction aligned and BOSage≤24h;
  missingbar, stale/oppositestructure and openprice alreadybeyondstop cancel.
- Long trigger usesasktouch, short usesbidtouch. Fill fromdeclaredtrigger; if openquote
  hasgapped favorably below/above trigger useactualopenquote. Market-on-touch
  appliesdeclaredentryslippage; do not call this a strictlimitfill. Exit slippage/stressspread still charged. Reserve7days
  usesfilldate, notfutureexit. No timeexit afterfill.
- If limit-and-stop couldtouchsamebar, chooseentrythenstop (conservative).
  If targettouchandlimitfill ordering unknown on intrabarfill, do not book certain
  TP: keep position throughbar and markuncertain. Management may act fromclose
  only when entry occurs in thatbar; nextbarorders only, priorclosed>1R forBE.
- Record entryinterval [baropen,barclose], fillatopen vsintrabar, ambiguity,
  pending/unfilled/cancelled IDs. Pendingorders not fundedentries. H1samebarclose
  cannot licensean earlierintrabarfill.
- Afterfirstfill allorders/process/BE reuse validatedfullpositionmanagement;
  firstbarabove ambiguity handledexplicitly. No useoldforceddeadlinehelper.

## Tests and experiment

TDD fixedprices, bothdirections bid/asktouch, gap/exactexpiry/H1counterdirection,
samebarstop and targetordering, futureprices do not change existingorderprices.
Declare24pathsourcehashes beforeoutcomes; commonobserveddates including0,
partialendpoints andunresolvedendpositions. Deterministiconefillperclockpolicy;
multiplependingorders cannot inflate hypotheticalfrequency through duplicates.
Beforeanyfundedclaim buildcausalorder-aware aggregatebook; do not passfuture
limitfills tooldopen-onlybook because that would move intrabarentry toopen.

Ruling: limitentryintrabar timing is initially shadow-only due OHLCevent-order
uncertainty. Costifwrong: capacity/expectancy remainshypothesis and cannotpromote
tofunded/live without an order-aware book or tickvalidation.

Ruling: use market-on-touch execution to keep coststress consistent across both
fills; prices/levels stayfixed and actualadverseslippage remainsmodeled. Costifwrong:
results cannot be attributed to truebrokerlimitorders; declare separateexecution
beforetesting strictlimits.

## Completion record

Completed the declared 24 paths; every historical and stress mean is negative.
See `docs/superpowers/2026-10-07-h1-m5-pullback-evidence.md` for the exact results,
independent sensitivity, verification and limitations. These shadow diagnostics
do not fulfill the user's funded account goals. No method was promoted.
