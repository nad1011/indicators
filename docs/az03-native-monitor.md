# Native activation monitoring

The native EA publishes activation state in its committed telemetry snapshot.
The monitor reads that snapshot and displays `absent`, `staged`, `installed`,
`latched` or `expired`, the native reason, and seconds until expiry. An installed
capability does not by itself mean effective Live; the effective mode still
comes from the EA's health snapshot.

Expiry warnings use the broker `server_epoch` from that same snapshot. The
monitor does not derive broker time from the PC clock. Its default warning
threshold is 300 seconds; change it with `--warn-before-seconds 60`, for example.
This changes the display only, not an EA expiry or trading guard.

Example, after provisioning the actual native telemetry root and a monitor-only
binding file:

```powershell
$env:PYTHONPATH='C:\Dev\indicators\.worktrees\az03-native\src'
& C:\Dev\indicators\.venv\Scripts\python.exe `
  C:\Dev\indicators\.worktrees\az03-native\scripts\az03_native_monitor.py `
  --root '<native-telemetry-root>' --binding '<monitor-only-binding.json>' `
  --warn-before-seconds 300 --open-browser
```

The binding file contains only server/login/symbol/magic. The two placeholders
must identify the provisioned native instance; launching against an absent root
cannot show a running EA. A legacy Python dashboard shortcut is a separate
application and does not acquire these native fields automatically.

Partial, invalid or stale telemetry shows activation as `unknown`. A hung HTTP
request is aborted after five seconds; the UI marks the state unknown and
allows subsequent polling. Missing activation fields in older snapshots also
show unknown rather than assuming that Live is available.

The monitor has GET routes only. It cannot activate, confirm, revoke, place or
close orders, change SL/TP, or write to the EA's execution-owner directory.
Closing its browser tab does not change the EA's trading mode.

Native Tester and temporary-fixture browser/installer checks verify code paths;
they do not install the EA on a trading account or prove production terminal
liveness. The current fix does not enable Live or send Telegram notifications.
