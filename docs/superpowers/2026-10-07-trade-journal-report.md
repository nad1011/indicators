# Plain trade journal and monthly account report

User request replaces additional method search in this turn with a simple report:
each strategy's actual entry/SL/TP, entry reason, net profit, factual win/loss
analysis, and each month's trade count, profit and remaining account.

## Delivered

`reports/nas100/trade-journal/report.html`, served at
`http://127.0.0.1:8765/runs/trade-journal/report.html`.

Thirty-nine configurations, paired historical-spread/stress costs:78 separate
funded account simulations,166508 trade records,61 NY calendar months each.
All saved trades are present, with CSV exports per account for months/trades.
Three end-open trades retain null realized profit/R. Accounts start10000USD;
this is the actual simulation capital, not a fabricated100000USD rescaling.

Monthly report separates entered/closed trades, wins/losses/flat, realizedUSD/R,
endingbalance/equity, openpositions and observedmarktime. Exit date allocates
realizedprofit to month; balance/equity carry through inactive months. Partial
endpoint months and all zero-trade months remain.

Trade journal uses executed prices from account records, not signal's modelprice.
Each “Vì sao?” section explains original H1 direction/knownstructure/protected
swing, IFVG zone/inversionclose/nextopen, known sweep or its absence, stopregion/
buffer, gross TP, observed exit and netUSD. It preserves management times and
reasons, earlierclosed1R state, and gaps. Completed M5 floating marks distinguish
profit reversals and interim losses; these are observedclose statistics, not
tick MFE/MAE or causal claims about market manipulation/news.

No new searchgrid, acceptance thresholds or productionstrategy changed for this
report. Unfinished reclaimhypothesis work remains separate, unrun and unpromoted.
The original method objective remains active; this report does not prove viability.

## Verification

Fresh gpt-6.1-sol reviewer independently compared all78 exported accounts and
166508 actualtradefields plus4758 monthrows against original gzip sources.
No arithmetic discrepancies: entry/SL/TP/PnL, monthly entries/exits/profit/R,
carriedbalance/equity/openpositions, final account totals allmatch.

Material wording fixes verified RED→GREEN: earliercompleted1R memory is not
necessarily immediatelypreviouscandle; gap trailingstop can realize a loss.
Browser RED→GREEN also proves CSV links clear during loading/failure, preventing
an export from the previousaccount under a newlyselected strategy.

Loss reversal analysis regression observed RED then GREEN. Openpositions retain
unknown realizedprofit; BE cashloss and crossmonthprofit/carry/zeros verified.

Browser test:39strategyoptions/overviewrows,61months/account,4 account/cost samples,
actualfilldetails, entry/outcomeexplanation, win/loss/open and monthfilters,
50-rowpagination, CSV links, dashboardselection,1440/390viewports, noJSerrors.

Final full-suite and final export audits are recorded in the progress ledger.
Full workspace suite:342 passed in9.60s; reporting-specific suite:6 passed.
Final export audit:78accounts/166508trades/4758months,CSVcomplete/sourcehashesintact.
ChangedPythonfiles Ruffclean. Frozen prior reports/source helpers are untouched.

## Limits

The page needs the local HTTP server because data load on strategy selection.
Profit and win/loss explanations describe recorded simulation evidence; they do
not establish why market participants moved price. When both stops/targets touch
one M5 bar, underlying simulation takes stop first. Timezone is NewYork with DST.
Reported endingequity includes floating P&L at the last observed mark. Raw source
hashes and local audits are available with the report.
