# Run locally to reload dashboard code. Does not stop the bot or modify positions.
$ErrorActionPreference = 'Stop'
$AzWorkspace = Split-Path -Parent $PSScriptRoot
$AzHome = Join-Path $env:LOCALAPPDATA 'AZ03-MT5'
$AzUrl = 'http://127.0.0.1:8780'
$AzPython = Join-Path $AzWorkspace '.venv\Scripts\python.exe'
$AzWebScript = Join-Path $AzWorkspace 'scripts\az03_mt5_web.py'

if (-not (Test-Path -LiteralPath $AzPython) -or -not (Test-Path -LiteralPath $AzWebScript)) {
    throw 'Dashboard workspace or Python missing.'
}
$AzListener = @(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8780 -State Listen -ErrorAction SilentlyContinue)
if ($AzListener.Count -gt 1) { throw 'Ambiguous dashboard listener; no process stopped.' }
if ($AzListener.Count -eq 1) {
    $AzHealth = Invoke-RestMethod -Uri "$AzUrl/api/health" -TimeoutSec 5
    $AzSnapshot = Invoke-RestMethod -Uri "$AzUrl/api/snapshot" -TimeoutSec 10
    if ($AzHealth.service -ne 'az03-local-web' -or $AzSnapshot.command.busy -or $AzSnapshot.bot.starting) {
        throw 'Dashboard command/startup in progress or wrong service; retry after completion.'
    }
    $AzProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($AzListener[0].OwningProcess)"
    $AzCommand = ([string]$AzProcess.CommandLine).Replace('/', '\').ToLowerInvariant()
    if (-not $AzCommand.Contains($AzWebScript.ToLowerInvariant()) -or -not $AzCommand.Contains($AzHome.ToLowerInvariant())) {
        throw 'Listener is not this workspace dashboard; no process stopped.'
    }
    Stop-Process -Id $AzProcess.ProcessId -ErrorAction Stop
    $AzDeadline = [DateTime]::UtcNow.AddSeconds(5)
    while (Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8780 -State Listen -ErrorAction SilentlyContinue) {
        if ([DateTime]::UtcNow -ge $AzDeadline) { throw 'Port still occupied; no replacement started.' }
        Start-Sleep -Milliseconds 200
    }
}
$env:PYTHONPATH = Join-Path $AzWorkspace 'src'
Start-Process -FilePath $AzPython -ArgumentList @($AzWebScript, '--home', $AzHome) -WorkingDirectory $AzWorkspace -WindowStyle Hidden -RedirectStandardOutput (Join-Path $AzHome 'web.stdout.log') -RedirectStandardError (Join-Path $AzHome 'web.stderr.log') | Out-Null
Start-Sleep -Seconds 2
$AzNewHealth = Invoke-RestMethod -Uri "$AzUrl/api/health" -TimeoutSec 5
if ($AzNewHealth.service -ne 'az03-local-web') { throw 'Dashboard restart verification failed.' }
Start-Process $AzUrl
