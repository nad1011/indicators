# Direct IFVG temporal quality research

User constraints remain average1–2 accepted trades/marketday, zero-day allowed;
minimum3R net/month desired5R,1%cost-budgetedrisk,floatingDD≤10%,steadyR.
Autonomous research authorized; no Astra reviewers/orders/productiontier/Pinechanges.

Previous turn completed audited economics branch:864configs,490frequencypassers,
zero account/combinedpassers;allstressDD>10%. BestmeanR3.251/month/DD24.613%,
lowestDD11.393% butonly0.488trades/day/0.887Rmonth. Sourceclosureinvestigation
identified5synchronizedholiday-likecases; exacthistoricalbrokerhoursunverified.

Hypothesis: causal estimates of expected netR using entry-known IFVG geometry,
friction and regime can reject poor opportunities while preserving sufficient
daytrade volume, improving tier evidence rather than adding more fixed cutoffs.
Prior temporal models targeted sparse Sweep/MSS setups; this experiment uses the
much larger direct IFVG stream. No expectation that tierA must have >50%wins;
compare netR, payoff and confidence as well as winrate at consistent management.

Alternatives: calendar filter would reduce uncertainty but would not fix demonstrated
DD/return failure by itself; account guards often lose frequency. Evaluate a
time-calibrated direct IFVG ranking first. No outcome-date exclusions or new claimed
out-of-sample evidence: all historical prices already viewed.

Frozen source annotation and account simulator; three structural stops×1/1.5/2,
two policiesTP3BE0.5/TP5bar7. Features only completedM5/H1/prior spread and executable
opening bid: signed inversionbody/ATR,zonewidth/ATR,close-location,openingdistance
tozone midpoint/ATR,zoneage,stoprisk/ATR,estimatedfrictionR,TR12/TR72,
directionalmomentum12/72ATR,efficiency12,NYsin/cos/cash,h1aligned/opposed/unavailable,
directionlong. Any72requiredTRgap/missingATR/invalidzone/context makes unavailable.
No prediction features from entryhigh/low/close/currentspread or futureoutcome.

Train ridge expectedR on independent opportunity episodes with reliable outcomes,
excluding uncertain/reserve-breached labels. Each label includes its original
entry/exit/deadline. At each quarter, use only labels whoseexit AND predeclareddeadline
are strictly before decisionminus24h. Training windows12/24months/expanding;
penalties10/100/1000;minimum100labels. Standardization/coefficients/tierquantiles
fit on that training set only. Keep exacttrainingIDs, decisiontimes and forecasts.
Forecast all available opportunities independent of later label availability.

Firstpredictiondecision2022-10-06T17:20UTCafterone-yearinitial training. Thenquarterly
refitsatJan/Apr/Jul/Oct00UTC. Evaluation ends2026-10-06T17:20UTC,48months; denominator
observed cash market dates in that exact evaluation interval including zero days,
explicit partial endpointdiagnostic. Keep5-year source fortraining anddeclare48-month
goal conversion, never divide evaluated4-yearRby60. Both costs: historicalspread and
stress+2spread/+1slippageperfill,commission0;1%risk,nextopen,oneposition,flat16NY,
margin4%/swapcurrentproxy. Fullaccount/frequency/monthly/data gates atbothcosts.

Each architecture forecasts from stress labels only, permissions shared costs.
Filters expectedR none/≥0/≥0.05/≥0.10/≥0.20, windowsNYcash/06–16.
3stops×2policies×3trainingwindows×3penalties×5thresholds×2windows=540configs.
Allno-prediction-threshold profiles are controls requiring valid feature/model context,
not all-raw controls. Include12 all-raw no-model stop/policy/window accounts separately
to measure unavailable/initialtraining/opportunity selection loss. They applysame
evaluationinterval/costs. Do not inflate count with duplicate accountpaths.

Persist originaltiers separately from research predictedR/calibratedtiers. TierA/S
from training predictionquantiles50/80/95; not win probabilities or production replacement.
Tieraudit uses independent opportunity results, certain/reserve-compliant only;
unlabeled forecasts stillretained. Alloldaccountpassers getstability; fullcombined
promisingpaths frozen beforecost/delay/opportunityblockpunishment andneighbors.
No promotion if source/data/robustness/frequency/R/DD requirements fail.
