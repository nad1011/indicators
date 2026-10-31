# ROUND16 P1 + P3 — INDEPENDENT REVIEW of the canonical path bound and Timer fixture root decision

Date: 2026-10-31, Asia/Bangkok. Reviewer role: independent reviewer only.
Repo: `nad1011/indicators`, branch `feature/az03-native-mql5`, base
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`. Local tree reviewed:
`~/workspace/az03/2c8e290/` (the implementer's changed tree).
**This review modified no source, test, or registry file; the only file
written by the reviewer is this report. No push was made.**
Live DISABLED, production Observe-only, migration Observe-only, Telegram
disabled, no production EA install/attach, no MT5 migration commit, no
cutover, no real Telegram send, no evaluation test trades, no deleting
halt/ledger, no weakening any guard, no fake/synthetic Observe evidence,
no fabricated receipt/key/reviewer identity, no self-approved trust, no
changing proof/hash/nonce, no native approval inferred from Python/static
tests, no optimisation, no financial rerun, no Pine/frozen-data edits,
no gpt-6-astra, no private data in this report.

Read in full before reviewing: the implementer's report
(`round16-taskP1P3-path-report.md`), the Task 1 baseline report
(`round16-task1-baseline-report.md`), and the ROUND16 handoff
(`CONTINUE-HERE-ROUND16.md`, First priorities 1 and 3). Every claim below
was checked by direct inspection of the changed code, not by trusting
the implementer's paraphrase.

## VERDICT: ACCEPT WITH LIMITATIONS

**No Critical safety issue was found.** In particular, and stated first
and plainly because it was the safety-critical question: **the short
root cannot reach a Live path** (see §4 — both Controller gates were
read, and the non-Tester branch refuses the short root outright), and
**no traced publication path can still publish a truncated 63-char name
or report a partial write as success** (see §3 — every native
clock-proof publication site was enumerated). There is no Critical or
Important finding that requires a fix worker before the next
implementer. The limitations in §8 are real, owned, and stated with
their blocking status; the largest one — the services-suite fixture
decision — is an owed follow-up for the services owner, not a defect in
this implementation (see the explicit judgment in §6).

**All 18 new native assertions are NOT RUN on this Linux machine
(no MT5/MetaEditor) and must never be reported as passed; they are
WINDOWS-PENDING.** Native compilation is likewise unproven here (brace/
paren balance was checked by tool in §7, which is not compilation).
Status remains CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING: P1+P3 do not
complete coalesce reconstruction, ceremony/export, or any external
gate.

## 1. What was verified, and how

- Direct read of every claimed change: `OperatingClock.mqh` bound,
  resolver, preflight, store, and writer; `Ownership.mqh` short-root
  branch; the new native cases in `ClockProducerCases.mqh` and
  `ClockIntegrationCases.mqh`; the Python mirrors in
  `service_contracts.py` and `clock_producer.py`; the new Python tests.
- A real line diff of `OperatingClock.mqh` and `Ownership.mqh` against
  the remote 2c8e290 blobs (GitHub MCP `get_file_contents`), and a
  blob-SHA diff of the whole fetched tree against the Task 1 manifest
  (`~/workspace/az03/tree_manifest_2c8e290.json`): exactly 7 files
  differ from base, all inside the claimed set (see §7).
- Re-ran the implementer's focused Python tests and scoped Ruff
  myself (§7). I did NOT re-run the implementer's full native-file
  sweep (816/87/22); that figure is taken as reported, not re-verified
  (limitation L5).
- Read the Controller Live/activation gates, the Loop/Credentials
  fixed-offset reconstruction, the Loop direct-publication path, and
  the services Loop fixture construction, rather than accepting the
  report's description of them.

## 2. The bound definition: native vs Python — CONSISTENT, with one Minor divergence

Bound (both languages, verified in code): the **resolved** physical
home — an absolute home as given (separators normalized to
backslashes), or a relative home resolved to
`CommonDataPath + "\Files\" + home` — must end with a separator, and
its longest destination (home + 86-unit artifact suffix) must be at
most **258 UTF16 units**. 258 accepts, 259 refuses, before any write.
Suffixes are 83 (batch), 86 (artifact, binding), 20 (head pointer) in
both languages.

Native (`mt5/Include/AZ03/OperatingClock.mqh`):

- `AZOperatingProofPathCapacity` (lines 35–61): 259 → 258 confirmed in
  the diff; the suffix checks are `n+83>258 || n+86>258 || n+20>258`,
  with drive-or-UNC and trailing-separator requirements unchanged.
- `AZOperatingResolvedProofHome` (lines 76–109): absolute (drive/UNC)
  homes resolve to themselves; relative homes resolve to
  `TerminalInfoString(TERMINAL_COMMONDATA_PATH)` with trailing
  separators stripped + `"\Files\"` + the cleaned home. Relative homes
  must end with a separator, must not be rooted, must not contain
  `:` (drive-qualified), and must not contain a `..` segment (refused,
  never normalized away). Duplicate interior separators collapse.
  The base diff confirms this function is entirely new and
  `HomeIsAbsolute` (the old absolute-only guard) is removed.
- `AZOperatingProofHomeCapacity` (lines 113–117): resolve, then apply
  the 258 bound, for absolute AND relative homes alike. This is the
  closure of the reported skip: base `Begin`/`CommitInner` guarded
  only `HomeIsAbsolute(m_home)` (confirmed in the base diff), so
  relative homes reached FileMove unchecked.

Python (`src/az03_native/service_contracts.py`):

- `proof_path_capacity` (lines 2011–2022): same 258 bound, same
  suffixes (83, 86, 20), UTF16 units via `len(text.encode("utf-16-le")) // 2`.
- `utf16_units` (lines 2025–2027), `resolve_proof_home` (lines
  2030–2060), `proof_home_capacity` (lines 2062–2071): same
  construction, same refusals (empty, missing trailing separator,
  rooted, `:`, `..` segment, missing Common root), same duplicate-
  separator collapse (`[seg for seg in normalized.split("\\") if seg]`),
  same `.` segment preservation (both languages keep a `.` segment
  literally — checked, not assumed).
- Spot-checked edge behaviour directly in Python: `\foo\` refuses in
  both languages (native: rooted refusal; Python:
  `PureWindowsPath("\\foo\\").is_absolute()` is False, then the
  rooted check refuses); `C:foo/` refuses in both; `a/../b/` refuses
  in both; absolute homes keep `..` segments literally in both
  (string-length bound, conservative direction since Windows would
  resolve `..` to a shorter physical path).

Verified arithmetic (reporting machine, Common 58): 43-root owner
directory 108 → resolved 173 → artifact destination 259 → REFUSES;
40-root owner directory 105 → resolved 170 → 256 → ACCEPTS (2 units
of margin); short-root fit ceiling Common ≤ 60; long-root fit ceiling
Common ≤ 57. All arithmetic is ASCII, so it does not depend on the
UTF16-unit question.

Minor divergence M1 (non-blocking): Python accepts non-letter drive
prefixes that native refuses. `PureWindowsPath("é:\\x\\").is_absolute()`
and `PureWindowsPath("1:\\x\\").is_absolute()` are both True, so
Python `proof_path_capacity`/`resolve_proof_home` accept them (if
within 258 units), while native `AZOperatingProofPathCapacity`
requires an ASCII letter drive or a valid UNC and refuses them.
Real-world impact is nil — `TerminalInfoString` never returns such a
drive, and the Python writer performs no Windows FileMove — but the
mirror is not exactly identical here. Owner: next Python mirror
worker; fix: require an ASCII-letter drive (or valid UNC) in the
Python absolute check, mirroring the native letter test. Does not
block the next implementer.

Unproven-but-consistent point (not a finding): native supplementary-
character counting rests on MQL `StringLen` counting UTF16 units.
The new absolute-home unicode cases assert `StringLen(astral)==2`
(`ClockProducerCases.mqh:563`), so if that assumption were wrong the
cases fail rather than silently pass. The resolver copies surrogate
halves unit by unit (`OperatingClock.mqh:97–101`), which preserves
the count under the same assumption, but there is no native
relative-home unicode case; relative-home astral handling is covered
by inspection plus the Python supplementary tests only (limitation
L4, Windows lane to note, not a fix demand).

## 3. The truncation hole: CLOSED on every publication path traced

Native clock-proof publication sites in the tree are exactly two
(verified by grep for `clock-proof` writes outside
`OperatingClock.mqh`): the file store/writer in `OperatingClock.mqh`
and the Loop direct path in `Services/Loop.mqh`. Both are covered:

Store/writer path (`OperatingClock.mqh`):

- `CAZFileProofStore.Configure` (lines 1885–1891): runs the resolved
  preflight for every home; clears `m_home` and `m_configured` at
  entry, so ANY failure — including a failed reconfigure — leaves no
  stale writable home. All read/write methods refuse with
  `operating_store_config` when unconfigured; `LatestHeadPresent`
  (line 2016) returns false when unconfigured.
- `PutBytesAtomic` (lines 1924–1949): final name must be a plain
  basename (no `/`, `\`, `.`, `..`); staging uses only the short
  same-directory basenames `a.tmp`/`b.tmp`/`h.tmp` from the callers;
  after a successful `FileMove` it verifies
  `FileIsExist(final_path, FILE_COMMON)` (line 1948). A FileMove
  that silently published a truncated 63-hex name therefore fails
  here: the full canonical name does not exist. The truncated orphan
  is inert litter — it is never addressable, since every read and
  every put requires the full 64-hex name.
- `PutArtifact` (lines 1951–1971): full 64-hex only
  (`AZOperatingIsHex64` — a 63-hex name refuses, never shortens);
  input bytes must digest to the claimed SHA256 BEFORE any write;
  a pre-existing file under the full name is accepted only via
  `ReadArtifact`, which re-digests and refuses on mismatch (this also
  fixes the base behaviour, confirmed in the diff, where a
  pre-existing file was accepted with no verification at all); after
  a new publish, read-back via `ReadArtifact` must succeed.
- `PutBatch` (lines 1973–1994): full 71-char `v2-<64hex>.bin` only
  (prefix, hex, and `.bin` suffix all checked); input bytes must
  digest to the embedded hash before writing; pre-existing and newly
  published batches are both read back and digest-checked.
- `PutHead` (lines 1997–2004): head payload goes through `PutArtifact`
  (digest + read-back); the pointer itself goes through
  `PutBytesAtomic`, whose staging-write check
  (`FileWriteArray == ArraySize`) plus post-move existence check
  cover it. The pointer name is a fixed 20-char suffix, 66 units
  shorter than the artifact destination, so whenever the artifact
  destination fits the bound the pointer destination fits with
  margin; no hex truncation applies to it.
- Writer (`CAZClockProofWriter`): `Configure` (lines 2048–2055)
  requires a configured store, runs the resolved preflight, and
  clears store pointer, home, head, and configured flag on failure;
  `Begin` (lines 2064–2069) and `CommitInner` (line 2126, before any
  store write) re-run the resolved preflight and require a configured
  store. `Commit` advances `m_head` only after the pointer publish
  (lines 2132–2136), so a failed verification leaves the head
  unadvanced. One pre-existing structural observation, checked and
  cleared (not a hole): the writer does not compare its own home
  against the store's home — but the store's home was itself
  bound-checked at `Configure`, a failed store reconfigure clears
  `Configured()` which the writer re-checks at `Begin`/`Commit`, so
  no mismatched or stale store home can bypass the bound.

Loop direct path (`Services/Loop.mqh`, `TryOperatingAcquire`):

- Preflight at lines 373–374 calls `AZOperatingProofPathCapacity`
  directly on `CommonDataPath + "\Files\" + m_home`, before the
  direct `AZLoopWriteBinary` calls (lines 376, 382, 391). Names are
  full digests by construction (batch name from
  `AZOperatingEncodeProofBatch`, artifact names from
  `AZBinaryDigest` of the bytes), so the only truncation vector was
  path length, and 259 is now refused before any write. This path has
  no post-write read-back, but it does not need one for the 259 case:
  the bound refuses before writing. Its length construction is never
  more permissive than the resolver: a trailing separator on Common
  or duplicate separators in `m_home` only make the Loop string
  longer (resolver strips/collapses them), i.e. Loop refuses earlier,
  fail-closed. Note the precision correction R1 in §8: this preflight
  is a direct capacity call, not a call through the resolver.

Python mirror (`clock_producer.py`):

- `ProofWriter.__init__` (lines 407–436): both-homes refuses;
  absolute homes bound-checked; relative homes resolved and
  bound-checked; a refusal raises before the writer object escapes.
- `ProofWriter.commit` (artifact loop lines 581–600, batch loop
  lines 602–612): a pre-existing artifact whose bytes do not digest
  to its address refuses; a newly published artifact is read back and
  must digest to its address; a newly published batch is read back
  and must equal the wrapped bytes; writer state advances only
  afterwards (line 629 onwards). Stores exposing no read method skip
  verification; every store in this tree exposes reads.
- `MemoryProofStore.put_artifact` (`service_contracts.py:2180–2189`)
  and `DictStore.put_artifact` (`clock_producer.py:257–266`) refuse
  different-bytes overwrites under an existing address, matching
  `FileProofStore` (verified).

Minor divergence M2 (non-blocking, tamper-masking only, not
wrong-content publication): Python `commit` does not refuse a
pre-existing batch whose bytes differ from the new wrapped bytes
under the same canonical name — it overwrites via `put_batch` and
then read-backs the new bytes, which pass. Native `PutBatch`
refuses that case. Because the batch name IS `v2-<sha256(wrapped)>.bin`
in both languages, a different wrapped batch cannot share a name
except by hash collision or a planted foreign file; the Python
overwrite replaces a foreign file with correctly-addressed bytes, so
no mismatched batch is ever published or referenced — but tamper
evidence is lost, unlike native. Note the native in-memory store
shares the overwrite behaviour (`CAZMemoryProofStore.PutBatch`,
`OperatingClock.mqh:763–767`), so this is a cross-store strictness
gap, not a Python-only invention. Owner: next Python mirror worker;
fix: check a pre-existing batch before `put_batch` in `commit`
(mirror native `PutBatch`) or explicitly document the accepted
difference. Does not block the next implementer.

Minor divergence M3 (non-blocking): the Python writer stores no home
and therefore performs no `Begin`/`Commit` capacity re-check (native
does at `Begin`/`CommitInner`). Python has no reconfigure, so the
construction-time check is the only boundary and no reconfigure path
exists to bypass it. No fix is required unless the mirror later gains
reconfiguration; recorded for exactness.

Conclusion on §3: no remaining path was found where a 63-char name,
a mismatched put, or a partial write can be published or reported as
success. The one residual asymmetry (Loop direct path: preflight only,
no read-back) is safe under the bound for the reason given above.

## 4. P3 fail-closed claim: VERIFIED by reading the gates

Controller (`mt5/Include/AZ03/Controller.mqh`, untouched by this
change — confirmed by the scope diff in §7):

- `EffectiveLive` (lines 173–183, gate at line 179): requires
  `MQLInfoInteger(MQL_TESTER)` AND
  `StringFind(m_root, "AZ03-Test/")==0` AND activation verified AND
  the remaining binding/config/build/reference/generation/expiry/
  mode/readiness conditions. The short root `AZ03-T/...` fails the
  prefix test at character 6 (`/` vs `e`), so `EffectiveLive` is
  false under the short root regardless of any other field.
- `InstallActivationEvidence` (lines 447–451): refuses unless Tester
  AND `StringFind(m_root, "AZ03-Test/")==0`, with error
  `release_producer_unavailable`. `m_activation` is assigned nowhere
  else in `Controller.mqh` (verified by grep), and its default is
  `verified=false` (`Types.mqh:484`), so no activation can become
  verified under the short root through this path.
- All Live entry paths funnel through `EffectiveLive` (entry
  allowance line 322, phase receipt line 372, health/release status
  lines 238, 371). There is no second Live gate that the short root
  could satisfy.
- Non-Tester branch of `AZStorageDirectory` (`Ownership.mqh:56`)
  still requires exactly `AZ03-Native/`, so a production terminal
  cannot even acquire ownership under the short root.

The claim is therefore correct and complete for the gates that exist:
under `AZ03-T/`, Live is impossible and activation install is
refused — strictly safer than under the long tester root, as the
report states. **No Critical safety issue.**

## 5. P3 decision itself: correctly scoped

- `Ownership.mqh:52–53`: short root accepted only if length is
  exactly 40, prefix exactly `AZ03-T/`, `/` at index 39, and all 32
  nonce characters lowercase hex (loop lines 52–53, same validation
  shape as the 43-char root). The nonce is never shortened.
- Production branch unchanged (line 56, confirmed in the real diff:
  the only `AZStorageDirectory` logic change is `!fixture` →
  `!fixture_any` in the Tester branch).
- Isolation: `AZ03-T/<nonce>/<hash>/` cannot collide with
  `AZ03-Test/<nonce>/<hash>/` or `AZ03-Native/...` (distinct root
  strings, still nonce-scoped and binding-hash-scoped).
- `AZCITimerRoot()` (`ClockIntegrationCases.mqh:136`) is used only
  by the positive Timer block: `AZStorageDirectory` (line 197),
  `controller.Init` (line 210), `restarted.Init` (line 281), and the
  `wowner`/`wjournal` reopen (line 289) — 4 sites as claimed — plus
  the P3 decision cases inside the same Timer block section (lines
  302–326). No other file references `AZCITimerRoot` (verified by
  grep). Every other block in the file keeps `AZStateRoot()` (43-char
  root) or `AZCIHome` (43-char root + sub-path). `AZControllerFixture`
  uses no root (verified: `ControllerCases.mqh:82–90`).
- Timer block internal consistency verified: owner, journal,
  telemetry, and service inputs all resolve through
  `AZStorageDirectory` or take the owner directory as given
  (`Journal.mqh:129`, `Telemetry.mqh:164`, controller `Init` at
  `Controller.mqh:397–431`); the block asserts Observe adoption only,
  so the Live/activation refusal under the short root does not affect
  it.
- Original overlimit home kept as an explicit rejection case:
  `timer_original_home_bound_consistent` (`ClockIntegrationCases.mqh:313`)
  asserts the long home's store Configure outcome equals the bound
  outcome — a machine-independent consistency assertion, correctly
  written (it passes whether the long home fits or refuses on a given
  machine). `timer_short_root_overlimit_still_refused` (line 321)
  pads a short-root home to exactly 173 resolved units (259-unit
  destination) and requires refusal. `timer_short_root_malformed_refused_long_root_kept`
  (line 326) covers a shortened nonce, a wrong prefix, and retention
  of the long root.
- Decision documentation is present at both decision points as
  claimed (`Ownership.mqh:15–51`, `ClockIntegrationCases.mqh:129–135`)
  and in the implementer's report §3.
- Option (a) rejection is sound: the controller owner directory is
  fixed at 108 relative characters under the 43-char root (43 + 64 +
  1), so no fixture-side change under option (a) can move the
  reporting-machine destination off 259. Option (b) widens the
  passing envelope from Common ≤ 57 to Common ≤ 60. Residual
  conditionality remains (see L2): the Timer positive block and
  `timer_short_root_home_fits_bound` (line 305) are unconditional-fit
  asserts, so on a Common > 60 machine they fail fail-closed. That is
  a property of any fixed-layout owner-directory fixture under a
  machine-dependent bound, not a defect in option (b), and it is
  disclosed in the report and in the native case comment. The Windows
  lane must record its Common path length when reporting integration
  results (limitation L2).

OPEN LIMIT carried forward (correctly stated in the report, verified
here): Loop (`Services/Loop.mqh:642`) and Credentials
(`Services/Credentials.mqh:57`) reconstruct a root by fixed offsets
(`"AZ03-Test/" + StringSubstr(home,10,32) + "/"`). For a short-root
home, `StringSubstr(home,10,32)` is nonce[3..31] + `/` + hash[0..1],
which fails hex validation, so both `Configure` paths refuse — this
is fail-closed (no silent misrouting, no Live path), but it means the
short root cannot be used with Loop/Credentials until they parse
segments instead of offsets. This is load-bearing for the services
decision in §6.

## 6. JUDGMENT — the services-suite consequence: REFUSAL IS CORRECT; fixture work is OWED (OPEN)

**Verdict on the central question: refusing those Loop Step cases on
Common ≥ 58 machines is the CORRECT behaviour under the handoff's
bound. The bound is not misapplied, the unit definition is not wrong,
the home construction is not wrong, and the fixture was not
wrongfully left behind by an incomplete P1/P3 — the fixture decision
is genuinely separate owed work. It must be recorded explicitly as
OPEN with an owner (below), and the bound must NOT be loosened to
make the cases pass.**

Reasoning, with the exact fixture and arithmetic:

- Fixture: `AZOperatingLoopCases` (`ServiceRuntimeCases.mqh:134–170`),
  via `AZOperatingLoopProvision` → `CAZServiceProducer.Configure`
  (`ServiceDeliveryCases.mqh:14–19`), whose root is the exact 43-char
  `AZ03-Test/<nonce>/` and whose home is the owner directory
  `root + binding-hash + "/"` = 108 relative characters.
- Arithmetic on the reporting machine (Common 58): resolved home =
  58 + 7 (`\Files\`) + 108 = 173; artifact destination = 173 + 86 =
  259 > 258 → must refuse. Units are unambiguous here (the home is
  entirely ASCII, so UTF16 units equal characters), and the home
  construction matches both the resolver and Loop's own construction
  (`Loop.mqh:373`). There is no unit-definition or construction error
  to correct.
- Operative gate for these cases (precision correction R1): the cases
  call the 9-argument `Loop.Configure` without an observation source,
  so `m_observation_source` is NULL, the producer-clock lane is not
  taken, and the legacy pair flow reaches `TryOperatingAcquire`,
  whose preflight (`Loop.mqh:374`, now 258 via the shared helper)
  refuses at the pair-completing Step. The first failing assert is
  therefore `operating_loop_pair_publishes_frame`
  (`ServiceRuntimeCases.mqh:148`), with downstream frame-dependent
  asserts (`operating_loop_proof_flushed_before_publication`,
  `operating_loop_calendar_keeps_frame`, renewal asserts) failing
  consequently; `ConfigureProducer`'s store `Configure`
  (`Loop.mqh:796`) is the gate only in the producer-clock lane, which
  these cases do not use. The implementer's report names both gates
  without distinguishing lanes; the outcome (refusal) is the same
  either way, but the lane attribution matters for the fix owner.
- Why the old 348/0 pass does not make refusal wrong: at base the
  bound was 259, so the 259-unit destination was accepted by the
  preflight, and the Loop direct-write path (`FileOpen`, not
  `FileMove`) evidently succeeded on that machine. The handoff's P1
  mandates a reviewed 258 bound for canonical destinations precisely
  because the store/writer (`FileMove`) path demonstrably truncated
  259-unit destinations — the same home through the writer path DID
  truncate. A bound is a reviewed safety limit, not a probe of one
  machine's `FileOpen` behaviour, and it must apply uniformly: a
  destination that truncates through one publication path cannot be
  declared supported because another path happened to write it. The
  previous pass was therefore achieved under a bound the handoff has
  now superseded, not under a correct bound that P1/P3 broke.
- Why loosening is forbidden: restoring 259 would re-admit exactly
  the truncation the ROUND15 evidence demonstrated (five artifacts
  renamed to 63 hex, Timer correctly refusing
  `operating_artifact_missing`). Redefining units (code points) or
  home construction (excluding `\Files\`) would misstate the physical
  path Windows actually opens. None of those is available.

**Owed action (OPEN, owner: services owner / next services worker —
NOT the coalesce worker, and NOT a precondition for the coalesce
work):** decide and implement one of:

- (a) Migrate services fixtures to the P3 pattern: switch
  `CAZServiceProducer` to the short root AND FIRST fix the
  fixed-offset root reconstruction in `Loop.mqh:642` and
  `Credentials.mqh:57` to parse segments instead of offsets
  (without that fix, `Loop.Configure` refuses short-root homes, as
  shown in §5 — the migration cannot be a root-only change), with a
  blast-radius review across the delivery/runtime suites that share
  `CAZServiceProducer` and across `Outbox`/home-equality checks; or
- (b) Run the services suite on a machine with Common ≤ 57 units and
  record the Common path length (resolved home + suffix arithmetic,
  not an assumed username length) in the evidence.

Audit note for that owner: the same question applies to any other
services case that drives a clock pair under a 43-root home, not only
`AZOperatingLoopCases`; the owner must enumerate those cases rather
than assuming the Loop block is the only affected block. Until (a) or
(b) is done, no claim may be made that the services suite passes on a
Common ≥ 58 machine, and the services registry count (348) must not
be quoted as a green result on such a machine.

Controller case note (same pattern, different owner): 
`clock_recovery_timer_accepts_operating_frame`
(`ControllerCases.mqh:769`) uses `AZStateRoot()` (43-char root,
`ControllerCases.mqh:737` area `controller.Init(AZStateRoot(),...)`)
for its controller, so its owner directory is likewise 108
characters and its Timer replay path configures proof storage on a
259-unit destination on the reporting machine. The implementer's
prediction that its failure reason changes to
`operating_path_capacity` is plausible given the home arithmetic,
but it is a PREDICTION, not a verified fact (native NOT RUN; the
case was already failing as 1 of the controller 7, so no new failure
count is introduced either way). Owner: controller worker — apply the
same P3-style decision there if green-on-this-machine is wanted, or
record the Common length. This does not block the next implementer.

## 7. Re-runs, recounts, balance, scope, guards — all re-checked by the reviewer

Re-run Python (this reviewer, Linux, Python 3.12.3, `PYTHONPATH=src`,
`TMPDIR` redirected to avoid the `/tmp` fill noted in the
implementer's report):

- New tests: `python3 -m pytest
  tests/test_az03_native_path_bound_p1p3.py -q` →
  **19 passed** (matches the claim; 19 `def test_` functions counted
  in the file).
- Focused set (the implementer's exact 10-file list) →
  **191 passed, 5 skipped, 3 failed**. The 3 failures are exactly the
  implementer's: `test_az03_native_service_contracts.py` provisioner
  tests failing with `FileNotFoundError: 'powershell'` (PowerShell
  absent on Linux — environmental, pre-existing, unrelated to path
  work). Counts match the claim exactly.
- Scoped Ruff (ruff 0.17.3, project config `pyproject.toml`:
  line-length 100, target py312, select E,F,I,UP,B):
  `python3 -m ruff check src/az03_native/service_contracts.py
  src/az03_native/clock_producer.py
  tests/test_az03_native_path_bound_p1p3.py` →
  **All checks passed!** (matches the claim).
- Touched Python files compile (`python3 -m py_compile` OK; the
  pytest runs above already import them).

Native recount (mechanical, literal `AZAssert(` occurrences, same
method as the report: straight-line asserts only, no assert inside a
loop or helper in the new blocks — verified by inspection of the new
blocks):

| Suite | Literal asserts | + runtime | Registry | Before |
| --- | --- | --- | --- | --- |
| clock_producer | 73 | 74 | 74 | 60 |
| clock_integration | 52 | 53 | 53 | 49 |
| clock_provisioning | 60 | 61 | 61 | 61 |
| **suites.json total** | — | — | **3604** | **3586** |

- Producer delta +14 is exactly the 14 new `path_bound_*` asserts
  (`ClockProducerCases.mqh:558–618`, listed by name in the recount
  check); integration delta +4 is exactly the 4 new `timer_*` P3
  asserts (`ClockIntegrationCases.mqh:305–326`). No other assert was
  added or removed in either file (literal counts move by exactly
  the new asserts). The Timer-block root switch itself adds zero
  asserts, as claimed. `suites.json` total recomputed from the file
  is 3604, and against the Task 1 baseline table only the two clock
  suites changed (60→74, 49→53); every other suite count is unchanged.
- Native helpers verified: `AZPathPadAbsolute(172)` builds
  `C:\` + 168 `x` + `\` = 172 units (172+86=258 accepts; 173+86=259
  refuses); `AZPathPadRelative` grows one ASCII char at a time to
  exactly 172/173 resolved units on any machine (fails closed, not
  falsely green, if the starting resolved length already exceeds the
  target — unrealistic for Common paths, but the asserts check the
  resolved length explicitly rather than assuming it).

Brace/paren balance (tool, strings/comments stripped; NOT
compilation — compilation remains unproven):

- `OperatingClock.mqh`: `{` 313 / `}` 313, `(` 2392 / `)` 2392,
  `[` 543 / `]` 543 — balanced. (Raw counts showed one extra `)`
  from a string/comment; stripping explains it.)
- `Ownership.mqh`: 33/33, 190/190, 4/4 — balanced.
- `ClockProducerCases.mqh`: 38/38, 532/532, 104/104 — balanced.
- `ClockIntegrationCases.mqh`: 33/33, 750/750, 197/197 — balanced.

Changed-file scope (strongest check available without git metadata):
for every file in the Task 1 remote manifest, recomputed the local
git blob SHA-1 and compared it with the remote blob. Result:
**1,424 files checked; exactly 7 differ, all inside the claimed set**
(`OperatingClock.mqh`, `Ownership.mqh`, `ClockProducerCases.mqh`,
`ClockIntegrationCases.mqh`, `suites.json`, `service_contracts.py`,
`clock_producer.py`); 236 manifest files are absent from disk, which
is exactly the Task 1 fetch-gap total (128 policy-skipped + 108
unfetchable) — no fetched file was deleted. On-disk extras beyond the
manifest are exactly: the Task 1 baseline report (pre-existing, not
P1+P3), the P1+P3 report, and the new Python test file. Reviewer
artifacts (`.pytest_cache`, `__pycache__`, `.ruff_cache`) were
removed after the runs. Separately, the real diffs of
`OperatingClock.mqh` and `Ownership.mqh` against the remote base
blobs were read in full: `OperatingClock.mqh` changes are exactly
the claimed P1 set (bound, resolver, preflight, store configured
flag + guards, basename + post-move existence, PutArtifact/PutBatch
full-name + digest + read-back, LatestHeadPresent gate,
`HomeIsAbsolute` removal, writer Configure/Begin/Commit preflight +
store-configured checks — 198 diff lines, nothing else);
`Ownership.mqh` changes are exactly the P3 comment + short-root
branch + `!fixture` → `!fixture_any` (production branch untouched).
The Python diffs likewise contain only the claimed mirrors and
verifications. **No file outside the claimed set was changed.**

Guards, limits, frozen bytes, production roots (checked, unchanged):

- Guards/limits in `OperatingClock.mqh` intact by diff and by grep:
  600/300/3000 policy limits (`operating_policy_limits` check),
  2000 ms agreement / 3000 ms staleness, 1 GiB (`1073741824`), 1 MiB
  wrapper, 256 records/batch, 1,048,576 records. `Controller.mqh`
  untouched (not in the diff set), so `EffectiveLive`,
  `InstallActivationEvidence`, `release_producer_unavailable`, and
  Tester-only EffectiveLive are unchanged. Activation files untouched;
  trust pin remains EMPTY (no key material in the diff set).
- Production roots unchanged: non-Tester `AZ03-Native/` branch
  identical (see §5). `Loop.mqh`/`Credentials.mqh` untouched (not in
  the diff set) — deliberately not switched to the short root.
  Coalesce reconstruction, controller logic, ceremony/export code
  untouched (not in the diff set).
- Secret scan over all touched files (private-key headers, GitHub
  token formats, AWS key format): **CLEAN**. No credentials, keys,
  bindings, journal/ledger content, account data, or binaries in the
  changed files or in this report. (The `SECRET` strings noted in
  the implementer's report are pre-existing harness placeholders in
  files this change did not touch.)

Implementer claims adjudicated (summary): bound definition ✓;
store/writer enforcement ✓ (including failed-reconfigure
invalidation, verified in code); PutBytesAtomic post-move check ✓;
full-name + digest + read-back ✓; Python mirrors ✓ (subject to M1–M3);
ProofWriter relative homes ✓; commit verification before head advance
✓; in-memory overwrite refusal ✓; P3 option (b) scope ✓; fail-closed
Live claim ✓; file list ✓ (proven by blob diff, not just asserted);
Python 19 / focused 191+5+3 / Ruff ✓ (re-run, exact match);
suites 74/53/3604 ✓ (recounted); full-sweep 816/87/22 — NOT re-run
by this reviewer (L5); native compilation/execution — unproven (L1).
Two report-precision corrections (R1, R2) do not change any code
conclusion.

## 8. Findings and limitations

No Critical findings. No Important findings requiring a fix worker
before the next implementer. Minor findings M1–M3 and report
corrections R1–R2 are recorded for the next workers; limitations
L1–L5 state what still blocks which claim.

### Minor findings (non-blocking; owner + fix stated)

- **M1 — Python accepts non-letter drive prefixes; native refuses
  them.** `service_contracts.py:2011–2022` (`proof_path_capacity`)
  and `:2030–2060` (`resolve_proof_home`) accept `é:\x\` and `1:\x\`
  via `PureWindowsPath.is_absolute()`; native
  `AZOperatingProofPathCapacity` (`OperatingClock.mqh:35–61`)
  requires an ASCII-letter drive or valid UNC and refuses them.
  Severity: Minor (no Windows publication flows through Python;
  TerminalInfoString never returns such a drive). Owner: next Python
  mirror worker. Fix: require ASCII-letter drive or valid UNC in the
  Python absolute check. Blocks next implementer: NO.
- **M2 — Python commit overwrites a pre-existing different-bytes
  batch instead of refusing (native file store refuses).**
  `clock_producer.py:602–612` (`ProofWriter.commit` batch loop)
  puts then read-backs the new bytes; a planted foreign file under
  the same canonical name is replaced rather than refused.
  Consequence is tamper-evidence loss only (the name is the digest
  of the new bytes, so no mismatched batch is published), and the
  native in-memory store shares the overwrite behaviour. Owner: next
  Python mirror worker. Fix: pre-existing batch check mirroring
  native `PutBatch` (`OperatingClock.mqh:1973–1994`), or explicitly
  document the accepted difference. Blocks next implementer: NO.
- **M3 — Python writer has no Begin/Commit capacity re-check.**
  `clock_producer.py:407–436` checks capacity at construction only
  and stores no home. Python has no reconfigure, so no bypass path
  exists. Recorded for exactness only; no fix required unless
  reconfiguration is added. Blocks next implementer: NO.

### Report-precision corrections (not code defects)

- **R1 — Loop gate attribution.** The implementer's report says
  Loop's "resolved preflight (Loop.mqh ~line 373)" and
  "ConfigureProducer's store Configure will both refuse" for the
  Loop cases. Precisely: `Loop.mqh:374` is a direct
  `AZOperatingProofPathCapacity` call on a constructed absolute home,
  not a resolver call; and for `AZOperatingLoopCases` the operative
  gate is `TryOperatingAcquire` (legacy flow, no observation source),
  while `ConfigureProducer` (`Loop.mqh:796`) gates only the
  producer-clock lane. Outcome (refusal) is unaffected; the fix owner
  in §6 needs the lane distinction.
- **R2 — Controller reason-change is a prediction.** The claim that
  `clock_recovery_timer_accepts_operating_frame` "will now refuse
  with `operating_path_capacity`" follows from the home arithmetic
  (108-char owner directory, 259-unit destination on the reporting
  machine) but is not verified by any run in this review (native NOT
  RUN; the case was already failing). It must be reported as a
  predicted reason change, not an observed one, until the Windows
  lane runs the controller suite.

### Limitations (owner + blocking status)

- **L1 — Native compilation and execution entirely unproven.**
  All 18 new native asserts are NOT RUN; balance checks in §7 are not
  compilation. Owner: Windows lane. Blocks: any native pass claim,
  any release/acceptance claim. Does NOT block the next (coalesce)
  implementer from starting code work.
- **L2 — Timer positive block fits only while Common ≤ 60 units;
  services 43-root publication fits only while Common ≤ 57 units.**
  `timer_short_root_home_fits_bound` and the Timer positive asserts
  fail fail-closed beyond Common 60. Owner: Windows lane (record
  Common path length — resolved home + suffix arithmetic — in every
  integration/services report). Blocks: integration-green and
  services-green claims on longer-Common machines. Does NOT block the
  next implementer.
- **L3 — Services fixture decision OPEN (see §6).** Owner: services
  owner / next services worker. Action: option (a) short-root
  migration WITH Loop/Credentials segment-parsing fix first, or
  option (b) Common ≤ 57 machine + recorded Common length; never a
  bound loosening. Blocks: services-suite green claims on Common ≥ 58
  machines. Does NOT block the coalesce implementer.
- **L4 — No native relative-home unicode case.** Absolute-home
  astral counting is asserted (`StringLen==2`); relative-home
  astral preservation rests on inspection of the unit-by-unit
  resolver copy plus Python tests. Owner: Windows lane (note when
  reporting the unicode cases). Blocks: nothing; no new case is
  demanded by this review.
- **L5 — Full native-file sweep not re-run by this reviewer.**
  The implementer's 816 passed / 87 failed / 22 errors triage and its
  "zero failures in touched files except PowerShell" summary are
  taken as reported. What this reviewer re-ran and confirms exactly
  is the focused set (§7). Owner: none (informational). Blocks: any
  claim by this review about the full sweep.

## 9. What the next implementer inherits

- P1 bound and P3 root decision are accepted as implemented and
  reviewed (code level only, Windows-pending for execution).
- The coalesce worker (next) is NOT blocked by M1–M3, L2, or L3, and
  must not "fix" the services/controller failures by loosening the
  bound, redefining units, or redefining home construction.
- Still open from before (unchanged by this review): coalesce
  reconstruction (next worker's task), native Task 4 ceremony/export,
  controller 7 failures + latency diagnosis, Section A/B/C items,
  installer/monitor, operator Confirm/`committed_native`, real
  Observe ≥ 2 days + rollover + accepted setup on the FINAL build,
  C1–C8, final freeze/review/certificate, user Live decision,
  Telegram only with separate permission. Overall status stays
  CODE_INCOMPLETE_NATIVE_INTEGRATION_PENDING.
- Windows lane checklist for this closure: compile first (any compile
  error is a blocker, not a test failure to work around); run
  clock_producer (expect 74) and clock_integration (expect 53) and
  report Common path length with every result; on Common ≥ 58 expect
  the services Loop block and the controller recovery case to refuse
  at the capacity gate as described in §6 — that refusal is the
  reviewed behaviour, not a regression to work around by loosening
  the bound.

---

*Reviewer note on evidence discipline: every number in §7 was computed
or re-run on this machine from the 2c8e290 tree or from GitHub MCP
responses quoted there; every Windows figure in this report is quoted
from the implementer's/baseline reports and labelled as reported, never
re-verified here. Nothing in this report claims a native run, a Windows
run, or a Python pass beyond the runs in §7.*
