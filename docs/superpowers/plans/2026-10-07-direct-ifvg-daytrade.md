# Direct IFVG Daytrade Implementation Plan

> **For agentic workers:** Use executing-plans inline; anyreviewer explicitly
> non-Astra. Userauthorizesautonomousbase-methodresearch;no orders/Pinechanges.

**Goal:** TestdirectIFVGbasewithsufficientfrequency andfullcombinedaccountcriteria.
**Architecture:** Trustedobservationcache→causalATR/H1annotation→closedentryfilters
→existingstop/episode/accountengine. Signals andmetadata separatefromaccountstate.
**Tech Stack:** Python,existingStrategyEngine/LegacyScanner/localMT5cache.
**Spec:** `docs/superpowers/specs/2026-10-07-direct-ifvg-daytrade.md`.

## Global Constraints

- 360configs+3controls,bothcosts,1%risk,floatingDD≤10%,1–2avgday,≥3R/month.
- OriginalIFVGIDs/geometry preserved;Pineparityexplicitlyunproven.
- MetadatafromclosedM5/H1only,exactprefixannotation;oneposition/flat16NY.

## Review Focus

- FutureH1/entryopeningOHLC neveralterpastannotations/filterpermissions.
- MissingclosedATR/H1 means unavailable,notautoapprovedbiasedfeature.
- Unfilteredoriginalstop controlsretainrawsignalsregardlessfeatureavailability.
- Long/shortbody/zonestopmirroring andoutwardtickrounding.
- Dailydenominatorincludeszero-days;allcost/uncertainty/accountgatescombined.

## Tasks

- [x] Tests RED→GREEN forclosedmetadata/filterinvariance,missingcontext,symmetric
      zonegeometry,immutableoriginalIDs/entryplans;implementannotation/predicates.
- [x] `scripts/run_direct_ifvg_daytrade_search.py`:declare/hashes,source/prefix
      audits,363fullaccounts/ledgers/stability/frequency/unique shortlisttrades.
- [x] Independentreviewnon-Astra,frozenchallengerpunishmentwherejustified,
      Vietnamesereport/suite/lint/browser/localcommit;goalactiveuntiltrue.

Ruling: directIFVGmatches user'sexistingPineopportunitysequence betterthanmaking
Sweep/MSSmandatory. Adaptverifiedexistingobservationstreamfirst,discloseaccount-
state/paritydifference. Costifwrong: extra researchadaptation needsliteralPine
lifecycle implementation later;no unqualifiedparity/performanceclaims.

Evidence: GPT-6.1 Sol independently audited all 726 cost accounts, 12,253
annotations and 44,207 shortlist trades. PASS; no Important/Critical findings.
208 tests pass; Ruff clean; Edge desktop/mobile report checks pass.
No challenger punishment justified: all 360 normal configs fail stress DD.
120 frequency passers, zero combined passers. Best reported stress-R path:
1.1075 trades/day, 3.096R/month, DD 24.446%, three uncertain outcomes and three
reserve breaches. Rejected; goal remains active. Acceptance record:
`../2026-10-07-nas100-direct-ifvg-results.md`.
