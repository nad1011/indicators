[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$TerminalDataPath,
    [Parameter(Mandatory=$true)][string]$SourceHome,
    [Parameter(Mandatory=$true)][string]$BindingPath,
    [Parameter(Mandatory=$true)][string]$ProvenancePath,
    [string]$Python='C:\Dev\indicators\.venv\Scripts\python.exe',
    [string]$StagePath,
    # StageOnly may validate an archived source; it never publishes runtime files.
    [switch]$StageOnly,
    [long]$NowUtc=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
function Full([string]$p) { [IO.Path]::GetFullPath($p).TrimEnd('\') }
function Hash([string]$p) { (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() }
function No-Reparse([string]$p) {
    $cursor=Full $p
    while($cursor) {
        if((Test-Path -LiteralPath $cursor) -and ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Installer refuses reparse points' }
        $cursor=[IO.Path]::GetDirectoryName($cursor)
    }
}
function Tree([string]$p) {
    $result=@{}
    if(Test-Path -LiteralPath $p) {
        foreach($f in @(Get-ChildItem -LiteralPath $p -File -Recurse -Force)) {
            No-Reparse $f.FullName
            $relative=$f.FullName.Substring($p.Length+1)
            if($relative -eq "owner.bin") { continue }
            $result[$relative]=Hash $f.FullName
        }
    }
    return $result
}
function Same($a,$b) {
    if($a.Count -ne $b.Count) { return $false }
    foreach($k in $a.Keys) { if(-not $b.ContainsKey($k) -or $a[$k] -ne $b[$k]) { return $false } }
    return $true
}
function Assert-SimpleRuntimeHome([string]$Legacy,[string]$Private,[string]$Python) {
    # Reuse the exact native binding-wire hash, never a caller-claimed root/hash.
    $code='import json,sys; from pathlib import Path; from az03_native.migration import binding_directory_hash; print(binding_directory_hash(json.loads(Path(sys.argv[1]).read_text(encoding=sys.argv[2]))))'
    $digest=& $Python -c $code $Private 'utf-8-sig'
    if($LASTEXITCODE -ne 0 -or [string]$digest -notmatch '^[a-f0-9]{64}$') { throw 'Runtime binding hash validation failed' }
    $roaming=[Environment]::GetFolderPath('ApplicationData')
    if(-not $roaming) { throw 'Actual MT5 Common Files root is unavailable' }
    $runtime=[IO.Path]::GetFullPath((Join-Path $roaming ('MetaQuotes/Terminal/Common/Files/AZ03-Native/'+$digest))).TrimEnd('\')
    if(-not [string]::Equals([IO.Path]::GetFullPath($Legacy).TrimEnd('\'),$runtime,[StringComparison]::OrdinalIgnoreCase)) {
        throw 'SourceHome must match the canonical MT5 Common Files binding home'
    }
}
function Stage-SimplePrior([string]$Prior,[string]$Stage) {
    $profile=Test-Path -LiteralPath (Join-Path $Prior 'profile.bin') -PathType Leaf
    $state=Test-Path -LiteralPath (Join-Path $Prior 'state.bin') -PathType Leaf
    if($profile -ne $state) { throw 'Existing Simple profile/state pair is incomplete' }
    if(-not $profile) { return }
    New-Item -ItemType Directory -Path $Stage|Out-Null
    foreach($name in @('profile.bin','state.bin')) {
        $original=Join-Path $Prior $name; $copy=Join-Path $Stage $name
        Copy-Item -LiteralPath $original -Destination $copy
        if((Get-FileHash -LiteralPath $original).Hash -ne (Get-FileHash -LiteralPath $copy).Hash) { throw 'Prior Simple staging copy mismatch' }
    }
}
function Stage-SimpleExport([string]$Prior,[string]$Stage,[string]$Legacy,[string]$Private,[string]$Python,[long]$Now) {
    Stage-SimplePrior $Prior $Stage
    & $Python -m az03_native.simple_profile --source-home $Legacy --destination $Stage --binding $Private --now-utc $Now | Out-Null
    if($LASTEXITCODE -ne 0) { throw 'Simple profile export failed; original installation retained' }
}
function Invoke-SimpleFileTransaction($Targets,[string]$Backup,[scriptblock]$AfterApply=$null) {
    $saved=@{}; $applied=@(); $pending=@()
    New-Item -ItemType Directory -Path $Backup|Out-Null
    try {
        foreach($target in @($Targets.Keys | Sort-Object)) {
            $saved[$target]=$null
            if(Test-Path -LiteralPath $target) {
                $copy=Join-Path $Backup ([Guid]::NewGuid().ToString('N')+'.bin')
                Copy-Item -LiteralPath $target -Destination $copy
                if((Get-FileHash -LiteralPath $copy).Hash -ne (Get-FileHash -LiteralPath $target).Hash) { throw 'Rollback backup mismatch' }
                $saved[$target]=$copy
            }
        }
        $saved | ConvertTo-Json | Set-Content -LiteralPath (Join-Path (Split-Path -Parent $Backup) 'rollback.json') -Encoding UTF8
        foreach($target in @($Targets.Keys | Sort-Object)) {
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
            $temporary=$target+'.install-'+[Guid]::NewGuid().ToString('N'); $pending+=,$temporary
            Copy-Item -LiteralPath $Targets[$target] -Destination $temporary
            if((Get-FileHash -LiteralPath $temporary).Hash -ne (Get-FileHash -LiteralPath $Targets[$target]).Hash) { throw 'Staged replacement changed' }
            $applied+=,$target
            if(Test-Path -LiteralPath $target) { [IO.File]::Replace($temporary,$target,$null) }
            else { [IO.File]::Move($temporary,$target) }
            if((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $Targets[$target]).Hash) { throw 'Installed file hash mismatch' }
        }
        if($null -ne $AfterApply) { & $AfterApply }
    } catch {
        $failure=$_; $restoreErrors=@()
        foreach($target in $applied) {
            try {
                if($null -ne $saved[$target]) {
                    Copy-Item -LiteralPath $saved[$target] -Destination $target -Force
                    if((Get-FileHash -LiteralPath $target).Hash -ne (Get-FileHash -LiteralPath $saved[$target]).Hash) { throw 'Rollback hash mismatch' }
                } elseif(Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Force }
            } catch { $restoreErrors+=,$_.Exception.Message }
        }
        if($restoreErrors.Count -gt 0) { throw ('Rollback incomplete; retain backup and inspect transaction: '+($restoreErrors -join '; ')) }
        throw $failure
    } finally {
        foreach($path in $pending) { if(Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force } }
    }
}
$sourceRoot=Full $SourceHome; $terminal=Full $TerminalDataPath
if(-not $StagePath) { $StagePath=Join-Path $workspace ('.tmp/simple-install-'+[Guid]::NewGuid().ToString('N')) }
$stage=Full $StagePath
if(-not $stage.StartsWith((Join-Path $workspace '.tmp')+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'StagePath must be inside workspace .tmp' }
if($stage.StartsWith($sourceRoot+'\',[StringComparison]::OrdinalIgnoreCase) -or
   $sourceRoot.StartsWith($stage+'\',[StringComparison]::OrdinalIgnoreCase) -or $stage -eq $sourceRoot) { throw 'Staging must not overlap source home' }
foreach($p in @($stage,$sourceRoot,$terminal,$BindingPath,$ProvenancePath)) { No-Reparse $p }
foreach($p in @($BindingPath,$ProvenancePath,(Join-Path $sourceRoot 'owner.bin'),$Python)) {
    if(-not (Test-Path -LiteralPath $p -PathType Leaf)) { throw 'Installer input is missing' }
}
if(Test-Path -LiteralPath $stage) { throw 'StagePath must be fresh; retained transactions are never overwritten' }
if(-not $StageOnly -and -not (Test-Path -LiteralPath (Join-Path $terminal 'MQL5') -PathType Container)) { throw 'Explicit terminal data path is invalid' }
$binding=Get-Content -LiteralPath $BindingPath -Raw|ConvertFrom-Json
foreach($key in @('server','login','symbol','magic')) {
    if([string]$binding.$key -eq '' -or [string]$binding.$key -match '[\r\n=]') { throw 'Private binding is invalid' }
}
$env:PYTHONPATH=Join-Path $workspace 'src'
if(-not $StageOnly) { Assert-SimpleRuntimeHome $sourceRoot $BindingPath $Python }
if(@(Get-Process terminal64,metatester64 -ErrorAction SilentlyContinue).Count -gt 0) { throw 'Close all conflicting MT5 terminals and Tester agents before installation' }
$proof=Get-Content -LiteralPath $ProvenancePath -Raw|ConvertFrom-Json
if($proof.suite -ne 'simple') { throw 'Installer requires guarded Simple suite provenance' }
& $Python (Join-Path $workspace 'scripts/export_az03_native_reference.py') verify $ProvenancePath $workspace | Out-Null
if($LASTEXITCODE -ne 0) { throw 'Installer provenance failed complete source and native validation' }
$compiled=$proof.artifacts.simple_binary
if((Hash $compiled.path) -ne $compiled.sha256) { throw 'Compiled Simple artifact changed' }
$owner=$null; $mutex=[Threading.Mutex]::new($false,'Global\AZ03-Simple-Install'); $held=$false
$success=$false
try {
    $held=$mutex.WaitOne(0); if(-not $held) { throw 'Another Simple installation is running' }
    $markerHash=Hash (Join-Path $sourceRoot 'owner.bin')
    $owner=[IO.File]::Open((Join-Path $sourceRoot 'owner.bin'),[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
    $before=Tree $sourceRoot
    New-Item -ItemType Directory -Path $stage|Out-Null
    $profileStage=Join-Path $stage 'simple'
    $simpleHome=Join-Path $sourceRoot 'simple'
    $owner.Dispose(); $owner=$null
    Stage-SimpleExport $simpleHome $profileStage $sourceRoot $BindingPath $Python $NowUtc
    if((Hash (Join-Path $sourceRoot 'owner.bin')) -ne $markerHash) { throw 'Original owner marker changed' }
    $owner=[IO.File]::Open((Join-Path $sourceRoot 'owner.bin'),[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
    if(-not (Same $before (Tree $sourceRoot))) { throw 'Source home changed during staging' }
    foreach($name in @('profile.bin','state.bin')) {
        if(-not (Test-Path -LiteralPath (Join-Path $profileStage $name) -PathType Leaf)) { throw 'Exporter did not produce required files' }
    }
    Copy-Item -LiteralPath $compiled.path -Destination (Join-Path $stage 'AZ03Simple.ex5')
    $preset="AZ03Symbol=$($binding.symbol)`r`nAZ03Magic=$($binding.magic)`r`nAZ03Profile=profile.bin`r`n"
    [IO.File]::WriteAllText((Join-Path $stage 'AZ03Simple.set'),$preset,[Text.UTF8Encoding]::new($false))
    if((Hash (Join-Path $stage 'AZ03Simple.ex5')) -ne $compiled.sha256) { throw 'Staged binary hash mismatch' }
    # Revalidate frozen source/artifact closure immediately before writes.
    & $Python (Join-Path $workspace 'scripts/export_az03_native_reference.py') verify $ProvenancePath $workspace | Out-Null
    if($LASTEXITCODE -ne 0 -or -not (Same $before (Tree $sourceRoot))) { throw 'Source or provenance changed before installation' }
    if($StageOnly) { $success=$true; Write-Output 'Simple staging validated; no terminal/profile installation performed'; return }
    $targets=@{
        (Join-Path $simpleHome 'profile.bin')=(Join-Path $profileStage 'profile.bin')
        (Join-Path $simpleHome 'state.bin')=(Join-Path $profileStage 'state.bin')
        (Join-Path $terminal 'MQL5/Experts/AZ03Simple.ex5')=(Join-Path $stage 'AZ03Simple.ex5')
        (Join-Path $terminal 'MQL5/Profiles/Presets/AZ03Simple.set')=(Join-Path $stage 'AZ03Simple.set')
    }
    foreach($target in $targets.Keys) { No-Reparse $target }
    if(@(Get-Process terminal64,metatester64 -ErrorAction SilentlyContinue).Count -gt 0) { throw 'MT5 started during staging; installation refused' }
    Invoke-SimpleFileTransaction $targets (Join-Path $stage 'rollback') {
        $after=Tree $sourceRoot
        foreach($name in @('simple\profile.bin','simple\state.bin')) { $before.Remove($name); $after.Remove($name) }
        if(-not (Same $before $after)) { throw 'Original legacy artifacts changed' }
    }
    $success=$true
    Write-Output ('Simple installed with entries OFF; rollback retained at '+$stage)
} finally {
    if($null -ne $owner) { $owner.Dispose() }
    if($held) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}

