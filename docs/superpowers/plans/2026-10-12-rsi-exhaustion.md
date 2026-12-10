# RSI2 exhaustion implementation plan

Goal: research a distinct short-term exhaustion recovery entry with fixedTP2.25.
Spec: ../specs/2026-10-12-rsi-exhaustion-design.md
Architecture: isolated rsi_exhaustion.py scanner and run_rsi_exhaustion.py runner;
fixed account and liquidity manager unchanged. No production Pine changes.

1. RED independently computed RSI, mirrored recovery, priorATR, complete structural
   stop, no samebar entry, threebarexpiry, ambiguity/weakfirstconsumption,
   neutral/freshreferences reset, gap rewarming, filters/prefix.
2. Implement immutable rule and scanner; GREEN, scopedRuff.
3. Independent code review and repair findings before output declaration.
4. Fresh input diagnostic/native checks; freeze sources and run actual monthly
   S04 + fourJprofiles. Export all sources/dispositions/accounts/qualityexposure.
5. Independently audit actualsource/account/BE/SL/TP/locks/financing/margin/floor.
6. Publish full failures as well as winners; never redefine requested goals.
