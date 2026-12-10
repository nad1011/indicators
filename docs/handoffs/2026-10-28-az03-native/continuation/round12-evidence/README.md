# ROUND12 portable evidence

These are selected historical reports and a redacted hash summary, exported at
the user's requested stop/transfer. Read `CONTINUE-HERE-ROUND12.md` two directories
above and the cross-device completion plan before resuming.

Reports are append-only histories: an initial WIP/pending paragraph is followed
by the actual final result. The final Task2 verdict is **spec/code approved**,
native324/0 on runtime6230 and Python67passed/3skipped at source commit1fc2e3f.
Task1 design fix1 is **reviewed at design-contract level**; clock implementation
approval/code/coverage are still pending. The latest user direction is stop and
transfer, not continue product implementation on this sending machine.

`task-2-native-summary.json` includes only suite counts, source/artifact hashes,
compiler/runtime versions and protection outcomes. It is deliberately not a
native provenance input. Raw bindings/binaries/proofs and account state are not
included; missing raw artifacts must be privately transferred or rerun on a
proper Windows target. No test ran merely because these reports were copied.

`manifest.json` binds the explicitly listed portable files. Its own bytes are
bound by Git, not by a circular self-checksum. Review reports are ordinary
independent task reviews; they are not signed production release reviews.
