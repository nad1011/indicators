# ROUND8 Stage 5 — Ceremony + Observe checklists (PREPARE, do NOT perform)

- **Base:** repo `nad1011/indicators`, branch `feature/az03-native-mql5`,
  base `448dcb2`. Working tree `~/workspace/az03/448dcb2/`.
- **Status:** PREPARATION ONLY. Nothing in this document performs the
  trust ceremony, attaches an EA, commits a migration, enables Live or
  AlgoTrading, sends a real Telegram message, or places any order.
- **Full text:** `docs/az03-mql5-ea.md`, sections
  "ROUND8 Stage 5 — Trust ceremony checklist",
  "ROUND8 Stage 5 — Observe startup / binding / provisioning checklist",
  and "ROUND8 Stage 5 — Native activation reader/integration:
  DESIGN-ONLY status". This checklist is a tick-box summary of those
  sections; if it ever disagrees with the EA guide, the guide wins
  and the disagreement must be reported, not resolved silently.
- **Production trust pin:** EMPTY until the real ceremony is completed
  and landed. No fixture/test key was created or pinned in this round
  — in particular never `fixture-key-1`.
- **No guard changed in this round.** The production refusal
  (`release_producer_unavailable`) and the Tester-only `EffectiveLive`
  guard stay in force. Live stays disabled. Release certification is
  still pending.

## A. Trust ceremony checklist (user/operator + reviewer)

Tick each box only when its evidence (right column) is in hand.
Any stop condition stops the whole ceremony.

| # | Step | Stop if | Evidence to return |
| --- | --- | --- | --- |
| C1 | Reviewer identity confirmed via a channel independent of the evidence bundle (e.g. a previously established contact channel) | Identity cannot be confirmed independently, or only bundle-supplied identity exists | Independent channel used, date/time, reviewer identity exactly as confirmed — recorded outside the bundle |
| C2 | Ed25519 public key (raw 32 bytes, as agreed) + fingerprint received via a second independent channel, where possible independent of C1's channel; fingerprint recorded exactly as received, never trusting a bundle/review/certificate fingerprint | Fingerprint differs between channels; only the bundle channel is available; any private key is offered or received (private key stays with the reviewer only, never committed/emailed/placed in the repo) | Both channels, fingerprint as received on each, confirmation no private key was transmitted |
| C3 | Trust decision written down OUTSIDE the bundle: reviewer identity, key id, fingerprint, date, exact verifier source — reviewed as a separate change | Decision not written down; names a test-fixture key (esp. `fixture-key-1`), a key whose private half is known to anyone but the reviewer, or a key id already used for a different reviewer | Out-of-bundle decision record (location/reference, date, reviewer, key id, fingerprint, verifier source) + its separate review record |
| C4 | Pin (key id, reviewer identity, raw public key) added to `observe.py` `TRUSTED_REVIEW_KEYS` in a reviewed source change, no other guard/schema/strategy change in the same change if avoidable | Change touches any guard, pins anything other than the C2 key, or pinned key does not match the C2 fingerprint | Reviewed change reference, diff confined to the pin, fingerprint recomputed from landed source matching C2 |
| C5 | Second party (or operator via a second independent channel) recomputes the pinned fingerprint from the landed source, compares with C2, and builds a fresh trust record with `build_trust_record()` over the FINAL FROZEN tree only, obtaining `verifier_source_sha256`; that record becomes current approved only after the comparison passes | Fingerprint differs; record built from a different tree; record bundle-supplied; tree changed after the record was built | Frozen-tree identifier/hash, second-channel comparison result, fresh `verifier_source_sha256`, full file map, independent channel by which the approved record was obtained; recorded = recomputed = approved hash, all identical |
| C6 | Dependency pin + lock-vs-import audit BEFORE approval: `cryptography ==50.0.2` in `contracts/az03-verifier-dependencies.json` (declared `cryptography>=43` in `pyproject.toml`); run `audit_verifier_dependencies()` / the audit test on the real final frozen tree (AST scan must find exactly `["cryptography"]`, lock audit passes) | Installed cryptography differs from `==50.0.2`; audit finds imported-but-unlocked or locked-but-unimported package; audit not run on the final frozen tree | Installed version, audit result (imports list, lock result), tree audited. Note: the audit is a process control, not a runtime gate — it is not wired into `check_activation_inputs()` |
| C7 | Fresh certification ONLY after C1–C6, with the review signed by the newly pinned key, dated within 90 days of certification, checked with the current approved trust record (`verify_az03_native_release.py --trust-record ...`, `--verifier-root` = executing checkout, `--approved-verifier-source-sha256` = C5 record) | Certificate predates the ceremony or uses an older trust record (does not become valid retroactively); `review_max_age_days=None` certificate (refused by the activation reader even though `certify()` can stamp `None` for test callers; production CLI stamps 90) | Fresh certificate (status, `live_activation_allowed`, certification UTC actually used), `activation_trust` result, review date/key id, trust record reference. Without a trust record, `activation_trust: not_checked` — exit 0 does NOT establish trust. Certificate exit 0 proves neither an installer run nor a Telegram send |
| C8 | Revocation: (a) immediate refusal via `--revoked-review-key-id` / `revoked_key_ids` (a collection of non-empty strings — a bare string refuses on type, never by substring); (b) durable removal of the pin, new approved trust record, re-certification; (c) DEMONSTRATED stale-copy refusal: run the OLD verifier tree (still containing the removed pin) against the NEW record and confirm refusal, before relying on revocation | Stale-copy refusal cannot be demonstrated, or any activation step proceeds on a certificate from the revoked key after revocation was decided | Revocation decision record, new approved record, stale-copy refusal run (old tree vs new record, exit/refusal text), fresh re-certification result |

## B. Observe startup / binding / provisioning checklist (operator/user, MT5 only for attach/import/commit)

| # | Step | Stop if / evidence |
| --- | --- | --- |
| P0 | Prerequisites in order: exact terminal binary + data directory verified; exact binding JSON (server/login/symbol/magic, login/magic decimal strings, operator's own values, no token/password in file or command line); retained validated controller build manifest (+ services manifest from same runtime/closure if applicable) | Any planned hash differs, origin check fails, or closures differ — stop. Evidence: prerequisite verification output |
| P1 | Steps 0–1: installer preview (changes nothing; one `Planned:` line per file with SHA256, ends `Preview only: no files changed. Observe; ownership and AlgoTrading unchanged.`), then apply (`-Apply`; hashes re-checked, originals kept under `<data>\.az03-native-backups\`, output states no chart/service attachment, no AlgoTrading change) | Installer only copies — installing is NOT attaching. Evidence: preview + apply outputs with post-replacement hashes, backup location |
| P2 | Steps 2–4: operator-typed credentials only (never CLI-passed/printed; file only under the exact bound home with owner-only ACL; WebRequest list confirmed exactly the required URLs); optional read-only monitor (apply needs `-OwnershipHome` + committed-native evidence); input proposal preview first, `--write` only after review | Any credential exposure, wrong WebRequest list, or `refused:` on a proposal — stop, do not work around it |
| P3 | Step 5 `inspect` + `prepare` (artifact exists, hash = printed hash, binding = exact binding); then STOP before `apply-observe` on a fresh install. Identity must agree in every leg: binding, build hash, frozen reference hash `84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`, prepared artifact hash | Any leg mismatch — stop before the attach. A startup-procedure refusal from `apply-observe` is the fence working, not an error to work around |
| P4 | Self-attach stop point: legacy home NOT yet fenced (`config.json` does not name `handoff_pending`, no `migration-handoff.json` for this artifact). If already fenced, resume only with `running_ea_migration`, never by deleting handoff/halt/ledger files. Then manual MT5 attach only: AZ03 onto the bound NAS100 chart, inputs exactly `BoundServer` / `BoundLogin` / `AZ03Magic` per the binding (magic default only if it IS the binding magic), logged in to the exact account/server | Any other chart/symbol/account, any other EA/service in this step — stop. Asymmetry: `fresh_install_self_attach` only for an unfenced home; `running_ea_migration` also covers a first fence of an already-running EA on an unfenced home |
| P5 | Post-attach checks, ALL must pass: logs show startup success, no `INIT_FAILED`; Panel/health = effective Observe (never Live, never an entry request); owner held for the bound directory; snapshot connected + complete, binding = artifact binding; no open position / pending order / amendment, no halt or unclear execution | Any check fails — stop, resolve it, never write an attestation for an unverified EA. "Running, not collecting": writer stays `waiting` until Step 6 import + `committed_native`; no records expected yet, never backfilled |
| P6 | Attestation, ONLY after P5: local JSON (with migration evidence, never inside a bundle), exactly these fields, no others: `schema=az03-observe-startup-v1`, `binding={server, login, symbol=NAS100, magic}`, `mode=Observe`, `observe_running=true`, `startup_kind=fresh_install_self_attach` or `running_ea_migration` (latter: same P5 checks re-run/re-confirmed at `confirmed_utc`, no re-attach), `confirmed_utc` (ISO 8601 with timezone), `procedure_ref=docs/az03-mql5-ea.md: Observe startup self-attach procedure`. Must be strict, Observe mode, binding = artifact binding, confirmed within 1 hour at `apply-observe` time | Stale (>1h) attestation — re-run P5 and write fresh, never reuse. Item (f) CLOSED in ROUND8: CLI uses `parse_observe_startup()`; non-object/malformed/duplicate-key JSON refuses with the procedure message before fencing. ROUND9 restores nonfinite JSON refusal too. This supersedes the historical Stage 5 deferred wording; attestation is not MT5 liveness proof. |
| P7 | Then `apply-observe` (with the attestation), then MT5-only import, then user-only `committed_native`. Verify `migration.commit.json` pair (sequence/generation) + writer Gate acceptance (else `waiting` — restore evidence, never backfill). `finalize-observe` only mirrors an existing MT5 commit. Then Step 7 collection + Step 8 real broker sessions (≥2 full trading days + rollover + accepted setup, production driver; fixtures cannot substitute). Step 9 verification is read-only, never activating | Any `waiting` writer, gap, or missing coverage — preserve the refusal/gap and extend observation, never relabel it continuous |
| P8 | Honesty check: the ROUND7 fence demo (`continuation/round7-windows-fence-demo.json`) is a synthetic CLI demo (`synthetic_fixture: true`, `real_mt5_liveness_proven: false`, `committed_native: false`, `live_enabled: false`, `production_root_touched: false`) — it proves CLI fence behaviour, NOT a real Observe EA. Likewise, an attestation is an operator declaration, not MT5 liveness proof — import/commit/Panel gates still apply | Never present a fence-demo outcome, an attestation file, or any ROUND7 figure as real Observe, real MT5 liveness, or `committed_native` evidence |
| P9 | Full stop conditions (any point): halt; unclear/unreconciled execution; open position / pending order / amendment; wrong account/server/symbol/magic; expired evidence (clock proof, daily evidence, certification evidence, attestation >1h); changed artifact/installed-file hash; any binding/build/config/reference/migration identity mismatch; `INIT_FAILED` or non-Observe Panel; any chart attach beyond the one approved Observe attach; any AlgoTrading/Live change; any Telegram send; any evaluation/demo order; any demo/evaluation ownership mixing | On any stop: preserve all evidence + halt/ledger files, leave the EA in effective Observe (or the legacy home unfenced if never attached), resolve before retrying — never delete, close, or relabel anything to pass, never enable AlgoTrading/Live to force a running EA |

## C. Native activation — DESIGN-ONLY (do not replace in this round)

- Design exists: the DESIGN-ONLY production release-evidence path
  (ROUND4 Stage 4), the implemented activation reader
  (`check_activation_inputs()` + verify-CLI trust options), and the
  native seam that currently refuses.
- Still needed before any activation claim: the ceremony (Section A)
  completed; a separately reviewed + approved native change replacing
  `release_producer_unavailable` with a path installing ONLY evidence
  satisfying the exact replacement condition, and deliberately
  replacing/qualifying (not deleting) the Tester-only `EffectiveLive`
  guard with its own review; an independent signed final review on
  the frozen release; real Observe + user MT5 `committed_native`.
- Windows verification required for that future change: compile,
  native suites on the changed closure, and the activation path
  itself, on Windows/MT5. No Linux review, synthetic fence demo, or
  certificate exit 0 substitutes.
- In THIS round: the production refusal and the Tester-only
  `EffectiveLive` guard must NOT be replaced, qualified, deleted, or
  loosened. No activation evidence is installed. Effective mode stays
  Observe. Live stays disabled.
