# ROUND14 M4 — empty SHA256 and refusal sentinel review

Reviewed the complete five-file frozen delta against `c09aa89`, plus actual retained native contracts RED/GREEN provenance, summaries and assertion journals. No tests, verifier, native runner, source/test edits, subagents, account actions, Live or Telegram. This report is the only file written.

## Verdict

**PASS for the narrow M4 source change and demonstrated contracts regression. No Critical or Important findings.** Controller confirmation and the newly started full Python run remain separate validation outcomes; this report does not claim either has completed.

## Source assessment

`AZBinaryDigest` adds only the `ArraySize(bytes)==0` branch, returning the canonical lowercase SHA256 empty-preimage digest `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. This is the correct standard digest. Nonempty input retains the exact prior CryptEncode path. No field encoding, record framing, authority check, clock continuation, expiry or runtime-anchor behavior changes.

The three literal native vectors cover empty binary input, empty operating text through its real helper, and unchanged SHA256("abc")=`ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. Registry and certificate minimum both increase132-to135, with no expected-failure exemption.

The five-argument recovery refusal case now explicitly initializes the candidate configuration ID to `unmodified-candidate` and checks that exact sentinel after the existing `clock_recovery_checkpoint_required` refusal. It preserves the original error/false assertions and tests the assigned prior value, avoiding reliance on an uninitialized/default NULL-versus-empty string. The production recovery function is unchanged.

Only `BinaryIO.mqh`, `ClockMaintenanceCases.mqh`, `ContractCases.mqh`, `suites.json` and `certificate.py` differ in this scoped delta. No artifact reader, runtime-gap workaround, service acquisition, policy/Confirm path, legacy state codec, migration/reference data, risk or strategy logic changes were introduced.

## Evidence inspected

| Run | Nonce | Actual summary | Actual vector journal |
| --- | --- | --- | --- |
| RED | `a5925eb83d5f45f4ac670958a023d919` |135assertions,2failed|Exactly the two empty-input vectors fail; abc passes|
| GREEN | `d2f92e43cd08432da3c5c4513e475b66` |135assertions,0failed|All three vectors pass|

Provenance paths are `.tmp/round14-validation/native-contracts-empty-sha-{red,green}/<nonce>/provenance.json`. Both report native6230,0compile errors,0warnings and0remaining private agents. Each actual summary's SHA256 matches its provenance. GREEN's89source hashes match the frozen current checkout. RED differs from current source only in `BinaryIO.mqh`, as expected for the isolated empty-input fix. This establishes a meaningful RED-to-GREEN change rather than a fixture/count-only pass. The coordinator reported GREEN accepted; this reviewer did not rerun acceptance verification.

## Remaining boundary

The controller runtime check-gap behavior remains Task4. Empty HTTP artifacts still need the separately planned reader/writer support; correctly hashing an empty body does not certify its retained proof or grant readiness. Acquisition, immutable storage, bounded replay, native ceremony, historical/bootstrap evidence and production/operator gates remain open. Original100k/USD1000 price risk, TP2.25, structural SL, observed liquidity BE, regions and account guards remain unchanged. Live and Telegram remain off.
