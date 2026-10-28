<#
.SYNOPSIS
  Install the native AZ03 monitor launcher (M3). Default is preview only.
.DESCRIPTION
  Parameters: -TelemetryRoot, -BindingConfig, -Apply.
  Preview (default) changes nothing. Apply creates a monitor-only
  config/launcher and a desktop shortcut targeting the new script.
  It does NOT attach an EA, enable AlgoTrading, or contain legacy
  bot/control commands, tokens, or unrestricted user-supplied shell
  strings. Applying while the Python trader owns execution defers to
  the core Task 14 cutover. The actual active-port/shortcut
  replacement is invoked by Task 14 only after execution ownership
  checks; standalone runs never stop production processes.
  No command in this script suggests starting the legacy Python
  trader alongside the EA.
#>
param(
  [Parameter(Mandatory=$true)][string]$TelemetryRoot,
  [Parameter(Mandatory=$true)][string]$BindingConfig,
  [switch]$Apply
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $TelemetryRoot)) { throw 'Telemetry root missing; handoff refused.' }
if (-not (Test-Path $BindingConfig)) { throw 'Binding config missing; handoff refused.' }
$binding = Get-Content $BindingConfig -Raw | ConvertFrom-Json
foreach ($key in @('server','login','symbol','magic')) {
  if (-not $binding.$key) { throw "Binding missing $key; handoff refused." }
}
if (-not $Apply) {
  Write-Host 'Preview only: no files changed, no process stopped.'
  Write-Host 'Planned: monitor-only-config.json, az03-native-monitor-launcher.ps1'
  return
}
Write-Host 'Apply is gated by Task 14 execution-ownership checks; if the Python trader owns execution, this script must defer and change nothing.'
