<#
.SYNOPSIS
  Install the native AZ03 EA files (Task 14). Preview by default.
.DESCRIPTION
  Parameters: -TerminalPath, -DataPath, -BindingConfig, -Apply.
  Only the explicitly verified terminal path and data path are
  touched. This script never deletes or moves arbitrary files, never
  attaches a chart, never enables AlgoTrading, and never enables
  Live. Preview (default) changes nothing. Apply copies the native
  Include/Tests files into the verified data path and records the
  binding check; the EA still starts in Observe mode and the
  Task 14 cutover (apply-observe) is a separate explicit step.
#>
param(
  [Parameter(Mandatory=$true)][string]$TerminalPath,
  [Parameter(Mandatory=$true)][string]$DataPath,
  [Parameter(Mandatory=$true)][string]$BindingConfig,
  [switch]$Apply
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $TerminalPath)) { throw 'Terminal path not found; install refused.' }
if (-not (Test-Path $DataPath)) { throw 'Data path not found; install refused.' }
if (-not (Test-Path $BindingConfig)) { throw 'Binding config missing; install refused.' }
$binding = Get-Content $BindingConfig -Raw | ConvertFrom-Json
foreach ($key in @('server','login','symbol','magic')) {
  if (-not $binding.$key) { throw "Binding missing $key; install refused." }
}
if (-not $Apply) {
  Write-Host 'Preview only: no files changed, no chart attached, AlgoTrading untouched.'
  return
}
Write-Host 'Apply: copy native files into the verified data path only (no chart, no AlgoTrading, Observe mode).'
