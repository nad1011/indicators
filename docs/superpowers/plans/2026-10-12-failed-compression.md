# Failed compression implementation

1. Tests/test_fixed_liquidity_management.py RED: mirrored sweep/rejection BE;
   no BE from threshold alone/FVG alone/sameclose1R; guards reject target
   extension/trailing. Implement fixed_liquidity_management.manage exact wrapper.
2. Tests/test_failed_compression.py RED: mirrored first outside/reclaim, prior
   references, full-legstop, earliesttokens/prefix. Implement FailureRule and
   scan(bars,contexts,spec,rule) in failed_compression.py. Pin weakfirstreclaim,
   oppositeovershoot, two-sidedbreak, expiry/timeout/freshreferences/gap/cashDST,
   H1futurecontext and longonly. All targetratios2.25, no exposed alternative.
3. Isolate fixed_structure_account.py from reviewed compression_account,
   execution_rule contract and immutable campaign guards. Test actual executable
   stop/target/fees/risk and equality to prior economics with correctsettings.
4. Independent prereview; repair findings RED/GREEN before declaration.
5. Runner run_failed_compression.py freezesallmodules/runner, integrity/native
   checks, fixedfourprofiles andsource/decisionprefix. Regenerate S04 and actual
   monthly accounts, store allsources/dispositions/cycles/quality/CSV.
6. Independentaudit actualsources/accountpaths/BE/locks/economics/floors/quality.
7. Present fullobjectives, immutable oldresults, explicitTP2.25newconstraint.
   Browser/hash/fulltests verification. No promotion of a failedcandidate.
