# Signal architecture and daytrade frequency

The user clarified average1–2 accepted trades per marketday, includingzero-trade
days (allowed), in addition to minimum3R net average/month,desired5R,1%risk,
floatingDD≤10%. Sparse profitable methods do not satisfy this daytrade goal.
No GPT-6 Astra review agents were created; new review uses GPT-6.1 Sol.

Seven immutable reducer configurations compare confirmed pivot1/2/3 with
default or compact lifetimes, plus pivot2/lookback144/MSS24/sequence60/zone60.
Each uses5directcomponentgates×4NYclock/H1universes×2stops×2exitpolicies=80,
total560configs, both historicalspread andstress(+2spread,+1slippage/fill).
Source remains NAS100 five-year cache SHA256
`f828075dbb66584aa793c00d805988ddef4fbb0c44e43c58182745f202ade484`.
Same full-risk account simulator: nextopen/oneposition/flat16NY/lotroundeddown,
costbudget1%,current4%margin/economics/financing proxies.

Allsevenprefix1yearreplays exactly match canonicalfullreplay snapshots.
Prefixsetupcounts460/264/377/144/244/75/587. Defaultresearch3,228snapshots exactly
matchtrustedoriginal;80defaultconfigs×2costfingerprints matchcomponentstudy.
The adapter loads4streams; unchangedcore does not directly use SP500H1.

17historicalpassers all measured for both-cost stability,9provisionalstable;
11distinctshortlistpairedpaths,4,427unique cost-specifictrades. Independently
reconstructed560configs/1,120costaccounts/17stability/4,427fulltraderows exact.

Besteligible`d6d773f8b7d54e03d637c4a4`:pivot2wide,MSSbody≥1ATR andnormal
sweeppenetration0.05–0.50ATR,NYcash,H1aligned/neutral,sweep0.20ATRstop,TP5bar7.
190stress trades,+50.121203R,0.835353R/month,floatingDD6.816530%,zero uncertain/
reservebreaches. Not accepted: average190/1,293=0.146945trades/day,1,113zero days
(86.078886%); needs at least1,293trades and180R over this60monthperiod.

All560frequencygates fail: maximum1,274/1,293=0.985305/day;no monthlygoalpasser.
Maxreported84.457524R is the already-known ineligible default source diagnostic,
with dataexposure/financingreservebreaches. No source raises eligibleperformance
near the usertarget. Compactlifetimes generally decrease sourceopportunities;
wide increases source3,228→3,808 but not enough acceptedprofitableentries.

Frequencyoverlay acrosscomponent+architecture now3,038configs,zero passers.
Observedmarketdate denominator1,293countsNAS100cashbar presence,includeszero-trade
dates;12weekdaydateswithno cashbars areobservedclosures/unverifiedabsence rather
than a verifiedholidaycalendar. Two partialboundarydates arekept with separate
exclusiondiagnostic. Testszero-day/boundaryentryclock/DST RED→GREEN,fullsuite205.

Report `reports/nas100/signal-architecture/report.html`; allaccountreasons and
fullsnapshots retained. No further bootstrap of these failing sparse methods.
Continue with a separatelydeclaredbroaderNY00/02–16session study (504configs)
using the same exactverifiedsourcefamilies. Goal remains active; no promotion.
