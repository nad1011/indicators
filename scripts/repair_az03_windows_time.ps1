# Run in an Administrator PowerShell. Only configures Windows Time, never MT5.
[CmdletBinding()]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$AzSystem = [Environment]::GetFolderPath('System')
$AzW32Time = Join-Path $AzSystem 'w32tm.exe'
$AzTaskName = 'AZ03 Windows Time Resync'
$AzDescription = 'Keep Windows UTC synchronized for AZ03; uses only Windows sc.exe/w32tm.exe, never MT5 or trading APIs.'

function Invoke-AzTimeCommand {
    param([string[]]$Arguments)
    & $AzW32Time @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Windows Time command failed: $Arguments (exit $LASTEXITCODE)." }
}

if ($CheckOnly) {
    Get-Service W32Time | Format-List Name, Status, StartType
    Invoke-AzTimeCommand -Arguments @('/query', '/status', '/verbose')
    Invoke-AzTimeCommand -Arguments @('/query', '/peers')
    Get-ScheduledTaskInfo -TaskName $AzTaskName | Format-List LastRunTime, LastTaskResult, NextRunTime
    return
}

$AzIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$AzPrincipal = [Security.Principal.WindowsPrincipal]::new($AzIdentity)
if (-not $AzPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Open PowerShell as Administrator to repair Windows Time; no changes made.'
}
if ((Get-CimInstance Win32_ComputerSystem).PartOfDomain) {
    throw 'Domain-managed clock: contact the domain administrator; no changes made.'
}
$AzExisting = Get-ScheduledTask -TaskName $AzTaskName -ErrorAction SilentlyContinue
if ($AzExisting -and $AzExisting.Description -ne $AzDescription) {
    throw 'Existing task is not the AZ03 clock task; no changes made.'
}

$AzEvidence = Join-Path $env:LOCALAPPDATA ('AZ03-MT5\clock-repair-' + [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ'))
New-Item -ItemType Directory -Path $AzEvidence | Out-Null
& (Join-Path $AzSystem 'reg.exe') export 'HKLM\SYSTEM\CurrentControlSet\Services\W32Time' (Join-Path $AzEvidence 'w32time-before.reg') /y | Out-Host
if ($LASTEXITCODE -ne 0) { throw 'Cannot back up Windows Time configuration; no changes made.' }
& $AzW32Time /query /configuration | Set-Content -LiteralPath (Join-Path $AzEvidence 'configuration-before.txt')
if ($AzExisting) {
    Export-ScheduledTask -TaskName $AzTaskName | Set-Content -LiteralPath (Join-Path $AzEvidence 'task-before.xml')
}

Set-Service -Name W32Time -StartupType Automatic
Start-Service -Name W32Time
Invoke-AzTimeCommand -Arguments @('/config', '/manualpeerlist:time.cloudflare.com,0x8 time.windows.com,0x8', '/syncfromflags:manual', '/update')
Set-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config' -Name MinPollInterval -Value 6
Set-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config' -Name MaxPollInterval -Value 8
Restart-Service -Name W32Time

# Native Windows actions avoid executing workspace code as SYSTEM.
$AzActions = @(
    (New-ScheduledTaskAction -Execute (Join-Path $AzSystem 'sc.exe') -Argument 'start W32Time'),
    (New-ScheduledTaskAction -Execute $AzW32Time -Argument '/resync')
)
$AzStartup = New-ScheduledTaskTrigger -AtStartup
$AzStartup.Delay = 'PT30S'
$AzLogon = New-ScheduledTaskTrigger -AtLogOn
$AzLogon.Delay = 'PT30S'
$AzPeriodic = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$AzSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 1)
$AzSystemPrincipal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName $AzTaskName -Action $AzActions -Trigger @($AzStartup, $AzLogon, $AzPeriodic) -Settings $AzSettings -Principal $AzSystemPrincipal -Description $AzDescription -Force | Out-Null
Export-ScheduledTask -TaskName $AzTaskName | Set-Content -LiteralPath (Join-Path $AzEvidence 'task-installed.xml')
Invoke-AzTimeCommand -Arguments @('/resync', '/rediscover')
& $AzW32Time /query /configuration | Set-Content -LiteralPath (Join-Path $AzEvidence 'configuration-after.txt')
& $AzW32Time /query /status /verbose | Tee-Object -FilePath (Join-Path $AzEvidence 'status-after.txt')
Write-Output "Windows Time configured. Backups: $AzEvidence. Run dashboard Verify to check independent UTC references."
