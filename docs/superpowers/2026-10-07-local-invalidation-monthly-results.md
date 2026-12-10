# Local invalidation: win rate and monthly consistency

Updated user goal: improve actual net win rate and stable positive monthly
profits, avoiding large differences between months. User subsequently permits
other ICT methods if2025/26 cannot recover IFVG performance like2022. Goal
unmet; next research changes entry architecture, not fitted historical tiers.

8methods ×2costs =16paths/976cycles/53039entry records. Each NYmonth resets
to$10000 with$9000floor includingfloating;1%actualequity entryrisk, no financing
reserve. FullTP2.25gross or earned4R on supporting breakoutcompletedclose>1R.
BEliquidity only after separateearlierclose>1R. No partial/timeexit/trailing.
Specific knownIFVG/sweep/origin SL outsideentirezone+.05ATR compared with
exact archived swing6controlsL01=A05/L02=A06 bothcosts. Body>=.5ATR, original
parents/order and protectedsame-direction account unchanged. No missing-region
fallback or arbitrary price stop.59fullmonths,61cycles;2026/zero/deficient/open
positions retained. Terminalopenpositions marked separately,no carry/fakeexit.

| Bộ | Vùng SL | TP | Win sau phí | TP toàn bộ | Mean R/tháng | Trung vị | IQR R/tháng | Std R/tháng | Tháng dương | 2022 mean | 2025 mean | 2026 mean |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| L01 | control | 2.25R | 30.24% | 28.22% | -1.277 | -9.404 | 5.903 | 17.365 | 13/59 | +19.726 | -6.151 | -6.106 |
| L02 | control | 2.25R/earned4R | 25.24% | 21.10% | +1.118 | -9.267 | 14.056 | 17.648 | 18/59 | +18.864 | -0.928 | -1.327 |
| L03 | ifvg | 2.25R | 22.08% | 21.31% | -9.397 | -9.552 | 0.219 | 0.913 | 0/59 | -8.794 | -9.483 | -9.460 |
| L04 | ifvg | 2.25R/earned4R | 18.28% | 17.12% | -9.221 | -9.552 | 0.249 | 1.436 | 0/59 | -8.794 | -9.471 | -8.565 |
| L05 | sweep | 2.25R | 28.06% | 26.15% | -4.451 | -9.428 | 1.792 | 11.072 | 10/59 | +8.700 | -7.020 | -7.396 |
| L06 | sweep | 2.25R/earned4R | 22.60% | 19.31% | -2.899 | -9.398 | 11.239 | 11.784 | 16/59 | +7.461 | -3.200 | -3.432 |
| L07 | origin | 2.25R | 27.57% | 26.18% | -6.037 | -9.375 | 0.428 | 8.785 | 7/59 | +5.128 | -9.195 | -9.335 |
| L08 | origin | 2.25R/earned4R | 22.24% | 19.08% | -5.139 | -9.432 | 0.549 | 9.430 | 11/59 | +4.179 | -5.393 | -8.211 |

All specific local-region stress means and all medians remain negative.
Low dispersion alone is not stability success:IFVG L03 hasstd0.913R but
0/59positive months andmean-9.397R/month because it repeatedly approaches the
floor. No method demonstrates consistently positive2025/26,high win rate and
the user's earlier >6R/month/nearlydaily3entries/floor goals together.

Netwin counts closed profit>1e-8 USD; TP rate separately counts actual
take_profit exits. SmallpositiveBE is a netwin but never a fullTP. Aggregate
closed-trade rates excludepartialcycletrades/terminalopenpositions; monthly
win rates use equal weights only for fullmonthswithclosedtrades. Zero-entry
months still count for monthlyprofitdispersion and positivefraction. Quantiles
linear at(n-1)*p; populationstd;IQR=Q75-Q25. All metrics advisory, no fittedpass
thresholds. The reported monthlymean includesfloating, notsumtradeR.

561fullsuite tests/12newtests PASS; observed12REDNotImplemented thenGREEN
withoutfixturecorrections;scopedRuffformatPASS. Author and Sol reviewer inspect
all18475body+73900geometrydecisions includingrejects; everyaccountcycle/trade/
regionalSL/risk/TP/BE/earned/P&L/reset/frequency/CSV/consistencymetrics and four
exactraw/publiceconomiccontrols. Author admission validates195503called
predicates including37998rejects; all53039acceptedentries,immutablechild-parent
join/currentOPEN/stops/financing/fillfees. Browser8methods/61months/2026/open/
entryandSLdetails/fiveconsistencycards/CSV/desktopmobilePASS. SevenauditPASS.
Scope excludesfullintrabar/originalfloor-margin-initializerrejection/scanner
replay/liveeconomics. Reviewer artifact records its schema correction and
terminalrerun; production didnotchange. Frozen hashes match.

MT5historyreused,notunusedholdout;spreadfloor1.52assumption/stress+2spread
points/+1adversepointperfill. Commission0/swaplong3.575short3.438tripleFriday/
margin4% unverifiedliveproxies. Gap/financingriskandfloorovershoots notclipped.
No liveorders/Pine/push/merge/unrelatedcommits.

Report: http://127.0.0.1:8765/runs/local-invalidation-monthly/report.html
