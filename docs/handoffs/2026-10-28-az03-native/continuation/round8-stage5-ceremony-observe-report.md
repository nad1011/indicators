# ROUND8 Stage 5 — Ceremony + Observe preparation report (PREPARE, do NOT perform)

- **Tree:** `~/workspace/az03/448dcb2/` (repo `nad1011/indicators`,
  branch `feature/az03-native-mql5`, base `448dcb2`).
- **Inputs read first:** `round8-stage1-pull-verify-report.md`,
  `round8-stage2-followups-report.md` (§8 doc proposals),
  `round8-stage2-followups-review.md`,
  `round8-stage3-quote-activity-report.md` (§8 proposals) and its
  review, and `docs/az03-mql5-ea.md` (provisioning Steps 0–9,
  trust ceremony steps 1–7, Observe startup self-attach procedure
  from ROUND6).
- **Scope of this stage:** preparation ONLY. No ceremony was
  performed, no EA was attached, no migration was committed, no
  Live/AlgoTrading change was made, no real Telegram message was
  sent, no evaluation order was placed, and no guard was weakened.
- **Hard rules honoured:** no push/PR/merge, no `gpt-6-astra`,
  no subagents spawned, no `.py` / `.mqh` / `.mq5` / `.ps1` /
  `suites.json` file touched. Only `docs/az03-mql5-ea.md`
  (additions, plus the three narrow Stage 2 §8 insertions in §3
  below) and two new docs in this directory were written.

## 1. What was prepared

### 1a. EA-guide additions — `docs/az03-mql5-ea.md`

Three new sections appended after the existing closing line
("Release certification is still pending. Live stays disabled.",
which is preserved verbatim):

1. **"ROUND8 Stage 5 — Trust ceremony checklist (PREPARE, do NOT
   perform)"** — steps C1–C8: reviewer identity verified via an
   independent channel; second-channel fingerprint verification;
   recorded trust decision OUTSIDE the bundle; pin into reviewed
   verifier source; second-channel pin verification + fresh trust
   record over the FINAL FROZEN tree only (never over a
   development tree); dependency `cryptography==50.0.2` + the
   Stage 2 (d) lock-vs-import audit as a reviewed-change-time
   check that must run before any trust-record approval (process
   control, not a runtime gate); fresh certification only with
   the current approved record; revocation procedure including
   demonstrated stale-copy refusal (old verifier tree vs new
   record must refuse, explicitly, before revocation is relied
   on). Each step states its stop conditions and the evidence
   the Windows lane / operator must return.
2. **"ROUND8 Stage 5 — Observe startup / binding / provisioning
   checklist (PREPARE, do NOT perform)"** — steps P0–P9:
   prerequisites in order; Steps 0–1 (installer only copies,
   preview then apply); Steps 2–4 (operator-typed credentials,
   optional monitor, preview-first input proposal); Step 5
   inspect/prepare then STOP before `apply-observe` on a fresh
   install; manual MT5 self-attach only (NAS100 chart,
   `BoundServer`/`BoundLogin`/`AZ03Magic` exactly per
   `AZ03.mq5`); post-attach checks (no `INIT_FAILED`, Panel
   effective Observe, owner held, connected/complete snapshot
   with binding = artifact binding, no position/order/amendment/
   halt, "running, not collecting" distinction); attestation
   only after those checks (strict `az03-observe-startup-v1`,
   Observe mode, binding equal to artifact binding, confirmed
   within 1 hour); then `apply-observe`, MT5-only import,
   user-only `committed_native`; honest ROUND7 fence-demo
   cross-reference (synthetic CLI demo,
   `real_mt5_liveness_proven: false` — NOT proof a real Observe
   EA is running; attestation is an operator declaration, not
   MT5 liveness proof — import/commit/Panel gates still apply);
   full stop conditions (halt, unclear execution, open
   position/pending order/amendment, wrong account, expired
   evidence, changed hash, identity mismatch, anything needing
   a further chart attach / AlgoTrading / Live / Telegram /
   evaluation orders / ownership mixing → refuse, keep
   everything, stay in Observe).
3. **"ROUND8 Stage 5 — Native activation reader/integration:
   DESIGN-ONLY status"** — what design exists (ROUND4 Stage 4
   DESIGN-ONLY release-evidence path; the implemented
   `check_activation_inputs()` reader + verify-CLI trust
   options; the native seam that currently refuses), what
   review is still needed (a separately reviewed + approved
   native change, an independent signed final review on the
   frozen release), what Windows verification is required
   (compile, native suites on the changed closure, and the
   activation path itself, on Windows/MT5), and — stated
   plainly — that the production refusal
   (`release_producer_unavailable`) and the Tester-only
   `EffectiveLive` guard must NOT be replaced in this round.
   No activation evidence is installed by anything in this
   round. Effective mode stays Observe. Live stays disabled.

### 1b. Standalone checklist doc (new)

- `docs/handoffs/2026-10-28-az03-native/continuation/round8-stage5-ceremony-observe-checklists.md`
  — tick-box summary of C1–C8, P0–P9, and the DESIGN-ONLY
  activation status, with a stop-condition and evidence column
  per step. It states explicitly that if it ever disagrees
  with the EA guide, the guide wins and the disagreement must
  be reported, not resolved silently.

### 1c. Confirmation: no key created or pinned, no guard changed

- **No key was created or pinned.** The production trust pin
  stays EMPTY. No fixture/test key was created, pinned, or
  used to pass any gate. `fixture-key-1` is mentioned in the
  new docs only as a key that must never be used.
- **No guard was changed.** No source file was touched, so
  the Controller Tester-only `EffectiveLive` guard, the
  `release_producer_unavailable` refusal, TP 2.25R, structural
  SL, sweep/rejection BE, one-fill regions, and the USD 100
  risk bound are all untouched by this stage. This stage
  performed no test run and claims no test result; nothing
  here is evidence of a run, a suite pass, or a certification.

## 2. Stage 2 §8 doc proposals — applied

| # | Proposal (Stage 2 report §8) | Disposition in this stage |
| --- | --- | --- |
| 1 | EA guide, Observe startup procedure step 1 / step 4: state the (e) asymmetry in words | **APPLIED.** Inserted in the self-attach step-1 stop point in the EA guide, and repeated in the new P4 checklist step: `fresh_install_self_attach` valid only for an unfenced home; an already-fenced home resumes only with `running_ea_migration`; `running_ea_migration` is also the kind for a first fence of an already-running EA on an unfenced home; `apply_observe` enforces the fresh-on-fenced refusal before fencing and does not refuse a running attestation on an unfenced home, because fence state alone cannot distinguish a first fence from a resume for a running EA. |
| 2 (part) | EA guide, Step 6 / apply-observe: note that a `review_max_age_days=None` certificate is refused by the activation reader even though `certify()` can stamp `None` for test callers | **APPLIED.** Inserted as a "ROUND8 Stage 2 (a) activation-reader note" after the self-attach attestation paragraph, and repeated in C7: the reader refuses `None` (and any non-integer or >90 stamp; integers 0–90 pass), while the production verify CLI passes no `review_max_age_days` and therefore stamps exactly 90. A `None`-stamped certificate is auditable but never activation evidence. |
| 3 | EA guide, trust ceremony / verifier section: note the lock-vs-import audit (`audit_verifier_dependencies`) as a reviewed-change-time check — any verifier change adding a third-party import must update the lock in the same reviewed change, or the audit test on the real tree fails | **APPLIED.** Inserted in the dependency-pinning paragraph of the verifier-source trust-record section, and expanded in C6: the audit is a process control, not a runtime gate; it is deliberately not wired into `check_activation_inputs()`; the trust record must only be approved after running the audit on the final frozen tree. The Stage 2 review's residual gap is stated, not hidden: a record approved without running the audit would not be caught by the activation gate itself, because `check_verifier_dependencies()` only verifies locked packages are installed at pinned versions. A future runtime tripwire in the production verify-CLI trust path is a recommendation only, not present code. |

## 3. Deliberately NOT applied — and why

| Proposal / item | Why not applied here |
| --- | --- |
| Stage 2 §8 proposal 2 (other part): note that a non-dict startup file refuses naming the procedure (once the CLI wiring in Stage 2 §6 lands) | **DEFERRED to the migrate-script owner (parallel worker), per the task's file ownership.** That worker owns `scripts/migrate_az03_native.py` and the (f) CLI wording. Until that owner wires the CLI's `--observe-startup` load through `migration.parse_observe_startup()` (that option only; artifact/broker loads must stay on `_document`), a non-dict startup file via the CLI still refuses with the generic loader message ("migration object required") — a refusal, never a proceed path, but not yet the procedure message. This stage documents that caveat honestly in P6 and in the new checklist (Section B, P6), but does NOT present the CLI message as fixed. A later stage must verify the CLI message after wiring and then close (f) fully. The direct-API path enforced by `apply_observe` (procedure prefix + actual type) is already fixed in owned code per Stage 2 and is described as such. |
| Stage 3 §8: add native boundary asserts to Fixture G (exact-15 s freshness boundary, quote at exactly `active_day`, rollover Pump with `quote_ready=false`) | **NOT added as native asserts — correctly out of scope for this stage.** Adding them would change `mt5/Tests/AZ03/BrokerSessionsDriverCases.mqh` and `suites.json` (both forbidden to this stage), and they could not be compiled or run on Linux, so an un-run native edit would add Windows-lane risk without Linux evidence. Instead, the proposals are documented verbatim for the Windows lane in §5 below (exact proposed steps, recount, and `suites.json` update rule), and the current status is stated in the EA guide's DESIGN-ONLY section: those branches are covered by the Python mirror tests only and are labelled NOT RUN natively until the Windows lane adopts them. This follows the Stage 3 review's judgement (acceptable as a documented limitation of Stage 3, NOT acceptable as permanent closure). |
| Any rewrite of existing EA-guide sections beyond the three Stage 2 §8 insertions above | **Not done, per task ownership.** Existing sections were left intact except for those three insertions; all other Stage 5 material is new sections/docs. No history was rewritten and no existing stop condition, step order, or guard wording was altered. |

## 4. What was NOT done (still preparation only)

- The trust ceremony was NOT performed: no reviewer identity was
  confirmed, no fingerprint was exchanged or verified, no trust
  decision was recorded, no pin was landed, no trust record was
  built or approved, no fresh certification for activation was
  produced, and no revocation (including the stale-copy refusal
  demonstration) was run.
- The Observe sequence was NOT performed: no installer run, no
  MT5 attach, no attestation was written, no `apply-observe`
  was run, no MT5 import or `committed_native` happened, and
  no Observe collection or broker-session evidence was collected.
- No native activation integration was designed, drafted, or
  changed in this round. The DESIGN-ONLY status in §1a(3) is
  the complete statement.

## 5. Exact evidence the user / reviewer / Windows lane must still produce

### 5a. Trust ceremony (user/operator + reviewer) — C1–C8 evidence

1. C1: independent channel used, date/time, reviewer identity
   exactly as confirmed, recorded outside the bundle.
2. C2: both channels used, fingerprint as received on each,
   confirmation no private key was transmitted.
3. C3: out-of-bundle decision record (location/reference, date,
   reviewer, key id, fingerprint, verifier source) + separate
   review record.
4. C4: reviewed pin change reference, diff confined to the pin,
   fingerprint recomputed from the landed source matching C2.
5. C5: frozen-tree identifier/hash, second-channel fingerprint
   comparison result, fresh `verifier_source_sha256`, full file
   map, independent channel for the approved record;
   recorded = recomputed = approved hash, all identical.
   The record must be built over the FINAL FROZEN tree only;
   any later source change requires a new record.
6. C6: installed `cryptography` version exactly `==50.0.2`,
   lock-vs-import audit result (imports exactly
   `["cryptography"]`, lock audit passes) run on the final
   frozen tree.
7. C7: fresh certificate (status, `live_activation_allowed`,
   certification UTC actually used), `activation_trust` result,
   review date/key id, trust record reference; separately,
   the out-of-band installer record and the Telegram
   result/permission disposition (neither is a `certify()`
   gate and neither is proved by certificate exit 0).
8. C8 (on revocation, when applicable): revocation decision
   record, new approved record, demonstrated stale-copy
   refusal (old tree vs new record, exit/refusal text),
   fresh re-certification result.

### 5b. Observe startup / binding / provisioning (operator/user + Windows lane) — P0–P9 evidence

1. P0–P1: prerequisite verification, Step 0 preview output,
   Step 1 apply output with post-replacement hashes, backup
   location under `<data>\.az03-native-backups\`.
2. P2: credentials-file location + owner-only ACL confirmation
   (no token printed), WebRequest list confirmation, monitor
   (if installed) and input-proposal preview/write outputs.
3. P3: Step 5 `inspect`/`prepare` outputs (artifact hash,
   binding), and the four-leg identity agreement (binding,
   build hash, frozen reference hash
   `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`,
   prepared artifact hash).
4. P4–P5: the manual MT5 attach record (NAS100 chart, exact
   `BoundServer`/`BoundLogin`/`AZ03Magic`), plus log excerpts
   proving every P5 check: no `INIT_FAILED`, Panel effective
   Observe, owner held, connected/complete snapshot with
   binding = artifact binding, no position/order/amendment/
   halt. The "running, not collecting" state (`waiting`
   writer, no records yet) must be recorded as expected, not
   as a failure and never backfilled.
5. P6: the attestation file itself (exact fields, no others)
   and its `confirmed_utc` timestamp; proof it was written
   only after P5 passed and within 1 hour of `apply-observe`.
6. P7: `apply-observe` output, MT5-only import record,
   user-only `committed_native` confirmation,
   `migration.commit.json` pair (sequence/generation) +
   writer Gate acceptance, then Step 7 collection evidence
   and Step 8 real broker-session evidence: at least two
   full broker trading days plus a rollover and an accepted
   setup, via the production driver, evaluated against the
   same Observe identity/server epoch. Native fixture success
   cannot substitute.
7. P8 honesty: no fence-demo outcome, attestation file, or
   ROUND7 figure may be filed as real Observe, real MT5
   liveness, or `committed_native` evidence.
8. P9: for any stop condition that fires, the preserved
   evidence + halt/ledger files and the resolution record
   before any retry — never a deletion, closure, or
   relabelling to make the sequence pass.

### 5c. Windows lane re-runs still owed (from Stages 2–3, unchanged by this stage)

1. Full Python suite on the FINAL FROZEN source. ROUND7's
   2611 passed / 22 skipped / 0 failed proves the `448dcb2`
   closure only and does not carry over to the Stage 2
   (`trust_record.py`, `observe.py`, `migration.py`) or Stage 3
   (`broker_driver.py`) changed closures.
2. Trust/review/startup test files on Windows, and the
   verify-CLI trust path — including a `None`-stamped
   certificate through `--trust-record` exiting 1 with the
   review-age reason, and (after CLI wiring) a CLI run with
   a non-dict startup file asserting the procedure message
   in stdout and no handoff created.
3. Stage 3 G3 native boundary asserts, IF the Windows lane
   adopts them (proposals, exact): add to Fixture G a 15 s-old
   quote step that counts (e.g. server `tuesday + 3620`,
   quote epoch `tuesday + 3605`, fresh distinct ID, expecting
   the Tuesday tick count to rise by exactly 1) and a rollover
   Pump with `quote_ready=false` that still finalizes a
   0-tick day; then recount
   `BrokerSessionsDriverCases.mqh`, update `suites.json`
   `broker_sessions` `case_count` exactly (110 + added
   asserts), and re-run the broker_sessions suite on Windows.
   Until then those branches are Python-mirror-only, NOT RUN
   natively, and no release claim may repeat the ROUND7 native
   numbers for them.
4. The pushing agent must confirm the full ROUND8 stage
   footprint with `git diff` before any push (this tree has
   no `.git`, so no diff proof is claimed here), and the
   `.tmp/` frozen-reference provisioning gap must be resolved
   by the documented Windows provisioning procedure — never
   by faking a reference.

### 5d. Release-level items still open (unchanged)

Real same-broker Observe (2 complete trading days + rollover +
accepted setup); operator-reviewed startup/import and user MT5
`committed_native`; real account monitor and production
installation acceptance; the trust ceremony above (pin still
EMPTY); separately approved native activation integration and
explicit user Live action; actual endpoint evidence and
independent signed final review on the frozen release; real
Telegram only with separate permission. Release certification
is still pending. Live stays disabled. O1 remains
informational (commit-before-amend + journal poison +
exact-target guard; `fresh_receipt` means sample receipted,
not reconciliation succeeded).
