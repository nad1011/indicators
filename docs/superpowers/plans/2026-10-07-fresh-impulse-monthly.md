# Fresh H1 / decisive M5 IFVG monthly comparison

> **For agentic workers:** implement inline via executing-plans; independent
> requesting-code-review reviewer is required. Never Astra.

**Goal:** Test whether fresh structure and decisive IFVG inversion improve
actual monthly accounts without changing the user's target or risk rules.

**Architecture:** Filter frozen continuity parents by information at inversion
close, then reuse the regional six-M5 SL, earned account and monthly journal.
No outcome-fitted tiers, scanner changes or management fork.

**Tech Stack:** Python, pytest, immutable MT5 SQLite, gzip JSON, existing HTML.

**Spec:** This bounded design is specified here; autonomous research/management
authorization in the active user goal supersedes repeated design approval.

Previous goal turn was progress: executed/audited 24 IFVG/M5break paths,
1,464 independent cycles and89,542entries;431tests passed. Beststress mean
+0.411R but median−9.460R,11/59positive and38.2%days≥3,2floorcycles.
Original objective remains active/unmet. No process is live from that run.

## Global constraints

- Independent NY months $10,000initial/$9,000floor incl floating.
- Risk1%entryequity for regional SL and modeled fill costs, no financing reserve.
- FullTP2.25Rgross; earned4R after supporting completedclose>1R.
- BE earliercompletedclose>1R then sweep/rejection OR strongFVGpullback.
- Trailing only supported continuation-zone stop locking strictly>2Rgross.
- No partialTP, no holdingdeadline, no orders/Pine/push/merge/unrelatedcommits.
- Target net>6R/month, stableR, nearlydaily≥3actualentries remains unchanged.
- Retain deficient/zerodays/terminalopens/partialendpoints/floor and loss overshoots.
- Mean/median over59complete months;61cycles/path;actual2026months included.
- Costs/source immutable:1.52spreadfloor assumption;stress+2spread/+1eachfill;
  commission0/financing/margin proxies unvalidated. Reused history not holdout.

## Hypothesis and alternatives

Selected: a recent H1 break and a young inverted FVG, confirmed by a directional
M5 candle closing in the favorable quarter of its range, should reduce entries
after momentum has faded. Comparison relaxes body strength and adds NY cash
hours to examine frequency and timing. Rejected for this experiment: fitted
TierA scoring; narrowerSL rescue (previous local-stop test failed economically).

Six frozen entry policies:
1. directcontrol: originalparents, no additional quality filter.
2. bodycontrol: directionalbody≥0.5originalATR (M03/M04control).
3. fresh4: H1BOS≤4h,FVGage≤6M5bars,body≥0.5ATR,close≥75%toward favorableedge.
4. fresh8: H1BOS≤8h,FVGage≤12M5bars,samebody/close.
5. fresh4_relaxed: samefresh4 but only strictlypositive directionalbody.
6. fresh8_ny: fresh8 plus actualentryNYclock [09:30,16:00),weekday.
Maximum permitted ages are inclusive; time ages nonnegative, contiguous FVG
history required for fresh policies. H1 latestcompleted snapshot at decision
must match frozen snapshot; current-hour observed/aligned/recent checked.
Close location uses exactDecimal OHLC and range>0. Body measured using original
ATR from frozen source, no futureATR. Sessions use NY DST at next-openclock,
not UTCfixedhours. Missing/gappednextopen not admitted to fresh policies;
controls preserve archived nofilter/strengthonly behavior.
Every parent decision exported before outcomes; same-clockselection remains
the account's original parent ID. Rejected parents are retained in decisions.

Each entry policy x3management policies: fixedfullTP/no trailing;
earned4R breakout/no trailing; earned4R either support/trailing>2R.
Direct fixedcontrol uses archived delegateNone; others exactDecimal threshold1.
18methods x2costs x61months =2,196cycles. ControlsF01→M01,F02→M02;
F04→M03,F05→M04 atbothcosts. Directtrailing replicatesE05economics.

## Review focus

- Future or stale H1 snapshots cannot qualify; exact4/8hour ages inclusive.
- FVG age counts contiguous observed bars; gaps/futurezone reject.
- Exactbody/closequarter comparisons and short reflection.
- NY session boundaries/DST/weekday use actualnextopen, no futureclose.
- Filtered account counts actualentries incl zerodays; no counterfactual cohort
  results promoted as complete-account evidence.

## Tasks

### Task1: Causal entry-quality policy

Create src/indicators/fresh_impulse.py and tests/test_fresh_impulse.py.
Interfaces FreshRule; evaluate(parent,series,timeline,spec,rule)->decision;
filter_source(parents,series,timeline,spec,rule)->setups/decisions.

- [x] Tests first: controls,bodyboundary,closequarter,shortreflection,
      exact4/8hourages,currenthourH1,opposition/futurecontext,zoneage/gap,
      futureperturbation,NY09:30/16:00/DST/weekend,fullregionalriskintegration.
- [x] Observe RED then implement minimal immutable evidence/selection.
- [x] Targeted GREEN/Ruff; preserve all archived source files.

### Task2: Frozen run and evidence

Create scripts/run_fresh_impulse_monthly.py; reuse monthly_account/report_html.

- [x] Predeclare all36paths/code/source/config hashes; export eachparentdecision.
- [x] Execute once in new reports/nas100/fresh-impulse-monthly; everytrade/month
      CSV/JSON/rawcycle/detail/rules/median/positivemonths and2026visible.
- [x] Full author reconstruction of quality decisions; every monetary/monthly
      export and management evidence; F01/F02/F04/F05 controls atbothcosts (8 paths).
- [x] Independent Sol review,fullsuite/Ruff/browserdesktop/mobile.
- [x] Resultdoc and ledger classify progress, never call goalcomplete unless
      original all requirements actually achieved.

Ruling: retain feature branch/uncommitted workspace and no unsolicited commits;
archive experiment bytes and audit artifacts for review rather than committing
unrelated accumulated user work. No repeat authorization requests.
