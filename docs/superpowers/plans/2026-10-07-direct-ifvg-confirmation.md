# Direct IFVG confirmation implementation plan

Superseded before simulation by user steering: defaultTP2, support-conditioned hold/
trail, liquidity-rejectionBE, fixed90%initialcapitalfloor. See
`2026-10-07-supported-tp2-fixed-floor.md`. No obsoleteTP3/TP5grid may be started.
Original-context/confirmation integration was TDD implemented (5tests passed),
including delayed entry reordering/overlap, before the steering arrived.

Execute inline under existing autonomous authorization. Spec:
`../specs/2026-10-07-direct-ifvg-confirmation.md`.

- [ ] Inspect and reuse40 reviewed `EntryRule` definitions and immutable confirmation
      helper. TDD integration: original body filter unaffected by confirmation candles,
      waiting stop/gap cancellation, original+decision clock permissions, future opening
      intrabar invariance, delayed entry sorting/overlap and immutable source snapshots.
- [ ] Source/hash/annotation chain, declaration1,440 configs before outcomes; full60month/
      1,293day gates; reusable confirmation, membership, execution and rejection ledgers.
      All36 immediate references match prior paired fingerprints. Persist unique shortlists,
      trades/stability for all basic passers. Full promising paths alone freeze/punish.
- [ ] Independent GPT-6.1 Sol source/numerical/causal/frequency/stability audit. Vietnamese
      report, appropriate tests/lint/browser verification, result record and local commit.
      No Astra/orders/production scoring changes. Goal remains active unless fully achieved.

Current status: spec/plan declared after completed temporal experiment (HEAD9ac07d9).
No direct-confirmation integration code or simulation has run yet. Prior confirmation
tests belong to sparse Sweep/MSS universe and do not prove this dense IFVG experiment.
