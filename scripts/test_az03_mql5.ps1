[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidateSet('smoke','smoke-red')][string]$Suite,
    [Parameter(Mandatory=$true)][string]$RunRoot,
    [string]$MetaEditor = 'C:\Program Files\Five Percent Online MetaTrader 5\MetaEditor64.exe',
    [string]$Terminal = 'C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe',
    [string]$InputPack
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-NoReparse([string]$Target) {
    $cursor = [IO.Path]::GetFullPath($Target)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -LiteralPath $cursor -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Reparse points are forbidden in native run paths: $cursor"
            }
        }
        $next = [IO.Path]::GetDirectoryName($cursor)
        if ($next -eq $cursor) { break }
        $cursor = $next
    }
}

function Get-ProtectedSnapshot([string]$Install) {
    $lines = foreach ($name in @('Config','Bases','Profiles','MQL5\Files')) {
        $directory = Join-Path $Install $name
        if (Test-Path -LiteralPath $directory) {
            Get-ChildItem -LiteralPath $directory -Recurse -File -Force | ForEach-Object {
                '{0}|{1}|{2}' -f $_.FullName, $_.Length, $_.LastWriteTimeUtc.Ticks
            }
        }
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(
            (($lines | Sort-Object) -join "`n")))).Replace('-','').ToLowerInvariant()
    } finally { $sha.Dispose() }
}

$workspace = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$guard = Join-Path $workspace '.tmp'
$root = [IO.Path]::GetFullPath($RunRoot)
if (-not $root.StartsWith($guard + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'RunRoot must be inside this workspace .tmp and outside production data paths'
}
$relativeRoot = $root.Substring($guard.Length)
if ($relativeRoot -match '(?i)(^|\\)(AZ03-Native|AZ03-MT5)(\\|$)|MetaQuotes\\Terminal') {
    throw 'RunRoot must be inside this workspace .tmp and outside production data paths'
}
Assert-NoReparse $root
if (-not (Test-Path -LiteralPath $Terminal -PathType Leaf) -or
    -not (Test-Path -LiteralPath $MetaEditor -PathType Leaf)) {
    throw 'Native MetaEditor and Terminal prerequisites are missing'
}
if ($InputPack) {
    $pack = [IO.Path]::GetFullPath($InputPack)
    Assert-NoReparse $pack
    $packManifest = Get-Content -LiteralPath (Join-Path $pack 'manifest.json') -Raw | ConvertFrom-Json
    foreach ($entry in $packManifest.files.PSObject.Properties) {
        $file = [IO.Path]::GetFullPath((Join-Path $pack $entry.Name))
        if (-not $file.StartsWith($pack + '\',[StringComparison]::OrdinalIgnoreCase)) {
            throw 'InputPack contains an escaping path'
        }
        Assert-NoReparse $file
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne
            $entry.Value.sha256) { throw 'InputPack hash mismatch' }
    }
}

$mutex = [Threading.Mutex]::new($false, 'Global\AZ03-Native-Isolated-Tester')
$locked = $false
$ownedTerminal = $null
$ownedEditor = $null
$run = $null
try {
    $locked = $mutex.WaitOne(0)
    if (-not $locked) { throw 'Another native terminal test is running' }
    $nonce = [Guid]::NewGuid().ToString('N')
    $run = Join-Path $root $nonce
    New-Item -ItemType Directory -Path $run | Out-Null
    $portable = Join-Path $run 'portable'
    $experts = Join-Path $portable 'MQL5\Experts'
    New-Item -ItemType Directory -Path $experts | Out-Null
    $installed = Split-Path -Parent $Terminal
    $before = Get-ProtectedSnapshot $installed
    # Exact executable allowlist: no Config, Bases, Profiles, saved login or account files.
    Copy-Item -LiteralPath $Terminal -Destination (Join-Path $portable 'terminal64.exe')
    Copy-Item -LiteralPath $MetaEditor -Destination (Join-Path $portable 'MetaEditor64.exe')
    $agent = Join-Path $installed 'metatester64.exe'
    if (Test-Path -LiteralPath $agent) {
        Copy-Item -LiteralPath $agent -Destination (Join-Path $portable 'metatester64.exe')
    }
    $source = Join-Path $experts 'AZ03Harness.mq5'
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5\Experts\AZ03Harness.mq5') -Destination $source
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5\Tests\AZ03\Assert.mqh') -Destination $experts
    $deliberate = if ($Suite -eq 'smoke-red') { 'true' } else { 'false' }
    [IO.File]::WriteAllText((Join-Path $experts 'RunBinding.mqh'),
        "#define AZ03_RUN_NONCE `"$nonce`"`r`n#define AZ03_DELIBERATE_FAILURE $deliberate`r`n")
    $compileLog = Join-Path $run 'compile.log'
    $editor = Join-Path $portable 'MetaEditor64.exe'
    $ownedEditor = Start-Process -FilePath $editor -ArgumentList @('/portable',
        ('/compile:"{0}"' -f $source), ('/log:"{0}"' -f $compileLog)) `
        -WorkingDirectory $portable -WindowStyle Hidden -PassThru
    if (-not $ownedEditor.WaitForExit(45000)) { throw 'Native compilation timed out' }
    $compiled = Get-Content -LiteralPath $compileLog -Raw
    if ($compiled -notmatch 'Result: 0 errors, 0 warnings' -or
        -not (Test-Path -LiteralPath (Join-Path $experts 'AZ03Harness.ex5'))) {
        throw "Native compile did not produce zero-error, zero-warning output. See $compileLog"
    }
    $common = Join-Path $env:APPDATA ('MetaQuotes\Terminal\Common\Files\AZ03-Test\' + $nonce)
    Assert-NoReparse $common
    if (Test-Path -LiteralPath $common) { throw 'Fresh nonce directory already exists' }
    New-Item -ItemType Directory -Path $common | Out-Null
    if ($InputPack) {
        $inputRoot = Join-Path $common 'inputs'
        New-Item -ItemType Directory -Path $inputRoot | Out-Null
        foreach ($entry in $packManifest.files.PSObject.Properties) {
            $target = Join-Path $inputRoot $entry.Name
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
            Copy-Item -LiteralPath (Join-Path $pack $entry.Name) -Destination $target
            if ((Get-FileHash -LiteralPath $target).Hash.ToLowerInvariant() -ne
                $entry.Value.sha256) { throw 'Copied InputPack hash mismatch' }
        }
        Copy-Item -LiteralPath (Join-Path $pack 'manifest.json') -Destination $inputRoot
    }
    $ini = Join-Path $run 'tester.ini'
    # No account credentials. The bounded synthetic bootstrap experiment also failed;
    # an authorized external prerequisite is required before native gates can pass.
    [IO.File]::WriteAllText($ini, @"
[Common]
KeepPrivate=1
NewsEnable=0
CertInstall=0
[Experts]
Enabled=0
AllowLiveTrading=0
AllowDllImport=0
[Tester]
Expert=AZ03Harness.ex5
Symbol=AZ03-FIXTURE
Period=M5
Model=0
FromDate=2026.01.01
ToDate=2026.01.02
Optimization=0
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report=$run\tester-report
ReplaceReport=0
ShutdownTerminal=1
"@)
    $started = [DateTime]::UtcNow
    $ownedTerminal = Start-Process -FilePath (Join-Path $portable 'terminal64.exe') `
        -ArgumentList @('/portable', ('/config:"{0}"' -f $ini), '/skipupdate') `
        -WorkingDirectory $portable -WindowStyle Hidden -PassThru
    $summaryPath = Join-Path $common 'native_summary.json'
    $deadline = [DateTime]::UtcNow.AddSeconds(35)
    while ([DateTime]::UtcNow -lt $deadline -and -not $ownedTerminal.HasExited -and
        -not (Test-Path -LiteralPath $summaryPath)) { Start-Sleep -Milliseconds 300 }
    if (-not $ownedTerminal.HasExited) {
        Stop-Process -Id $ownedTerminal.Id -Force
        $ownedTerminal.WaitForExit()
    }
    $after = Get-ProtectedSnapshot $installed
    $provenance = [ordered]@{
        nonce=$nonce; suite=$Suite; terminal_pid=$ownedTerminal.Id
        terminal_path=(Join-Path $portable 'terminal64.exe'); data_path=$portable
        installed_terminal_sha256=(Get-FileHash -LiteralPath $Terminal).Hash
        installed_metaeditor_sha256=(Get-FileHash -LiteralPath $MetaEditor).Hash
        native_binary_sha256=(Get-FileHash -LiteralPath (Join-Path $experts 'AZ03Harness.ex5')).Hash
        source_sha256=(Get-FileHash -LiteralPath $source).Hash
        terminal_file_version=(Get-Item -LiteralPath $Terminal).VersionInfo.FileVersion
        started_utc=$started.ToString('o'); compile_log=$compileLog
        compile_errors=0; compile_warnings=0; common_namespace=('AZ03-Test/' + $nonce + '/')
        protected_before=$before; protected_after=$after
    }
    $provenance | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $run 'provenance.json')
    if ($before -ne $after) { throw 'Protected installation metadata changed during native test' }
    if (-not (Test-Path -LiteralPath $summaryPath)) {
        [ordered]@{status='BLOCKED'; accepted=$false; nonce=$nonce
            reason='Offline native Tester produced no fresh native summary'
            provenance=(Join-Path $run 'provenance.json')
        } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $run 'blocked.json')
        throw "Offline native Tester prerequisite unmet: no fresh native summary. Inspect $run"
    }
    $summaryFile = Get-Item -LiteralPath $summaryPath
    $summary = Get-Content -LiteralPath $summaryPath -Raw | ConvertFrom-Json
    if ($summaryFile.LastWriteTimeUtc -lt $started -or $summary.nonce -ne $nonce -or
        $summary.binding -ne ('AZ03-Test/' + $nonce + '/') -or $summary.case_count -ne 1 -or
        $summary.execution_context -ne 'tester' -or $summary.cases.actual_native_version -le 0) {
        throw 'Rejected stale, misbound, incomplete or nonnative result'
    }
    $journal = @(Get-ChildItem -LiteralPath $portable -Recurse -File -Filter '*.log' |
        Where-Object { $_.LastWriteTimeUtc -ge $started -and
            (Select-String -LiteralPath $_.FullName -SimpleMatch $nonce -Quiet) })
    if ($journal.Count -eq 0) { throw 'Native result lacks a fresh journal containing run nonce' }
    $provenance['summary_path'] = $summaryPath
    $provenance['journal_path'] = $journal[0].FullName
    $provenance['accepted'] = ($summary.failed -eq 0)
    $provenance | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root "latest-$Suite.json")
    if ($summary.failed -ne 0) { throw "Native assertion failure: $($summary.failed)" }
    Write-Output "Native $Suite passed: $summaryPath"
} finally {
    foreach ($owned in @($ownedTerminal, $ownedEditor)) {
        if ($null -ne $owned -and -not $owned.HasExited) { Stop-Process -Id $owned.Id -Force }
    }
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
