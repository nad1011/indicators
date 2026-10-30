# ROUND10 — local provisioning checkpoint

Source base: `c6141d43f1f97c9705a7113dbdf7dafe324edbe3`.
User requested continuing the Windows-only work here. This is an operational
checkpoint, not release approval, completed Observe, or a new code-review round.

## Latest accepted result — installation complete

After the user closed production MT5, both exact-build6230 invocations passed
the full current-source validator with protected metadata unchanged:

| Suite | Result | Nonce |
| --- | --- | --- |
| Controller | 165/0, compile0/0 | `354aaec628334151b505ecbf498301d0` |
| Services | 272/0, compile0/0 | `5aa431723c584040a42e1a3cbeef2faa` |

Production runtime SHA256:
`b38c89a602b3ef1eef4fa6a9e157ed277b24dac210f0dd04401c02e372ed1b98`.
Original isolated demo binaries restored afterward. These are fresh accepted
invocations, superseding the earlier rejected/aborted installation attempts
described below. Other native suites retain their ROUND9/ROUND7 stated scope;
this is not a fresh all-suite run or release certification.

The actual installer preview exposed a portable-layout bug: MT5 reported its
data directory as the terminal program directory, which has no `origin.txt`.
Added explicit `-PortableData`, permitted only when the normalized data path
equals the explicit terminal directory. The default still requires origin;
an existing contradictory origin still refuses. No substitute origin was made.
Three selected regression tests failed before the flag existed; all12 Windows
installer tests passed after the fix. Independent scoped review found no
Important/Critical findings. Ruff and whitespace checks passed.

Full Windows Python suite, without PYTHONPATH: **2672 passed / 22 skipped /
0 failed**,169.54s. Installer preview and apply then succeeded against the actual
bound terminal. Independent post-install verification matched **49/49 file
hashes**, with originals retained in transaction
`625bd36e4e3e4ae2a500227834585652`. No EA/service attachment, AlgoTrading toggle,
ownership commit, account order or Telegram send occurred.

Production was reopened for read-only inspection afterward: same binding,
build6230 and terminal binary hash; connected,0positions/0pendingorders.
This does not prove an EA is running: no native Observe attach has happened.

The independent CME NQ5m timestamp diagnostic now covers eight observed UTC
dates, October21–30. All align uniquely at +3h among the five predeclared
0/+1/+2/+3/+4h candidates, with daily return correlations0.997651–0.999536;
alternatives are materially lower. It covers the current128H1 warmup span.
This is bounded alignment evidence, not independent broker price certification
or a general DST rule. No clock map/configuration was applied. The forthcoming
DST transition and immutable consumed-clock reconciliation still need an explicit
reviewed solution before treating continuous Observe coverage as ready.

Actual accepted summaries, compile logs, test logs, installer receipts and
redacted alignment diagnostic are in `round10-evidence/`. Original provenance,
binaries and raw captures remain local/ignored and are not made portable by
these summaries. Installation is complete; Task14 actual MT5 cutover and
Task15 operational/release gates remain open.

## Completed on the actual machine

- Identified the exact bound The5ers evaluation terminal. It runs build **6230**;
  retained ROUND7/ROUND9 accepted proofs use **6283**. The installer correctly
  requires target runtime equality, so those proofs cannot install this target.
- Actual read-only verification passed on October30. Two independent HTTP UTC
  references agreed with local UTC; the current broker offset was +3hours.
  Completed M5/H1 history was available. The complete cash ledger and flat server
  midnight reconciled, without another user-supplied daily-equity assertion.
- Recovered the exact stale `MT5 completed history unavailable` halt through the
  existing audited flat-account recovery helper. Required fresh verification,
  duplicate completed-history reads, binding/offset equality and no intervening
  bot deals. Audit written before clearing only halt. Two consumed regions, two
  attempts and the last processed close remain unchanged; archive retained.
- Disabled legacy Live authorization and set legacy mode to Observe. Added the
  explicit NAS100 configuration symbol after checking durable state binding.
  Original local configuration/state bytes were retained before changes.
- Prepared an immutable migration artifact, exact account-bound EA input preset
  and local setup descriptor under `%LOCALAPPDATA%\AZ03-Native-Setup\20261030`.
  Migration is not fenced or imported, and ownership is not committed.
- Captured the actual full account ledger twice: **101 deals / 104 orders**, with
  identical captures, reconstructed current balance and flat exposure. Prepared
  an empty post-initial-deposit, pre-request anchor. Private raw evidence stays
  local. This is same-provider reconciliation, not independent retention proof or
  an official daily-equity assertion.

## Earlier attempts — installation blocker subsequently resolved above

The first isolated build6230 controller invocation
`cb4b0b4f8dd84ad7aa52c17076409963` compiled EA/harness/bootstrap with zero errors
and warnings, then produced **165 assertions / 0 failures**. The runner rejected
the invocation because production MT5 updated
`<protected-installed-root>\Config\terminal.ini` during testing. **Rejected
evidence must not be used to install or certify.** Services did not run.

A second invocation, `03bcb49ea3284f5fae22ee491a74ba3e`, was started after a
PowerShell mixed-object table was misread as indicating no production process.
An explicit JSON process query corrected this: production remained running.
Protected `terminal.ini` changed again. This second invocation was aborted;
no completed assertion result is claimed. Only its isolated terminal, child
tester agent and wrapper were stopped. Production was left running. Both original
private demo binaries were restored and checked against their retained backups.

The local exact-runtime wrapper now refuses **before copying any binary** when
production MT5 is open, and checks again before each suite. The repository runner
and its environment-isolation guard have not been changed. The user was
asked about temporarily closing production MT5 and subsequently
confirmed it was closed, enabling the successful final runs above.

## Next concrete operations

1. **Done:** fresh exact6230 controller/services invocations with the normal
   environment guard, using new nonces; rejected attempts were not reused.
2. **Done:** actual installer preview/apply and independent49-file hash check.
   Installation did not attach EA/service or change AlgoTrading.
3. Complete the actual bound configuration. The native startup reads up to128H1
   and256M5 rows and needs at least100/200 completed rows. Every supplied row needs
   explicit historical clock coverage. The bounded independent diagnostic above
   supplies new alignment evidence for warmup; today's measured +3hours and the
   migration watermark map alone did not. Future DST/expiry and consumed-clock
   lineage handling still need review. Do not mark guessed intervals as verified.
4. The user attaches Observe in MT5 with the local preset. Verify initialization,
   Observe mode and fresh Timer publications before creating startup attestation.
   Only then stage the fence. Import/Commit migration remain user-only MT5 actions.
5. Install the monitor after matching committed-native receipt; provision the real
   service locally. Actual Telegram sends need separate permission.
6. Collect at least two full same-broker trading days, rollover and an accepted
   setup. Finish production trust ceremony, reviewed activation integration and
   signed release evidence afterward. Production Live remains disarmed.

Only the portable installer, its regression tests and documentation changed;
no native strategy/runtime source changed. No optimization,
financial research replay, Pine change, account order, SLTP amendment, Telegram
send or scripted production process stop occurred. Task14 actual cutover and Task15 remain
incomplete. ROUND9 Python/native results retain their original stated scope.

Machine-readable, redacted facts: `round10-local-provisioning.json`. Private
bindings, account ledger and original-state backups must not enter Git.
