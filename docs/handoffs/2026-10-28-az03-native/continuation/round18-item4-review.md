# ROUND18 Item 4 — INDEPENDENT REVIEW (P4 diagnostics)

Reviewer: independent reviewer, not the implementer. Reviewed fresh from
source in local tree `~/workspace/az03/5e67416/` only (base
`5e67416250fd8e42281a8410da4912f6b2930775`). No older tree touched.
No push, no Live, no production EA attach, no migration commit, no real
Telegram send, no real trade/SLTP, no trust-key action, no guard loosened.
No native case is marked passed: all native cases remain NOT RUN.

## VERDICT: PASS WITH LIMITATIONS

The fixture, runner switch, and validator wiring are code-level correct
for their stated diagnostic purpose, with two Important interpretation
defects in the implementer report (F1, F2) that must be corrected before
Windows interprets results, and the limitations in §7 below. No stub/mock,
no secrecy leak, no runner weakening, and no control-flow change was
found, so nothing in this review blocks Item 5 on those four grounds.
The fixture code itself needs no change for F1/F2: both are corrected by
reading the recorded fields as specified in §6 of this review.

PASS here means code-level correct with Windows execution still owed.
It never means "diagnoses the bug". The six controller phase failures
and the roughly 299-second local-input delay remain OPEN and UNRETESTED
on this closure, exactly as the implementer report states up front.
Native compilation is UNPROVEN on this Linux machine (no Windows/MT5/
MetaEditor/PowerShell here); the Windows lane must compile the whole
harness (including the Item 1 repairs) before any P4 result exists.

## 1. Per-claim verification

### (a) DIAGNOSTIC-ONLY — VERIFIED

- Local-input literal asserts counted independently by slicing
  `AZControllerLocalInputCases()` → `AZControllerClockProof()` in
  `mt5/Tests/AZ03/ControllerCases.mqh`: **13** (`local_input_owned_journal`,
  `local_input_bound_directory`, `missing_service_cannot_supply_capability`,
  `complete_local_service_roundtrip`, `partial_service_marker_rejected`,
  `service_checksum_rejected`, `wrong_binding_service_rejected`,
  `trailing_service_bytes_rejected`, three panel-confirmation asserts,
  two publication asserts).
- New helper `mt5/Tests/AZ03/ControllerP4Diagnostics.mqh` contains zero
  executable `AZAssert(` calls (the single grep hit for `AZAssert` is the
  header comment "Print, never AZAssert, so they add zero native
  assertions"). It contains only `Print` helpers plus two string builders.
- `mt5/Tests/AZ03/suites.json` summed independently: controller **334**,
  total **3677**, no suite name containing `p4`. Standalone expected
  count 14 = 13 literals + 1 harness assert is consistent with
  `mt5/Experts/AZ03Harness.mq5:169-172` (`actual_native_version` asserted
  once by `OnInit`) and `Assert.mqh:7` (`az_assertions++` per assert);
  no other `AZAssert` runs on the standalone path (`AZControllerServiceFile`,
  `AZControllerOpen`, panel/telemetry/journal helpers contain none).
- Caveat: this tree carries no `.git` metadata, so the "files changed"
  scope could not be confirmed by diff; it was confirmed by grep (no
  `P4_DIAG`/`p4_standalone` reference in `mt5/Include/`, `mt5/Experts/`,
  or `mt5/Services/`).

### (b) REAL IMPLEMENTATION UNDER TEST — VERIFIED

- Local input uses the real `CAZServiceInputs service;`
  (`ControllerCases.mqh:341`) and the real calls `service.Configure(...)`
  (:343) and `service.Load(...)` six times (:349, :358, :366, :374, :381,
  :389). No stub, mock, or simulated Load exists in the helper or the
  case; the helper never calls `Load` itself, it only prints around the
  call site.
- Production `mt5/Include/AZ03/ServiceInputs.mqh` contains zero
  `P4`/`AZ03_P4_DIAG` references (grep clean). `Controller.mqh` and
  `Types.mqh` likewise contain no P4 wiring. The fake brokers
  (`CAZControllerPhaseBroker`, `ControllerCases.mqh:625-646`) and the
  fixture service are pre-existing harness artifacts, not new mocks
  introduced by this item; the report discloses that SLTP counts are
  fake-broker counts, recorded only.
- Management instrumentation wraps the real `controller.Init` (:732),
  `InstallActivationEvidence` (:736), `Timer` (:738), `Tick` (:740, :764,
  :770), `Health` and `State` calls. The setup loop uses the real
  strategy `Step` and feed `Configure`.

### (c) BOTH RUNS + RUNNER — VERIFIED, no weakening

- Selector (`ControllerCases.mqh:1054-1056`): under
  `#ifdef AZ03_P4_DIAG_STANDALONE`, `AZControllerCases()` calls only
  `AZControllerLocalInputCases()` and returns the fragment
  `"p4_standalone":{"local_input_only":true}`. Standalone isolation is
  real within a run: fresh locals (`CAZServiceInputs`, owner, journal),
  test-only magic `9732` (:339), and the run's own nonce root via
  `AZControllerOpen` (:100-101, `owner.Configure(AZStateRoot(),...)`).
  Default mode (`:1058-1059`) runs the full dispatch order unchanged:
  ConfigurationFix, IdleFix, ReceiptStageFix, ManagementFix,
  Publication, HistoryOnly, ManualConfirmation, NoClock, then Baseline,
  Receipt, Deadline, Bootstrap, LocalInput, Clock, Lifecycle,
  ClockExtension, ClockRecovery, ActivationDormant — matching the
  report's stated order.
- Runner (`scripts/test_az03_mql5.ps1`): the P4 delta is exactly four
  points — switch param (:10), controller-only guard
  (`P4Standalone requires -Suite controller`, :104), header define
  (:247), evidence flag (`$evidence['p4_standalone']=$P4Standalone.IsPresent`,
  :510). The EA-compile block (:310ff, "Actual production EA compile
  only; never deployed, attached or run") is untouched, the controller
  terminal timeout is still **600 s** (:431), and the runner still ends
  with the full validator `verify` step that throws on failure. No check
  skipped, no compile acceptance loosened, no new bypass.
- Validator (`src/az03_native/fixtures.py:334-337,370`): standalone
  with a non-controller suite is rejected; header define must match the
  evidence flag exactly (define present + flag absent, or vice versa,
  both reject); expected cases are 14 iff the flag is set, else the
  registry count. Flag absent therefore reproduces old behavior exactly
  (flag defaults to `False` via `.get`, define absent, registry 334).
  This strictly tightens, not weakens, acceptance.
- Gap: `run-native.ps1` (the Windows wrapper) is not present in this
  tree, so forwarding of `-P4Standalone` through it could not be
  verified here. The implementer report correctly does not claim it;
  the Windows lane must forward the switch there and must not edit the
  fixture to work around the wrapper (owner: Windows lane, §7 L9).

### (d) RECORDED FIELDS — VERIFIED except F1

- Both final Ticks captured: Tick 1 return saved as `p4_tick1` and its
  code saved as `p4_code1` before Tick 2 overwrites `error`
  (`ControllerCases.mqh:764`), printed at :766; Tick 2 uses `driven`,
  printed at :771. Storing a return value changes no control flow; the
  original three phase asserts (:774-779) and the `phase diagnostic`
  print (:773) are untouched in meaning. The same holds
  for the first-drive capture (`p4_first_tick`, :740).
- Health rendering (`ControllerP4Diagnostics.mqh:40-49`) loops over all
  `health.components` as `name=status/reason` plus `ready`, `reason`,
  `callback_ms`, `mode`, `server_epoch`. Every gate component the
  controller can emit is covered by construction, including `account`,
  `clock`, `reconciliation`, `calendar`, `baseline`, `release`, `inputs`,
  `bot_be`, `manual_be`, `telemetry` (`Controller.mqh` `Status("...")`
  sites at :276, :356-386, :392-402, :1084). See F2 for the stale-health
  caveat after poisoning.
- State rendering (`ControllerP4Diagnostics.mqh:50-62`): journal sequence,
  `strategy.configured`, `last_strategy_close`, `service_sequence`,
  `pending_m5` count, feed last close, positions
  (`ticket:stop/init/atr`), manual records (`status:target/atr`) — all
  present as claimed.
- All six Loads bracketed: 12 `AZP4DiagServiceBin` probes (before+after
  × 6) and 7 `AZP4DiagElapsed` calls (Configure + 6 Loads). Each Load
  print carries return value and `error.code` (:352, :361, :369, :377,
  :386, :394). The absent Load — the call behind the ~299 s gap — has
  explicit `absent-load begin mono=` (:348) / `absent-load end ok= code=`
  (:352) brackets, with the elapsed line (:350) printed between them,
  so: begin with no elapsed/end = stall inside `Load`; begin+elapsed
  with no end = stall in the after-probe or log path, not in `Load`;
  begin+elapsed+end close in monotonic time but far apart in journal
  wall timestamps = log-flush delay. The discrimination the report
  claims for H5 holds.
- Per-ticket SLTP counts `1001`/`3000`/`3002` via `ProtectionSends`,
  phase sends, `service.loads`, and History fields are present on both
  final-Tick lines (:766, :771). Step-error evidence: setup-loop via
  the `p4 phase seed` line (:727); final-Tick via Tick `ok`/`code` plus
  `pending_m5` and `last_strategy_close` in the state line. **Except
  F1 (History)**, the recorded-field claims check out.
- Timing: all P4 elapsed figures come from `GetTickCount64` /
  `GetMicrosecondCount` at the call sites (helper receives them as
  parameters, `ControllerP4Diagnostics.mqh:36-39`). No `Sleep` call
  exists in the local-input or management P4 segments, and no elapsed
  figure is computed from `TimeCurrent`/`server_epoch` (the pre-existing
  `Sleep(1000)` at `ControllerCases.mqh:545` is in the unrelated Clock
  refresh path, not P4 instrumentation; `server_epoch` appears only as
  a rendered fixture-epoch state field, never as a duration). The
  helper's `FileOpen` probe is read-only (`FILE_READ`, no write flag),
  so it cannot create or mutate `service.bin`.

### (e) SECRECY — VERIFIED, no leak channel found

Audited every `Print("p4 ` line (16 in `ControllerCases.mqh`, 2 print
helpers in `ControllerP4Diagnostics.mqh`) field by field:

- Tags are fixed literals; `exists`/`size` are presence/byte-size only
  (payload never read: the probe uses `FileSize` only, no `FileRead`);
  `dir_len` is `StringLen(dir)` only — the directory string (nonce,
  binding hash) is never printed.
- `ok`/`code` are error-code vocabulary only; no `error.message` is
  printed by any `p4` line. `order`/`tick` are fixture indices;
  counters are fake-broker ints; `mono`/`micro` are uptime counters.
- Health reasons are gate codes or fixture identifiers only:
  `clock` reason is a fixture proof/lease id (`fixture-current-clock`
  via `AZControllerClockProof`), `calendar`/`baseline` reasons are
  fixture calendar/daily ids, `release` is `phase-fixture-release` or
  `observe_release_pending`, `inputs` reason is the feed reason
  (`stabilizing`, etc.), all other reasons are fixed status vocabulary
  (`Controller.mqh` `Status` sites). No account id, server, login,
  path, nonce, binding value, credential, or file content appears.
- State line prints fixture tickets (3000/3002), fixture stops/targets/
  ATRs, and fixture epochs only; no real position, account, or order
  identifier exists in this harness.
- Minor observation M1 (not a leak finding): the retained pre-existing
  `phase seed` print (:727) is the only print in the touched functions
  that emits `error.message`. The implementer report discloses this.
  Seed-path messages sampled (Strategy/Feed) are fixed vocabulary, but
  this review did not exhaustively audit every seed-path message
  producer; the Windows lane must keep run roots local and must not
  paste journals regardless (as report §4 already requires).

### (f) HYPOTHESIS DISCRIMINATION — MOSTLY HOLDS, with F1/F2 corrections

Rows H1 (feed gate), H3 (direct Load), H4-as-presence (preceding-state
effect exists or not), H5 (stall vs flush), H8 (amend path via sends +
state stops), and H9 (present `service.bin`) are discriminated by the
recorded fields as tabled. The following pairs/limits are NOT fully
discriminated and must be read as in §6:

- **H2 vs H7 when a Tick fails (F2):** both a ConfigureRuntime/Restore
  failure and a Drive Step failure poison the controller, after which
  later Ticks return the generic `controller_storage_or_startup`
  (`Controller.mqh:351`) with stale health — not the original code.
  Discrimination therefore rests on the **first-drive line alone**
  (original code + `strategy_configured` + `last_strategy_close`) and
  on mapping the first-drive code to its producer; the Tick lines
  after poisoning cannot confirm H2 or H7.
- **H6 vs H7 when Tick 2 fails:** receipt failure and Step failure
  share the proxies (journal sequence unchanged, History unconsumed,
  gates waiting). They separate only by Tick `ok`/`code` specificity
  (Tick true + `manual_be` waiting with a reconciliation reason → H6;
  Tick false with a strategy code → H7). The table does not enumerate
  the code→hypothesis map; the coordinator must build it from the
  returned codes.
- **H4 mechanism:** standalone-fast/full-slow proves a preceding-state
  effect exists but not which preceding case, nor lifetime vs memory
  mechanism. Per-case bisection is future work if H4 rules in.
- **H3 inner location:** call-site bracketing cannot say where inside
  `Load` time goes (empty-snapshot construction, assignment, `FileOpen`,
  `AZReadCommittedBinary`) — acknowledged implementer limitation 2.
- **H1 after poisoning:** if the first drive poisons, Tick 1's `inputs`
  component is stale first-drive state, not Tick 1 feed state; the H1
  Tick 1 pattern is valid only when the first drive was unpoisoned.

### (g) LIMITATIONS HONESTY — VERIFIED, plus F1/F2 corrections owed

- "Six phase failures and ~299 s delay OPEN and unretested" is stated
  up front in the implementer report (Status section) and repeated in
  §8 item 8; "diagnosis-driven repair is later work" is stated in §10.
  Verified accurate.
- Inner-Load probes not implemented: verified — `ServiceInputs.mqh`
  untouched, call-site bracket only. Accurate and complete.
- `phase_receipt` has no accessor: verified — it is a local in
  `Drive`/`Reconcile` (`Controller.mqh` `Reconcile(error, fresh_receipt)`)
  with no stored flag exposed via `State()`; only proxies recorded.
  Accurate.
- Feed Poll Wait reason only via `inputs` component: verified — `Poll`
  runs inside `CaptureFeed` (`Controller.mqh` `CaptureFeed`), no Poll
  return field exists at the fixture call site; `inputs` reason carries
  the feed reason (`stabilizing`, `Controller.mqh:276`, `Feed.mqh:441-443`).
  Accurate.
- Validator positive test impossible on Linux: verified — the frozen
  reference manifest (`.tmp/az03-native-reference-final/manifest.json`,
  hash `84796537...` per runner) is absent from this tree (no `.tmp`
  at all), and its content cannot be synthesized to a given SHA-256.
  Accurate. The Windows runner `verify` step on Run A is the positive
  test, as the report states.
- Two inaccuracies found (F1, F2 below) mean the limitations section is
  honest but incomplete until corrected: the History paragraph (§2.2)
  overclaims Tick 1/first-drive discrimination, and the H2 row (§5)
  misstates post-poisoning Tick codes.

## 2. Findings

### F1 — IMPORTANT — Tick 1 / first-drive History fields are vacuous (report §2.2 overclaim; fixture field values structurally zero)

Evidence:

- `ControllerCases.mqh:629`: `CAZControllerPhaseBroker()` sets
  `remaining_history_advances=0`.
- `ControllerCases.mqh:636-640`: `History()` decrements the counter
  only `if (ok && remaining_history_advances>0)`.
- `ControllerCases.mqh:767` is the ONLY reset in the management case
  (`remaining_history_advances=2`, immediately before Tick 2).
- Hence the first-drive line (:742, single `hist_advances`) is always 0,
  and Tick 1's `hist_before`/`hist_after` (:763/:766) are always 0→0 —
  regardless of whether reconciliation consumed History during those
  Ticks. Only Tick 2's delta (2→1/0/…) discriminates anything.

Impact: the report §2.2 sentence "before/after deltas show whether
reconciliation actually consumed History during that Tick" is false for
Tick 1 and for the first drive. A Windows reporter reading §2.2 could
misread Tick 1's guaranteed 0→0 as "History unconsumed" evidence for H6.
The §5 H6 row itself is correctly scoped to Tick 2, so the table survives
if read strictly — but §2.2 must be corrected.

Required correction (owner: coordinator, before Windows interpretation;
no fixture change strictly required): either (i) reset
`remaining_history_advances` to 2 before Tick 1 as well as Tick 2
(fixture-only counter, no control-flow effect on the controller), or
(ii) amend report §2.2/§5 to state explicitly that only the Tick 2
History delta discriminates and that Tick 1/first-drive History fields
are non-discriminating. This review's §6 states the corrected reading,
so Windows may proceed using it even before the report is amended.
This finding does not block Item 5 (not a stub/mock, leak, runner
weakening, or control-flow change).

### F2 — IMPORTANT — §5 H2 "later Ticks also false with the same code" is wrong after poisoning (report interpretation defect; fixture itself is fine)

Evidence:

- `Controller.mqh:351` (`Drive`): `if(!m_initialized || m_poisoned)
  return AZFail(error,"controller_storage_or_startup",...)` — no
  `Status`/`FlushStatus` refresh, so `m_health` is left stale.
- `Controller.mqh:459` (ConfigureRuntime failure) and `:380` (Step
  failure) both set `m_poisoned=true` and return with the original code
  — but only on the drive where they occur.
- Therefore after a first-drive ConfigureRuntime/Restore (or Step)
  failure, Tick 1 and Tick 2 return `controller_storage_or_startup`,
  NOT the original code, and their health lines repeat stale first-drive
  components. The report §5 H2 row's parenthetical "(or poisoned: later
  Ticks also false with the same code)" is factually incorrect, and any
  reading of Tick 1/Tick 2 `inputs`/`bot_be`/`manual_be` components after
  poisoning as current-tick gate state is invalid.

Required correction (owner: coordinator, before Windows interpretation):
amend §5 H2 to "first-drive `ok=false` with its original code is the
H2 evidence; later Ticks will show `controller_storage_or_startup` with
stale health and must not be used to confirm or refute H2/H1". The
fixture needs no change: the first-drive line (:742) already captures
the original code, health, and state. Same correction applies to H7
when the Step failure occurs at the first drive. This finding does not
block Item 5.

### M1 — Minor — Retained `phase seed` print emits `error.message` (disclosed, not a P4 line)

`ControllerCases.mqh:727` keeps the pre-existing
`Print("phase seed: ",error.code," ",error.message)` alongside the new
code-only `p4 phase seed` line. No leak was demonstrated (sampled
seed-path messages are fixed vocabulary), but this is the one print in
the touched functions outside the `p4`-line secrecy audit. Owner:
Windows lane — keep run roots local, never paste journals (already
required by report §4).

### M2 — Minor — No monotonic elapsed on phase Timer/Tick lines

Only Init (`AZP4DiagElapsed("phase-init",...)` at :732) and the
local-input loads carry monotonic elapsed. Phase Timer/Tick lines rely
on journal wall timestamps for inter-Tick gaps. The report does not
claim per-Tick elapsed, so this is a limitation to note, not a false
claim. Owner: coordinator — only if Windows needs inter-Tick stall
timing, add elapsed brackets to the phase Ticks in a follow-up item.

### M3 — Minor — Standalone comparability depends on separate RunRoots and wrapper forwarding

Report §4 correctly requires distinct `-RunRoot`s (per-run
`latest-controller.json`) and per-run nonces. This review could not
verify `-P4Standalone` forwarding in the Windows-local `run-native.ps1`
(it is absent from this tree). Owner: Windows lane.

## 3. Re-run counts (independent, this machine)

```text
python3 -m pytest tests/test_az03_native_controller_p4_diag.py -q
→ 6 passed, 0 failed
python3 -m pytest tests/test_az03_native_runner.py::test_clock_evidence_requires_its_exact_compile_selector \
    tests/test_az03_native_runner.py::test_clock_registry_includes_common_runtime_assertion \
    tests/test_az03_native_runner.py::test_evidence_rejects_self_consistent_stale_and_changed_source -q
→ 11 passed, 0 failed
python3 -m ruff check tests/test_az03_native_controller_p4_diag.py src/az03_native/fixtures.py
→ all checks passed
```

Total touched-Python evidence: **17 passed, 0 failed**, matching the
implementer report exactly (6 + 11). No mismatch. No wider pytest run is
claimed here (only the touched files, per the item's scope).
PowerShell runner tests were NOT run: `powershell` does not exist on
this Linux machine. That is environmental, neither a pass nor a failure,
and is not reported as either.

## 4. Corrected reading for the Windows lane (use this over report §2.2/§5 where they differ)

1. History discrimination is Tick 2 only: Tick 2 `hist_before=2` with
   `hist_after` 1/0 shows History consumption; Tick 1 and first-drive
   History values are structurally 0 and prove nothing (F1).
2. After any first-drive poisoning, Tick 1/Tick 2 codes will be
   `controller_storage_or_startup` and their health lines are stale;
   H2/H7 evidence is the first-drive line's original code (F2). H1's
   Tick 1 `inputs` pattern is valid only if the first drive was
   unpoisoned.
3. H6 vs H7 on a failed Tick separates only by code specificity; the
   coordinator must map returned codes to producers before ruling.
4. Run A (standalone) first, then Run B (full order), each in its own
   `-RunRoot`, with `-P4Standalone` forwarded through `run-native.ps1`;
   Run A validator outcome must be ACCEPTED (14 cases) or the wiring
   itself is defective — a REJECTED Run A is not a diagnostic result.

## 5. Limitations, with owners

1. **Native NOT RUN; compilation unproven here.** Owner: Windows lane
   (§4 of the implementer report). If the harness fails to compile, the
   P4 result is "no result", not a diagnosis.
2. **Inner-Load probes not implemented** — call-site bracket only.
   Owner: coordinator approval, then a future implementer, only if
   Run A reproduces a large absent-load gap.
3. **`phase_receipt` has no direct print** — proxies only (Tick 2
   reconciliation component, journal-sequence delta, Tick 2 History
   delta, `bot_be`/`manual_be`). Owner: coordinator (Drive/Reconcile
   probe if proxies stay ambiguous).
4. **Feed Poll Wait reason only via `inputs` component** plus feed last
   close and `pending_m5`. Owner: coordinator (`CaptureFeed` probe if
   the raw Poll return is needed).
5. **Setup-loop Step attribution is last-call only.** Owner: future
   implementer, only if seed fails.
6. **Validator positive test for standalone mode is Windows-only**
   (frozen reference manifest absent on Linux). Owner: Windows lane —
   report Run A's ACCEPTED/REJECTED outcome explicitly.
7. **F1/F2 report corrections owed before Windows interpretation.**
   Owner: coordinator (amend the implementer report, or attach this
   review as the errata; §4 above is the corrected reading).
8. **H4 mechanism, H2/H7 and H6/H7 code mapping, and H4 per-case
   bisection are future work.** Owner: coordinator (code map from
   returned fields); future implementer (bisection if H4 rules in).
9. **Wrapper forwarding of `-P4Standalone` unverified here.** Owner:
   Windows lane (forward in `run-native.ps1`; never edit the fixture
   to work around the wrapper).
10. **Standalone summary fragment differs from full-order** (no
    `startup_schedule` etc.). Owner: Windows lane — compare counts,
    `failed`, and `p4 ` journal lines, not fragment keys.

## 6. Handoff checklist for the coordinator

- [ ] Accept this review's PASS WITH LIMITATIONS, or record disagreement
  with F1/F2 evidence above (both are grounded in cited source lines).
- [ ] Apply §4's corrected reading to Windows interpretation; amend
  implementer report §2.2 (History) and §5 (H2) or attach this review
  as errata before the Windows runs.
- [ ] Windows: Run A then Run B per implementer report §4, on a tree
  where the Item 1 compile repairs are in, with `-P4Standalone`
  forwarded through the wrapper.
- [ ] Windows: return the `p4 ` lines (both runs, both orders, both
  final Ticks), the absent-load begin/end/elapsed lines, both
  `native_summary.json` files, the validator ACCEPTED/REJECTED outcome
  for Run A, and journal wall timestamps around any gap — or an
  explicit "no gap on this closure" with absent-load `mono_ms` from
  both runs.
- [ ] Do not authorize a `Load` rewrite, a bound loosening, or a
  phase-gate change on the basis of this fixture alone. Any
  diagnosis-driven repair is later work.
