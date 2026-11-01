# ROUND20 Item 8 — Carried source/design items (implementer report)

- Base: `d4f497c` (`feature/az03-native-mql5`, repo `nad1011/indicators`),
  local tree `~/workspace/az03/d4f497c/` only. Older trees untouched.
- Status: **CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING** (unchanged).
  **All native cases are NOT RUN on this machine** (no MT5 / MetaEditor /
  PowerShell / Wine / runner / private state) and **compilation is unproven
  here**. Nothing below is Windows/MT5 proof or release certification.
- Hard rules kept: no push, no Live enablement, no production EA attach
  or AlgoTrading change, no migration commit (Observe-only), no real
  Telegram send, no real trade/SLTP, no trust-key action. No guard
  loosened (258 bound, 600/300/3000 clock limits, 2000 ms agreement,
  `release_producer_unavailable` refusal, Tester-only EffectiveLive,
  1 GiB / 1048576-record / 256-record batch limits, USD1000/order risk
  budget, TP 2.25R, structural SL, liquidity BE, regional locks, daily
  3%, floor 90000, buffer 200). No private bindings / journal / ledger /
  account / credential / key / binary / `.tmp` content in any file
  written. All previous reports and old evidence preserved; **no earlier
  implementer/review report was rewritten** — corrections live in dated
  addenda (see §4) and in this report, never as silent edits.
- Items 1–7 starting point (per task, not re-verified here except where
  stated): suites total **3719** (contracts 135, broker_sessions 134,
  strategy 588, controller 338, clock_integration 96, services 372,
  clock_producer 85).
- **Explicit scope note:** this item touched `ClockIntegrationCases.mqh`,
  a file Items 2 and 7 also touched — only for the two Item 8 changes
  in §2 and §4 (the one new latch assert and the Item 7 M-3 comment fix).
  No other Items 1–7 file was modified. No production file was modified
  at all: every Item 8 code change is Python-mirror or native-test-only,
  except the comment fix (comment text only, zero behavior).

## 0. Disposition summary

| Item | Disposition |
|---|---|
| (a) Mirror parity — transition-proof digest | **CLOSED (fixed + tested, mirror only)** |
| (a) Mirror parity — candidate-segment | **CLOSED (fixed + tested, mirror only)** |
| (a) Mirror parity — journal-absent default | **OPEN — known mirror limitation (mirror owner)**; native side separately RETAINED-OPEN (Windows lane). Mirror default deliberately NOT flipped (fail-closed). |
| (b) Latch workflow coverage | **PARTLY CLOSED**: success-clears gap closed with 1 new native assert (NOT RUN). Controller-gate end-to-end + ratification stay **OPEN** (Windows lane / ceremony-design owner). Semantics **NOT ratified** by this item — never self-ratified. |
| (c) Stored-head 768 / budget decision | **OPEN (design owner)** — proposals NOT adopted. Binding arithmetic verified in-tree (§3); adoption would need a new production enforcement point, which is a design decision, not arithmetic. Covers Item 2's wrapped-head 768/48h decision (same decision, one disposition). |
| (d) Stale report wording | **CLOSED via addendum (§4)** + 1 in-file comment fixed in place (Item 7 M-3). No earlier report rewritten. |
| (e) Other carried items | Each dispositioned in §5 (table). Nothing silently dropped. |

## 1. (a) Mirror parity

### 1.1 Transition-proof digest — CLOSED (fixed, mirror only)

**Native behavior verified from source (not inherited from the fix
note).** Native Apply for `clock_recovery` flips the LOCAL proposal
copy to confirmed at `Controller.mqh:661`
(`proposal.policy.confirmed=true;`), AFTER `ClockCandidateCheck` (so
the candidate-file digest check still sees unconfirmed bytes) and
BEFORE `AZClockRecoveryStageWithCheckpoint`. Inside
`StageWithCheckpoint` (`OperatingClock.mqh:2452-2552`), `new_policy`
is that flipped copy, so every derived field binds flipped bytes:
`new_policy_digest` (`:2529`), the lineage id via `AZClockLineageId`
(`:2550`, i.e. `lineage-<generation>-<policy_digest>`), the lineage
root (`:2540`, binding `new_policy_digest`), the transition proof's
`new_policy_digest` / `new_lineage_root` (`:2546`, `:2542`), and the
transition digest itself (`:2549`, `:2552`). The confirmed flag IS
encoded: native `AZOperatingCodeAZClockLeasePolicy`
(`OperatingClock.mqh:149`) encodes `confirmed` as a bool, and the
Python `_enc_lease_policy` (`service_contracts.py:866`) encodes it
identically — so pre-confirm and flipped digests genuinely differ
when nothing else changes. The Item 3 re-review's carried
observation was therefore confirmed exactly as disclosed.

**Mirror fix** (`src/az03_native/service_contracts.py`,
`recovery_confirm`): on a successful confirm, after flipping the
committed checkpoint policy and the new lineage policy (the Item 3
C1 behavior, unchanged), the mirror now recomputes every
flipped-derived field from the flipped bytes: new policy digest,
new lineage id, lineage root, transition proof
(`new_policy_digest`, `new_lineage_root`), and the staged transition
digest. The staged values needed are recoverable from the staged
transition proof itself (`old_lineage_root`, `new_historical_digest`,
`consumed_mapping_digest` are flip-independent). Prior lineages are
never touched; the staged candidate object is never mutated (the
recompute runs on the committed deepcopy only). Guards, so the fix
cannot change behavior for non-staged candidates: recompute runs
only when a staged transition proof with all three flip-independent
fields is present AND the new lineage already carries a transition
digest; if the policy digest computation fails, or if the flipped
digest already equals the staged digest (already-confirmed stage),
the function returns with flags flipped as before (identity
no-op). The Panel-direct `confirm_policy` path in
`clock_adoption.py` carries no transition proof and is untouched.

**Tests** (new file `tests/test_az03_native_round20_item8.py`):
- `test_item8_confirm_recomputes_transition_proof_from_flipped_bytes`
  — discriminating case: pre-confirm vs flipped bytes differ ONLY
  in the confirmed flag. Asserts the staged proof binds the
  pre-confirm digest, the committed proof binds the flipped digest
  (and differs), lineage id / root / transition fields follow the
  flipped bytes, the new lineage transition digest equals an
  independently re-encoded transition digest, the prior lineage is
  byte-identical, and the staged input object is unmutated.
- `test_item8_confirm_on_already_confirmed_stage_is_identity` —
  control: an already-confirmed stage recomputes to identical
  digests. (Mirror identity only: natively Apply refuses a
  self-confirm before staging, so this is not a native Confirm
  claim.)

### 1.2 Candidate-segment parity — CLOSED (fixed, mirror only)

**Divergence verified from source.** Native `AZValidateClockCandidate`
(`ClockProvisioning.mqh:472`) compares the **candidate segment**
(`cursor.VerifiedCoverageForLineage`, `OperatingClock.mqh:1818`:
view rows filtered by lineage id, headed by the caller-supplied
candidate historical digest / generation) to the claimed frame
coverage. The mirror's `validate_candidate_proof` compared
`cursor.ready_coverage()` — the **active lineage's view only**
(`clock_producer.py`: `_view` holds active rows;
`_frozen_coverages` holds frozen rows) — headed by the active
lease. The two agree whenever the candidate lineage IS the
cursor-active lineage (all pre-Item 8 mirror tests), and diverge
when it is not: on a combined store the mirror could refuse a
candidate whose own segment is empty, exactly the ROUND18 Task D
Finding 1 shape. The mirror's kind gate (records under the
candidate lineage must be quote/HTTP/lease) was already segment
shaped and is unchanged.

**Mirror fix:**
- `ReplayCursor.segment_coverage(lineage_id, historical_digest,
  generation)` (`clock_producer.py`): active lineage → `_view`;
  any other lineage → `_frozen_coverages.get(id, [])` (a lineage
  with no rows yields an empty coverage, never another lineage's
  rows); headed by the caller-supplied descriptor values, never
  the active lease. This mirrors `VerifiedCoverageForLineage`
  over the cursor's existing active/frozen partition; no replay
  semantics changed.
- `validate_candidate_proof` (`clock_adoption.py`) now compares
  the segment, and resolves the candidate lineage descriptor
  **before replay**, in native order (native requires the
  descriptor before `cursor.Advance`): a missing descriptor, or
  one without a historical digest / generation, refuses with
  `operating_candidate_lineage` (fail closed). Producer-style
  descriptors (`generation` direct) and checkpoint-style
  descriptors (`policy.generation`) are both accepted. The
  no-claim rule is now segment-empty, and the
  empty-with-proof-refs check runs on the segment.

**Tests** (same new file; combined store built without a
transition record, so no replay-semantics change was needed to
prove the filter): a stepped producer A plus a second pair under
lineage B in the same chain (B pair records remapped from A's
pair records: sequences, chain digests, quote
`active_lease_record`, lease HTTP refs; same policy fields so
frozen/active lease continuity passes).
- `test_item8_segment_coverage_filters_by_lineage` — cursor
  level: segment(A) equals A's full stepped coverage (rows,
  proof records, chain digests, digest, sequence) while
  ready coverage is B's empty view and segment(B) is empty.
- `test_item8_validate_uses_segment_not_active_coverage` —
  validate level: candidate B with an empty claim PASSES both
  when B is non-active (A last/active — the discriminating
  order; the old active comparison refused here) and when B is
  active; a stepped lineage claimed empty still refuses via the
  kind gate; a missing descriptor refuses with
  `operating_candidate_lineage`.

**Residual segment limitation (documented, not hidden):** a
combined store WITH a post-transition lease still cannot be
replayed to READY by the mirror cursor, because
`_fold_transition` freezes coverage but does not reset the
active lease, so a new-generation lease after the transition
trips the active-lease continuity check in `_fold_lease`. That
is a cursor replay limitation, not a comparison limitation: the
segment comparison itself is now native-shaped, but end-to-end
combined-store validation through a transition remains unproven
in the mirror. Owner: mirror owner. No change was made to
transition/lease replay here — that would be a replay-semantics
change, out of this item's parity scope.

### 1.3 Journal-absent parity — OPEN, known mirror limitation

**Verified current state, both sides:**
- Native: journal-absent homes still take the descriptor-only
  branch; tightening to refuse is **RETAINED-OPEN** with the
  Windows lane (`Services/Loop.mqh:273`, `:867` comments, still
  present in-tree). The closure condition is unchanged:
  confirmation on the real service host that the service home IS
  the EA owner directory, after which the `Loop.mqh` else-branch
  must refuse.
- Mirror: `clock_adoption.py:515` still defaults
  `allow_descriptor_only=False`, with mode
  `"descriptor_only_retained_open"` only on explicit opt-in
  (`:540-558`). The mirror default therefore refuses where
  native takes the descriptor-only branch.

**Disposition: OPEN (mirror owner for the mirror default;
Windows lane for the native branch).** The mirror default was
deliberately NOT flipped to the native default: that would
loosen a fail-closed mirror gate toward the riskier native
behavior, which this item must never do. The divergence is
fail-closed in direction (mirror false refusal, not false
authority) and the mirror has no production caller, so it does
not block code acceptance — but parity is NOT claimed: any
handoff quoting mirror journal-absent results must carry this
limitation, and mirror journal-absent coverage remains
opt-in-only until the mirror owner decides otherwise with the
native branch resolved.

## 2. (b) Latch workflow — coverage map, semantics as implemented, ratification owed

**Semantics are stated as IMPLEMENTED, not as ratified.** The
unratified latch semantics from ROUND18 stay UNRATIFIED: this
item does not ratify them, and no handoff may describe the
ceremony as design-approved on this item's authority.

### 2.1 Semantics as currently implemented (source-verified)

1. Panel member `m_candidate_publish_failed`
   (`Panel.mqh:43`, init `:52`): set ONLY by
   `Panel.PublishCandidateRequest` on failure (`:113`, the
   single choke point — the Controller route and the Panel
   staged route latch identically); cleared on success (`:114`),
   on `Stage` (`:76`), and on `Cancel` (`:97`, unconditional);
   deliberately KEPT by `Confirm` (`:90-95`, touches pending /
   preview only) so the Controller's `Apply`, which runs after
   Confirm (`Controller.mqh:845`: `Panel.Confirm(...) &&
   Apply(...)`), still sees it. Accessor
   `CandidatePublishFailed()` (`:116`).
2. Controller gate `ClockCandidateCheck`
   (`Controller.mqh:503-518`): after the published gate, ONLY
   in the file-absent branch — latch set refuses with
   `operating_candidate_publish_failed`; latch clear and no
   file returns true (legacy path); a present file proceeds to
   full validation regardless of the latch. Scope is narrow by
   construction: callers are only `clock_lease_policy` (`:577`)
   and `clock_recovery` (`:647`).
3. Published-then-deleted is NOT a latch case: the published
   branch refuses deleted-after-publish with
   `operating_candidate_absent` (`ClockProvisioning.mqh:367-368`).
4. A failure BEFORE the Panel call (challenge fetch,
   non-clock action check in `PublishClockCandidateRequest`)
   sets NO latch — no publication was attempted and no file
   expectation was created; the operator still gets an explicit
   ChartEvent error.
5. Consequence (the semantic change): a failed publication now
   BLOCKS a bare Confirm of that stage until republication
   succeeds or the operator Cancels and re-stages. While
   publication persistently fails (e.g. an over-limit home on
   that machine), that clock action cannot be Confirmed on that
   machine via the legacy path for that stage.
6. Recovery wording correction (carried, not yet in code): the
   in-code message at `Controller.mqh:515` and the comments
   still say "re-Review to republish". Because `Panel.Confirm`
   consumes the stage BEFORE `Apply` runs, a latch refusal at
   Apply time leaves the stage already consumed — so recovery
   is a FRESH Stage (via ReviewFile) + republish, or Cancel +
   fresh Stage, NOT republication of the consumed stage. The
   message text was NOT edited here: it is production
   user-facing text, and correcting it belongs with the
   ratification decision (see §2.3, question 2), not with a
   silent implementer edit.

### 2.2 Coverage map (tested = asserted; reviewed = code-read only)

| # | Latch workflow path | Native test | Python mirror test | Status |
|---|---|---|---|---|
| L1 | Failed publish sets latch, published flag clear | `round18_item3_panel_failed_publish_sets_latch` (`ClockIntegrationCases.mqh:1410`, over-limit home resolved 173 → 259, `operating_path_capacity`) | — (Panel state is not mirrored) | COVERED (NOT RUN natively) |
| L2 | Cancel clears latch | `round18_item3_panel_cancel_clears_latch` (`:1412`) | — | COVERED (NOT RUN) |
| L3 | Second failed publish sets latch again | `round18_item3_panel_failed_publish_sets_latch_again` (`:1416`) | — | COVERED (NOT RUN) |
| L4 | New Stage clears latch (Pause action proves per-stage, not per-action) | `round18_item3_panel_new_stage_clears_latch` (`:1419`) | — | COVERED (NOT RUN) |
| L5 | **Successful republication clears latch** | **NEW `round18_item3_panel_success_clears_latch` (`:1434`, see §7)** — panel re-Configured to a fitting home (`AZCIHome("ok")`, resolved 206 on the reporting machine) and a staged publish succeeds with latch clear and published flag set | — | **CLOSED by this item (NOT RUN)** — this was the one closable Panel-mechanics gap; it changes no semantics (it asserts the existing `:114` clear-on-success) |
| L6 | Latch + absent file → Confirm refuses `operating_candidate_publish_failed` | NONE — the 3-line `ClockCandidateCheck` gate is code-reviewed only | `test_item3_latch_absent_after_failed_publish_refused` (gate function only) | **OPEN (Windows lane)** — end-to-end ChartEvent-fail → Confirm-refused on a real run; see §2.3. NOT closed by a new controller assert here: the controller suite uses executed-count semantics and ROUND18 Item 2 deliberately added zero controller asserts for that reason; adding one is a suite-count change for a future controller item, not a silent Item 8 edit |
| L7 | Latch + present file → full validation, never blocked | NONE natively (no native test drives a full Controller Confirm with latch set) | `test_item3_latch_present_file_still_validated_in_full` | **OPEN with L6 (Windows lane)** — same end-to-end run must confirm a present file validates despite the latch |
| L8 | Never attempted + absent → legacy path unchanged | NONE natively (legacy path is the pre-latch behavior) | `test_item3_latch_never_attempted_keeps_legacy_path` | COVERED in mirror; native legacy path unchanged by the latch code (gate sits after the published gate, before the legacy return) — code-reviewed |
| L9 | Published-then-deleted → `operating_candidate_absent` (not a latch case) | Covered by the published-gate tests (pre-latch code, unchanged by the latch) | — | COVERED as published-gate behavior; latch correctly does not need to cover it |
| L10 | Pre-Panel failure sets NO latch | NONE | NONE | **OPEN (not a semantic change to close)** — boundary observation from ROUND18 review, still unasserted. A future test would drive a Controller publish failure before the Panel call and assert `CandidatePublishFailed()` false; it is NOT added here because it needs a controller+panel fixture beyond the Panel-mechanics block and would be an unproven native assert. Owner: next latch-test item / Windows lane to confirm by code path if asserted |
| L11 | Restart clears stage + latch (in-memory Panel state) | NONE (constructor initializes latch false, `Panel.mqh:52`) | — | NOT meaningfully testable natively (a fresh Panel trivially starts clear); constructor-evident, code-reviewed. Windows lane may confirm restart behavior operationally if desired; not a gate for this item |
| L12 | Latch kept by Confirm so Apply sees it | NONE (Confirm body touches pending/preview only, code-read) | — | Code-reviewed only; folds into the L6 end-to-end Windows confirmation (a Confirm that consumed the stage must still refuse at Apply) |
| L13 | Refused stage is consumed → recovery needs fresh Stage + republish | NONE (wording only) | — | **OPEN (ceremony-design owner, via ratification text §2.3)** — the "re-Review" shorthand in code comments/message must be corrected when the semantics are ratified |

**What was NOT changed:** no latch semantics changed. No latch
clear/set condition, gate position, error code, or scope was
altered. The only latch code touched is the new test assert
(test file, not production).

### 2.3 Exact ratification text owed to the ceremony-design owner

> **To: ceremony-design owner. Ratification owed (ROUND18 Item 3
> (g), carried through ROUND20 Item 8, still UNRATIFIED).**
>
> Please ratify, amend, or reject the following latch semantics
> as implemented in `mt5/Include/AZ03/Panel.mqh` (member
> `m_candidate_publish_failed`: set only on
> `PublishCandidateRequest` failure, cleared on success, on
> Stage, and on Cancel, kept by Confirm) and
> `mt5/Include/AZ03/Controller.mqh` (`ClockCandidateCheck`:
> file-absent branch only, after the published gate):
>
> 1. A failed candidate publication BLOCKS a bare Confirm of
>    that stage with `operating_candidate_publish_failed`,
>    instead of silently falling back to the legacy
>    no-evidence Confirm path that previously applied.
> 2. The block lasts until either (a) a successful
>    republication clears the latch, or (b) the operator
>    Cancels (explicit abandonment, clears the latch) and
>    re-stages. A new Stage supersedes the attempt and clears
>    the latch.
> 3. A present candidate file is always validated in full
>    regardless of the latch; valid evidence is never blocked
>    by a stale latch. The gate applies only to the
>    `clock_lease_policy` and `clock_recovery` Confirm paths,
>    and only when no request file exists.
> 4. The availability cost is accepted as intended: while
>    publication persistently fails for a stage (e.g. an
>    over-limit home on that machine), that clock action
>    cannot be Confirmed on that machine for that stage until
>    publication succeeds or the operator abandons via Cancel
>    and re-stages; the legacy Confirm is unavailable for that
>    stage.
>
> Questions owed with the ratification:
>
> Q1. Do you ratify semantics 1–4 as the designed ceremony, or
>     do you direct the legacy-fallback option (accept a bare
>     Confirm after a failed publication) instead?
> Q2. Do you approve correcting the "re-Review to republish"
>     shorthand (error message at `Controller.mqh:515` and
>     related comments) to "fresh Stage (via ReviewFile) +
>     republish", since `Panel.Confirm` consumes the stage
>     before `Apply` runs and a latch refusal therefore
>     leaves the stage already consumed?
> Q3. Do you require any additional escape (beyond Cancel +
>     fresh Stage and successful republication) before the
>     ceremony may be described as design-approved?
>
> Evidence owed back with the answer: the ratification in
> writing (owner name + date), plus the Windows end-to-end
> confirmation of L6/L7 (ChartEvent-fail → Confirm-refused,
> and present-file-validates-despite-latch) from the Windows
> lane. Until then the latch stays code-complete, not
> Windows-proven, and not design-approved.

## 3. (c) Stored-head 768 / budget decision — OPEN (design owner)

**Decision: NOT adopted. The figures 1024 / 126 /
1,018,953,728 remain PROPOSALS, not adopted limits.** This one
disposition covers both the ROUND18 stored-head decision and
Item 2's carried wrapped-head 768/48h decision — they are the
same decision.

### 3.1 Binding arithmetic, verified from in-tree code (not assumed)

Enforced bounds (actual code paths):
- Retained proof: `PROOF_MAX_BYTES = 1073741824` (1 GiB),
  `PROOF_MAX_RECORDS = 1048576` (`service_contracts.py:837-840`);
  batch ≤ 256 records, record ≤ 65536 bytes (writer preflight,
  `clock_producer.py:538-556`; cursor gates `:814`, `:979`).
  These already bound retained bytes independently of any head
  bound.
- Production binding validation: `AZBindingValid`
  (`Ownership.mqh:9-10`) checks ONLY server/symbol non-empty
  and decimal login/magic. **There is no length cap on any
  binding field in production code.** Production binding
  characters are therefore unbounded in code.

Measured head sizes (recomputed here via
`measure_capacity_components`, `clock_producer.py:2160`):
- Raw (unwrapped) head payload: **350** bytes.
- Complete wrapped head, fixture binding (23 chars: server
  `round14-fixture`, login `1`, symbol `NAS100`, magic `1`):
  **817** bytes, equal to `739 + 2 * binding_bytes` where
  `binding_bytes = sum(4 + len(field))` per field.
- General form: for N total binding characters across the 4
  fields, `binding_bytes = N + 16` (4 length prefixes), so
  `wrapped = 739 + 2(N + 16) = 771 + 2N`. At N = 126:
  `771 + 252 = 1023 ≤ 1024`; at N = 127: `1025 > 1024`.
  The 126-char figure is therefore arithmetically correct
  AS a consequence of a 1024 allowance — but the 1024
  allowance itself is not enforced anywhere.

48 h model arithmetic (plan model, not a code path):
- Model: 172800 dense observations (48 h × 1/s) × (4096
  per-second batch allowance + head) + 128 MiB reserve
  (`RESERVE_BYTES = 134217728`).
- At the proposed 1024 allowance:
  `172800 × (4096 + 1024) + 134217728 = 1018953728 <
  1073741824`, remainder `54788096`.
- At the measured wrapped head 817:
  `172800 × (4096 + 817) + 134217728 = 983184128`,
  remainder `90557696`.
- Measured reserve-use estimate: `12696834`, which is below
  either remainder.
- The 768 figure fails DEFINITIONALLY, not by overflow: the
  complete wrapped head is 817 > 768, so 768 was never a bound
  for wrapped heads — but the 1 GiB total still fits at 817.
  The failure is that 768 is not a bound for the thing it
  purported to bound.

### 3.2 Why arithmetic alone cannot adopt the limit

1. **No enforcement point exists.** Adopting "126 binding
   characters" would require ADDING a production refusal for
   long bindings (at `AZBindingValid`, at head encode, or at
   writer preflight). That is a new production behavior change
   — a new refusal for previously accepted bindings — which
   only the design owner can approve. An implementer must not
   adopt it by arithmetic.
2. **The 48 h model inputs are plan assumptions, not code
   paths.** Neither "4096 bytes per second" nor "one wrapped
   head stored per second" is enforced by any code path (batches
   are bounded by 256 records / 65536 bytes per record, not by
   4096 bytes; retained-byte accounting is enforced only
   against the 1 GiB total). A total that "fits" under assumed
   inputs does not bind real retained bytes.
3. **No existing bound is loosened to fit the proposal.**
   The 258 bound, the 1 GiB / record / batch limits, and all
   clock limits are untouched by this item, as required. In
   particular the 768 figure is NOT adopted by relabeling it,
   and the 1024 figure is NOT adopted by asserting it.

### 3.3 Exact decision question owed (design owner)

> **To: design owner. Stored-head bound decision (ROUND18 P5 /
> ROUND20 Item 2 wrapped-head 768/48h, still OPEN).** Please
> decide in writing ONE of:
>
> (A) Approve a 126-total-binding-character cap with its
>     enforcement point (where in production code a longer
>     binding refuses, and with what error code), together
>     with the 1024 wrapped-head allowance and the 48 h total
>     1,018,953,728 — accepting that this adds a new
>     production refusal for long bindings; OR
> (B) Approve a measured binding bound with a re-measurement
>     trigger (what is measured, on what data, and what
>     re-opens the decision); OR
> (C) Direct a head-format change so the stored head does not
>     scale with binding length (and state the new format's
>     bound).
>
> Evidence owed with the answer: the decision in writing, and
> (for (A)) the enforcement-point code location + refusal
> code. Until then, no stored-head bound may be quoted as
> adopted, and 1024 / 126 / 1,018,953,728 must be cited only
> as proposals with this arithmetic attached.

## 4. (d) Stale-citation refresh — dated corrections addendum

**Rule applied:** no earlier implementer/review report was
rewritten. Every correction below lives in its original dated
fix note (already written by that item's fix worker) and/or in
THIS addendum (2026-11-01, Item 8). Where a correction was
already made in a fix note, this addendum re-states it so the
refresh is complete in one place; the original report text is
preserved as history. The single in-file correction is the
Item 7 M-3 comment (§4, entry 17), fixed in place because the
comment itself was wrong; the Item 3 M3 fixture comment was
deliberately NOT edited (entry 5) for the reason stated there.

| # | Stale citation (where it lives) | Correction (this addendum + where else it lives) |
|---|---|---|
| 1 | Item 2 report §1/§2: "`Advance` returning READY + commit" / "READY + commit" (report `:52` and wherever §1/§2 merge READY and commit) | READY means the cursor verified the head; it commits nothing. The journal commit happens in `Controller.Timer` after a `TimerOperatingReplay` result of 1 with `m_replay_needs_commit` set (sequence/digest update + `MarkAccepted` only after the commit). Correct call-count sentence: "walk last, walk middle, walk first + fold first, fold second, fold third + READY" (5 calls), with the commit as a separate Timer step afterwards. (Also in Item 2 fix note §5 M1; fix review §5 M1 confirms.) |
| 2 | Item 2 report §1/§2, `:62`: manifest verification "ruled out as the mechanism" | NOT ruled out: the V2 codec is structurally complete (fields + `manifest_digest`, `OperatingClock.mqh:199-210`, `ServiceInputs.mqh:49-55`), but structural completeness is not an exclusion. The Timer-path-only manifest failure remains a live alternative; the Item 2 §2.3 stage-tag diagnostic (per failing Timer assert: stage tag + code) is what settles it on the re-run. (Also in Item 2 fix note §2; fix review M1.) |
| 3 | Item 2 report §3, `:273`: restored loop "13 calls: walk 7 + fold 6" | The Timer path is phase 1 (11 calls over the frame-2 head from the Reset cursor) + phase 2 (1 call) = **12** stepping calls, not 13. The loop bound (50) covers both counts. The old ~33-iteration total is superseded by the Item 2 fix §4 accounting (~20 not-due spinning iterations + 12 stepping). The in-place code comment was corrected to 12 by the Item 2 fix (M2); the report sentence is corrected by the fix note, not by editing the report. (Fix note §5 M2; fix review §5 M2.) |
| 4 | Item 2 report/brief premise: Python mirror "5 calls" for the scratch-advance fixture | The mirror does NOT guarantee five calls: the mirror's `_set_target` walks raw bytes only and each `_process` call decodes AND folds exactly one batch; the `_adopt_setup` head has exactly 4 batches (pair + 3 polls, 12 records), so the mirror contract is exactly `[PENDING, PENDING, PENDING, READY]` (4 calls). Do not cite that test as native 5-call proof; it pins the mirror's own 4-call contract for the same resume semantics. Native needs exactly 5 because the native cursor walks backward and folds forward as separate passes. (Item 2 fix note §5 M3; test name kept, docstring states the distinction.) |
| 5 | Item 3 report §2 F3: "the full 2000 ms budget" | Precisely: the at-quote move restores **~1999 ms of post-throttle work allowance** (elapsed allowance 3000 ms vs 2000 ms for the agreement check) against the UNCHANGED 2000 ms agreement gate (`OperatingClock.mqh:567`), 3000 ms freshness gate, 600 s lease span, and 600/300/3000 policy limits. (Also in Item 3 fix note §3 M3.) The fixture header comment at `ControllerCases.mqh:801` ("the budget is the full 2000 ms") was DELIBERATELY left byte-unchanged by the Item 3 fix (review required no code action; editing it would shift every later line, including assert `:912`, for no behavioral gain). This addendum does not override that decision: the correction lives in notes, not in that comment. |
| 6 | Item 3 report §5 lifecycle reasoning (incl. "26 × 8 = 208" capacity arithmetic) | Superseded by the strengthened evidence statement (Item 3 fix note §3 M1; fix review §4 M1 confirms): ROUND19 JSON `p4_summaries.round19-p4-fullorder01.cases.startup_schedule` shows `tick_calls = 2, timer_calls = 0, max_feed_work = 0` — the startup loop broke at the FIRST iteration's Tick, before any Timer, via the `Print("Task13 first startup failure ...")` path (`ControllerCases.mqh:514`). The 208 arithmetic is irrelevant to the actual failure mode (and understates capacity: two Drive opportunities per iteration, Tick + Timer's internal Tick). Cascade: Step failure poisons (`Controller.mqh:380`); poisoned Ticks fail at the Drive guard; poisoned Applies fail at the Apply guard; poisoned Shutdown SKIPS the owner release (`Controller.mqh:1217`, release only `if (!m_poisoned)`) → restart-init contention. Idle failing conjunct most likely `current_component` (poisoned Drives return before `Status("account", ...)` at `:365`); feed-epoch conjunct ruled out by the passed journal-sequence assert. Daily failing conjunct identified: `daily_baseline_missing.eligible_be_allowed = false` (the `az_controller_be` conjunct). Remaining unknown, precisely: the first-loop-Tick Step error code. The 11-item carry itself is UNCHANGED (see §5). |
| 7 | Item 3 report §5.2: operating-home authorization merely "unappended" | Corrected: it STRANDS the checkpoint. `AZClockPolicyAuthorizable` permits generation+1, different-offset authorization on an operating home (`OperatingClock.mqh:2642-2645`); Apply stages `m_operating` with the policy replaced but old lineages carried (`Controller.mqh:590`, `:592`) and no new lineage appended; a subsequent policy-2 frame's records bind lineage-2, which no retained lineage matches, so cursor fold refuses with `operating_replay_lineage` (`OperatingClock.mqh:1512`). Interim rule stands: the Windows lane must not treat operating-home authorization as working. (Also in Item 3 fix note §3 I3.) |
| 8 | Item 3 report §6 Windows ask (stale/pending "committed digest byte-identical"; no export check) | Extended ask (Item 3 fix note §4 I4): (a) export-content verification — no native assert checks export-file content, so Windows must verify `clock-policy.bin` carries policy-2 bytes and the authority descriptor matches the journal tip (this is also the direct Windows confirmation that C1 landed: a pre-C1 build cannot produce a confirmed export at all); (b) journal-identity confirmation — the no-mutation asserts check STATE-digest equality (`AZClockStateDigest`), so Windows must confirm BOTH state-digest equality AND journal sequence/record-digest unchanged across each refusal. |
| 9 | Item 1 report file-level sentence: "Both 'one day' / OPEN wordings in this file are gone" | Literally false at file level: `Services/Loop.mqh:273` and `:867` still contain `RETAINED-OPEN`, but for the UNRELATED journal-absent topic (§1.3), not the candidate flow. The candidate-specific "one day" / OPEN wordings are indeed gone. (Also in Item 1 fix note §3 M2.) |
| 10 | Item 4 report §3.1.3: "If isolated retry also fails, the good retry itself fails" | Wrong attribution: `retry_step` conjoins restores and Steps (`StrategyCases.mqh:209-211`: `retry_target_restored && retry_clean_restored && retry_target && retry_clean`). A target or clean Restore failure fails `retry_step` with no Step failure at all. Correct rule: check `retry_*_restore` and error fields BEFORE attributing an isolated-retry failure to Step; same caveat for the bad branch (`bad_rejected` includes `bad_restored`). The diagnostics themselves were always sound (restore booleans and error codes present). (Corrected in Item 4 fix §3.1, incl. the isolated-function header comment.) |
| 11 | Item 4 report omission: `strategy_guards.passed` conjoining isolated results, undisclosed | Disclosed: `AZStrategyItem4Isolated(all)` (`StrategyCases.mqh:344`) ANDs the isolated outcomes into `all` (`:226`, `:258`). Consistent with the registry counting the 10 isolated asserts as cases; original failures still fail `passed` independently; but an isolated-only failure will fail the opt-in Python check asserting `guards["passed"] is True` (`tests/test_az03_native_strategy.py:95`) even if all original guards pass. (Disclosed in Item 4 fix §3.2 + clarifying comment at the isolated function.) |
| 12 | Item 4 report §5 timeout owed list (items 1–5), gaps | Extended with the Item 4 review M-3 gaps (Item 4 fix §3.3; no Item 4 code change; Item 7 ownership stands): (a) the runner timeout value's configuration source and owner, and whether Item 7 is permitted to raise it; (b) cross-suite correlation — ROUND19 also timed out `clock_integration` and `clock_producer`, bearing on global-runner-limit vs strategy-specific slowness; (c) whether a longer-timeout rerun is part of Item 7's decision; (d) a fallback if the journal carries no per-assert timestamps (runner log timestamps). |
| 13 | Item 5 report §2 Fixture G sentence: "Fixture G begins Monday and finalizes Monday on the Tuesday Pump" | Partial description (true as far as it goes, conclusion stands): Fixture G (`BrokerSessionsDriverCases.mqh:204-247`) ALSO finalizes Tuesday on the Wednesday Pump (`broker_driver_quotes_finalized`, `Sequence()==2`). Completed sentence: Fixture G finalizes Monday on the Tuesday Pump AND Tuesday on the Wednesday Pump. (Item 5 review M2; report wording only, no code effect.) |
| 14 | Item 7 report §5.3 conditional: "a one-off diagnostic invocation at a non-default timeout, if the Windows lane's runner accepts it as a parameter without editing the tracked script, is a Windows-lane operational choice" | The condition is FALSE for the tracked script (Item 7 review I-1, verified): the parameter block (`scripts/test_az03_mql5.ps1:2-12`) contains no general timeout parameter — only `ReplayTimeoutSeconds`, applied to the replay suite alone (`:430-432`); clock_producer, clock_integration, and strategy hardcode the 55 s default (`:432`). Corrected routing (see §5, Item 7 I-1): the 600 s diagnostic rerun requires either (a) user go-ahead for a temporary tracked-script timeout change (reverted after the diagnostic, or converted to a permanent change only on §5.2 evidence), or (b) explicit user approval of an untracked invocation — noting the ROUND20 handoff's warning that ignored local scripts do not replace the tracked guarded runner. The Windows lane cannot authorize this rerun on its own. Instrumentation, FINITE verdicts, and the no-permanent-change recommendation are unchanged. |
| 15 | Item 7 report §1.3/§4 Step-call arithmetic (components sum to 912 vs "<~900" claim; "valid 354"; corrupt ≤ 22; saves 2) | Corrected arithmetic (Item 7 review §1 + M-1, re-stated here): components are 17 × ≤ 22 + forged ≤ ~140 + valid + isolated ≤ ~44 — but valid total is **361**, not 354 (Seed loops `i<=stop`, `StrategyCases.mqh:166`: valid seeds total 347, not 340); corrupt per-variant Steps are ≤ **20** (Seed ≤ 18 + 2 Steps), not ≤ 22; corrupt per-variant Saves are **3** (after + a + b, `:347-355`), not 2. Corrected total ≤ **844**, so "<~900" and FINITE stand. Also the Step-loop summary omitted the transitive decimal/digit loops (`H1Context.mqh`, `OrderBlock.mqh:9/14/22`); each was verified length-bounded, so FINITE stands. Use the corrected arithmetic in future handoffs. |
| 16 | Item 7 report "~520 sliced calls per loop" (coalesce) | Approximation only: read as "**~520s**", not a strict bound. Walk + fold over ~261 batches is ~522 calls, and the post-tail stream adds at least one more batch; the sliced loops are hard-guarded at 100,000 (`ClockProducerCases.mqh:698/:706`) so there is no safety issue, and the new print reports actual counts — Windows should use the printed counts, not the "~520" figure. (Item 7 review M-2.) |
| 17 | Item 7 in-file comment, `ClockIntegrationCases.mqh:1047-1051` (BEFORE this item): "the next file assert is the orphan assert" | **FIXED IN PLACE by this item** (the comment itself was wrong): the next file assert after `clockint_bar_developing_h1_exemption` (`:1044`) is `clockint_bar_no_late_signal` (`:1046`, file assert 72); the orphan asserts follow after the bar-done print. New comment text (lines 1047-1053) states this and marks the correction as Item 8 / review M-3. The `clockint_bar_done` print (`:1053`, after the latebar assert) already bracketed the latebar computation correctly, so no diagnostic was misplaced. (Item 7 review M-3.) |
| 18 | Item 7 report drifted line references (M-4) | Corrected actuals, verified in-tree by this item: path-bound loop function `AZPathPadRelative` is at `ClockProducerCases.mqh:123` with its guarded loop at `:129` (not `:145-153`); integration observation wait `while` is at `ClockIntegrationCases.mqh:331` (deadline `:330`), not `:334`; Loop restore block is at `mt5/Include/AZ03/Services/Loop.mqh:924-930` (cursor Advance loop `:925-927`, `RestoreViewFromCursor` `:930`) — the path prefix `mt5/Include/AZ03/` was missing, not just the line. No conclusion depended on an exact line number. (Item 7 review M-4.) |
| 19 | Item 7 report §6: Tick2 22 s callbacks attributed to "the separate P4 standalone run (`AZControllerManagementFixCases`, `ControllerCases.mqh:770-773`)" | Imprecise attribution (Item 7 review M-5): in-tree, `AZControllerManagementFixCases` is called only from the full-order `AZControllerCases` path (`:1071`); the standalone path (`:1067-1069`, `AZ03_P4_DIAG_STANDALONE`) calls only `AZControllerLocalInputCases` and returns `p4_standalone` JSON. The 22 s figures appear nowhere in the results JSON (only in review prose, unattributed to a run nonce), and the Windows-local `round19-p4-*.txt` files are not in this tree, so the exact run cannot be confirmed here. Say "phase Tick2 callbacks from the management-fix cases" unless Windows confirms the run. Reconciliation conclusion unaffected (different controller instances; `az_controller_latency` has a single assignment). |
| 20 | Item 7 report §6: "22 s as ~40% of a 55 s budget" | Arithmetic correct (22.025 / 55 = 40.0%) but the 55 s premise is unconfirmed: §5.1 establishes ROUND19's applied timeout is unrecorded. Carry the qualifier explicitly — "if the tracked 55 s default applied in ROUND19" — so the figure is not quoted later as a measured budget share. (Item 7 review M-6.) |
| 21 | Latch "re-Review to republish" shorthand (in-code message `Controller.mqh:515`, Panel/Controller comments, ROUND18 Item 3 report) | Imprecise, carried (see §2.1 item 6 and §2.3 Q2): because `Panel.Confirm` consumes the stage before `Apply` runs, a latch refusal leaves the stage consumed, so recovery is a FRESH Stage (via ReviewFile) + republish (or Cancel + fresh Stage). The message text was NOT edited by this item (production user-facing text; correction belongs with ratification). Future handoffs must use the corrected sentence. (ROUND18 Item 3 review Finding 5; ROUND18 Task D P6.) |

## 5. (e) Other carried items — explicit dispositions

| Carried item | Disposition + owner + exact question/evidence owed |
|---|---|
| Item 1: transition-commit method — operating-home recovery refused fail-closed with `operating_candidate_transition_required` | **OPEN (service/EA owner — Loop transition-commit vs EA-side transition publication decision).** The refusal is NEVER silently downgraded: Loop still refuses recovery on an operating home fail-closed, because no production transition-commit method exists (Loop has no transition-commit path; no EA-side transition publication exists). Question owed: does Loop gain a transition-commit method fed by the recovery proposal, or does the EA publish transitions? Evidence owed: the decided method + its native tests. This is the same open point as Item 3's operating-home append (§3 of Item 3 report / §1.3 above) — the two must be decided together, since recovery on an operating home needs both. |
| Item 1: literal `candidate-<request_digest>` lineage naming (not adopted; Section C D2 lineage retained) | **RETENTION CONFIRMED as the standing decision (design owner if revisited).** D2 staged-policy lineage (`AZClockLineageId`, `lineage-<generation>-<policy_digest>`) is retained: adopting literal naming would require a validation change, and the D2 id is already digest-bound to the exact staged policy bytes (`AZValidateClockCandidate` requires the lineage to carry the exact staged policy). No change by this item; revisit only on a design-owner decision to change validation. (Item 1 review §8(b) ACCEPT.) |
| Item 1 fix M1: terminal-code set omissions in `CandidateStepIsTerminal` (`Loop.mqh:1152-1161`) — `operating_candidate_request_id`, `operating_candidate_stage`, `operating_candidate_frame`, `operating_candidate_sequence` not in the terminal set | **OPEN (future production-touching pass / service owner).** Not fixed here: it requires editing production `Loop.mqh`, outside this item's mirror/test scope, and the review's bounded-effect reasoning is recorded, not overridden: the Step pre-check branch clears the acquisition unconditionally on any linkage failure, the `Build` frame is deterministic (candidate, sequence 1, zero coverage), and a hypothetical mid-Step mutation would only retry fail-closed until request expiry. The future pass must either add the four codes to the terminal set or record the omission as accepted with that reasoning. (Item 1 fix note §3 M1.) |
| Item 2: legacy `TryOperatingAcquire` minting-path retirement/upgrade | **OPEN (service/design owner).** Production Loop Step still mints pairs via `TryOperatingAcquire` (`Services/Loop.mqh:1514`); the Item 2 D3/I2 restart asserts pin the legacy path only as a fail-closed non-restore outcome, and the restart asserts as a whole must still not be reported as proving production service restart until this path is retired or upgraded. Question owed: retire the legacy minting path, or upgrade it to restore under current gates (and with what gate change, if any — no gate may be loosened silently)? |
| Item 2: journal-absent acquisition RETAINED-OPEN | **OPEN (Windows lane).** See §1.3: confirm on the real service host that the service home IS the EA owner directory, then make the `Loop.mqh` else-branch refuse. Until then the descriptor-only branch stands and standalone/test homes are not proof of the production authority gate. |
| Item 3: operating-home policy-lineage append (design owner — append vs refuse) | **OPEN (design owner).** Question owed (same decision family as Item 1's transition-commit): does the authorization path APPEND a lineage on an operating home (with coverage/head semantics for the new lineage), or REFUSE authorization on an operating home (e.g. `clock_recovery_required`, as bare extension already does)? **Interim rule for Windows, stated plainly:** the Windows lane must not treat operating-home authorization as working — it strands the checkpoint (§4 entry 7). |
| Item 3: 11 lifecycle items (startup 3 + Observe/Pause 6 + restart 2) | **OPEN — carry CONFIRMED (Windows lane first, then controller owner).** The carry is justified, not an evasion: no product defect is provable from code + names alone, and the Item 3 fix strengthened (not weakened) the evidence — including the `p4_summaries` evidence `tick_calls = 2, timer_calls = 0` localizing the break to the first iteration's Tick (see §4 entry 6 for the full strengthened statement). Windows ask (narrowed): re-run the lifecycle function and supply, per assert, the failing conjunct, the error code, and (for startup) the first-loop-Tick Step error code; plus the Item 3 fix §4 extended ask (Timer acceptance sequence 1; Confirm success with tip exactly `[policy-1, policy-2]`; stale/pending refusal codes with BOTH state-digest equality AND journal sequence/record-digest unchanged; export-content verification). The 11 items must not be marked fixed on the basis of the Item 3 F1/F2 code fixes. |
| Item 4: strategy component (the 4 guard failures' failing component) | **OPEN (Windows lane — owed the `item4_isolated` diagnostics).** The four failures (`strategy_bad_step_rejected_5/6`, `strategy_bad_step_valid_retry_5/6`) remain carried-OPEN with the shared seeded-state cause hypothesis (seed/restore/Step component undetermined). Windows ask: re-run the strategy suite on the Item 4-fix closure and return the isolated-retry diagnostics — including the now-flowing `good_target_error` / `good_clean_error` in the original-loop Print + `steps[]` JSON (Item 4 fix §1 I-2) — plus the §5 diagnostics as extended by Item 4 fix §3.3. The Item 4 review's sharpest-hypothesis correction stands: confirm `clean_restore` for 5/6 first (with the determinism caveat), before attributing anything to bad-Step/Step code; the Item 4 fix §2 re-derivation (not "clean Restore" as a proven cause) must be re-derived from the full new diagnostic set, not quoted as a finding. |
| Item 4 + Item 7: strategy timeout (TIMEOUT_NO_SUMMARY, 486 logged assertions) | **OPEN (Windows lane + user decision — Item 7 diagnostic rerun, per Item 7 review I-1).** Routing confirmed: Item 7 owns the timeout-adequacy question (suites FINITE in step count, wall time unpredictable; corrected Step bound ≤ 844); the Windows lane owns executing the 600 s diagnostic rerun of clock_producer, clock_integration, and strategy, returning every `AZ03 item7` print, the last logged assert, runner wall time, and tester-process state (including the script's post-run metatester check outcome), plus confirming which runner/timeout actually applied in ROUND19 and the Tick2 22 s run attribution; the USER owns the I-1 authorization — go-ahead for a temporary tracked-script timeout change (reverted after the diagnostic, or converted to a permanent change only on Item 7 §5.2 evidence) OR explicit approval of an untracked invocation. No permanent timeout change is made or recommended by this item, and no timeout or production bound was loosened. The WalkBack in-walk cap remains a separate follow-up item (limit metric + refusal semantics, own review), not an Item 8 gate. |
| Item 5 M1: optional strengthening (new refusal assert omits the diagnostic conjunct) | **OPEN — optional, non-blocking (next Fixture H touch / broker owner).** `BrokerSessionsDriverCases.mqh:311` checks Pump failure + `Sequence()==2` + `ActiveDay()==wednesday` but, unlike Fixture A `:99`, does not check `StringFind(driver.Diagnostics(), "trade index=8 present")`. The assert is non-vacuous and Fixture A covers the diagnostic, so this is not a suite-coverage gap. NOT closed here: adding the conjunct blind would risk breaking a passing native assert on Windows if Fixture H's Diagnostics text differs — the conjunct may be added only when Fixture H is next touched, after confirming H's Diagnostics text contains the string. (Item 5 review M1.) |
| Item 6 M1: pre/post byte-identity unverifiable in the git-less tree | **OPEN — closes at push time (coordinator at push) + Windows re-run (Windows lane).** Required action, none for this item: the push-time remote diff against the pre-Item 6 head must confirm only the two fill literals changed in `RawProofCodecCases.mqh`, and Windows must re-run the contracts suite (135 cases), confirming `raw_v2_final_path_limit` / `raw_v2_utf16_path_limit` now accept and their `_plus_one` negatives still refuse, with the two ROUND19 failures gone and no new failure. (Item 6 review §7 M1, §9.) |
| Item 7 I-1: rerun mechanics (600 s diagnostic rerun not parameter-available) | **OPEN (user + Windows lane).** See §4 entry 14 and the strategy-timeout row above: user go-ahead for a temporary tracked-script timeout change, or explicit user approval of an untracked invocation; Windows lane executes and returns the §5.2 evidence. The Windows lane cannot authorize this rerun on its own. |
| Item 7 minors M-1 / M-2 / M-5 / M-6 | **CLOSED via this addendum (§4 entries 15, 16, 19, 20).** Wording corrections only; no code change; conclusions (FINITE, <~900, reconciliation in substance) stand. |
| Item 7 minor M-3 | **CLOSED — fixed in place (§4 entry 17).** The in-file comment was genuinely wrong and is now corrected; no assert, line-count, or behavior change. |
| Item 7 minor M-4 | **CLOSED via this addendum (§4 entry 18).** Drifted references corrected; no conclusion depended on an exact line number. |
| Services fixture migration route (from ROUND16) | **OPEN (services owner).** The route decision is still unmade: short-root migration of services fixtures (with the Loop/Credentials segment-parse fix, already in place — `ServiceRuntimeCases.mqh:475-488` still asserts BOTH short and long roots parse) vs a Common ≤ 57 machine with recorded Common length. Until the services owner chooses, the ROUND16 Task D rule stands: services Loop cases refuse on Common ≥ 58 machines (fail-closed, not regressions), and no services-green claim may be made on a long-Common machine. The 258 bound was never loosened. This item does not resolve it — no services fixture was migrated here, and no evidence of a migration decision appears in any ROUND20 document. |
| Staged service startup | **OPEN — future enhancement (service owner). NOT implemented, and must NOT be described as implemented.** Current reality: single-shot `Begin` + single-shot restore replay remain at startup (writer `begin()` loops the bounded `begin_step` primitive for callers that explicitly want single-shot startup; Timer paths must drive `begin_step` once per call). Single-shot work must NOT be described as bounded. The safety-case sentence, corrected per ROUND18 Task D Finding 3, is: "startup happens once per SUCCESSFUL start; failed startups retry `ConfigureProducer` on the next clock Step" (60 s cadence) — each attempt is bounded and fail-closed, but the availability cost under persistent failure is recurring, not one-time. Staged startup needs pending-state plumbing and its own design; it is not a gate for code review. |

## 6. Files changed — before / after behavior

| File | Before | After |
|---|---|---|
| `src/az03_native/service_contracts.py` (`recovery_confirm`) | Successful confirm flipped checkpoint + new-lineage `confirmed` flags only; staged transition proof still bound the pre-confirm policy digest (Item 3 carried observation). | Flips flags (unchanged) AND recomputes new policy digest, new lineage id, lineage root, transition proof fields, and new lineage transition digest from the flipped bytes — matching native `StageWithCheckpoint` on already-flipped bytes. Prior lineages untouched; staged input unmutated; hand-built candidates without a staged transition digest keep flags-only behavior; already-flipped stages are identity no-ops. No other function changed. |
| `src/az03_native/clock_producer.py` (`ReplayCursor`) | No lineage-filtered coverage accessor; `ready_coverage()` returned the active view only. | New `segment_coverage(lineage_id, historical_digest, generation)`: active → `_view`, other → `_frozen_coverages.get(id, [])`, headed by caller-supplied descriptor values. No replay/fold semantics changed; all existing cursor behavior preserved. |
| `src/az03_native/clock_adoption.py` (`validate_candidate_proof`) | Compared `ready_coverage()` (active view) to the claim; no descriptor requirement; descriptor order after replay. | Compares the candidate SEGMENT to the claim; requires the lineage descriptor BEFORE replay (native order), accepting producer-style and checkpoint-style descriptors; missing/malformed descriptor refuses `operating_candidate_lineage`. Kind gate, head proof, and all refusal codes otherwise unchanged. |
| `tests/test_az03_native_round20_item8.py` (NEW) | — | 4 new mirror tests: flipped-digest recompute (discriminating), already-confirmed identity control, cursor segment filter, validate segment-vs-active discrimination + kind-gate + descriptor requirements. |
| `mt5/Tests/AZ03/ClockIntegrationCases.mqh` (Item 2/7 file — see scope note in header) | Latch block ended at the new-Stage assert; Item 7 bar-section comment wrongly said the next file assert after developing-H1 was the orphan assert. | +1 native assert `round18_item3_panel_success_clears_latch` (see §7); Item 7 M-3 comment corrected in place (lines 1047-1053). No other line in the file changed; no production logic touched. |
| `mt5/Tests/AZ03/suites.json` | clock_integration 96; total 3719. | clock_integration 97; total 3720 (see §7). No other suite value changed. |
| This report (NEW) | — | Deliverable; contains the §4 corrections addendum. No earlier report edited. |

Files explicitly NOT touched: every production file under
`mt5/Include/` (including `Panel.mqh`, `Controller.mqh`,
`Services/Loop.mqh`, `OperatingClock.mqh`); every other
Items 1–7 test file; every other ROUND20 report/review/fix
note.

## 7. New / changed native asserts and suites totals

**New native asserts (1):**

| Assert | Suite | What it pins |
|---|---|---|
| `round18_item3_panel_success_clears_latch` (`ClockIntegrationCases.mqh:1434`) | clock_integration | After a failed publish sets the latch (twice, with Cancel + re-Stage between), re-Configuring the same panel to a fitting home (`AZCIHome("ok")`, `AZCIMakeDirs`) and publishing the still-pending stage2 succeeds, sets the published flag, and clears the latch. Closes latch coverage gap L5 (§2.2). Machine note: on the reporting machine (Common 58) the fitting home resolves to 206 artifact units (relative 55 + 65 Common/Files + 86 suffix), 52 under the 258 bound; on a longer-Common machine the assert fails closed (publish must succeed) rather than passing vacuously — same fail-closed pattern as the over-limit asserts in the block. |

**Changed native asserts (0):** no existing assert's name, formula,
or requirement was altered. The M-3 edit is comment text only.

**Literal / registry recount:**
- `ClockIntegrationCases.mqh` literal `AZAssert(` count: 95 → **96**
  (one added line; verified by literal grep).
- Registry convention (as in prior items): literals + 1 harness
  version assert = registry count. clock_integration: 96 → **97**.
- `suites.json` before: total **3719** (clock_integration 96,
  contracts 135, broker_sessions 134, strategy 588, controller
  338, clock_producer 85, services 372, others unchanged).
- `suites.json` after: total **3720** (clock_integration 97;
  every other suite value unchanged, verified by recomputation
  over all 22 suites).

## 8. Focused Python + Ruff results

All runs from the tree root with `PYTHONPATH=src:tests`. The
`/tmp` tmpfs (512 MB) was 100% full during the first run (the
known Item 7-review failure mode: accumulated pytest scratch),
so the quotable run below used a scratch `TMPDIR` inside the
tree (removed afterwards); `__pycache__` / `*.pyc` /
`.pytest_cache` / `.ruff_cache` created by the runs were
removed afterwards.

**Focused run (8 files — every file touched + every module
mirroring touched behavior): 180 passed, 3 failed, 0 skipped.**
- `tests/test_az03_native_round20_item8.py` (new): **4 passed**.
- `tests/test_az03_native_clock_adoption.py`,
  `tests/test_az03_native_clock_producer.py`,
  `tests/test_az03_native_clock_producer_extra.py`,
  `tests/test_az03_native_sectionC.py`,
  `tests/test_az03_native_round18_item3.py`,
  `tests/test_az03_native_round20_item1.py`,
  `tests/test_az03_native_service_contracts.py`: remainder of
  the 180.
- The 3 failures are the SAME pre-existing environmental
  failures recorded by the Item 3 fix review (not attributable
  to this item): `test_provisioner_writes_native_plaintext_with_owner_only_acl`
  and both `test_provisioner_rejects_invalid_input_without_changing_existing_state`
  parameters in `test_az03_native_service_contracts.py`, all
  `FileNotFoundError: 'powershell'` (PowerShell absent on
  Linux; no runner code touched). The first (full-`/tmp`) run
  additionally failed `test_file_store_staging_and_empty_artifact`
  with `OSError: No space left on device`; it passes with a
  clean `TMPDIR` and is not a code failure.
- The full pytest suite was NOT run and is NOT claimed.

**Scoped Ruff** (`python3 -m ruff check` on the 4 touched
Python files — `service_contracts.py`, `clock_producer.py`,
`clock_adoption.py`, `test_az03_native_round20_item8.py`):
**All checks passed** (after removing 2 dead assignments in
the new test file and letting Ruff separate the first-party
import block with a blank line, as in the existing test files).

**Secret scan** of all changed files (patterns for private
keys, passwords, credentials, account/ledger/journal content,
binaries): **clean** — no private bindings, journal/ledger
contents, account data, credentials, keys, or binaries were
written. Test values are synthetic fixtures only (computed
digests, placeholder hex strings).

## 9. Explicit limitations (read before quoting any result)

1. **All native cases are NOT RUN here** (no MT5/MetaEditor/
   PowerShell/Wine/runner/private state) and **compilation is
   unproven here** — including the 1 new latch assert and the
   M-3 comment edit (comment-only, but the file as a whole
   still needs a Windows compile). Nothing in this report is
   Windows/MT5 proof, native acceptance, or release
   certification.
2. **Python mirror tests are not native execution evidence.**
   The transition-proof recompute and segment comparison are
   proven in the mirror only; Windows must confirm any
   mirror/test change on the native side where applicable —
   specifically: the new `round18_item3_panel_success_clears_latch`
   assert must compile and pass on MT5, and the mirror fidelity
   claims (flipped-digest binding, segment equality) must not
   be quoted as native behavior beyond the source-verified
   native code paths cited in §1 (which Windows has not
   re-run on this closure).
3. **Latch semantics remain UNRATIFIED** and the controller
   latch gate remains end-to-end unproven (§2). No handoff may
   describe the ceremony as design-approved until the
   ceremony-design owner answers §2.3 in writing AND the
   Windows lane confirms L6/L7.
4. **The 768/budget decision remains OPEN** (§3). No stored-head
   bound is adopted; 1024/126/1,018,953,728 are proposals only.
5. **Status stays `CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING`.**
   Live stays disabled, migration stays Observe-only, no push
   happened here (push goes in the final confirmation list
   with a remote diff), no real Telegram send, no trust-key
   action.
6. **What Windows must still do (Item 8 subset):** compile the
   tree (EA, service, common harness, 0/0 bar); run
   `clock_integration` and confirm the new latch assert passes
   (with the reporting machine's Common length stated) and no
   new failure; execute the Item 7 I-1 diagnostic rerun under
   the §4-entry-14 authorization; confirm L6/L7 end-to-end;
   and carry every §5 OPEN item to its named owner. The
   remaining ROUND20 items (1–7) keep their own Windows asks
   from their reports/reviews; this item does not re-disposition
   them beyond the carried items in §5.
