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

- [ ] Tests RED→GREEN forclosedmetadata/filterinvariance,missingcontext,symmetric
      zonegeometry,immutableoriginalIDs/entryplans;implementannotation/predicates.
- [ ] `scripts/run_direct_ifvg_daytrade_search.py`:declare/hashes,source/prefix
      audits,363fullaccounts/ledgers/stability/frequency/unique shortlisttrades.
- [ ] Independentreviewnon-Astra,frozenchallengerpunishmentwherejustified,
      Vietnamesereport/suite/lint/browser/localcommit;goalactiveuntiltrue.

Ruling: directIFVGmatches user'sexistingPineopportunitysequence betterthanmaking
Sweep/MSSmandatory. Adaptverifiedexistingobservationstreamfirst,discloseaccount-
state/paritydifference. Costifwrong: extra researchadaptation needsliteralPine
lifecycle implementation later;no unqualifiedparity/performanceclaims.
