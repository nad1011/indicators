# ROUND17 Windows review and test ledger — 2026-10-31

Received `9d3a5981a22439051d4f5dc54710bd4ffc6dd1f5`, parent
`2c8e2909afedfbe9aaba58f49827a68fdd8e427a`, by clean fast-forward.
Git diff confirms 41 files: 19 modified and 22 added, no deletions. The five
reported blob prefixes match the actual Git objects; remote branch HEAD also
matched. Git is available on this machine, so this is an actual diff, not only
a comparison against report inventories.

Role: review and Windows/MT5 testing only. No product source, tests, runner,
registry, configuration or installed production artifact changed here.

## Verification results and limits

| Check | Observed result | Scope |
| --- | --- | --- |
| Full Python | 2958 passed / 22 skipped / 0 failed, 224.18 s, exit0 | Current complete Windows checkout |
| Scoped Ruff | All checks passed | All Python files changed from `2c8e290` to received HEAD |
| Received diff whitespace | FAIL: three Markdown trailing spaces and one Python EOF blank line | Existing received content; not edited locally |
| Guarded native `clock_integration` | Compile rejected: 3 errors / 0 warnings, wrapper exit1 | Current unmodified source, MetaEditor6230 |
| Actual EA compile | 0 errors / 0 warnings, 26328 ms compiler time | Isolated compile only |
| Actual service compile | 0 errors / 0 warnings, 7142 ms compiler time | Isolated compile only |
| Native runtime assertions/counts | NOT RUN | Harness compile is the blocker |
| Installer/monitor/operator/Observe/ceremony | NOT RUN | Not progressed after compiler blocker |

Commands:

```powershell
C:\Dev\indicators\.venv\Scripts\python.exe -m pytest -q -ra
$changedPy=@(git diff --name-only 2c8e290 HEAD -- '*.py')
C:\Dev\indicators\.venv\Scripts\python.exe -m ruff check @changedPy
& .tmp\round14-validation\run-native.ps1 -Suite clock_integration -Tag round17-integration01
git diff --check 2c8e290 HEAD
```

Python output and exit status: `.tmp/round17-validation/pytest-full.log` and
`pytest-full.exit`. The 22 skipped tests are explicitly reported there:
18 opt-in native lanes, one Windows-specific migration branch whose condition
does not apply here, and three browser tests needing a verified replay export.
No skip was converted into a pass, and no native opt-in was enabled during
pytest. Python did not prove native execution or certify strategy performance.

The received whitespace findings are:

- `round16-sectionC-review.md:281,588`: trailing whitespace;
- `round16-taskP1P3-path-review.md:453`: trailing whitespace;
- `tests/test_az03_native_sectionC.py:588`: new blank line at EOF.

## Harness compiler blocker

Invocation directory:
`.tmp/round14-validation/round17-integration01/c422d6fb5ca1424693f9a4aa49d56c23/`.
Retained `compile.log` and `rejected.json` describe the failure. The wrapper
restored both isolated demo runtime tools and independently checked their
restored hashes. It never reached bootstrap or Strategy Tester launch.

Canonical source diagnostics:

```text
mt5/Tests/AZ03/ClockProducerCases.mqh(586,28): error 199: wrong parameters count, 3 passed, but 4 requires
  bool CAZClockProofWriter::Configure(CAZFileProofStore&,const string,const AZBinding&,AZError&)
mt5/Tests/AZ03/ClockIntegrationCases.mqh(909,106): error 256: undeclared identifier 'scleases'
mt5/Tests/AZ03/ClockIntegrationCases.mqh(909,106): error 200: parameter passed as reference, variable expected
Result: 3 errors, 0 warnings
```

The two source mistakes are independently confirmed against the source:
the first negative reconfigure call omits binding; the second references
`scleases` although `sclease` is declared. The latter generates two errors.
All case headers are included by the common harness, so switching suite
selectors is not a legitimate workaround. Per ROUND17, native execution stopped
at this blocker. No source or diagnostic fixture was changed on Windows.

## Independent product compile

To distinguish fixture compile errors from EA/service compile errors, the
actual EA/service and every native include were copied byte-for-byte to
`.tmp/round17-validation/product-compile/MQL5/`. A local copy of MetaEditor
6230 compiled each product entry point serially with `/portable` and hidden
windows. No terminal was launched. The EA received a generated build header
whose local identity hashes the recorded native source map; its frozen
reference manifest was checked against
`84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a`.

All recorded native hashes were rechecked after compilation. Evidence and
compiler logs remain in `product-compile/compile-evidence.json`,
`AZ03-compile.log` and `AZ03Network-compile.log`. This local compile identity
is **not** installer identity, accepted suite provenance or a release artifact.
Neither binary was deployed, attached or executed.

## Source review disposition

See `../CONTINUE-HERE-ROUND18.md` for owner, exact call sites and requested
implementation-machine work. Findings are separate from runtime evidence:

- Candidate request publication and service-side acquisition/result remain
  unconnected to the actual production Panel/service path; absent request
  skips the optional candidate check.
- Restart view restoration has test-only callers. Real service producer
  startup does not call `RestoreViewFromCursor`.
- Journal-tip export repair has no operational caller. Later ordinary commits
  stale the old authority descriptor; restart needs a tested operational route.
- The newly added candidate raw-artifact publisher bypasses the repaired
  store path-capacity and canonical publication checks. This is a code-review
  finding; no new native boundary reproduction ran on this closure.
- Previously documented replayed/frame coverage equality, journal-absent
  authority behavior, wrapped-head/48h budget, service fixture migration and
  P4 diagnostics remain open. No implementation decision was made here.

The P1 path helper now consistently uses258 at source level. The coalesce
source now takes the committed head digest instead of rebuilding post-commit
records. Those corrections have Python evidence, **not native runtime
acceptance on this closure**.

## Path measurement and corrected terminology

Read-only Windows path arithmetic measures Common data at58 UTF16 units
without trailing separator, Common data plus `\Files\` at65. The short Timer
owner home is105 relative units; its longest artifact destination is
65+105+86=256, inside258. The original long root yields65+108+86=259 and must
refuse. Thus the short Timer fixture is not rejected by length on this machine
by arithmetic; services long-root compatibility remains open.

An initial progress message compared Common Files65 against Common data's
threshold60. That comparison was incorrect and corrected before handoff;
this ledger uses the correct bases. A host path measurement is not a native
assertion result.

## Pending Windows work after a corrected source return

Compile first, then serial native suites and observed registry accounting,
proof revalidation and P4 diagnostics. Any diagnostic instrumentation or source
repair belongs to the other machine. Re-run full Python on that final closure.
Installer/monitor, operator migration receipt, real Observe for at least two
complete broker trading days plus rollover/setup, trust C1–C8, final freeze and
release certification remain separate gates. This round does not close them.

Live/Telegram remain disabled; no production attach, AlgoTrading change,
real trade/SLTP, Import/Commit or trust action occurred. Risk and strategy
contracts are unchanged. Raw private state and binaries are not included in
the shareable evidence index.
