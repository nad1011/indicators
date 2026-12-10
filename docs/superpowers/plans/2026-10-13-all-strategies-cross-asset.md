# Historical strategies cross-asset implementation plan

> **For agentic workers:** Execute inline with independent requesting-code-review gates. User authorized the full rerun; no additional approval gate.

**Goal:** Regenerate every archived NAS entry strategy on XAUUSD and BTCUSD and rank net monthly profit and consistency.

**Architecture:** A provenance catalog reconciles modern overview and older declarations. New asset adapters regenerate signals from immutable asset bars, normalize incompatible managers explicitly, and deduplicate identical source/manager books while retaining every origin. Saved account paths and input bindings support independent audits and an HTML comparison.

**Tech Stack:** Existing Python scanners, fixed structural account engine, SQLite read-only inputs, gzip journals, pytest, HTML.

**Spec:** User request and reports/cross-asset/all-strategies-20261013-review/catalog-review.md.

## Global constraints

TP2.25, structural buffered SL, liquidity sweep/rejection BE, risk1%, monthly10000 reset, 9000 admission, regional one-fill/new-structure locks. Base native historical spread and disclosed financing proxies only. XAU margin.04; BTC margin.50. All quality flags retained. NY7/EET gold and FIXED2/FIXED3 BTC clocks remain provisional. No old runner main, frozen edits, NAS financial reruns, strategy tuning or stress runs. October partial excluded from full-month rankings.

## Review focus

Older loaders can silently import NAS geometry: reject residual NAS reads in extracted phases. Duplicate identifiers must be namespaced by origin. Target-dependent sources need explicit fixed-target adaptation. Pivot freshness clocks must not be fabricated. Native M1 entries require native M1 and completed M5 management. BTC financing aliases and native margin must bind every account path.

### Task 1: Catalog and source adapters

- [x] Create tests/test_cross_asset_strategy_transfer.py for archived origin reconciliation, bounded extraction refusing archived reads, normalized manager identity and fixed target.
- [x] Observe failing tests, implement scripts/cross_asset_strategy_catalog.py and scripts/cross_asset_sources.py, run scoped tests.
- [x] Reconcile each archived origin with regenerated source, adaptation or explicit nonfinancial status. Independent review before accounts.

### Task 2: Asset account runner

- [x] Test native margin admission, financing restoration, zero-trade aggregate, and regional evidence validity.
- [x] Implement scripts/run_cross_asset_all_strategies.py using existing read-only asset bindings, native costs, monthly account engine and quality exposure.
- [x] Freeze declarations, source hashes, implementation hashes and preserved archives. Run each unique declared account once per asset/clock; persist resumable completed cycles.

### Task 3: Audit and publication

- [x] Verify saved money/TP/SL/BE/risk/margin/floor/region/quality paths independently and reconcile aliases.
- [x] Implement scripts/render_cross_asset_all_strategies.py with every origin, profit/positive months/median/std/year results and transparent nondominated candidates.
- [x] Check HTML filters/counts/links, scoped Ruff, full pytest and frozen-file hashes. Publish recommendations with clock, financing and selection-bias limits.

## Resumption checkpoint 2026-10-13 19:08 UTC

All four source inventories have 120 families (49 modern, 38 old, seven early,
26 archived searches), 8,544 transferable profiles and 1,969 unavailable profiles
per case. Existing account/preparation provenance remains immutable. Monetary
execution and preparation are still in progress; no final winners declared.

Bounded stream parsing, exact memoization, compact adaptation ledgers, atomic
publication, disjoint pending account queues and exhaustive preparation markers
are independently reviewed. New marker checks original LABELS/config inventories,
source hash chains, every exact origin/config/category, primary financial bindings
and all compact ledgers. Final renderer requires exhaustive independent audit and
current checkpoint/CSV/source/registry hashes. Learned 12/18-month warmups have
separate calendar-eligible statistics.

Latest scoped tests: 44 pass; full suite before final two hash tests: 1,638 pass.
Browser: 32 filter/detail cases pass, desktop/mobile and no JavaScript errors.
Read-only auditor is frozen at
`79ac0fe878452fe7797866ae5ac5ed738a4e6ee5676ee4920740b4abe40e24f2`.
Four owned `finish-case.ps1` supervisors wait for the sole preparation writer,
reconcile final sources, publish a verified marker, wait for every summary and run
the saved-path audit. They never rerun financial paths themselves.

## Resumption checkpoint 2026-10-13 20:17 UTC

All four source-count audits PASS: 120 families, 8,544 transferable profiles and
1,969 unavailable profiles per case. XAU NY7/EET preparation markers verified;
all 4,050/4,045 unique accounts complete. Independent disjoint saved-path audits
continue, with no final exhaustive certificate yet. BTC sole registry writers and
two account queues per clock continue; supervisors reconcile all families before
markers and monetary audits. Do not launch overlapping writers or account owners.

Ruling: paired display includes the profit/positive-month frontier as well as
profit leaders and the descriptive no-observed-violation frontier. This prevents
the profit-only top eight from hiding consistency alternatives; it does not make
absence of violations a selection gate or change any financial behavior.
Regression observed RED then GREEN; scoped suite 46 PASS. Prior full suite
1,640 PASS before this additional display regression. Learned Vietnamese display
and audited final paired note corrected; financial/source/auditor files frozen.
Recommendations remain provisional until all four exhaustive audits and fresh
coverage/publication bindings pass.

## Checkpoint 2026-10-13 21:09 UTC

All four cases have verified preparation markers and exact 8,544 transferable
origins each. Active books: XAU NY7 4,050 / EET 4,045; BTC FIXED2 4,326 / FIXED3
4,290. Both XAU exhaustive saved-path audits and strict merges PASS (8,095 books,
178,090 monthly cycles). BTC accounts still finishing; final selection pending.

Ruling: replace BTC waiting supervisors only with a copied four-partition
supervisor. Read-only reviewer independently checked count4 ownership/full union
and generic merge/publication support. Verified exact old WAIT process identity
and stopped only those six supervisor/wait processes before launching replacements;
financial queues never stopped. Original auditor/merge/wrapper hashes unchanged.
New supervisors use existing verified markers, wait for all accounts, then run
four disjoint read-only audits per case; no count2 BTC audit was launched. Final
publication supervisor waits for all four exhaustive certificates and checks
fresh coverage, all source/checkpoint hashes, tests and browser.

## Checkpoint 2026-10-13 21:30 UTC

All 16,711 active account books complete; XAU exhaustive audits/merges PASS.
BTC disjoint count4 audits continue; FIXED2 account checks finished and rehashing,
FIXED3 account checks nearly finished. No financial reruns or source mutations.
Fresh 190 financial implementation hashes and four frozen auditors PASS.

Owned renderer file rechecks use eight read-only threads with bounded256-file
batches, after distinct1,980-file benchmark2.144s parallel versus14.285s serial.
New barrier/corruption/missing-late-batch regression observed RED then GREEN;
47scoped tests/Ruff PASS; independent threaded-publication-hash-review PASS.
Final supervisor still waits four exhaustive certificates, then executes fresh
coverage/publication/full suite/browser. Recommendation remains audit-pending.

## Completed exhaustive audit checkpoint

All four frozen read-only monetary audits and strict merges PASS:16,711books,
367,642cycles,2,554,961trade records including Octoberpartial. Source-count,
freshsource/input1,254path and exactfourcertificate bindings independently PASS.
Final coverage now zero missing sources/incomplete transferable accounts in every
case;1,969unavailable and three no-saved-execution declarations per case retained.
Recommendations final: XAUAK03; BTCG0133balanced withG0086profit/D012consistency
andG0118lowerobservedmargin tradeoffs. Actualgap/financing budgetoverruns retained.
Final publication supervisor is rehashing every audited result, then runs fresh
fullpytest/scopedRuff/browser; final publication status verification remains pending.

## Final publication verified 2026-10-13 22:05 UTC

SupervisorEXIT0. Comparison statusTRANSFERABLE_COMPLETE_INDEPENDENTLY_AUDITED,
fourboundexhaustiveauditsPASS,16,711rows/8,473pairedidentities/22shortlistrows and
zeropendingaccounts. Fresh1,642pytestPASS25.31s,scopedRuffPASS,32browserchecks
desktop/mobilePASS withzeroJavaScripterrors. Final-completion-verification.json
binds exact comparison/report/recommendation/coverage/log hashes. No financial
reruns,stress/tuning orPinechanges; source/input/frozenimplementation hashes exact.
