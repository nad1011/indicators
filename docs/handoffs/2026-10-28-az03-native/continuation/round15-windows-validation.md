# ROUND15 Windows receiving validation

Date: 2026-10-31. Received commit `dcab4df71618034636cf2aff70a6bdca5b96b43a`
on `feature/az03-native-mql5`, parent `1fee1330b9ae42e6d9ed34d36ef928b798b5ef80`.
Actual Git fast-forward and diff: 46 files, 13099 insertions, 144 deletions.

**CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING. Live and Telegram disabled.**
Compilation and helper suites cannot close the missing native ceremony/export,
production bounded replay, restart restoration, or other authority findings.
No production install/attach, Confirm, migration Import/Commit, trade, SL/TP
change, key provisioning, or Telegram send occurred in this validation lane.

**Final scope:** user explicitly assigned this machine review and Windows/MT5
testing only. No additional product fixes after that instruction. All remaining
implementation belongs to the other machine; start from ROUND16. Existing
earlier edits remain in this handoff, including incomplete Python258/native259
path work, which must not be mistaken for a finished cross-language repair.

## Findings and repairs

The first actual build6230 contracts invocation failed with 101 compiler errors
and 13 warnings. Mechanical repairs use the existing string digest API, pass
proof wrapper `.bytes` to the byte-array encoder, move the process marker to
the scope where it is compared, correct duplicate fixture locals and a missing
error argument, and use int for private ArraySize-derived cursor offsets.
Serialized fields and generated StateCodec are unchanged.

The runner omitted all three new clock suites from ValidateSet. The selectors
now reach the existing guarded dispatch; prerequisite refusal remains tested.
The Python evidence validator also omitted their compile selector checks. A
synthetic summary with the right count and wrong/missing compile define was
accepted. Six negative tests reproduced that flaw and now require the exact
clock suite define. Synthetic validator tests are not MT5 execution evidence.

The registry counted only each new suite's own assertions and omitted the
common runtime-build assertion. Actual provisioning produced61/0; producer
produced58/1 before fixture repairs. Registry corrections require a fresh run.

Producer's failing frozen-lineage fixture used an orphan transition and an
unrelated malformed step. The approved plan explicitly leaves the old policy
active until a recovery transaction commits. The repair tests a valid old
continuation without installing authority, and separately supplies a retained
committed successor to test refusal of frozen old-lineage coverage. Do not
change production replay to freeze a lineage merely on an orphan record.

Integration setup constructed a magic9799 controller while its clock map and
policy remained bound to magic1. Configuration Confirm correctly refused;
the fixture then used an unconfigured producer and crashed in PollFromSource.
Bindings are corrected before digesting the map; unsafe dependent fixture
calls are gated. The unconfigured producer crash is also checked separately.

Full Python baseline: 2 failed, 2866 passed, 22 skipped in172.44s. One stale
activation arithmetic assertion omitted three actual ClockMaintenance cases;
it now explicitly accounts for all three, retaining the40 activation cases.
The other failure was Windows WinError10053 in a legacy web security test;
all three scoped security cases passed on rerun without changing web code.
Scoped Ruff initially reported36 errors. Import/unused-variable/formatting
repairs preserve existing canonical percent-format preimages.

## Verification ledger

Local raw evidence is retained under `.tmp/round14-validation/` and
`.tmp/round15-validation/`; these directories are not a portable proof bundle.
Do not quote the following as release evidence or erase earlier failed runs.

| Invocation | Actual result | Evidence |
| --- | --- | --- |
| contracts-baseline | Compile101errors/13warnings; no runtime | nonce50fa7c6868ac4da99d8ec98bd286cbd5 |
| contracts-compile02 | ACCEPTED; compile0errors/0warnings, build6230 | nonce2739c2604b9440c1bec0fc4ac9c5b83d |
| provisioning01 | REJECTED;61assertions/0failures, registry60 | noncea1c91a0095c74a21850deff81fb2970b |
| producer01 | REJECTED;58assertions/1failure, registry57 | nonce54a7d6f7c4c8472d8dc66ed9b2f0ffe6 |
| producer02 | ACCEPTED;60assertions/0failures, compile0/0, build6230 | nonce21a1ab2e85104126afb1e70ddcd100a5 |
| integration01 | REJECTED; setup failures, invalid pointer, no summary | noncea9e3136fba84435c8ecdae410532a01e |
| integration02 | REJECTED;49assertions/9failures, no crash, compile0/0 | nonce8512c63830f147c78a5fc6409bd68197 |
| integration03 | REJECTED; tester virtual Sleep loop, no summary, compile0/0 | nonce9263ddc83a99426b839d744bf8e29a1e |
| integration04 | REJECTED;49assertions/5failures, compile0/0 | nonce049e2ed6f31c44afa9d8394fa4a1be31 |
| controller01 | REJECTED;332assertions/7failures; harness+actual EA compile0/0 | noncefa3d1c9dc79d495f97b6295b072d3988 |
| Python final01, before final runner/fixture regressions |2871passed/22skipped,149.95s,exit0 | pytest-final01.log |
| Python final02, before second integration fixture correction |2880passed/22skipped,149.12s,exit0 | pytest-final02.log |
| services01 | ACCEPTED; harness+actual service compile0/0, build6230 | nonce5ec29cd8b28a49af9d7bee80ec58ae14 |
| New selector validator RED |9failed:6selector checks+3count checks | new-suite-evidence-red.log |
| New selector validator GREEN |6passed | focused pytest |
| Final runner tests |25passed/3skipped; registry61/60/49 | runner-final02.log |
| Final clock_provisioning | ACCEPTED;61assertions/0failures | nonce6e7a46661e594f94bf83fccfc563a53f |
| Final state | ACCEPTED;103assertions/0failures | nonce0ba8a678d4444cee82c0ce4089a521e9 |
| Final contracts | ACCEPTED;135assertions/0failures | noncee71502839dc84c00a2018de8dde32f7d |
| Final clock_producer | ACCEPTED;60assertions/0failures | nonceea627e4cb1d74fd0bb5bce1d89e7e056 |
| Final services | ACCEPTED;348assertions/0failures; actual service compile0/0 | nonce2e3e8bb12201427db78bd581e4ce30ca |
| Python final03, final working source |2880passed/22skipped,151.82s,exit0 | pytest-final03.log |
| Path-boundary pure Python RED/GREEN |1failed, then63focused tests passed | path-boundary-red/green.log |

The seven final selected native invocations cover1088assertions with12failures:
five suites707/0, integration49/5 and controller332/7. All seven describe the
same final native source map. Each selected compile had0errors/0warnings on
build6230. These are selected repair/regression lanes, not the complete release
matrix. Five GREEN invocations were independently revalidated against current
sources; the two failing suites correctly remain unaccepted. See the sanitized
`round15-windows-evidence-summary.json` for exact source hashes, per-invocation
acceptance, summary/provenance digests and all16retained runs. Raw local
provenance/binaries/private bootstrap files are not bundled or published.

Final project-config scoped Ruff and git diff --check PASS. Generated native
StateCodec is unchanged against dcab4df. Test terminal/tester processes exited;
the wrapper restored isolated-demo tools and checked their hashes after runs.
No production terminal was started or closed by this final validation lane.

Integration02 failures: `clockint_config_confirmed`,
`clockint_policy_confirmed`, `timer_replays_producer_frame`,
`repeat_frame_idempotent`, `restart_requires_new_pair_and_preserves_mapping`,
`checkpoint_commit_before_feed_watermark`,
`coalesced_frame_postcommit_readiness`, `marker_race_refused`,
`clockint_bar_h1_completed_successor`. Binding repairs remove the crash cascade
but do not establish successful configuration/Timer adoption. These assertions
were failures in integration02; integration04 below supersedes that list.

Integration04 narrowed the remaining failures to `timer_replays_producer_frame`,
`repeat_frame_idempotent`, `restart_requires_new_pair_and_preserves_mapping`,
`checkpoint_commit_before_feed_watermark`, and
`coalesced_frame_postcommit_readiness`. Timer explicitly reports service blocked
with `operating_artifact_missing`, sequence0. Five actual artifact filenames at
the259UTF16 intended-path boundary were truncated to63hex characters; retained
bytes hash to a64character name with exactly that prefix. Separately, coalesce
replay reached READY with45correct rows/300mapped seconds but exact coverage
digest equality failed. Producer reconstructs BuildRecords after commit rather
than using the committed coalesce digest. These fixes were reviewed as proposals
but NOT applied to native. See `round15-path-coalesce-review.md`.

Controller01 failed these7assertions:

- `completed_rejection_reaches_controller_management_phases_0`
- `controller_manages_both_phases_across_advancing_native_observations_0`
- `phase_progress_retains_independent_original_risk_and_manual_consent_0`
- `completed_rejection_reaches_controller_management_phases_1`
- `controller_manages_both_phases_across_advancing_native_observations_1`
- `phase_progress_retains_independent_original_risk_and_manual_consent_1`
- `clock_recovery_timer_accepts_operating_frame`

An observed logging gap after local_input_bound_directory lasted about299s;
the suite later resumed and completed at10:01:28local time. The exact slow
operation remains unlocalized. Source review does not establish a new Load
algorithm bug. The retained latency review was written while it was waiting;
its proposed diagnostic boundaries are suggestions, not performed probes.

## Open implementation work

Read `round15-clock-authority-review.md` for the seven source findings and
`round15-mechanical-review.md` for the narrower first patch review. None of
these open findings is resolved by the compiler repairs:

1. Service policy loader does not verify committed journal authority/export.
2. Native initial Confirm lacks candidate request/replay/ValidateCandidate,
   current quote validation and committed-authority export/repair.
3. Controller Timer still starts unbounded full-prefix replay, rather than
   retaining a cursor with at most256new records processed per Timer.
4. Python Confirm accepts incomplete account/evidence summaries, future times
   and missing replay/lease evidence.
5. Producer restart loses retained coverage/proof/coalescing view.
6. Same-head lease identity equality was removed without a valid contract.
7. Native/Python absent optional-text encodings differ. Preserve frozen native
   StateCodec and explicitly resolve affected sidecar compatibility.

The wrapped-head capacity768 calculation and associated48h retained-byte
budget also remain open. Existing ROUND14 limitations and independent trust,
Observe and release gates remain in force.

## Device boundaries

The other machine can implement/review the remaining source and Python
contracts, add native fixtures, and perform Linux Python checks on a COMPLETE
checkout. It must not claim native tests ran or mark these code gaps as only
external operator gates. A return must identify every unimplemented item.

This Windows machine only reviews and tests the source returned by the other
machine. All further source fixes and implementation belong there. Fresh
build6230 validation after its final source freeze, and actual installer/monitor
and authorized operator ceremony/migration/Observe, remain separate gates.
Real Observe still requires two complete broker trading days, a rollover and
an accepted setup on the final identity. Independent trust C1-C8, final review
and the user's separate Live decision remain open; production trust is empty.

Risk stays USD1000 price loss, 1% of original USD100000, with costs additional;
TP2.25R, structural SL, liquidity BE, regions, multiple positions and account
guards remain unchanged. No financial research rerun or Pine change.
