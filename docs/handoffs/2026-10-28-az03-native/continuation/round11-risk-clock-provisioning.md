# ROUND11 — initial-capital risk and explicit clock maintenance

This continues the user's authorized clock/configuration preparation after
ROUND10. Initial capital is USD100,000; the corrected native price-risk budget
is **1% of original capital = USD1,000 per new entry**, independent of current
equity. Costs remain additional. No optimization or account backtest was run.

## Implemented

- One named budget is used in native sizing, converted-loss recheck and admission.
  Lot flooring/broker limits can reduce achievable risk. Different equity does
  not change the budget. Existing position stops, ATR, risk and TP remain intact.
- TP2.25, structural SL, sweep/rejection BE, regional locks, multiple positions,
  daily3%, total floor90,000, buffer200 and aggregate margin/exposure rules remain.
- Explicit `clock_extension` uses MT5 Review/Confirm. It requires requested
  Observe, a complete flat account and resolved entry/manual amendments. The
  old clock envelope/lineage/prefix and every non-clock configuration field stay
  byte-identical. Only ordered forward, independently evidenced intervals append;
  gaps stay uncovered. Server and UTC overlap/backtracking are refused.
- Feed/strategy Restore validates the staged map before commit. Populated native
  checkpoints, consumed regions, attempts, source cursor, collection identity and
  service sequence survive restart. Old service proof loses clock capability;
  newer matching evidence is required. Rejected proposals preserve state.
- An expired unchanged economics policy can be carried only through clock-only
  recovery. It is not renewed; current entry valuation still rejects it. Renew
  costs separately after restoring mapping, preserving the full map.

## Fresh exact-runtime verification

| Suite | Assertions / failures | Accepted nonce |
| --- | --- | --- |
| risk | 112 / 0 | `e7774f7ae7c24bc381d7c115bafe744c` |
| execution | 220 / 0 | `63c9f2954aa04595ae8e6ab179fe91f6` |
| controller | 209 / 0 | `9db4573dbe3d4ef1b51fb233344a6cc3` |
| services | 272 / 0 | `fe6c7ecf7e9b4a828758f814e183e2b2` |
| feed | 72 / 0 | `ce5dc622e64d4a91a9ff8eced4f8f72b` |
| management | 403 / 0 | `4d0e46a42c0b4bd794ae469ffabfff21` |
| observe | 52 / 0 | `a1b19192503c44dc9e3685ddad2009f0` |
| broker_sessions | 112 / 0 | `39ecd22d03b6463f9f300b283c980c13` |

All listed invocations passed complete current-source validation with production
MT5 closed and the normal environment guard retained. Runtime build6230, SHA256
`b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`.
Original isolated demo binaries were restored after testing. EA source build
`4fe32cc47b54211c1337dd8d4b7f3dc46c60e2f69ed82bff475055621a5cc0ec`; frozen reference SHA256
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

Full Windows Python: **2673 passed,22 skipped,0 failed**,158.61s. Scoped Ruff and
`git diff --check` passed. A fresh independent whole-change review led to added
populated-state, unresolved-intent, valid-exposure, collection-continuity and sell
coverage. Subsequent failures were stale old-budget fixtures, not disabled guards:
lot/cash/telemetry expectations were scaled consistently; selected two-fill BE
fixtures received synthetic daily capacity sufficient for both entries plus the
unchanged cost reserve. Production account allocation/rules were not raised.
Rejected/RED invocations are retained privately and are not installation evidence.

## Installation

Actual installer preview/apply succeeded. Independent post-install reads matched **50/50 file SHA256 hashes**; originals remain in backup transaction
`bea753090c87499ba0920b95ef6d2a54`. The installed header matches the private
proposal build/reference. Production terminal bytes remain unchanged. No chart/service
attachment, ownership change or AlgoTrading toggle occurred. MT5 can be reopened.

## Actual local configuration: prepared, explicitly NOT ready

The immutable private proposal is under
`%LOCALAPPDATA%\AZ03-Native-Setup\20261030\round11-bounded-observe-final4`.
It contains the exact binding/build/reference, captured symbol economics, retained
complete flat ledger anchor and42USD/lot BE reserve. Price risk comes from native
source policy, not an invented proposal field. Preview wrote nothing; explicit
local encoding and an independent typed binary decode matched the entire document,
wrapper length/checksum and `confirmed=false`. It has not been copied to native
`inputs/`, applied or confirmed.

Eight explicit broker rows cover the supplied warmup and the preserved legacy
watermark. They cover **255 completed M5/256 supplied** and **127 completed
H1/128 supplied**, including observed successors. Developing H1 future close is
not required by Feed and was not used to invent coverage. Mapping ends at the
recorded quote+1second, **2026-10-30T06:55:08+00:00**; it is expired and
`ready_to_apply=false`. Preparing historical evidence is not current readiness.
Oct24 is an explicit gap. Oct25's small Sunday session has21 paired returns
at+3h, correlation0.997544; alternatives and the small-sample limitation remain.
New York rows use installed IANA `America/New_York`, tzdata2026.5, with retained
TZif hash. No future broker DST/season rule is asserted. CME NQ return alignment
is bounded timestamp evidence, not independent broker-price certification.

The original migration artifact/projection remain unchanged: two consumed
regions, two attempts and the original completed-close watermark. Legacy Python
remains Observe with `live_authorized=false`; no sizing/state migration rewrite.
Private account identifiers, ledger, bindings and original provenance stay local.
Redacted summaries in `round11-evidence/` are not portable install/release proofs.

## Remaining operational gates

1. Refresh independently evidenced clock coverage for the actual operating
   interval and economics before producing an applicable new version. The bounded
   expired proposal must not be confirmed or represented as usable. Broker DST
   transition coverage remains unresolved; do not fill it using the NY calendar.
2. User-only MT5 attachment/Review/Confirm, fresh Timer/Observe publications,
   startup attestation, migration fence and native Import/Commit remain separate.
3. Actual monitor/service observation, production trust provisioning, two full
   broker trading days, rollover, an accepted setup and signed release evidence
   remain open under the main plan. Task14 cutover/Task15 release are incomplete;
   O1 remains open. Production Live stays disarmed.

No chart/service attachment, AlgoTrading toggle, migration fence/import/commit,
account order, SLTP amendment, Telegram send, commit or push occurred this round.
