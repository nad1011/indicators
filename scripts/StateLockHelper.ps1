[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{32}$')][string]$Nonce,
      [Parameter(Mandatory=$true)][string]$RunDirectory)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$common=[IO.Path]::GetFullPath((Join-Path $env:APPDATA ('MetaQuotes\Terminal\Common\Files\AZ03-Test\'+$Nonce)))
$run=[IO.Path]::GetFullPath($RunDirectory)
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not (Test-Path -LiteralPath $common -PathType Container) -or
    -not $run.StartsWith((Join-Path $workspace '.tmp')+'\',[StringComparison]::OrdinalIgnoreCase) -or
    [IO.Path]::GetFileName($run) -ne $Nonce -or -not (Test-Path -LiteralPath $run -PathType Container)) {
    throw 'State helper requires existing exact nonce directories'
}
function Assert-NoReparse([string]$Target) {
    $cursor=[IO.Path]::GetFullPath($Target)
    while ($cursor) {
        if ((Test-Path -LiteralPath $cursor) -and
            ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'State helper rejects reparse paths'
        }
        $cursor=[IO.Path]::GetDirectoryName($cursor)
    }
}
Assert-NoReparse $common
Assert-NoReparse $run
$buffer=[IO.MemoryStream]::new()
$writer=[IO.BinaryWriter]::new($buffer)
foreach ($value in @(('fixture-'+$Nonce),'1','AZ03-FIXTURE','9009')) {
    $bytes=[Text.Encoding]::UTF8.GetBytes($value)
    $writer.Write([int]$bytes.Length)
    $writer.Write($bytes)
}
$writer.Flush()
$sha=[Security.Cryptography.SHA256]::Create()
try { $hash=[BitConverter]::ToString($sha.ComputeHash($buffer.ToArray())).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose(); $writer.Dispose(); $buffer.Dispose() }
$directory=Join-Path $common $hash
$owner=Join-Path $directory 'owner.bin'
Assert-NoReparse $owner
New-Item -ItemType Directory -Path $directory -ErrorAction Stop|Out-Null
$stream=$null
$deadline=[DateTime]::UtcNow.AddSeconds(45)
function Wait-Fixture([string]$Name) {
    $target=Join-Path $common $Name
    while (-not (Test-Path -LiteralPath $target)) {
        if ([DateTime]::UtcNow -ge $deadline) { throw "State helper timeout: $Name" }
        Start-Sleep -Milliseconds 20
    }
}
try {
    $stream=[IO.File]::Open($owner,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    [IO.File]::WriteAllText((Join-Path $common 'state-lock-ready'),'ready')
    Wait-Fixture 'state-lock-release-request'
    $stream.Dispose(); $stream=$null
    # Delete only this helper's verified exact empty nonce-specific file.
    if ((Get-Item -LiteralPath $owner).Length -ne 0) { throw 'Helper owner file unexpectedly changed' }
    Remove-Item -LiteralPath $owner
    [IO.File]::WriteAllText((Join-Path $common 'state-lock-released'),'released')
    Wait-Fixture 'state-lock-native-held'
    $refused=$false
    try { $stream=[IO.File]::Open($owner,[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None) }
    catch [IO.IOException] { $refused=$true }
    if ($stream) { $stream.Dispose(); $stream=$null }
    $result=@{nonce=$Nonce; helper_pid=$PID; helper_refused=$refused; mechanism='Windows CommonFiles cross-process exclusive handle'}
    $json=$result|ConvertTo-Json -Compress
    [IO.File]::WriteAllText((Join-Path $run 'state-lock-helper-result.json'),$json)
    [IO.File]::WriteAllText((Join-Path $common 'state-lock-helper-result.json'),$json)
    [IO.File]::WriteAllText((Join-Path $common 'state-lock-probed.pending'),$(if ($refused) {'refused'} else {'acquired'}))
    Move-Item -LiteralPath (Join-Path $common 'state-lock-probed.pending') -Destination (Join-Path $common 'state-lock-probed')
    if (-not $refused) { throw 'Helper unexpectedly acquired native-held owner file' }
} finally { if ($stream) { $stream.Dispose() } }
