# AZ03 Observe Provisioning Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Complete authorized clock/configuration preparation with fixed USD1,000 price risk per entry.

**Architecture:** Preserve the existing native controller and journal. Add a narrowly scoped explicit append-only clock maintenance action and a named initial-capital risk budget. Encode the actual unconfirmed configuration locally; activation remains separate.

**Tech Stack:** MQL5, Python, PowerShell, isolated MT5 Strategy Tester.

**Spec:** `docs/superpowers/specs/2026-10-30-az03-observe-provisioning-design.md`

## Global Constraints

- Initial capital USD100,000; price risk 1% = USD1,000, independent of current equity.
- TP2.25R, structural SL, liquidity BE, regional locks and multiple-position policy unchanged.
- Daily3%, total floor90,000, operational buffer200 and aggregate margin/exposure checks unchanged.
- No inferred broker DST, consumed-history rewrite, automatic native confirmation or production Live.
- Private binding, ledger and credentials stay out of Git; Telegram sends require separate permission.

## Review Focus

- Broker fall-back produces repeated wall times: reject overlapping server intervals; preserve explicit gaps.
- Existing Observe/driver collection identity must survive an extension with increasing service sequence.
- Current equity falls/rises: sizing remains1,000 while account-wide admission can still refuse.
- Failed extension must preserve the exact previously committed state and remain restartable.
- Actual proposal expires during preparation: mark expiry explicitly; never call stale configuration ready.

### Task 1: Native initial-capital risk

**Files:** `mt5/Include/AZ03/Risk.mqh`, native Risk/Execution/Management/Controller cases, `src/az03_native/fixtures.py`, native risk Python checks.

**Interfaces:** existing `AZSizeFromSnapshot`/`AZAdmission`; expose named initial-capital/fraction/budget constants.

- [x] Add assertions for20lots/1,000USD at50USD per lot,9.17lots at109USD per lot, independent840USD cost reserve, nondecimal flooring, minimum-lot refusal, different equity and unchanged aggregate limits.
- [x] Run native risk against old implementation and retain failing assertions.
- [x] Use one named1,000USD policy in sizing/recheck/admission. Update affected execution fixture expectations honestly; preserve fixed original-position fixtures.
- [x] Run risk/execution/controller behavioral suites; update exact case registry and independent summary validator.

### Task 2: Explicit append-only clock maintenance

**Files:** new `mt5/Include/AZ03/ClockMaintenance.mqh`, `Controller.mqh`, `Panel.mqh`, native Controller cases, `src/az03_native/control_pack.py`, `tests/test_az03_native_control_pack.py`.

**Interfaces:** `AZClockAppend(const AZClockMap&,const AZClockMap&,AZError&)`; existing typed `AZLocalConfiguration` for action `clock_extension`.

- [x] Add failing native accepted append/restart and mutation/exposure/identity rejection cases; Python encoding case.
- [x] Validate immutable prefix/envelope/lineage, sorted nonoverlapping server/UTC intervals, fresh evidence and bounded forward growth.
- [x] Require identical non-clock configuration and Observe/flat/resolved state; stage map replacement using existing Restore before commit. Preserve service sequence and require fresh matching service map.
- [x] Run native controller/services/feed plus Python proposal tests; retain actual results.

### Task 3: Actual bound proposal and handoff

**Files:** local ignored preparation script/private setup files; `docs/az03-mql5-ea.md`; ROUND10 continuation addendum.

**Interfaces:** `write_control_proposal(document, types_source, output, write=False)`; existing private binding/anchor evidence.

- [x] Reconcile retained independent alignment bounds against all supplied M5/H1 open/close/successor timestamps. Construct explicit NY rows from installed IANA data, retaining version/hash.
- [x] Capture actual symbol economics read-only; bind exact current-source build/reference, retain immutable unconfirmed proposal and expiry manifest. No external action from encoding.
- [x] Run scoped Python, full Python, native relevant suites and independent final code review. New installation requires fresh accepted runtime-matching provenance.
- [x] Document exact outputs, verification scope and any remaining user-only attach/confirmation or expired evidence. Keep release pending and Live disabled.

All implementation/preparation checks above are complete at the bounded scope.
The private proposal is explicitly expired/not-ready; current operating clock
coverage, actual Observe attachment and native confirmation remain outstanding.
This plan does not complete the main plan operational/release gates.

Results: `docs/handoffs/2026-10-28-az03-native/continuation/round11-risk-clock-provisioning.md`.
