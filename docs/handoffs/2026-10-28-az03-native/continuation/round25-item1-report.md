# ROUND25 Item 1 report — candidate Confirm quote timeline fix

Date: 2026-11-02 (Asia/Bangkok). Working tree:
`~/workspace/az03/f7b0490/`, built from remote head `f7b0490` on
branch `feature/az03-native-mql5` (repo `nad1011/indicators`).
Scope: **Item 1 only**. No push was made, no other round item was
touched, no other tree was touched, no subagent was spawned.

**Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
This item is a Linux fixture fix plus instrumentation. No native
suite ran on this machine (no MT5/MetaEditor/PowerShell/Wine/
runner/private state), so **nothing here is native proof**.
The Windows rerun in §7 is owed in full; a Linux code read must
never be reported as a native pass.

## 1. The failure, traced (not re-asserted)

Windows-verified on the ROUND23 closure `fe3f8447` (MetaEditor
6230, compile 0/0), reproduced identically in the affected-suite
run and the full matrix (97 cases / 1 failure each):
`round20_candidate_confirm_commits_policy` fails at Confirm with
`operating_quote_stale`, with `policy_file=false` and
`authority_file=false`. The first failed stage is Confirm, not
source acquisition or publication; the refusal leaves both
exports absent, so it is not a successful ceremony and no
hand-published output was substituted.

Retained native artifacts (read-only decoding, ROUND24 return):

| Value | Old (failing) | New (this fix) |
| --- | --- | --- |
| Lease observed UTC | 1767661197 | 1767661199 (realistic gap; see §2) |
| Lease observed server | 1767671998 | 1767671999 |
| Confirm broker quote server | 1767672000 | 1767672000 (unchanged) |
| Confirm quote UTC (offset 10800) | 1767661200 | 1767661200 (unchanged) |
| Quote lead over lease observation | 3000 ms | 1000 ms |
| Guard: `ValidateCandidate`, `OperatingClock.mqh:617-620` | `diff > 2000` refuses | unchanged |

The guard, in full (before = after, file untouched):

```cpp
long quote_utc_msc=quote.server_epoch*1000-(long)lease.offset_seconds*1000;
long diff=quote_utc_msc-derived; if(diff<0) diff=-diff;
if(diff>2000 || derived-quote_utc_msc>3000 || quote.bid<=0 || quote.ask<quote.bid)
   return AZFail(error,"operating_quote_stale","current bound quote must agree within 2000 ms and be at most 3000 ms stale");
```

where `derived = lease.observed_utc*1000 + (now - lease.pair_uptime_msc)`
and `now` is the monotonic time inside `ValidateCandidate` at
Confirm. The `Now` guard at `OperatingClock.mqh:566-568` is the
same text and is likewise untouched.

## 2. Root cause, with the arithmetic

### 2.1 What the producer actually built (old timeline)

The Loop candidate producer (`CAZClockProducer.PairStep`) builds
the lease from the pair, not from the broker quote:

- PairStep 1 (cloudflare, Loop Step 1): before-quote, HTTP
  request, after-quote.
- PairStep 2 (google, Loop Step 2): before-quote, HTTP request,
  after-quote. `pair_uptime_msc` is the second request's
  after-quote uptime (live `GetTickCount64()`).
- `AZClockPairNormalizeAndFit` (exact plan formula, no extra
  tolerance): `mid_i = floor((start_i + end_i) / 2)`,
  `ref_i = Date_i * 1000 + 500`,
  `p_i = ref_i + (pair_uptime - mid_i)`,
  `anchor = floor((p_0 + p_1) / 2)`,
  `observed_utc = floor(anchor / 1000)`.
- `lease.observed_server` is the latest acquisition after-quote
  broker second (`max(after)` / 1000), independent of the HTTP
  dates.

Old live pair (consumption order, `CAZR20CILiveSource` /
`CAZR20CILiveTransport`, both zero-duration live transports, so
`mid_0` is the cloudflare call time and `mid_1` is essentially
the pair completion time):

| Role | Broker server (ms epoch) | UTC image (offset 10800) |
| --- | --- | --- |
| cloudflare before-quote | 1767671995900 | 1767661195.900 |
| cloudflare after-quote | 1767671996100 | 1767661196.100 |
| google before-quote | 1767671996900 | 1767661196.900 |
| google after-quote | 1767671998450 | 1767661198.450 |
| cloudflare HTTP Date | 1767661196 (00:59:56 GMT) | — |
| google HTTP Date | 1767661197 (00:59:57 GMT) | — |

With `D` = cloudflare-request to pair-completion elapsed
(Step 1 tail + Step 2 head + linkage + google PairStep):
`p_0 = 1767661196500 + D`, `p_1 ≈ 1767661197500`,
`anchor ≈ 1767661197000 + D/2`, so `observed_utc = 1767661197`
for any realistic `D`, while `observed_server = 1767671998`
(the google after-quote second). The lease's own two
observations already disagreed by 1 s: `1767671998 - 10800 =
1767661198 ≠ 1767661197`. That 1 s is HTTP-Date second
quantization (`ref = Date*1000 + 500`), not a code defect —
but the fixture then stacked a second, fatal 2 s on top of it
by keeping the Confirm quote at server 1767672000.

Old Confirm check (`ValidateCandidate`, `ClockProvisioning.mqh`
`AZValidateClockCandidate` → runtime `ValidateCandidate`):

```text
derived   = 1767661197000 + delta        (delta = Confirm now - pair_uptime)
quote_utc = 1767672000 - 10800 = 1767661200  (ms: 1767661200000)
diff      = |1767661200000 - (1767661197000 + delta)| = 3000 - delta  (ms)
```

Refusal (`diff > 2000`) whenever `delta < 1000 ms`. The
earlier freshness validation had already passed, and the
pair/produced uptimes were equal in both Windows runs, so the
refusal is consistent with "too early to bridge the 3 s lead",
**not** with "the runner was too slow". No exact delta is
claimed for the Windows runs: the old stage prints were
emitted after all calls, so Step-to-Confirm elapsed time was
uninstrumented. That missing instrumentation is fixed in §4;
it is not back-filled by guessing.

### 2.2 The stale comment prediction (corrected, not rewritten elsewhere)

The ROUND20 block comment claimed the fixture broker quote
"agrees with the Section C pair's derived UTC (1767661198 +
delta) within 2000 ms exactly while delta stays under 5000 ms".
That prediction was wrong twice over: the actual lease
observation was 1767661197 (not 1198 — the component-block
scripted-uptime arithmetic that yields 1198 does not transfer
to the live-uptime candidate pair, where the HTTP mid-times
sit at the request calls themselves), and the guard bound is
2000 ms with a 3000 ms freshness bound, not 5000 ms. The
comment in the file is corrected in place (§3); earlier
reports are **not** rewritten — this report is the dated
correction, and the ROUND24 return's recorded 1197 artifact
stands as the evidence for the old value.

### 2.3 What was reviewed and deliberately NOT changed

- `AZRiskFixture` (`mt5/Tests/AZ03/RiskCases.mqh:14-...`):
  quote `server_epoch = D'2026.01.06 04:00'` = 1767672000,
  bid 999 / ask 1000. **Unchanged.** It is shared by every
  controller/risk/management case; changing it globally to
  fit one candidate block would disturb unrelated cases.
  With the new pair timeline (§3.1) it is already the
  coherent Confirm tick (next second after the pair's last
  tick), so no local override of `broker2.account.quote` was
  needed either — and none was added, because a
  just-before-Confirm quote override would be a faked tick,
  not a causal observation.
- `CAZR20CILiveSource` / `CAZR20CILiveTransport`
  (`ClockIntegrationCases.mqh:96-135`): class logic
  **unchanged**. The source already stamps each consumed
  tick with live `GetTickCount64()` and the transport already
  stamps zero-duration live requests; only their scripted
  inputs (tick seconds, Date headers) changed, in §3.
- Producer lease construction (`ClockProducer.mqh:318-338`),
  `ValidateCandidate` (`OperatingClock.mqh:586-621`),
  `AZValidateClockCandidate` (`ClockProvisioning.mqh:411-...`),
  Loop candidate mode (`Loop.mqh`, `CandidateProducerStep` /
  `BuildCandidateResult`): **unchanged**. The candidate
  producer still runs PairStep only (never Poll, so coverage
  stays zero rows), the result is still built only from the
  completed pair, and Confirm still runs the real
  `ClockCandidateCheck` (request/result linkage, expiry,
  current challenge, runtime freshness, cursor replay to
  READY) before any commit.
- Guards, freshness (3000 ms), quote agreement (2000 ms),
  expiry (600 s lease, 60 s request), coverage/replay rules:
  **unchanged**. No bound was widened, no assertion was
  removed or reworded, no registry value was lowered, and no
  sleep was added (the file contains no `Sleep(` call after
  this change, as before).
- Still-open design questions were **not** selected:
  operating-home policy-2, latch Q1–Q3/L6–L7,
  768/stored-head/48 h budget. They stay design-owned.
- Trust pin stays EMPTY; no fixture key was created or
  pinned. No model selection was made for any chat or agent.

## 3. The fix (fixture timeline only)

One file changed:
`mt5/Tests/AZ03/ClockIntegrationCases.mqh` — ROUND20 block only.
All other files, including `mt5/Tests/AZ03/suites.json`, are
byte-untouched (see §5 for the count proof).

### 3.1 New pair, by construction

| Role | New broker server (ms epoch) | UTC image |
| --- | --- | --- |
| cloudflare before-quote | 1767671997900 | 1767661197.900 |
| cloudflare after-quote | 1767671998100 | 1767661198.100 |
| google before-quote | 1767671998900 | 1767661198.900 |
| google after-quote | 1767671999450 | 1767661199.450 |
| cloudflare HTTP Date | 1767661198 (00:59:58 GMT) | — |
| google HTTP Date | 1767661199 (00:59:59 GMT) | — |
| Confirm broker quote (unchanged) | 1767672000 | 1767661200.000 |

Causal coherence, check by check:

- Each HTTP Date second equals the UTC second of its
  bracketing ticks: cloudflare runs between 1997.9 and
  1998.1 (server ≈ 1998.0 → UTC 1198); google runs between
  1998.9 and 1999.45 (server ≈ 1999.x → UTC 1199).
- Tick spacing is monotonic and plausible: 1997.9, 1998.1,
  1998.9, 1999.45, then the Confirm tick 2000.0 (gaps 200 /
  800 / 550 / 550 ms).
- Pair normalization: `p_0 = 1767661198500 + D`,
  `p_1 ≈ 1767661199500`, `anchor ≈ 1767661199000 + D/2`,
  so `observed_utc = 1767661199` for any realistic `D`
  (0 < D < 2000 ms). A degenerate near-zero `D` anchors at
  1767661199 and still passes Confirm (see §3.2) — the fix
  does not depend on measuring `D` exactly.
- Lease server/UTC now agree: `observed_server =
  max(1998, 1999) = 1767671999`, and
  `1767671999 - 10800 = 1767661199 = observed_utc`.
  `expires_server = 1767672599`, `expires_utc = 1767661799`.
- Pair disagreement stays bounded: `|p_0 - p_1| =
  |D - 1000| ≤ 2000 ms` for `D ≤ 3000 ms` (same 1 s Date
  separation as before; a stalled Step 2 still refuses with
  `operating_pair_disagreement` on the step2 line, as it
  should).
- Candidate-fit margins (Python mirror, §6, exact
  `normalize_pair` / `check_candidate_offset` from
  `src/az03_native/clock_producer.py`, modelled uptimes):
  for `D` in 10…2000 ms the fitting set is exactly
  `[10800]` (7200 never fits), and the largest single-quote
  prediction error is ≤ 1100 ms — no knife-edge quote.
  The one borderline in the old design (cloudflare
  before-quote at `|D - 2100|` under a +1 s Date shift
  alone) is why the fix shifts **both** Dates and ticks,
  not Dates alone.

### 3.2 New Confirm check

```text
derived   = 1767661199000 + delta
quote_utc = 1767661200000
diff      = |1000 - delta|  (ms)
```

Inside 2000 ms for every plausible `delta` (tens to low
hundreds of ms), and at the expected prompt delta
`diff` is ≈ 800–1000 ms — a comfortable margin, not a
boundary equality. The old design at `delta = 0` sat
exactly at `diff = 3000` (refused) and the 1198 prediction
sat exactly at `diff = 2000` (boundary); the new design
has no boundary case at any plausible delta. The one
boundary equality in the full range the 3000 ms
freshness bound allows is at the freshness edge itself:
at `delta = 3000` ms, `diff = |1000 - 3000| =` exactly
2000 ms — a pass, since the guard refuses only on
`diff > 2000`, not a comfortable margin. The guard
arithmetic itself is unchanged and correct; this
paragraph only qualifies the wording.

### 3.3 Line references (current file)

- Block comment corrected: lines 1452–1480
  (ROUND25 Item 1 paragraph; the old "1767661198 + delta …
  under 5000 ms" text is gone).
- ROUND23 stage-diagnostic comment amended for the new
  timing lines: lines 1535–1539.
- Pair ticks and HTTP Dates: lines 1564–1566
  (`AddQuote(1767671997900)`, `AddQuote(1767671998100)`,
  `AddQuote(1767671998900)`, `AddQuote(1767671999450)`;
  cloudflare `Date: Tue, 06 Jan 2026 00:59:58 GMT`, status
  200, body `trace-body`; google `Date: Tue, 06 Jan 2026
  00:59:59 GMT`, status 204, empty body). Calendar
  transport (status 500, empty headers/body) unchanged:
  Step 3 still succeeds with `loop_last_error=
  service_calendar_http` and the candidate stays
  published/not failed, exactly as in the failing runs.
- Instrumentation: lines ~1569–1612 (stamps, pair read,
  derived/diff bounds) and timing prints: the comment
  block is at lines 1631–1639 and the two print
  statements themselves are at lines 1640–1641.
- The three ROUND20 assertions are byte-unchanged,
  including `round20_candidate_confirm_commits_policy`
  (still requires real Confirm **and** both export files).
- Loop Step server arguments (1767672000/2001/2002),
  request expiry (60 s), config/policy construction, and
  all other blocks in the file are unchanged. The
  component-block scripted values (Dates 00:59:56/57,
  ticks 1995/1996/1996/1998.45, lease 1198/1998) are
  intentionally **not** changed: they belong to the
  scripted-uptime Timer/producer blocks, where 1198 is the
  correct scripted arithmetic, and changing them would
  break `clockint_lease_fields` and its neighbours.

## 4. Instrumentation added (prints only, no new assertion)

Around the candidate stages only (loop_configure, step1,
step2, step3, confirm), each stage call is bracketed by
`(long)GetTickCount64()` stamps (`r20_t_before_*` /
`r20_t_after_*`). After Step 3, the candidate result file
is read back with its **own** error value
(`r20_pair_error`, so the shared error captured for
Confirm is untouched) into `r20_pair_result`, yielding:

- `pair_uptime_msc`, `lease.observed_utc`,
  `lease.observed_server`, `lease.offset_seconds`
  (0 / fallback 10800 if the read fails, in which case
  Confirm cannot pass anyway and the prints say so via
  `pair_ok=false`);
- the Confirm quote actually used:
  `broker2.account.quote.server_epoch` (Snapshot copies
  the account; `refresh_uptime` only refreshes
  `observed_msc`, so this is the quote Confirm sees);
- derived/diff at both Confirm brackets:
  `derived_lo/hi = observed_utc*1000 + (t_before/after_confirm
  - pair_uptime)`, `diff_lo/hi = |quote_utc*1000 - derived|`.

Because `ValidateCandidate` runs **inside** `Confirm`,
its true `now` lies between the two Confirm stamps, so
`pair_to_confirm_lo = t_before_confirm - pair_uptime`
and `pair_to_confirm_hi = t_after_confirm - pair_uptime`
bound the true Step-to-Confirm delta, and `diff_lo/hi`
bound the true guard difference. No production code was
changed for instrumentation (no new Loop accessor, no
guard logging); the prints carry fixture epochs and
monotonic uptimes only — no binding, digest, path, or
message payload.

Two new print lines, after the unchanged stage lines:

```text
AZ03 item6 timing loop_conf_ms=… step1_ms=… step2_ms=… step3_ms=… step2_to_confirm_ms=… confirm_ms=… pair_to_confirm_lo_ms=… pair_to_confirm_hi_ms=…
AZ03 item6 timing pair_ok=… lease_obs_utc=… lease_obs_server=… lease_offset=… pair_uptime=… quote_server=… quote_utc=… derived_lo=… derived_hi=… diff_lo=… diff_hi=…
```

## 5. Count reconciliation (no registry change)

Counting convention (established, ROUND23 §7):
`suites.json` case count = `body.count("AZAssert(") + 1`
(the +1 is the harness common `actual_native_version`
assertion in `mt5/Experts/AZ03Harness.mq5`; see
`tests/test_az03_native_runner.py`,
`test_clock_registry_includes_common_runtime_assertion`).

Count proof, re-verified in this completion (after the
comment-only correction at `ClockIntegrationCases.mqh:1468`,
which changes no code and no assertion):

- `ClockIntegrationCases.mqh`: 96 `AZAssert(` occurrences,
  raw and comment-stripped alike, so the comment fix did
  not add, remove, or reword any assertion.
- 96 + 1 harness common assertion = 97, exactly the
  `clock_integration` `case_count` in
  `mt5/Tests/AZ03/suites.json`.
- Sum of all `case_count` values in `suites.json` = 3720,
  unchanged.
- `suites.json` is byte-identical to the ROUND23 tree
  (`~/workspace/az03/1e3f488/`) version: SHA-256
  `ed4ab26c5a4f445162c59492c90da14e89f5084d7a68066b1529314ff6b25d9c`
  in both trees. No registry value was lowered and no
  file other than `ClockIntegrationCases.mqh` (Item 1
  fixture/instrumentation) and this report was changed
  by this completion; no Python file was touched.

## 6. Targeted Python rerun (this completion, 2026-11-02)

Run from the tree root, system `python3` (3.12) + pytest,
no Python file touched, no native suite involved. These
are the numbers observed in this completion — not copied
from the implementer's claim and not copied from the
independent review; the reviewer's breakdown was
reproduced by re-running, not by transcription.

| Command (from tree root) | Observed result |
| --- | --- |
| `python3 -m pytest -q tests/test_az03_native_clock_producer.py` | 32 passed |
| `python3 -m pytest -q tests/test_az03_native_clock_producer_extra.py` | 4 passed |
| `python3 -m pytest -q tests/test_az03_native_clock_adoption.py` | 41 passed |
| `python3 -m pytest -q tests/test_az03_native_round20_item1.py` | 16 passed |
| `python3 -m pytest -q tests/test_az03_native_controller_p4_diag.py` | 6 passed |
| `python3 -m pytest -q tests/test_az03_native_runner.py -k clock` | 9 passed, 3 failed (environmental, see below) |

Clock-mirror subtotal: 32 + 4 + 41 = 77 passed / 0 failed.
Full targeted set: 77 + 16 + 6 + 9 = 108 passed, plus
3 failed, all environmental. (The candidate-fit margins
in §3.1 are a modelled calculation using
`normalize_pair` / `check_candidate_offset` from
`src/az03_native/clock_producer.py` — the same mirror
code exercised by the clock-producer files above — not
a separate pytest case in this table.)

The 3 runner failures are the same test in three
parametrizations, all failing before any Item 1 code is
reached:

- `test_runner_accepts_guarded_worktree_name_before_checking_tools[clock_provisioning]`
- `test_runner_accepts_guarded_worktree_name_before_checking_tools[clock_producer]`
- `test_runner_accepts_guarded_worktree_name_before_checking_tools[clock_integration]`

Each fails with `FileNotFoundError: [Errno 2] No such
file or directory: 'powershell'` — this Linux machine
has no PowerShell, so the runner's tool check cannot
proceed. That is a missing-tool environment failure, not
a regression from the Item 1 fixture change: no Python
file, no runner code, no guard, and no assertion was
touched in this item, and the failure is in tool
discovery, not in any clock assertion. The runner clock
subset is therefore 9 passed + 3 pre-existing
environmental failures, not 9/0.

Correction to the implementer's claim: the report as
first written claimed a "99 passed / 0 failed" targeted
set, but that claim could not be reconstructed from the
truncated report (it ended mid-sentence in §5, with §§6–7
missing). The arithmetic now explains it: 77 (clock
mirrors) + 16 (`round20_item1`) + 6 (`controller_p4_diag`)
= 99 passed — exactly the implementer's number — but
that subtotal omits the runner clock subset. The full
targeted set observed here is 108 passed + 3
environmental failures. "99 passed / 0 failed" must not
be quoted as the full targeted result; the complete
result is 108 passed + 3 environmental failures, and
the 3 failures are the missing-PowerShell cases above.

Ruff: no Python file was touched in this completion, so
no scoped Ruff run was required and none is claimed.
Native status is unchanged: no native suite ran on this
machine, so nothing in §6 is native proof.

## 7. Windows rerun owed (exact checklist)

This item is not closed until Windows re-runs the
following and returns the printed evidence. A Linux code
read must never be reported as a native pass.

1. Harness recompile: MetaEditor compile of the harness
   (including `ClockIntegrationCases.mqh`) at 0 errors /
   0 warnings.
2. `clock_integration` rerun at 97 cases (96 literal
   `AZAssert(` + 1 harness common assertion, §5), with
   the full per-case outcome, not only a total.
3. `round20_candidate_confirm_commits_policy` passing:
   real Confirm **and** both export files present, i.e.
   the stage print reads `stage=confirm ok=true
   policy_file=true authority_file=true` (the two new
   timing lines below are in addition to, not instead
   of, this stage line).
4. The two new AZ03 item6 timing lines, printed after
   the unchanged stage lines:
   - `AZ03 item6 timing loop_conf_ms=… step1_ms=…
     step2_ms=… step3_ms=… step2_to_confirm_ms=…
     confirm_ms=… pair_to_confirm_lo_ms=…
     pair_to_confirm_hi_ms=…`
   - `AZ03 item6 timing pair_ok=… lease_obs_utc=…
     lease_obs_server=… lease_offset=… pair_uptime=…
     quote_server=… quote_utc=… derived_lo=…
     derived_hi=… diff_lo=… diff_hi=…`
   Windows must return both lines verbatim (with the
   numeric fields filled in), together with
   `pair_to_confirm_lo_ms` / `pair_to_confirm_hi_ms`
   bounding the true Step-to-Confirm delta.

### 7.1 How to judge the timing lines (do not assume 1199)

Judge the rerun by the PRINTED `lease_obs_utc` and
`diff_lo`/`diff_hi`, not by assuming the 1199 anchor:

- The 1199 anchor holds only for a Step 1 to Step 2 gap
  `D` ≲ 1995 ms. At `D` ≈ 1995–2000 ms the anchor flips
  to 1767661200; then `diff = delta` (the Step-to-Confirm
  delta itself), which still passes at a prompt delta
  and refuses only for `delta > 2000` ms. A printed
  lease of 1200 with a prompt delta is therefore still a
  guard pass, not a failure of this fix.
- At the freshness edge `delta = 3000` ms, `diff` is
  exactly 2000 ms: a boundary pass, since the guard
  refuses on `diff > 2000`, not a comfortable margin.
  Do not read a printed `diff` of exactly 2000 as a
  comfortable margin, and do not read it as a refusal.
- Only a printed `diff > 2000` (either bound), or a
  non-prompt `pair_to_confirm` pair (i.e. a
  Step-to-Confirm delta inconsistent with the tens to
  low hundreds of ms expected on a prompt run, or with
  the stage durations on the first timing line),
  indicates a real problem to investigate — not the
  lease value 1199 vs 1200 by itself.
- Expected on a prompt rerun: `pair_ok=true`,
  `lease_obs_utc` 1767661199 (or 1767661200 only in the
  near-2000 ms gap case above), `lease_obs_server`
  1767671999 (or 1767672000 in that same gap case),
  `quote_server=1767672000`, `quote_utc=1767661200`,
  `pair_to_confirm` in the tens to low hundreds of ms,
  and both diffs near 1000 ms or below (or, in the
  flipped-anchor case, near `delta` itself).
- If `round20_candidate_confirm_commits_policy` fails
  again, return the full stage lines plus both timing
  lines verbatim; do not substitute a hand-published
  policy/authority output, and do not widen the guard,
  remove an assertion, lower a registry value, or add
  an unexplained sleep to make it pass.

Status after this completion: Item 1 review limitations
I1, M1, M2, M3, M4 are closed (see the completion note
in the handoff); the Item 1 fix itself remains
Linux-only evidence until this §7 Windows rerun returns.
Overall status stays
`CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`, Live
disabled, production Observe, no push made by this
completion.
...[truncated 6639 chars]