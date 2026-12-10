# AE03 M5 structural protection implementation plan

> Execute inline using executing-plans/TDD; independent requesting-code-review.

Goal: test unchanged AT protective structure directly on AE03 without AR02 gate.
Architecture: original S04/O02 parents, BookRule, existing M5ProtectionRule,
immutable physicalmerge and account. No new scanner or account behavior.
Tech: Python, pytest, SQLite readonly, existing CSV/GZ/HTML export.
Spec: ../specs/2026-10-12-shared-source-base-m5-protection-design.md.
Continuous research authorization persists; no commits or repetitive approval.

- [x] tests/test_shared_source_base_m5_protection.py RED then GREEN: exact AE03
  prepare+merge control; no added gate rejects opposite dualH1; requiredrefusal
  reveals opening at collision; optional exactidentity; original formationtokens
  and ATR/priority unchanged in M5 protection (reuse suppliedAT behavioraltests).
- [x] scripts/run_shared_source_base_m5_protection.py AU01..04; OUT shared-source-
  base-m5-protection-20261012, BASE shared-source-book AE03. apply_protection
  delegates directly to protect_sources; no filter_sources. Frozenparents,
  H1/O02, M5timeline, protection/mergejournals, two prefixes, exactsource and
  22cycles, freshdiagnostic/native69/quality/code/spec, overwriteguard.
- [x] Independent pre-run/source+runner tests/Ruff/fullsuite. Fresh exactcache
  integrity/native checks before one88cycle run; no oldcache/stress/TP changes.
- [x] Independent rawM5/allobjects/journals/collision/88accounts/path/BE/risk/
  regionlocks/floor/TRUEsurviving-closemargin/quality/export/hashes; primaryrerun.
- [x] Finalize all reports/browser/hash/results/AGENTS/ledger and explain all
  win/profit/frequency/consistency/risk tradeoffs. Keep goal active if unmet.
