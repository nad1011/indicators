# Read-only controller01 stall audit

Observed boundary supplied by root: build6230 compilation completed with zero errors/warnings; agent journal last assertion at09:56:29 is `local_input_bound_directory` (ControllerCases.mqh:340). Next expression calls `!service.Load(output,error)` for an expected absent service. Metatester CPU continued; runner remained inside its600-second timeout. This audit did not change source, run a second terminal/tester, or modify production/private state.

## Source findings

* `CAZServiceInputs::Load` (ServiceInputs.mqh:164) is byte-for-byte unchanged between1fee133,dcab4df and current source. Its path constructs an empty AZServiceSnapshot, assigns it to output, then calls AZReadCommittedBinary. If FileOpen returns INVALID_HANDLE, AZReadCommittedBinary immediately returns AZFail(local_input_absent). There is no loop, Sleep, network, clock replay or callback on this expected absent path.
* `AZReadCommittedBinary` is also unchanged. Its only payload loop executes after a successful bounded file read and complete wrapper parsing; the size limit is1MiB. An unexpectedly present service.bin could reach this path, so absence is a fixture expectation rather than runtime evidence.
* Types.mqh has no differences across these revisions or working source. AZServiceSnapshot and its nested AZClockMap/AZCalendarEvidence/AZClockLease/AZClockCoverage/AZClockProofHead fields therefore did not acquire new Round14 members, fixed-size arrays, constructors or recursive references. Snapshot/ClockMap/CalendarEvidence constructors only assign scalar/string defaults; their arrays are dynamic. A newly enlarged recursive snapshot does not explain this regression from the inspected changes.
* The1fee133..dcab4df ServiceInputs changes only implement short same-directory publication staging (`stg.tmp`); the missing-service read does not call these helpers. They cannot directly introduce an infinite loop in Load. Current working-tree ServiceInputs/Types have no additional changes.
* AZAssert only increments counters and calls Print. A last printed assertion bounds observed logging, not an instruction-pointer trace. It does not prove FileOpen rather than snapshot initialization/assignment or a later buffered assertion is consuming CPU.
* Earlier ControllerCases now executes new Round14 controller fix cases before LocalInputCases. The current Controller working diff moves AZClockProcessMarker to its containing scope; it does not change ServiceInputs.Load. An earlier lifetime/memory effect remains possible, but no read-only source evidence establishes one.

## Conclusion and next discriminating evidence

No supported new Round14 source root cause exists on the expected absent-file Load path in these diffs. Naming the staging helper, expanded snapshot, or replay loop as the cause would contradict the inspected call path. The stall remains unresolved; compilation success does not validate native runtime.

After the active validation stops, a diagnostic-only native harness can distinguish: (1) entry into Load; (2) completion of empty snapshot construction; (3) completion of snapshot assignment; (4) before/after FileOpen, including actual path/handle/GetLastError/FileIsExist; and (5) return to AZAssert. These probes should precede any proposed code fix. A standalone unchanged local-input fixture compared with the full preceding case order would distinguish direct Load behavior from an earlier lifetime/memory interaction. None of these probes or reruns was performed during this read-only audit.

Commands inspected: `git diff 1fee133 dcab4df -- mt5/Include/AZ03/ServiceInputs.mqh mt5/Include/AZ03/Types.mqh`; `git diff dcab4df -- mt5/Include/AZ03/ServiceInputs.mqh mt5/Include/AZ03/Types.mqh`; `git show 1fee133:mt5/Include/AZ03/ServiceInputs.mqh`; current ServiceInputs/Types/Assert/ControllerCases reads; current Controller diff. No source mutations.
