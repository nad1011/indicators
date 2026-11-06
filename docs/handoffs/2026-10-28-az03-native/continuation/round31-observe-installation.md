# ROUND31 — actual MT5 Observe installation

On 2026-11-02 the user authorized installation and actual telemetry/activation
checks. The tested source is `f72564a4717c8213162c1e58efa2d3350e97bbc5`.
[Sanitized evidence](round31-observe-installation.json) records the results.

- Installed the retained EA and companion service from accepted ROUND31 native
  manifests into the user's The5ers terminal. Preview passed; all **55 installed
  file hashes** matched on independent readback. Originals remain in the local
  installer backup. Runtime is the tested MT5 build **6230**.
- The remembered account matched the intended binding, USD hedge mode, connected,
  with **0 positions / 0 pending orders**. The user manually attached AZ03 to
  NAS100 M5 using a locally prepared Inputs `.set`; no script attached a chart or
  changed AlgoTrading. EA shows requested/effective **Observe**.
- Actual committed telemetry is valid and fresh. The monitor API observed
  publication sequence **431 → 434** over three seconds. The browser rendered
  the actual native snapshot with activation **absent**, no page errors. This
  evidence is from the real terminal, not a Tester fixture or renewed archive.
- The user clicked **Review activation** once. Experts logged the expected
  `activation_trust_missing`; no trust/capability was present. Subsequent native
  telemetry remained unstaged, uninstalled, unlatched and effective Observe.
  This verifies the real missing-trust refusal, not positive activation,
  Confirm, expiry or latch recovery.
- Owner generation remained unchanged. Journal byte invariance across the
  operator waiting interval is **not claimed**: native account health briefly
  recorded `broker_snapshot_changed`, then recovered to `native_inventory`.
  Those original background events are retained.

Monitor: **http://127.0.0.1:8780/**, GET-only, running independently of the browser
tab. Local binding, Inputs file, installer logs, monitor stdout/stderr and restart
instructions are under
`%LOCALAPPDATA%\AZ03-Native-Setup\20261102\round31-observe`.
No desktop shortcut was replaced. Automatic browser opening was rejected by
approval review (`blocked by policy`); direct URL access works.

## Remaining before trading

This is a working installation and telemetry session, **not a configured trading
session**. Native health accurately reports `configuration_missing`, service
`local_input_absent`, Observe collection `observe_configuration`, and broker
sessions `broker_driver_configuration`.

Prepare fresh bound configuration and independently evidenced historical clock
coverage, then configure/start the clock/calendar service with Telegram disabled.
The old 2026-10-30 configuration proposal is expired and must not be confirmed.
Configuration Review/Confirm and migration Import/Commit remain manual MT5 steps.
Then validate actual collection and provision the trust/capability path before
positive activation lifecycle testing or a Live decision. No missing evidence was
manufactured to satisfy those gates.

No account order, SL/TP amendment, migration fence/Import/Commit, trust/capability
installation, Live activation or Telegram delivery was performed. Price risk
remains USD1,000 per entry, costs separate; TP2.25R and strategy/account guards
are unchanged. The companion binary is installed but its service is not started.
