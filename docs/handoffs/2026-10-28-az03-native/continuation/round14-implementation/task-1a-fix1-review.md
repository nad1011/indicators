# ROUND14 C1a FIX1 — independent source and evidence review

Base: `0a67487f5af305b0e392f2e90dad74528d0e388f`. Reviewed the full frozen C1a working-tree delta, including untracked `RawProofCodecCases.mqh` and `tests/test_az03_raw_v2_codec.py`, against the approved plan and locator amendment. Also read the implementation reports and actual fresh native provenance/summaries. The subsequent authorized Python-only maximum-sequence golden improvement was inspected; no native/product bytes changed after the validation freeze.

Read-only review. No tests, verifier, native runner, source/test edits, subagents, account actions, installation, Live or Telegram. This report is the only file written.

## Verdict

**PASS for C1a FIX1. No Critical or Important findings. The codec deliverable is suitable for the coordinator's narrow local commit.** This does not accept the complete operating clock, current controller suite, production data, operator ceremony or release.

## Contract and implementation

- `Types.mqh` now holds raw `uchar payload[]`; native `Octets` and Python raw-length encoding use a nonnegative little-endian four-byte length followed by exact bytes. Record codecs hash all preceding canonical fields and raw payload, excluding only final Text(digest). Independent native/Python fixtures pin raw `00 ff 80 41`, literal digest `9a735fca1da47b23ddc8a8a08528b0acc26e14ae87e335cb16f58ce22c0ed68d`, exact native record bytes, and independently packed wrapped batches at sequence1/1048576. Their literal complete-wrapper hashes agree.
- Complete records are bounded at65536bytes, including metadata and digest, through both standalone and batch codec paths. Complete committed wrappers are bounded at1048576bytes on encode/decode, with correct UTF8 format length and outer hex expansion preflight. Native and Python boundary fixtures cover exact acceptance and overflow refusal. Existing primitive encodings are unchanged; the new Position accessor/Octets method are additive.
- Raw-v2 batch/head wrappers and prototype-v1 rejection are explicit. The71character `v2-<SHA256(complete wrapped batch)>.bin` name is derived only after wrapping. Both replay implementations require canonical head/predecessor name equality with the linked SHA before a store read, then separately hash actual bytes. Existing batch/record sequence, digest and replay checks remain present; the conversion removes hex decoding of the record payload without removing proof checks. Unknown/traversal/uppercase/truncated/extra/sequence-style locators and actual byte mutation have negatives.
- The direct producer uses the actual Common data directory plus `Files` and its bound home to check absolute259UTF16-unit capacity before proof directory creation/write. Batch/artifact/head destinations are included. Native/Python fixtures cover the173/174home boundary, supplementary Unicode units and relative-path refusal. The current direct writer adds no staging suffix. Task3 still owns short staging names, full writer initialization, immutability, complete evidence accounting and prototype-home refusal.
- Shared bytes-to-hex conversion now uses a preallocated ASCII buffer and exact lowercase digits; framing/output semantics remain unchanged. The applicable native wrapper boundary cases passed. `AZBinaryDigest` was not changed.
- `save_closure` validates supported primitives within the requested reachable closure. Unrelated raw proof arrays no longer break strategy/state generation, while a reachable unsupported primitive still refuses. Generated `StateCodec.mqh`, migration, historical clock APIs, state/trailer field encoding, reference/oracle files and risk/strategy logic have no C1a changes. The old literal historical helpers remain intact.

## Fixture containment and truthful registry

Optional delivery uses distinct magic9863 consistently in producer/config/credentials; no other fixture uses that binding value. Six positive required producer/loop Configure paths retain their failed assertions and return before dependent writes or Step on failure. Negative setup cases and ownership/journal restrictions remain unchanged. All52 optional assertions remain; services still require348 total assertions. The contracts registry and certificate minimum correctly increase from93 to132 for39 added codec assertions, with no expected-failure waiver.

## Evidence inspected

Actual provenance and summary files were read at these retained run paths:

| Suite | Nonce | Summary | Compile/runtime |
| --- | --- | --- | --- |
| services | `989b5c6a85374ccd9122d3da87e5e3c4` |348assertions,0failed|0errors/0warnings;6230|
| contracts | `1f619e2e25084c15a99508ef949e7d44` |132assertions,0failed|0errors/0warnings;6230|
| state | `a0fdc2c47f914eafa2a67e4e26cc3d0d` |103assertions,0failed|0errors/0warnings;6230|

Each is under `.tmp/round14-validation/native-<suite>-rawv2-fix1/<nonce>/provenance.json`. Summary file hashes match their provenance entries. Every source hash in each retained provenance matches the current checkout; no frozen native source drift was found. The coordinator's separately executed actual-checkout verification reports `accepted:true` for all three, also recorded in `docs/handoffs/2026-10-28-az03-native/continuation/round14-codec-native-results.md`. This reviewer did not rerun that verifier.

Latest focused Python evidence is94passed/1native opt-in skip in1.59seconds, with scoped Ruff and diff check passed, as recorded by the implementer. The matching tests were read. The earlier2757passed/22skipped full-suite result remains pre-FIX1 evidence and is not represented as a current full-suite rerun.

The earlier260character FileOpen failure and identical-byte shorter-path success remain retained RED evidence. The fresh services completion demonstrates actual fixture publication after this correction; it does not certify the future immutable writer or continuous per-request acquisition.

## Remaining authorized milestones

C1b sidecars, Tasks2–5 acquisition/writer/cursor/controller/certification, exact runtime-gap behavior, valid-empty-input SHA256/recovery, historical bootstrap, and the real operator/Observe/trust/release gates remain open. The codec change neither repairs nor conceals those deficits. No candidate/export policy authority, Live/Telegram delivery, account mutation, clock-gap inference, proof-stream reset, archive conversion or new financial research is introduced. USD1000 price risk on original100k, TP2.25, structural SL, observed liquidity BE, regions and account guards remain fixed.
