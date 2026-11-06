[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidateSet('smoke','smoke-red','contracts','feed','h1','ifvg','order_block','strategy','replay','state','risk','execution','execution_tester','management','controller','services','migration','observe','broker_sessions','clock_provisioning','clock_producer','clock_integration','simple')][string]$Suite,
    [Parameter(Mandatory=$true)][string]$RunRoot,
    [string]$MetaEditor = 'C:\Program Files\Five Percent Online MetaTrader 5\MetaEditor64.exe',
    [string]$Terminal = 'C:\Program Files\Five Percent Online MetaTrader 5\terminal64.exe',
    [string]$InputPack,
    [string]$PrivateDemoBinding,
    [switch]$ExecutionTestTrading,
    [switch]$P4Standalone,
    [ValidateRange(60,3600)][int]$ReplayTimeoutSeconds = 1800
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Assert-NoReparse([string]$Target) {
    $cursor = [IO.Path]::GetFullPath($Target)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            if ((Get-Item -LiteralPath $cursor -Force).Attributes -band
                [IO.FileAttributes]::ReparsePoint) { throw 'Reparse points are forbidden' }
        }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
}
function Hash([string]$Path) { (Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant() }
function Artifact([string]$Path) { @{path=$Path; sha256=(Hash $Path)} }
function Retain-Replay {
    $retained=@{}
    # Task 8 M2 (deferred minor, fixed in Task 15 triage): $common is
    # assigned only later in setup. Under Set-StrictMode, reading it
    # before assignment throws and would mask the original failure in
    # the catch block. Guard first; a missing $common means nothing
    # to retain, and the original error is preserved by the caller.
    if (-not (Get-Variable common -ErrorAction SilentlyContinue) -or -not $common) { return $retained }
    if ($Suite -ne 'replay' -or -not (Test-Path -LiteralPath $common)) { return $retained }
    $destination=Join-Path $run 'replay'
    New-Item -ItemType Directory -Path $destination -Force|Out-Null
    foreach ($file in @(Get-ChildItem -LiteralPath $common -File | Where-Object {
        $_.Name.StartsWith('replay-') -or $_.Name -eq 'native_summary.json' })) {
        $target=Join-Path $destination $file.Name
        if (Test-Path -LiteralPath $target) {
            if ((Hash $target) -ne (Hash $file.FullName)) { throw 'Retained replay artifact changed' }
        } else { Copy-Item -LiteralPath $file.FullName -Destination $target }
        $item=Artifact $target; $item['size']=(Get-Item -LiteralPath $target).Length
        $retained[$file.Name]=$item
    }
    return $retained
}
function Snapshot([string]$Directory) {
    $lines = foreach ($name in @('Config','Bases','Profiles','MQL5\Files')) {
        $path = Join-Path $Directory $name
        if (Test-Path -LiteralPath $path) {
            Get-ChildItem -LiteralPath $path -Recurse -File -Force | ForEach-Object {
                '{0}|{1}|{2}' -f $_.FullName,$_.Length,$_.LastWriteTimeUtc.Ticks
            }
        }
    }
    if (-not (Get-Variable metadataSnapshots -Scope Script -ErrorAction SilentlyContinue)) {
        $script:metadataSnapshots=@{}
    }
    $script:metadataSnapshots[$Directory]=@($lines)
    $sha=[Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(
        (($lines|Sort-Object)-join "`n")))).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
function Stop-Owned($Process) {
    if ($null -ne $Process -and -not $Process.HasExited) {
        $null=$Process.CloseMainWindow()
        if (-not $Process.WaitForExit(5000)) { Stop-Process -Id $Process.Id -Force }
        $Process.WaitForExit()
    }
}
function Run-Terminal([string]$Config,[string]$Expected,[int]$TimeoutSeconds = 55) {
    $script:ownedTerminal=Start-Process -FilePath (Join-Path $portable 'terminal64.exe') `
        -ArgumentList @('/portable',('/config:"{0}"' -f $Config),'/skipupdate') `
        -WorkingDirectory $portable -WindowStyle Hidden -PassThru
    $script:invokedPids += $script:ownedTerminal.Id
    $deadline=[DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline -and -not (Test-Path -LiteralPath $Expected)) {
        if ($script:ownedTerminal.HasExited) {
            # MT5 may replace itself during its own update. Adopt only the same private
            # executable with this invocation's exact config, never another terminal.
            $replacement=@(Get-CimInstance Win32_Process -Filter "Name='terminal64.exe'" |
                Where-Object { $_.ExecutablePath -eq (Join-Path $portable 'terminal64.exe') -and
                    $_.CommandLine.Contains($Config) })
            if ($replacement.Count -eq 1) {
                $script:ownedTerminal=Get-Process -Id $replacement[0].ProcessId
                $script:invokedPids += $script:ownedTerminal.Id
            }
        }
        Start-Sleep -Milliseconds 300
    }
    Stop-Owned $script:ownedTerminal
    if (-not (Test-Path -LiteralPath $Expected)) {
        throw "Native runtime prerequisite unmet; no fresh $Expected. Inspect $run and private journals"
    }
}

$workspace=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$registry=Get-Content -LiteralPath (Join-Path $workspace 'mt5/Tests/AZ03/suites.json') -Raw|ConvertFrom-Json
$suiteSpec=$registry.$Suite
if ($P4Standalone -and $Suite -ne 'controller') { throw 'P4Standalone requires -Suite controller' }
$guard=Join-Path $workspace '.tmp'
$root=[IO.Path]::GetFullPath($RunRoot)
if (-not $root.StartsWith($guard+'\',[StringComparison]::OrdinalIgnoreCase) -or
    $root.Substring($guard.Length) -match
    '(?i)(^|\\)(AZ03-Native|AZ03-MT5)(\\|$)|MetaQuotes\\Terminal') {
    throw 'RunRoot must be inside this workspace .tmp and outside production data paths'
}
Assert-NoReparse $root
if (-not (Test-Path -LiteralPath $Terminal -PathType Leaf) -or
    -not (Test-Path -LiteralPath $MetaEditor -PathType Leaf)) {
    throw 'Native MetaEditor and Terminal prerequisites are missing'
}
$demo=$null
if ($PrivateDemoBinding) {
    $demo=Get-Content -LiteralPath $PrivateDemoBinding -Raw | ConvertFrom-Json
    $approved=Join-Path $guard 'az03-native-demo-setup\portable'
    if ([IO.Path]::GetFullPath($demo.data_path) -ne $approved) {
        throw 'Private demo root is not the authorized isolated root'
    }
    Assert-NoReparse $approved
    if ($demo.terminal_path -ne (Join-Path $approved 'terminal64.exe') -or
        $demo.demo_binding.trade_mode -ne 0 -or $demo.demo_binding.currency -ne 'USD' -or
        $demo.demo_binding.login -notmatch '^\d+$' -or $demo.demo_binding.login -eq '0' -or
        $demo.demo_binding.server -notmatch '^[a-zA-Z0-9_.-]+$' -or
        $demo.demo_binding.login -eq $demo.forbidden_evaluation_binding.login -or
        $demo.demo_binding.server -eq $demo.forbidden_evaluation_binding.server) {
        throw 'Private demo binding is invalid or matches forbidden evaluation binding'
    }
}
if (($Suite -eq 'execution_tester' -and (-not $ExecutionTestTrading -or $null -eq $demo)) -or
    ($ExecutionTestTrading -and $Suite -ne 'execution_tester')) {
    throw 'ExecutionTestTrading requires execution_tester and private demo binding'
}
$packFiles=@{}
if ($InputPack) {
    $pack=[IO.Path]::GetFullPath($InputPack)
    Assert-NoReparse $pack
    $packManifest=Get-Content -LiteralPath (Join-Path $pack 'manifest.json') -Raw|ConvertFrom-Json
    $packFiles['manifest.json']=Artifact (Join-Path $pack 'manifest.json')
    foreach ($entry in $packManifest.files.PSObject.Properties) {
        $file=[IO.Path]::GetFullPath((Join-Path $pack $entry.Name))
        if (-not $file.StartsWith($pack+'\',[StringComparison]::OrdinalIgnoreCase)) {
            throw 'InputPack contains an escaping path'
        }
        Assert-NoReparse $file
        if ((Hash $file) -ne $entry.Value.sha256) { throw 'InputPack hash mismatch' }
        $packFiles[$entry.Name]=Artifact $file
    }
}
$mutex=[Threading.Mutex]::new($false,'Global\AZ03-Native-Isolated-Tester')
$locked=$false
$ownedTerminal=$null
$ownedEditor=$null
$ownedStateHelper=$null
$invokedPids=@()
try {
    $locked=$mutex.WaitOne(0)
    if (-not $locked) { throw 'Another native terminal test is running' }
    $started=[DateTime]::UtcNow
    $nonce=[Guid]::NewGuid().ToString('N')
    $run=Join-Path $root $nonce
    $build=Join-Path $run 'compile-portable'
    $experts=Join-Path $build 'MQL5\Experts'
    New-Item -ItemType Directory -Path $experts|Out-Null
    Copy-Item -LiteralPath $MetaEditor -Destination (Join-Path $build 'MetaEditor64.exe')
    $installed=Split-Path -Parent $Terminal
    $before=Snapshot $installed
    $protectedDetailBefore=$metadataSnapshots[$installed]
    $evaluationRoots=@{}
    foreach ($directory in @(Get-ChildItem -LiteralPath (Join-Path $env:APPDATA 'MetaQuotes\Terminal') -Directory)) {
        $origin=Join-Path $directory.FullName 'origin.txt'
        if ((Test-Path -LiteralPath $origin) -and
            (Get-Content -LiteralPath $origin -Raw).Trim() -eq $installed) {
            # Read only origin and file metadata, never account/auth contents.
            $evaluationRoots[$directory.FullName]=Snapshot $directory.FullName
        }
    }
    $portable=Join-Path $run 'portable'
    if ($null -ne $demo) { $portable=$approved }
    else {
        New-Item -ItemType Directory -Path $portable|Out-Null
        foreach ($tool in @('terminal64.exe','metatester64.exe')) {
            Copy-Item -LiteralPath (Join-Path $installed $tool) -Destination $portable
        }
    }
    $common=Join-Path $env:APPDATA ('MetaQuotes\Terminal\Common\Files\AZ03-Test\'+$nonce)
    Assert-NoReparse $common
    if (Test-Path -LiteralPath $common) { throw 'Fresh nonce directory already exists' }
    New-Item -ItemType Directory -Path $common|Out-Null
    if ($InputPack) {
        foreach ($name in $packFiles.Keys) {
            $destination=Join-Path (Join-Path $common 'inputs') $name
            New-Item -ItemType Directory -Path (Split-Path -Parent $destination) -Force|Out-Null
            Copy-Item -LiteralPath $packFiles[$name].path -Destination $destination
            if ((Hash $destination) -ne $packFiles[$name].sha256) { throw 'InputPack copy mismatch' }
        }
    }
    $sourceHashes=@{}
    $nativeHeaders=@(Get-ChildItem -LiteralPath (Join-Path $workspace 'mt5/Include/AZ03'),
        (Join-Path $workspace 'mt5/Tests/AZ03') -Filter '*.mqh' -File -Recurse)
    foreach ($name in @('mt5/Experts/AZ03Harness.mq5','mt5/Experts/AZ03.mq5','mt5/Experts/AZ03Simple.mq5','mt5/Services/AZ03Network.mq5','mt5/Tests/AZ03/suites.json','scripts/StateLockHelper.ps1',
        'scripts/test_az03_mql5.ps1')) { $sourceHashes[$name]=Hash (Join-Path $workspace $name) }
    foreach ($item in $nativeHeaders) {
        $name=$item.FullName.Substring($workspace.Length+1).Replace('\','/')
        $sourceHashes[$name]=Hash $item.FullName
        $relative=if ($name.StartsWith('mt5/Include/AZ03/')) { $name.Substring(17) } else { $name.Substring(15) }
        $target=Join-Path $experts $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
        Copy-Item -LiteralPath $item.FullName -Destination $target
    }
    $serviceSource=Join-Path $build 'MQL5/Services/AZ03Network.mq5'
    New-Item -ItemType Directory -Path (Split-Path -Parent $serviceSource) -Force|Out-Null
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5/Services/AZ03Network.mq5') -Destination $serviceSource
    $source=Join-Path $experts 'AZ03Harness.mq5'
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5\Experts\AZ03Harness.mq5') -Destination $source
    $eaSource=Join-Path $experts 'AZ03.mq5'
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5\Experts\AZ03.mq5') -Destination $eaSource
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5\Tests\AZ03\Assert.mqh') -Destination $experts
    $simpleSource=Join-Path $experts 'AZ03Simple.mq5'
    Copy-Item -LiteralPath (Join-Path $workspace 'mt5/Experts/AZ03Simple.mq5') -Destination $simpleSource
    $deliberate=if ($Suite -eq 'smoke-red') { 'true' } else { 'false' }
    $testSymbol=if ($ExecutionTestTrading) { 'AZ03-EXEC-'+$nonce.Substring(0,12) } else { 'AZ03-FIXTURE' }
    $executionManifest=$null
    if ($ExecutionTestTrading) {
        $manifestPath=Join-Path $common 'execution-capability.txt'
        $manifestText="$nonce|$testSymbol|custom-real-ticks-v1|Model=4|4320|17280|2025-12-30|four-ticks-15s-OHLC-v1|direct9401|executor9402|flat-Dec31|trade-Jan1-after00|CFD100|tick.01|vol.01-100-.01|executor-stop2-atr.5|tight-stop.02-margin-denied"
        [IO.File]::WriteAllText($manifestPath,$manifestText,[Text.UTF8Encoding]::new($false))
        $executionManifest=Artifact $manifestPath
    }
    $header="#define AZ03_RUN_NONCE `"$nonce`"`r`n#define AZ03_DELIBERATE_FAILURE $deliberate`r`n"
    if ($Suite.StartsWith('contracts')) { $header+="#define AZ03_CONTRACT_SUITE`r`n" }
    if ($Suite -eq 'simple') {
        if (-not $InputPack -or -not $packFiles.ContainsKey('simple-profile.bin') -or -not $packFiles.ContainsKey('simple-state.bin')) { throw 'Simple requires a hash-bound Python interoperability InputPack' }
        $header+="#define AZ03_SIMPLE_SUITE`r`n#define AZ03_SIMPLE_PACK_HASH `"$($packFiles['manifest.json'].sha256)`"`r`n"
    }
    if ($Suite -eq 'services') { $header+="#define AZ03_SERVICES_SUITE`r`n" }
    if ($Suite -eq 'feed') { $header+="#define AZ03_FEED_SUITE`r`n" }
    if ($Suite -eq 'h1') { $header+="#define AZ03_H1_SUITE`r`n" }
    if ($Suite -eq 'ifvg') { $header+="#define AZ03_IFVG_SUITE`r`n" }
    if ($Suite -eq 'order_block') { $header+="#define AZ03_ORDER_BLOCK_SUITE`r`n" }
    if ($Suite -eq 'strategy') { $header+="#define AZ03_STRATEGY_SUITE`r`n" }
    if ($Suite -eq 'state') { $header+="#define AZ03_STATE_SUITE`r`n" }
    if ($ExecutionTestTrading) {
        $header+="#define AZ03_EXECUTION_TESTER`r`n#define AZ03_TEST_SYMBOL `"$testSymbol`"`r`n"
        $header+="#define AZ03_EXECUTION_MANIFEST_HASH `"$($executionManifest.sha256)`"`r`n"
    }
    if ($Suite -eq 'management') { $header+="#define AZ03_MANAGEMENT_SUITE`r`n" }
    if ($Suite -eq 'controller') { $header+="#define AZ03_CONTROLLER_SUITE`r`n" }
    if ($P4Standalone) { $header+="#define AZ03_P4_DIAG_STANDALONE`r`n" }
    if ($Suite -eq 'migration') { $header+="#define AZ03_MIGRATION_SUITE`r`n" }
    if ($Suite -eq 'broker_sessions') { $header+="#define AZ03_BROKER_SESSIONS_SUITE`r`n" }
    if ($Suite -eq 'observe') { $header+="#define AZ03_OBSERVE_SUITE`r`n" }
    if ($Suite -eq 'clock_provisioning') { $header+="#define AZ03_CLOCK_PROVISIONING_SUITE`r`n" }
    if ($Suite -eq 'clock_producer') { $header+="#define AZ03_CLOCK_PRODUCER_SUITE`r`n" }
    if ($Suite -eq 'clock_integration') { $header+="#define AZ03_CLOCK_INTEGRATION_SUITE`r`n" }
    if ($Suite -eq 'execution') { $header+="#define AZ03_EXECUTION_SUITE`r`n" }
    if ($Suite -eq 'risk') { $header+="#define AZ03_RISK_SUITE`r`n" }
    if ($Suite -eq 'replay') {
        if (-not $InputPack) { throw 'Replay requires a hash-bound InputPack' }
        $header+="#define AZ03_REPLAY_SUITE`r`n"
        $header+="#define AZ03_REPLAY_PACK_HASH `"$($packFiles['manifest.json'].sha256)`"`r`n"
        $header+="#define AZ03_REPLAY_CODEC_HASH `"$($sourceHashes['mt5/Tests/AZ03/ReplayCodec.mqh'])`"`r`n"
        $header+="#define AZ03_REPLAY_TYPES_HASH `"$($sourceHashes['mt5/Include/AZ03/Types.mqh'])`"`r`n"
        $closure=($sourceHashes.Keys | Sort-Object | ForEach-Object { $_+'='+$sourceHashes[$_] }) -join "`n"
        $sha=[Security.Cryptography.SHA256]::Create()
        try { $buildHash=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($closure))).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        $header+="#define AZ03_REPLAY_BUILD_HASH `"$buildHash`"`r`n"
    }
    if ($null -ne $demo) {
        $escapedRoot=$portable.Replace('\','\\')
        $header += "#define AZ03_DEMO_LOGIN `"$($demo.demo_binding.login)`"`r`n"+
            "#define AZ03_DEMO_SERVER `"$($demo.demo_binding.server)`"`r`n"+
            "#define AZ03_FORBIDDEN_LOGIN `"$($demo.forbidden_evaluation_binding.login)`"`r`n"+
            "#define AZ03_FORBIDDEN_SERVER `"$($demo.forbidden_evaluation_binding.server)`"`r`n"+
            "#define AZ03_DEMO_ROOT `"$escapedRoot`"`r`n"
    }
    [IO.File]::WriteAllText((Join-Path $experts 'RunBinding.mqh'),$header)
    $compileLog=Join-Path $run 'compile.log'
    $compiledInputs=@{}
    foreach ($pair in @(@('mt5/Services/AZ03Network.mq5',$serviceSource),@('mt5/Experts/AZ03Harness.mq5',$source),@('mt5/Experts/AZ03.mq5',$eaSource),@('mt5/Experts/AZ03Simple.mq5',$simpleSource),
        @('mt5/Tests/AZ03/Assert.mqh',(Join-Path $experts 'Assert.mqh')),
        @('RunBinding.mqh',(Join-Path $experts 'RunBinding.mqh')))) {
        $compiledInputs[$pair[0]]=Artifact $pair[1]
    }
    foreach ($item in $nativeHeaders) {
        $name=$item.FullName.Substring($workspace.Length+1).Replace('\','/')
        $relative=if ($name.StartsWith('mt5/Include/AZ03/')) { $name.Substring(17) } else { $name.Substring(15) }
        $compiledInputs[$name]=Artifact (Join-Path $experts $relative)
    }
    function Compile([string]$Source,[string]$Log) {
        $script:ownedEditor=Start-Process -FilePath (Join-Path $build 'MetaEditor64.exe') `
            -ArgumentList @('/portable',('/compile:"{0}"' -f $Source),('/log:"{0}"' -f $Log)) `
            -WorkingDirectory $build -WindowStyle Hidden -PassThru
        if (-not $script:ownedEditor.WaitForExit(45000) -or
            (Get-Content -LiteralPath $Log -Raw) -notmatch 'Result: 0 errors, 0 warnings') {
            throw "Native compilation failed or has warnings: $Log"
        }
    }
    Compile $source $compileLog
    if ($Suite -eq 'simple') {
        foreach ($item in @(Get-ChildItem -LiteralPath (Join-Path $workspace 'mt5/Include/AZ03') -Filter '*.mqh' -File -Recurse)) {
            $relative=$item.FullName.Substring((Join-Path $workspace 'mt5/Include/AZ03').Length+1)
            $target=Join-Path (Join-Path $build 'MQL5/Include/AZ03') $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
            Copy-Item -LiteralPath $item.FullName -Destination $target
            $compiledInputs['simple-include/'+$relative.Replace('\','/')]=Artifact $target
        }
        $simpleCompileLog=Join-Path $run 'simple-compile.log'
        Compile $simpleSource $simpleCompileLog
    }
    if ($Suite -eq 'services') {
        foreach ($item in @(Get-ChildItem -LiteralPath (Join-Path $workspace 'mt5/Include/AZ03') -Filter '*.mqh' -File -Recurse)) {
            $relative=$item.FullName.Substring((Join-Path $workspace 'mt5/Include/AZ03').Length+1)
            $target=Join-Path (Join-Path $build 'MQL5/Include/AZ03') $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
            Copy-Item -LiteralPath $item.FullName -Destination $target
            $compiledInputs['service-include/'+$relative.Replace('\','/')]=Artifact $target
        }
        $serviceCompileLog=Join-Path $run 'service-compile.log'
        Compile $serviceSource $serviceCompileLog
    }
    if ($Suite -eq 'controller') {
        # Actual production EA compile only; never deployed, attached or run.
        $eaIncludes=Join-Path $build 'MQL5\Include\AZ03'
        New-Item -ItemType Directory -Path $eaIncludes -Force|Out-Null
        foreach ($item in @(Get-ChildItem -LiteralPath (Join-Path $workspace 'mt5/Include/AZ03') -Filter '*.mqh' -File -Recurse)) {
            $relative=$item.FullName.Substring((Join-Path $workspace 'mt5/Include/AZ03').Length+1)
            $target=Join-Path $eaIncludes $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
            Copy-Item -LiteralPath $item.FullName -Destination $target
            $compiledInputs['ea-include/'+$relative.Replace('\','/')]=Artifact $target
        }
        $closure=($sourceHashes.Keys|Sort-Object|ForEach-Object { $_+'='+$sourceHashes[$_] }) -join "`n"
        $eaClosure=Join-Path $run 'ea-source-closure.txt'
        [IO.File]::WriteAllText($eaClosure,$closure,[Text.UTF8Encoding]::new($false))
        $sha=[Security.Cryptography.SHA256]::Create()
        try { $eaBuildHash=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($closure))).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        $referenceManifest=Join-Path $workspace '.tmp/az03-native-reference-final/manifest.json'
        if ((Hash $referenceManifest) -ne '84796537bc88b7db84faa9a8b8fdb262c9d1cba02478242ad3774111d328330a') { throw 'Approved frozen reference manifest changed' }
        $referenceSnapshot=Join-Path $run 'reference-manifest.json'
        Copy-Item -LiteralPath $referenceManifest -Destination $referenceSnapshot
        $eaBuildHeader=Join-Path $experts 'AZ03Build.mqh'
        $eaHeader="#define AZ03_BUILD_HASH `"$eaBuildHash`"`r`n#define AZ03_REFERENCE_HASH `"$(Hash $referenceSnapshot)`"`r`n"
        [IO.File]::WriteAllText($eaBuildHeader,$eaHeader,[Text.UTF8Encoding]::new($false))
        $compiledInputs['ea-build-header']=Artifact $eaBuildHeader
        $eaCompileLog=Join-Path $run 'ea-compile.log'
        Compile $eaSource $eaCompileLog
    }
    $binary=Join-Path $experts 'AZ03Harness.ex5'
    $expertDestination=Join-Path $portable ('MQL5\Experts\AZ03-Test\'+$nonce)
    New-Item -ItemType Directory -Path $expertDestination -Force|Out-Null
    Copy-Item -LiteralPath $binary -Destination $expertDestination
    if ((Hash (Join-Path $expertDestination 'AZ03Harness.ex5')) -ne (Hash $binary)) {
        throw 'Deployed harness binary does not match compiled binary'
    }
    if ($null -ne $demo) {
        # Only the explicitly approved user's private demo root is reusable; auth stays in place.
        foreach ($process in @(Get-Process terminal64 -ErrorAction SilentlyContinue)) {
            if ($process.Path -eq $demo.terminal_path) { throw 'Private isolated terminal already running; refusing to stop an unowned PID' }
        }
        $bootstrapDir=Join-Path $build 'MQL5\Scripts'
        New-Item -ItemType Directory -Path $bootstrapDir -Force|Out-Null
        $bootstrapSource=Join-Path $bootstrapDir 'AZ03FixtureBootstrap.mq5'
        Copy-Item -LiteralPath $source -Destination $bootstrapSource
        Copy-Item -LiteralPath (Join-Path $experts 'Assert.mqh') -Destination $bootstrapDir
        [IO.File]::WriteAllText((Join-Path $bootstrapDir 'RunBinding.mqh'),
            ("#define AZ03_BOOTSTRAP`r`n"+$header))
        $bootstrapLog=Join-Path $run 'bootstrap-compile.log'
        Compile $bootstrapSource $bootstrapLog
        $compiledInputs['bootstrap-source']=Artifact $bootstrapSource
        $compiledInputs['bootstrap-assert']=Artifact (Join-Path $bootstrapDir 'Assert.mqh')
        $compiledInputs['bootstrap-binding']=Artifact (Join-Path $bootstrapDir 'RunBinding.mqh')
        $scriptDestination=Join-Path $portable ('MQL5\Scripts\AZ03-Test\'+$nonce)
        New-Item -ItemType Directory -Path $scriptDestination -Force|Out-Null
        Copy-Item -LiteralPath (Join-Path $bootstrapDir 'AZ03FixtureBootstrap.ex5') `
            -Destination $scriptDestination
        if ((Hash (Join-Path $scriptDestination 'AZ03FixtureBootstrap.ex5')) -ne
            (Hash (Join-Path $bootstrapDir 'AZ03FixtureBootstrap.ex5'))) {
            throw 'Deployed bootstrap does not match compiled binary'
        }
        $bootstrapIni=Join-Path $run 'bootstrap.ini'
        [IO.File]::WriteAllText($bootstrapIni,@"
[Experts]
Enabled=0
AllowLiveTrading=0
AllowDllImport=0
[StartUp]
Symbol=EURUSD
Period=M1
Script=AZ03-Test\$nonce\AZ03FixtureBootstrap
"@)
        Run-Terminal $bootstrapIni (Join-Path $common 'bootstrap.json')
        $boot=Get-Content -LiteralPath (Join-Path $common 'bootstrap.json') -Raw|ConvertFrom-Json
        if ($boot.nonce -ne $nonce -or $boot.trade_mode -ne 0 -or $boot.rates -ne 4320 -or
            $boot.ticks -ne 17280 -or $boot.login -ne $demo.demo_binding.login -or
            $boot.server -ne $demo.demo_binding.server -or $boot.symbol -ne $testSymbol) { throw 'Native demo fixture binding failed' }
        if ($ExecutionTestTrading -and ($boot.execution_spec.volume_min -ne 0.01 -or
            $boot.execution_spec.volume_max -ne 100 -or $boot.execution_spec.volume_step -ne 0.01 -or
            $boot.execution_spec.contract_size -ne 100 -or $boot.execution_spec.tick_size -ne 0.01 -or
            $boot.execution_spec.calc_mode -ne 2 -or $boot.execution_spec.volume_setters_verified -ne $true)) {
            throw 'Native custom execution specification differs from declared fixture'
        }
    }
    $testerFrom=if ($ExecutionTestTrading) { '2025.12.31' } else { '2026.01.01' }
    $ini=Join-Path $run 'tester.ini'
    [IO.File]::WriteAllText($ini,@"
[Experts]
Enabled=0
AllowLiveTrading=0
AllowDllImport=0
[Tester]
Expert=AZ03-Test\$nonce\AZ03Harness.ex5
Symbol=$testSymbol
Period=M5
Model=4
FromDate=$testerFrom
ToDate=2026.01.02
Optimization=0
Deposit=100000
Currency=USD
Leverage=1:100
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
Report=$run\tester-report
ReplaceReport=0
ShutdownTerminal=1
"@)
    $summaryPath=Join-Path $common 'native_summary.json'
    if ($Suite -eq 'state') {
        $helper=Join-Path $workspace 'scripts\StateLockHelper.ps1'
        $ownedStateHelper=Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -PassThru `
            -ArgumentList @('-NoProfile','-File',('"'+$helper+'"'),'-Nonce',$nonce,'-RunDirectory',('"'+$run+'"'))
        $helperDeadline=[DateTime]::UtcNow.AddSeconds(8)
        while (-not (Test-Path -LiteralPath (Join-Path $common 'state-lock-ready'))) {
            if ($ownedStateHelper.HasExited -or [DateTime]::UtcNow -ge $helperDeadline) { throw 'State helper failed bounded readiness' }
            Start-Sleep -Milliseconds 50
        }
    }
    if ($Suite -eq 'replay') { Run-Terminal $ini $summaryPath $ReplayTimeoutSeconds }
    elseif ($Suite -eq 'controller') { Run-Terminal $ini $summaryPath 600 }
    # 29 real frozen strategy vectors plus restart/controller disk fixtures.
    elseif ($Suite -eq 'simple') { Run-Terminal $ini $summaryPath 900 }
    else { Run-Terminal $ini $summaryPath }
    if ($Suite -eq 'state') {
        if (-not $ownedStateHelper.WaitForExit(5000) -or $ownedStateHelper.ExitCode -ne 0) { throw 'State helper protocol failed' }
    }
    $remainingAgents=@(Get-Process metatester64 -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq (Join-Path $portable 'metatester64.exe') })
    if ($remainingAgents.Count -ne 0) { throw 'Private tester agents have not exited' }
    $journal=@(Get-ChildItem -LiteralPath (Join-Path $portable 'Tester') -Recurse -File `
        -Filter '*.log' | Where-Object { $_.LastWriteTimeUtc -ge $started -and
            (Select-String -LiteralPath $_.FullName -SimpleMatch ('AZ03 NATIVE COMPLETE nonce='+$nonce) -Quiet) })
    if ($journal.Count -eq 0) { throw 'Native result lacks fresh nonce-specific Tester journal' }
    # Retain the closed invocation's journal before a provenance guard can reject it.
    $journalSnapshot=Join-Path $run 'native-journal.log'
    Copy-Item -LiteralPath $journal[0].FullName -Destination $journalSnapshot
    $replayArtifacts=Retain-Replay
    $stateArtifacts=@{}
    if ($Suite -in @('state','execution','execution_tester','management','controller','services','observe','broker_sessions')) {
        $stateDirectory=Join-Path $run 'state'
        New-Item -ItemType Directory -Path $stateDirectory|Out-Null
        foreach ($file in @(Get-ChildItem -LiteralPath $common -Recurse -File)) {
            Assert-NoReparse $file.FullName
            $relative=$file.FullName.Substring($common.Length+1)
            $target=Join-Path $stateDirectory $relative
            New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force|Out-Null
            Copy-Item -LiteralPath $file.FullName -Destination $target
            $stateArtifacts[$relative.Replace('\','/')]=Artifact $target
        }
        $summaryPath=Join-Path $stateDirectory 'native_summary.json'
        $helperSnapshot=Join-Path $run 'StateLockHelper.ps1'
        Copy-Item -LiteralPath (Join-Path $workspace 'scripts\StateLockHelper.ps1') -Destination $helperSnapshot
        $stateArtifacts['StateLockHelper.ps1']=Artifact $helperSnapshot
    }
    $after=Snapshot $installed
    if ($before -ne $after) {
        $delta=@(Compare-Object $protectedDetailBefore $metadataSnapshots[$installed] | ForEach-Object {
            @{side=$_.SideIndicator; metadata=$_.InputObject.Replace($installed,'<protected-installed-root>')}
        })
        $delta | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $run 'protected-metadata-delta.json') -Encoding UTF8
        throw 'Protected installed data metadata changed'
    }
    # Reused terminal journals are append-only; retain an immutable run-local copy.
    $toolchain=Join-Path $run 'toolchain'
    New-Item -ItemType Directory -Path $toolchain|Out-Null
    $runtimeSnapshot=Join-Path $toolchain 'terminal64.exe'
    Copy-Item -LiteralPath (Join-Path $portable 'terminal64.exe') -Destination $runtimeSnapshot
    if ($Suite -eq 'replay') { $summaryPath=$replayArtifacts['native_summary.json'].path }
    $artifacts=@{summary=(Artifact $summaryPath); journal=(Artifact $journalSnapshot)
        compile_log=(Artifact $compileLog); binary=(Artifact $binary)}
    if ($Suite -eq 'services') {
        $artifacts['service_compile_log']=Artifact $serviceCompileLog
        $artifacts['service_binary']=Artifact ([IO.Path]::ChangeExtension($serviceSource,'ex5'))
    }
    if ($Suite -eq 'simple') {
        $artifacts['simple_compile_log']=Artifact $simpleCompileLog
        $artifacts['simple_binary']=Artifact ([IO.Path]::ChangeExtension($simpleSource,'ex5'))
    }
    $artifacts['terminal_binary']=Artifact $runtimeSnapshot
    $artifacts['compiler_binary']=Artifact (Join-Path $build 'MetaEditor64.exe')
    if ($Suite -eq 'controller') {
        $artifacts['ea_compile_log']=Artifact $eaCompileLog
        $artifacts['ea_binary']=Artifact (Join-Path $experts 'AZ03.ex5')
        $artifacts['ea_build_header']=Artifact $eaBuildHeader
        $artifacts['reference_manifest']=Artifact $referenceSnapshot
        $artifacts['ea_source_closure']=Artifact $eaClosure
    }
    foreach ($evaluationRoot in $evaluationRoots.Keys) {
        if ((Snapshot $evaluationRoot) -ne $evaluationRoots[$evaluationRoot]) {
            throw 'Evaluation origin-mapped data-root metadata changed during isolated test'
        }
    }
    if ($null -ne $demo) {
        $artifacts['bootstrap']=Artifact (Join-Path $common 'bootstrap.json')
        $artifacts['bootstrap_compile_log']=Artifact $bootstrapLog
        $artifacts['bootstrap_binary']=Artifact (Join-Path $bootstrapDir 'AZ03FixtureBootstrap.ex5')
    }
    $evidence=@{nonce=$nonce; suite=$Suite; started_utc=$started.ToString('o')
        compile_errors=0; compile_warnings=0; source_hashes=$sourceHashes
        compiled_inputs=$compiledInputs; artifacts=$artifacts; input_pack=$null
        private_demo=($null -ne $demo); data_path=$portable; terminal_pid=$ownedTerminal.Id
        terminal_file_version=(Get-Item -LiteralPath (Join-Path $portable 'terminal64.exe')).VersionInfo.FileVersion
        compiler_file_version=(Get-Item -LiteralPath $MetaEditor).VersionInfo.FileVersion
        protected_before=$before; protected_after=$after}
    $evidence['p4_standalone']=$P4Standalone.IsPresent
    $evidence['evaluation_data_roots']=$evaluationRoots
    $evidence['invoked_private_terminal_pids']=$invokedPids
    $evidence['remaining_private_agent_count']=$remainingAgents.Count
    if ($Suite -in @('execution','execution_tester','management','controller','services')) { $evidence['execution_artifacts']=$stateArtifacts }
    if ($Suite -eq 'observe') {
        # Fixed nonce-scoped fixture paths only. Caller-provided evidence paths
        # cannot stand in for bytes emitted by this guarded MQL5 invocation.
        $observed=@{}
        foreach ($name in @('manifest.json','manifest.commit.json','records.jsonl','migration.receipt.json','migration.receipt.commit.json')) {
            $observed[$name]=$stateArtifacts['observe-fixture/'+$name]
        }
        $evidence['observe_artifacts']=$observed
    }
    if ($Suite -eq 'broker_sessions') {
        $sessionArtifacts=@{}
        foreach ($name in @('manifest.json','manifest.commit.json','records.jsonl')) {
            $sessionArtifacts[$name]=$stateArtifacts['broker-sessions-fixture/'+$name]
        }
        $evidence['broker_sessions_artifacts']=$sessionArtifacts
        $driverArtifacts=@{}
        foreach ($name in @('manifest.json','manifest.commit.json','records.jsonl')) {
            $driverArtifacts[$name]=$stateArtifacts['broker-sessions-driver-fixture/'+$name]
        }
        $evidence['broker_sessions_driver_artifacts']=$driverArtifacts
    }
    if ($ExecutionTestTrading) {
        $evidence['execution_mode']='custom-real-ticks-v1'; $evidence['tick_model']=4; $evidence['custom_symbol']=$testSymbol
        $evidence['execution_manifest']=Artifact (Join-Path $stateDirectory 'execution-capability.txt')
        $evidence['tester_config']=Artifact $ini
    }
    if ($Suite -eq 'state') { $evidence['state_artifacts']=$stateArtifacts; $evidence['state_helper_pid']=$ownedStateHelper.Id }
    if ($Suite -eq 'replay') {
        $evidence['replay_artifacts']=$replayArtifacts
        $evidence['replay_timeout_seconds']=$ReplayTimeoutSeconds
        $evidence['machine']=[Environment]::MachineName
        $evidence['os']=[Environment]::OSVersion.VersionString
        $evidence['cpu']=@((Get-CimInstance Win32_Processor).Name)
        $evidence['elapsed_seconds']=([DateTime]::UtcNow-$started).TotalSeconds
    }
    if ($InputPack) { $evidence.input_pack=$packFiles }
    $evidencePath=Join-Path $run 'provenance.json'
    $evidence|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $evidencePath -Encoding UTF8
    # Same full validator for GREEN and deliberate RED, including current source closure.
    $python=Join-Path $workspace '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { $python='C:\Dev\indicators\.venv\Scripts\python.exe' }
    $env:PYTHONPATH=Join-Path $workspace 'src'
    & $python (Join-Path $workspace 'scripts\export_az03_native_reference.py') verify $evidencePath $workspace
    if ($LASTEXITCODE -ne 0) { throw 'Native evidence failed complete current-source validation' }
    Copy-Item -LiteralPath $evidencePath -Destination (Join-Path $root "latest-$Suite.json")
    if ($suiteSpec.expected_failures -gt 0) {
        throw "Native assertion failure propagated: $($suiteSpec.expected_failures) (RED)"
    }
    Write-Output "Native $Suite passed nonce=$nonce evidence=$evidencePath"
} catch {
    $failure=$_.Exception.Message
    Stop-Owned $ownedTerminal
    if ((Get-Variable run -ErrorAction SilentlyContinue) -and (Test-Path -LiteralPath $run)) {
        @{accepted=$false; reason=$failure; nonce=$nonce} | ConvertTo-Json -Depth 4 |
            Set-Content -LiteralPath (Join-Path $run 'rejected.json') -Encoding UTF8
        if ((Get-Variable portable -ErrorAction SilentlyContinue) -and (Test-Path -LiteralPath (Join-Path $portable 'Tester'))) {
            $failedJournals=@(Get-ChildItem -LiteralPath (Join-Path $portable 'Tester') -Recurse -File -Filter '*.log' |
                Where-Object { $_.LastWriteTimeUtc -ge $started })
            if ($failedJournals.Count -gt 0) { Copy-Item -LiteralPath $failedJournals[0].FullName -Destination (Join-Path $run 'rejected-native-journal.log') -Force }
        }
    }
    if ($Suite -eq 'replay' -and (Get-Variable run -ErrorAction SilentlyContinue) -and
        (Test-Path -LiteralPath $run)) {
        try { $failedArtifacts=Retain-Replay } catch { $failedArtifacts=@{} }
        @{accepted=$false; reason=$failure; nonce=$nonce; artifacts=$failedArtifacts} |
            ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $run 'rejected.json') -Encoding UTF8
    }
    throw
} finally {
    Stop-Owned $ownedStateHelper
    Stop-Owned $ownedTerminal
    Stop-Owned $ownedEditor
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
