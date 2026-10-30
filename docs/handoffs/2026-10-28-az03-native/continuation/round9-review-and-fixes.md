# ROUND9 — Windows review and fixes

Base `265e3426d0e996c8076ba6683b76789e3279c0a3`; final outcome:
Windows code/test verification passed, production release pending, Live disabled.

## Scope and review

Reviewed ROUND8 source and real Git diff against ROUND7 `448dcb2`.
Verified supplied Git blobs: ROUND8 handoff `0f1180f9a2d0049018399d7e24b637e8f574ff1e`,
trust_record `b68128ff5c1002d14ac46c644257fc6a86a57868`, broker_driver
`c78302e70981535f00822e7a810c98148bc9c283`, migration
`f4e10602f12d6f6d0be8fd8cc5b91b775a0ca727`.
All82 native hashes match ROUND7 and all19 retained proofs pass the current
validator. No MQL5/registry/runner change this round.

Fresh independent reviewer `/root/round9_review` (`gpt-6.1-sol`, high; not Astra)
reviewed Python trust/startup/quote mirror changes and ran150 scoped tests.
No Important/Critical production runtime defect confirmed. Review found stale
resume fixtures, missing strict nonfinite parser refusal, and a process-audit
limitation for dynamic `__import__`. Parent verified findings before changing code.
This is a code review, not a pinned reviewer signature or production approval.

## Confirmed changes

1. Baseline full Windows:4failed/2659passed/22skipped,131.58s. All4 failures
   were resume tests sending fresh-install attestation after a durable fence.
   Changing only resumed calls to running-EA attestation corrects the fixtures;
   fresh-install-on-fenced production refusal remains. Actual Windows CLI demo
   independently confirms the asymmetry and idempotent running resume.
2. `parse_observe_startup` accepted JSON NaN/Infinity that the former `_document`
   loader refused. Four new regressions initially failed (3parser +1CLI), then
   passed after restoring `parse_constant` rejection. CLI refuses before fencing
   and names the startup procedure. No demonstrated trading/activation bypass.
3. Corrected EA guide + Stage5 checklist deferred wording for ROUND8 item(f).
   Historical Stage5 report remains historical and is explicitly superseded.

Scoped final116passed/1skipped; final full Windows2667passed/22skipped,145.81s,
without PYTHONPATH. Scoped Ruff pass. Logs in `round9-evidence/`.

## Windows checks and limits

Fresh execution suite214/0, compile0/0, runtime6283. Existing O1 assertions
included; no assertion-count-only inference from an early return. Retained native
summary is the exact run output. Native provenance validated with current source.
Nineteen ROUND7 proofs were revalidated, not rerun; source82 map matches exactly.
smoke-red is expected to fail one assertion; all accepted under suite policy.

Fence fixture ran actual CLI subprocesses using redirected ProgramData/APPDATA/
LOCALAPPDATA and synthetic home/broker. Valid staging and running resume succeeded;
missing/non-dict/stale/fresh-on-fenced/finalize-without-receipt refused. No real
MT5 attestation, ownership cutover, attach, import or committed_native demonstrated.

Trust fixture imported the actual CLI and replaced only certify() with a labelled
passed-certificate fixture having `review_max_age_days=None`. Actual trust-record
reader and dependency loading succeeded on the current checkout, and activation
reader refused the age policy with exit1. This is wiring evidence, not production
certificate generation. Generated checksum record is NOT independently approved;
pins remain empty. Dependency audit actual tree finds exactly cryptography50.0.2.
Audit does not catch every dynamic import and is not wired as a runtime gate.

Real Observe, full release evidence, installed monitor/endpoints, user MT5 commit,
trust ceremony and separately reviewed activation integration remain pending.
G3 missing native-edge coverage and O1 direct BE-state assertion remain explicitly
deferred. No Telegram send/account order/production install was performed.
