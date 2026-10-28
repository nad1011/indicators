# M3 startup fix scoped review — 2026-10-28

Reviewed only `a762bde..359a626`: `scripts/az03_native_monitor.py`,
`scripts/install_az03_native_monitor.ps1` and
`tests/test_az03_native_monitor_cli.py`. Prior M3 fix1 approval stands.

## Findings

No findings in this change.

- The generated PowerShell launcher no longer opens a URL before starting
  Python. It passes `--open-browser` to the native monitor entry point.
- The CLI creates the server before opening the browser. `make_server`
  constructs `ThreadingHTTPServer` with its default bind/activate behavior,
  so the loopback socket has bound and begun listening before
  `webbrowser.open` is called. A bind failure prevents browser opening.
- Browser opening remains optional for direct CLI callers. The URL uses
  `server.server_port`, including an actual dynamically allocated port.
- The server context closes the listener when serving returns or an exception
  leaves the context. The patch preserves the read-only service/server and
  does not add account, process-control or trading behavior.
- The new parametrized test makes a real TCP connection during the mocked
  browser callback and checks listener closure; the browser itself is never
  opened. This verifies the corrected ordering at the relevant boundary.

## Verification

Independent isolated rerun:

`tests/test_az03_native_monitor_cli.py`
`tests/test_az03_native_monitor_install.py`
`tests/test_az03_native_monitor_install_windows.py`

**17 passed in 5.39s.** The installer tests use temporary fixtures and the
CLI tests use dynamically allocated loopback ports. No browser, account,
native terminal or production installation was opened or changed. No
source/index edits or broad test runs.

## Verdicts

**Spec compliance: PASS for the startup fix.** Browser startup follows
successful local listener creation and the launcher wires the opt-in flag.

**Code quality: PASS for the startup fix.** The change is narrow, preserves
existing M3 behavior and includes an actual connection-order regression test.

Task14 integration, actual cutover and release certification remain outside
this scoped verdict.
