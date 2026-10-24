# Recurring Windows UTC drift

User reported `local UTC disagrees with external reference` through the Desktop
dashboard shortcut on 2026-10-21. The shortcut targets the correct local
`open-web.ps1`; it is not launching a different strategy or verification build.

Root evidence: W32Time was Running/Automatic but reported Leap Indicator 3,
unsynchronized, no successful sync and `Local CMOS Clock`. One configured peer
used mode 0x9 and SpecialPollInterval 32768 seconds. Live NTP samples measured
local time approximately 2.896 seconds ahead; independent uncached Google and
Cloudflare HTTP Date responses disagreed by 3.30–3.43 seconds including their
whole-second rounding. Native `w32tm /resync /rediscover` failed with no time data.

This repair configures two client-mode 0x8 peers, time.cloudflare.com and
time.windows.com, with MinPollInterval 6 / MaxPollInterval 8 (64–256 seconds).
W32Time remains Automatic. A dedicated task starts W32Time then calls native
w32tm /resync at startup/logon (30-second delay) and every five minutes. It runs
as SYSTEM using absolute native executable paths, waits for network, runs missed
work when available, allows battery power and prevents overlapping task instances.
It never invokes workspace code or financial APIs. No dashboard restart needed.

`scripts/repair_az03_windows_time.ps1` provides an idempotent local repair and
read-only `-CheckOnly`. It requires administrator privileges, refuses domain
clock overrides and foreign tasks with the same name, and backs up registry,
task and diagnostic status before replacing configuration. No bot credentials
are used. Evidence is local under `%LOCALAPPDATA%/AZ03-MT5/clock-repair-*`.

Verification: PowerShell syntax parsed, installer executed successfully twice
(including a stopped W32Time service), native
resync returned success, task completed with result 0 and all three triggers
were inspected. NTP residual was about 2–4 milliseconds; both uncached HTTP
sources passed the existing Python clock_evidence check. The original two-second
threshold, freshness, cache checks and requirement for two sources are unchanged.
Three scoped UTC/structured-failure regression tests passed; diff check was clean.
The five-minute task was observed completing automatically as well as on demand.
Boot/resume and future network outages were not simulated; synchronization
cannot be guaranteed if all time sources or Windows Task Scheduler are unavailable.

CLI and authenticated dashboard Verify now pass clock validation. A distinct
pre-existing execution halt remains:
`intent_without_verifiable_open_position; inspect orders/deals`.
Read-only account history confirms stored order/position 618300422 entered
0.66 lot short on Oct19 and fully exited at broker SL; saved intent/position
were not cleared. The current account is flat with no pending orders. No
financial requests, execution recovery, live start, research or Pine changes
were made in this clock repair. Risk/SL/TP/BE rules remain unchanged.
