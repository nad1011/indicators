# Compression breakout implementation

1. RED tests in tests/test_compression_break.py: mirrored box break, frozen
   priorATR, no future/currentsource reference, whole-legSL and true extrema clocks.
2. Implement CompressionRule and scan(bars,spec,rule) in
   src/indicators/compression_break.py, returning setups/decisions. Test weak,
   ambiguous, outside-open, body/location, no retry, expiry+fullyfreshsixbar,
   gapwarmup/cashDST and source/decision prefix equality.
3. Isolate src/indicators/compression_break_account.py from reviewed value account;
   replace rule contract, remove mean-room only. Test actualcash/quote/stop/risk,
   gross target and exact shared economics when value gate would permit.
4. Independent prereview before declaration; fix findings with RED/GREEN.
5. scripts/run_compression_break.py: four fixed C profiles, fresh integrity,
   native69hashes, allmodules frozen, regenerate actualS04, prefix checks and
   all22monthlycycles includingpartialOctober. Retain source decisions and fills.
6. Independent actual source/account audit; no qualifiers promoted until verified.
7. Update overview/browser/hash/fulltests and results note without changing old
   economics. Do not apply all-fail finalizer if a candidate qualifies.
