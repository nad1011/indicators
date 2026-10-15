# H1 closure continuity with supported targets

Previous goal turn was progress: 54 regional monthly paths audited. This turn
adds corrected independent entry diagnostics, a causal H1 continuity variant,
and 16 completed independently reset account paths. Strategy goal remains active.

Frozen broad entries with swing6 regional stops have little independent edge:
10,069 closed episodes, zero-spread mean +.028995R/entry, historical spread
−.004558R, historical plus stress −.141876R (see exact scoreboard). A declared
1.52point spread floor gives −.036729R, and floor plusstress −.160672R.
These overlapping shadow episodes are not funded account performance.
All 50,359 episode records, 50,344 closed and 15 end-open across 5 profiles, had fill,
stop/target, profit, group arithmetic and hashes reconciled.

Data caveat: 2021 and 2022 recorded spread medians are zero; later medians rise
to .6/1/1.52 points. Zero metadata does not independently verify actual zero
broker spread. Floor1.52 is a sensitivity assumption, not historic truth.
Even zero-spread outcomes deteriorate after 2022; costs do not explain all of
the instability. The initial diagnostic used the legacy 7 day reserve in BE;
it is preserved in regional-entry-diagnostic but superseded by v2's correct
zero-reserve management. V2 executed runner was archived before a print-only
line wrap; runner_note.json records the exactbytes/hash and post-run change.

New H1 scan retains known confirmed levels and direction only across recurring
closures recognized causally by ObservedCalendar. First two observations and
unrecognized gaps reset state. Every gap resets pivot-window segmentation;
no pivot crosses a closure. Protected-level invalidation and structure age
remain enforced. M5 gaps still reset zones/ATR and require a new completed
H1 observation. Prefix/no-gap/unknown-gap/protected-break tests verify this.
18,661 annotations compared with about 11,301 in the previous broadsource.

16 paths: old/new source ×4management choices ×2costs;976monthly cycles and
69,252 trade records across scenarios. All reset to $10,000, floor $9,000 each
month. Means use 59 full months. SL behind completed 6 M5 extremes+.05ATR;
full TP 2.25 gross, optional supported 4R by breakout or continuationFVG;
trailing only on support after locking>2R. Existing BE remains conditional
on earlier completed >1R and sweep rejection OR strong FVGpullback.
Actual financing/gap losses remain charged; no future-fee sizing reserve.

Best floor-spread account H06: new H1 continuity, extension4R on breakout,
no trailing. Mean +11.5262 account R/month, 94.39 entries/month, mean marked
profit $1,152.62 and ending equity $11,152.62. Only 21/59 full months positive.
Nine 2026 full months mean +6.3417R. >=3entries on 50.88% observed weekdays.
Stress counterpart mean−3.4396R,67.69entries/month,35.74%days>=3.
Historical-floor account breaches once:2023-02 ending/minimum $8,967.34.
Actual gap fill and weekend financing cause the breach; no failure hidden.

Across16 paths:19modeled floor-breach cycles and 3,662 losses above entry budgets.
All 8 stress means negative. Oldfloor-spread TPcontrol +2.517R/month versus
new continuity control+9.109R; more useful opportunities, still not viable.
No account meets the complete requirements; neither mean 4.38 fills/day nor
a profitable average substitutes for near-daily 3 fills and 90% floor.

Verification: 369 tests passed, changed-files Ruff passed. Author audit all 16
summaries and 35,411 raw trades; browser 8 strategies/61 months/3 accounts, 2026 and
open filters, desktop/mobile, no JS errors. SQLite/source/code hashes matched.
Sol completed review found no Critical/Important issues. It checked eight
H05–H08 raw paths, 488 month cycles and 39,884 trades, including 15,235
supported target extensions, 12,543 BE and 1,535 trailing updates. Author
raw count 35,411 refers to eight sampled paths, while all 16 summaries and
69,252 journal records were reconciled. Two Minor findings:
source-specific hashes alter FVGlabels at 467 same-candidate timestamps, but
all 10,118 shared clocks retain identical direction/ATR and swing6 economics;
spread floor hardcodes 152 units, valid for frozen point .01. Both documented;
future geometry-dependent studies should use canonical tie ordering and derive
units frompoint. Existing frozen engines and older reports are unchanged.

Artifacts: reports/nas100/h1-session-continuity/report.html, per-account
monthly/trade CSV, rawcycles, final_audit.json, browser_check.json;
reports/nas100/regional-entry-diagnostic-v2 contains causal entry buckets.
These are reused-history research, not independently held-out validation.
Next question: mitigate near-floor/weekend gap exposure without inventing
fills, forcing partialTP, or falsely promising guaranteed 1% losses.

## Monthly reset verification

Fresh verification reconciled all 16 account paths / 976 month cycles: every
starting balance is $10,000, ending equity minus initial capital equals marked
monthly profit, and primary means reconcile across the 59 complete months.
The four monthly-reset regression tests passed.

H06 with recorded spread floored at the declared 1.52-point sensitivity assumption:
mean 94.39 entries, realized profit $1,093.94, marked profit $1,152.62, ending
equity $11,152.62 per full month. Median marked profit is **−$932.89**; only
21/59 full months are positive. Its stress counterpart averages 67.69 entries,
realized profit −$365.64, marked profit −$343.96, ending equity $9,656.04.
Stress median marked profit is −$958.67; 8/59 full months are positive.
The high positive primary mean does not describe a typical profitable month.

Open positions at each cutoff remain floating marks, separately from realized
profit. They are not carried to the next independently initialized account;
no month-end closing fill is assumed. Account R here uses $100 = 1% of initial
$10,000 capital, while each trade's risk budget uses equity at its own entry.
