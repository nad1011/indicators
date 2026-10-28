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
  [string]$OwnershipHome,
  [string]$InstallRoot,
  [string]$ShortcutPath,
  [string]$PythonExecutable,
  [ValidateRange(1,65535)][int]$Port = 8780,
  [switch]$Apply
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
function Assert-LocalPath([string]$Value) {
  $full = [IO.Path]::GetFullPath($Value)
  if ($full.StartsWith('\\')) { throw 'Local paths only; handoff refused.' }
  $cursor = $full
  while ($cursor) {
    $item = Get-Item -LiteralPath $cursor -Force -ErrorAction SilentlyContinue
    if ($null -ne $item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
      throw 'Reparse paths refused.'
    }
    $cursor = [IO.Path]::GetDirectoryName($cursor)
  }
  return $full
}
function Read-Object([string]$Path) {
  $null = Assert-LocalPath $Path
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw 'Required local evidence missing.' }
  if ((Get-Item -LiteralPath $Path).Length -gt 1048576) { throw 'Oversize local evidence refused.' }
  $data = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
  if ($null -eq $data -or $data -isnot [pscustomobject]) { throw 'Evidence object required.' }
  return $data
}
function Same-Binding($Data, $Expected) {
  foreach ($key in @('server','login','symbol','magic')) {
    if (-not ($Data.PSObject.Properties.Name -contains $key) -or
        [string]$Data.$key -cne [string]$Expected.$key) { return $false }
  }
  return $true
}
function Literal([string]$Value) { return "'" + $Value.Replace("'", "''") + "'" }
function Save-Reversible([string]$Path,[string]$Content) {
  $null = Assert-LocalPath $Path
  if (Test-Path -LiteralPath $Path) {
    Copy-Item -LiteralPath $Path -Destination ($Path+'.before-native-'+[Guid]::NewGuid().ToString('N'))
  }
  [IO.File]::WriteAllText($Path, $Content, (New-Object Text.UTF8Encoding($false)))
}
$TelemetryRoot = Assert-LocalPath $TelemetryRoot
$BindingConfig = Assert-LocalPath $BindingConfig
if (-not (Test-Path -LiteralPath $TelemetryRoot -PathType Container)) { throw 'Telemetry root missing.' }
$binding = Read-Object $BindingConfig
foreach ($key in @('server','login','symbol','magic')) {
  if (-not ($binding.PSObject.Properties.Name -contains $key) -or -not [string]$binding.$key) {
    throw "Binding missing $key; handoff refused."
  }
}
if ([string]$binding.login -notmatch '^[0-9]+$' -or [string]$binding.magic -notmatch '^[0-9]+$') {
  throw 'Numeric string binding identifiers required.'
}
if (-not $Apply) {
  Write-Host 'Preview only: no files changed, no process stopped.'
  Write-Host 'Planned: monitor-only-config.json, az03-native-monitor-launcher.ps1'
  return
}
if (-not $OwnershipHome) { throw 'Task14 ownership home required for apply.' }
$OwnershipHome = Assert-LocalPath $OwnershipHome
$ownerPath = Join-Path $OwnershipHome 'config.json'
$owner = Read-Object $ownerPath
if (-not (Same-Binding $owner $binding) -or $owner.execution_owner -cne 'native') {
  throw 'Python or unknown execution owner: defer monitor handoff to Task14.'
}
$ownershipLock = $null
try {
  $lockPath = Assert-LocalPath (Join-Path $OwnershipHome 'ownership.lock')
  $ownershipLock = [IO.File]::Open($lockPath,
      [IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
  $owner = Read-Object $ownerPath
  if (-not (Same-Binding $owner $binding) -or $owner.execution_owner -cne 'native') {
    throw 'Execution ownership changed; monitor handoff refused.'
  }
  $handoff = Read-Object (Join-Path $OwnershipHome 'migration-handoff.json')
  $nativePath = Join-Path $TelemetryRoot 'migration.commit.json'
  $null = Assert-LocalPath $nativePath
  $null = Assert-LocalPath ($nativePath+'.commit')
  $native = Read-Object $nativePath
  $marker = Read-Object ($nativePath+'.commit')
  $generation = $native.owner_generation
  $validGeneration = ($generation -is [int] -or $generation -is [long]) -and
      $generation -gt 0 -and $generation -lt 9007199254740991
  if ($handoff.state -cne 'committed_native' -or $native.schema -cne 'az03.migration.commit.v1' -or
      $native.state -cne 'committed_native' -or $native.mode -cne 'Observe' -or
      -not $validGeneration -or -not (Same-Binding $handoff.binding $binding) -or
      -not (Same-Binding $native.binding $binding) -or
      $handoff.artifact_hash -cne $native.artifact_hash -or
      $native.artifact_hash -notmatch '^[a-f0-9]{64}$' -or $marker.schema -ne 1 -or
      $marker.sha256 -cne (Get-FileHash -LiteralPath $nativePath -Algorithm SHA256).Hash.ToLowerInvariant()) {
    throw 'Committed Observe migration evidence missing or mismatched; handoff refused.'
  }
  $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
  if (@($listeners | Where-Object { $_.Port -eq $Port }).Count -gt 0) {
    throw 'Listener already present; no process stopped. Task14 must resolve the owned listener first.'
  }
  $workspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
  if (-not $PythonExecutable) { $PythonExecutable = Join-Path $workspace '.venv\Scripts\python.exe' }
  $python = Assert-LocalPath $PythonExecutable
  $entry = Assert-LocalPath (Join-Path $PSScriptRoot 'az03_native_monitor.py')
  if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Workspace Python missing.' }
  if (-not $InstallRoot) { $InstallRoot = Join-Path $OwnershipHome 'native-monitor' }
  $InstallRoot = Assert-LocalPath $InstallRoot
  if (-not $ShortcutPath) {
    $ShortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'AZ03 MT5 dashboard.lnk'
  }
  $ShortcutPath = Assert-LocalPath $ShortcutPath
  if ([IO.Path]::GetExtension($ShortcutPath) -cne '.lnk') { throw 'Shortcut must be a .lnk file.' }
  $null = New-Item -ItemType Directory -Path $InstallRoot -Force
  $configPath = Join-Path $InstallRoot 'monitor-only-config.json'
  $launcherPath = Join-Path $InstallRoot 'az03-native-monitor-launcher.ps1'
  $monitorBinding = [ordered]@{}
  foreach ($key in @('server','login','symbol','magic')) { $monitorBinding[$key] = [string]$binding.$key }
  Save-Reversible $configPath ($monitorBinding | ConvertTo-Json)
  $launcher = @(
    '# AZ03 native monitor: read only; no execution controls.',
    '$ErrorActionPreference = ''Stop''',
    ('$env:PYTHONPATH = '+(Literal (Join-Path $workspace 'src'))),
    ('Set-Location -LiteralPath '+(Literal $workspace)),
    ('Start-Process '+(Literal ('http://127.0.0.1:'+$Port))),
    ('& '+(Literal $python)+' '+(Literal $entry)+' --root '+(Literal $TelemetryRoot)+
      ' --binding '+(Literal $configPath)+' --port '+$Port)
  ) -join "`r`n"
  Save-Reversible $launcherPath $launcher
  if (Test-Path -LiteralPath $ShortcutPath) {
    Copy-Item -LiteralPath $ShortcutPath -Destination ($ShortcutPath+'.before-native-'+[Guid]::NewGuid().ToString('N'))
  }
  $shell = New-Object -ComObject WScript.Shell
  $shortcut = $shell.CreateShortcut($ShortcutPath)
  $shortcut.TargetPath = Join-Path $PSHOME 'powershell.exe'
  $shortcut.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "'+$launcherPath+'"'
  $shortcut.WorkingDirectory = $workspace
  $shortcut.WindowStyle = 7
  $shortcut.Description = 'AZ03 native monitoring only'
  $shortcut.Save()
  Write-Host 'Native monitor launcher installed. No process started/stopped; EA and AlgoTrading unchanged.'
} finally {
  if ($null -ne $ownershipLock) { $ownershipLock.Dispose() }
}
