# ROUND18 baseline note (Linux machine, implementation side)

- Base verified before any work: remote branch `feature/az03-native-mql5`, repo
  `nad1011/indicators`, head `5e67416250fd8e42281a8410da4912f6b2930775`
  ("docs(az03): ROUND17 Windows review and ROUND18 handoff; Live disabled"),
  parent `9d3a5981` (ROUND16 push). ROUND18 handoff blob
  `475ac563d9bcfd48d8e4c114886f06ccd0c5a94b` matched after fetching.
- New local tree ONLY: `~/workspace/az03/5e67416/`. Older trees untouched.
- Tree construction (documented because a full sequential MCP walk was too slow
  and was abandoned mid-collect): the tree is a copy of the ROUND16 base tree
  `~/workspace/az03/2c8e290/` (1447 files after removing `__pycache__/`,
  `.pytest_cache/`, `.ruff_cache/`, `.tmp/`, `*.pyc`), overlaid with exactly
  the three Windows-added documents at `5e67416`, each blob-verified against
  remote at that head: `CONTINUE-HERE-ROUND18.md` (`475ac563…`),
  `continuation/round17-windows-validation.md` (`109656cc…`),
  `continuation/round17-windows-evidence-summary.json` (`ebadd618…`).
  This is sound because the ROUND16 push changed only 41 files on top of
  `2c8e290`, and the ROUND17 Windows commit changed no source/fixture/runner/
  registry/configuration (per its handoff, confirmed by directory-diff of the
  two handoff dirs: the only new text files there are the three docs above).
- Spot-verification at `5e67416` (remote blob == local blob): `suites.json`,
  `OperatingClock.mqh`, `verification-summary.json`, `package-manifest.json`,
  `CONTINUE-HERE-ROUND17.md` — all MATCH.
- Known limitation, same as prior rounds: binary evidence artifacts (`.zip`)
  and the `sdd/` subtree were skipped by the original fetchers and remain
  absent locally; they are evidence binaries, not source, and no ROUND18 work
  depends on them. The "rollout checkpoint" named in the ROUND18 handoff was
  not found as a distinct new file in the two handoff dirs; if it is
  `verification-summary.json`, that file is unchanged at `5e67416` (verified).
- Windows ROUND17 results (recorded, NOT locally re-verified): full Windows
  Python 2958 passed / 22 skipped / 0 failed (224.18 s) on the ROUND16 closure;
  Ruff on ROUND16-changed Python PASS; EA compile 0/0 and service compile 0/0
  (build 6230, compile only, not deployed/run); native integration invocation
  COMPILE REJECTED 3 errors / 0 warnings, so native runtime assertions are
  NOT RUN on this closure and the 3650 registry total remains a prediction;
  installer/monitor/operator/Observe/trust not attempted after the blocker.
- Status at baseline: `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`. Live
  disabled, production Observe, migration Observe-only, trust pin EMPTY.
  No push in ROUND18 without a separate user go-ahead.
