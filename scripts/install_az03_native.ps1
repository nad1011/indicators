<#
.SYNOPSIS
  Validate and copy a retained production AZ03 build. Preview is read only.
.DESCRIPTION
  No chart/service attachment, AlgoTrading change, process control or Live
  authorization. Ownership is unchanged. Existing listed targets are backed up;
  interrupted installation is preserved for review, never rolled back silently.
#>
param(
  [Parameter(Mandatory=$true)][string]$TerminalPath,
  [Parameter(Mandatory=$true)][string]$DataPath,
  [Parameter(Mandatory=$true)][string]$BindingConfig,
  [Parameter(Mandatory=$true)][string]$BuildManifest,
  [string]$ServiceBuildManifest,
  [string]$SourceWorkspace,
  [string]$PythonExecutable,
  [switch]$PortableData,
  [switch]$Apply
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Local-Path([string]$Value) {
  $full=[IO.Path]::GetFullPath($Value)
  if ($full.StartsWith('\')) { throw 'Local paths required; install refused.' }
  $cursor=$full
  while ($cursor) {
    $item=Get-Item -LiteralPath $cursor -Force -ErrorAction SilentlyContinue
    if ($null -ne $item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
      throw 'Reparse paths refused.'
    }
    $cursor=[IO.Path]::GetDirectoryName($cursor)
  }
  return $full
}
function Read-Object([string]$Path) {
  $Path=Local-Path $Path
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf) -or
      (Get-Item -LiteralPath $Path).Length -gt 67108864) { throw 'Required build input missing or oversized.' }
  $value=Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
  if ($value -isnot [pscustomobject]) { throw 'Build input object required.' }
  return $value
}
function File-Hash([string]$Path) {
  $null=Local-Path $Path
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw 'Retained build file missing.' }
  return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Verified-Artifact($Item) {
  if ($null -eq $Item -or $Item.sha256 -notmatch '^[a-f0-9]{64}$' -or
      (File-Hash $Item.path) -cne $Item.sha256) { throw 'Retained build artifact hash mismatch.' }
  return (Local-Path $Item.path)
}
function Validate-Build([string]$Path,[string]$Suite) {
  $e=Read-Object $Path
  if ($e.suite -cne $Suite -or $e.compile_errors -ne 0 -or $e.compile_warnings -ne 0) {
    throw 'Successful production build provenance required.'
  }
  # Same complete current-source/recursive closure/runtime validator as runner.
  # It is read only: no terminal, network, credentials or native execution.
  $oldPythonPath=$env:PYTHONPATH
  $oldBytecode=$env:PYTHONDONTWRITEBYTECODE
  try {
    $env:PYTHONPATH=Join-Path $scriptWorkspace 'src'
    $env:PYTHONDONTWRITEBYTECODE='1'
    $validation=& $PythonExecutable (Join-Path $PSScriptRoot 'export_az03_native_reference.py') verify $Path $SourceWorkspace
    if ($LASTEXITCODE -ne 0) { throw 'Build provenance failed complete current-source validation.' }
    $result=($validation -join "`n") | ConvertFrom-Json
    if ($result.accepted -ne $true) { throw 'Build provenance was not accepted.' }
  } finally {
    $env:PYTHONPATH=$oldPythonPath
    $env:PYTHONDONTWRITEBYTECODE=$oldBytecode
  }
  return $e
}
$scriptWorkspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not $SourceWorkspace) { $SourceWorkspace=$scriptWorkspace }
if (-not $PythonExecutable) { $PythonExecutable=Join-Path $scriptWorkspace '.venv\Scripts\python.exe' }
$SourceWorkspace=Local-Path $SourceWorkspace
$PythonExecutable=Local-Path $PythonExecutable
$TerminalPath=Local-Path $TerminalPath
$DataPath=Local-Path $DataPath
$BindingConfig=Local-Path $BindingConfig
$BuildManifest=Local-Path $BuildManifest
if (-not (Test-Path -LiteralPath $TerminalPath -PathType Leaf) -or
    -not (Test-Path -LiteralPath $DataPath -PathType Container) -or
    -not (Test-Path -LiteralPath $PythonExecutable -PathType Leaf)) { throw 'Explicit terminal/data/Python identity missing.' }
if ([IO.Path]::GetFileName($TerminalPath) -cne 'terminal64.exe') { throw 'Explicit MT5 terminal64.exe required.' }
$origin=Local-Path (Join-Path $DataPath 'origin.txt')
if ($PortableData -and $DataPath.TrimEnd('\','/') -ine [IO.Path]::GetDirectoryName($TerminalPath).TrimEnd('\','/')) {
  throw 'Portable data must equal the explicit terminal directory.'
}
if (-not (Test-Path -LiteralPath $origin -PathType Leaf)) {
  if (-not $PortableData) { throw 'Terminal data origin.txt identity required.' }
} else {
  $originText=[IO.File]::ReadAllText($origin).Trim([char]0).Trim()
  if ((Local-Path $originText) -ine [IO.Path]::GetDirectoryName($TerminalPath)) {
    throw 'Terminal/data origin identity mismatch.'
  }
}
$binding=Read-Object $BindingConfig
foreach ($key in @('server','login','symbol','magic')) {
  if (-not ($binding.PSObject.Properties.Name -contains $key) -or -not [string]$binding.$key) {
    throw "Complete explicit binding missing $key."
  }
}
foreach ($key in @('login','magic')) {
  if ($binding.$key -isnot [string] -or $binding.$key -notmatch '^[1-9][0-9]*$') {
    throw 'Exact decimal string binding identifiers required.'
  }
}
$ea=Validate-Build $BuildManifest 'controller'
if ((File-Hash $TerminalPath) -cne $ea.artifacts.terminal_binary.sha256) {
  throw 'Target terminal binary differs from validated runtime.'
}
$plan=New-Object 'System.Collections.Generic.List[object]'
function Plan-File($Item,[string]$Relative) {
  if ($Relative -match '(^|[/\\])\.\.([/\\]|$)' -or [IO.Path]::IsPathRooted($Relative)) {
    throw 'Bounded install relative path required.'
  }
  $source=Verified-Artifact $Item
  $target=Local-Path (Join-Path $DataPath $Relative)
  if (-not $target.StartsWith($DataPath+'\',[StringComparison]::OrdinalIgnoreCase)) {
    throw 'Install target escapes explicit data directory.'
  }
  if (@($plan | Where-Object { $_.target -ieq $target }).Count -gt 0) {
    throw 'Duplicate install target refused.'
  }
  $plan.Add([pscustomobject]@{source=$source;target=$target;relative=$Relative;sha256=$Item.sha256})
}
$eaBinary=Verified-Artifact $ea.artifacts.ea_binary
if ([IO.Path]::GetFileName($eaBinary) -cne 'AZ03.ex5') { throw 'Production AZ03.ex5 required; harness rename refused.' }
Plan-File $ea.artifacts.ea_binary 'MQL5\Experts\AZ03.ex5'
Plan-File $ea.compiled_inputs.'mt5/Experts/AZ03.mq5' 'MQL5\Experts\AZ03.mq5'
Plan-File $ea.artifacts.ea_build_header 'MQL5\Experts\AZ03Build.mqh'
foreach ($property in $ea.compiled_inputs.PSObject.Properties) {
  if ($property.Name.StartsWith('ea-include/')) {
    $relative=$property.Name.Substring('ea-include/'.Length).Replace('/','\')
    Plan-File $property.Value ('MQL5\Include\AZ03\'+$relative)
  }
}
if ($ServiceBuildManifest) {
  $service=Validate-Build (Local-Path $ServiceBuildManifest) 'services'
  if ($service.artifacts.terminal_binary.sha256 -cne $ea.artifacts.terminal_binary.sha256) {
    throw 'Service runtime differs from validated EA runtime.'
  }
  foreach ($property in $service.source_hashes.PSObject.Properties) {
    if ($property.Name.StartsWith('mt5/Include/AZ03/') -and
        $ea.source_hashes.($property.Name) -cne $property.Value) { throw 'Service/EA source closures differ.' }
  }
  $serviceBinary=Verified-Artifact $service.artifacts.service_binary
  if ([IO.Path]::GetFileName($serviceBinary) -cne 'AZ03Network.ex5') { throw 'Production service binary required.' }
  Plan-File $service.artifacts.service_binary 'MQL5\Services\AZ03Network.ex5'
  Plan-File $service.compiled_inputs.'mt5/Services/AZ03Network.mq5' 'MQL5\Services\AZ03Network.mq5'
}
foreach ($item in $plan) { Write-Output ('Planned: '+$item.relative+' sha256='+$item.sha256) }
if (-not $Apply) {
  Write-Output 'Preview only: no files changed. Observe; ownership and AlgoTrading unchanged.'
  return
}
$lock=$null
try {
  $lockPath=Local-Path (Join-Path $DataPath '.az03-native-install.lock')
  $lock=[IO.File]::Open($lockPath,[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
  $transaction=Local-Path (Join-Path $DataPath ('.az03-native-backups\'+[Guid]::NewGuid().ToString('N')))
  $null=New-Item -ItemType Directory -Path $transaction
  $plan | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $transaction 'plan.json') -Encoding UTF8
  # Stage every validated byte before replacing any listed installed file.
  foreach ($item in $plan) {
    $staged=Local-Path (Join-Path $transaction ('staged\'+$item.relative))
    $null=New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($staged)) -Force
    Copy-Item -LiteralPath $item.source -Destination $staged
    if ((File-Hash $staged) -cne $item.sha256) { throw 'Staged file hash mismatch.' }
    $null=Local-Path $item.target
    if (Test-Path -LiteralPath $item.target) {
      $backup=Local-Path (Join-Path $transaction ('original\'+$item.relative))
      $null=New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($backup)) -Force
      Copy-Item -LiteralPath $item.target -Destination $backup
      if ((File-Hash $backup) -cne (File-Hash $item.target)) { throw 'Backup hash mismatch.' }
    }
  }
  foreach ($item in $plan) {
    $null=Local-Path $item.target
    $null=New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($item.target)) -Force
    $staged=Join-Path $transaction ('staged\'+$item.relative)
    # Same-volume replacement; backups and staged files remain after any failure.
    $temporary=$item.target+'.native-install-'+[Guid]::NewGuid().ToString('N')+'.tmp'
    Copy-Item -LiteralPath $staged -Destination $temporary
    if (Test-Path -LiteralPath $item.target) {
      $replaced=Join-Path $transaction ('replaced-'+[Guid]::NewGuid().ToString('N')+'.bak')
      [IO.File]::Replace($temporary,$item.target,$replaced)
    }
    else { [IO.File]::Move($temporary,$item.target) }
    if ((File-Hash $item.target) -cne $item.sha256) { throw 'Installed file hash mismatch.' }
  }
  [IO.File]::WriteAllText((Join-Path $transaction 'installed-observe.txt'),'Validated bytes copied. No chart/service attached; ownership unchanged; no Live authorization.')
  Write-Output 'Production files installed and hashes verified. Observe; no chart/service attachment or AlgoTrading change.'
} finally {
  if ($null -ne $lock) { $lock.Dispose() }
}
