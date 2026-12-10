param([string]$BotHome = (Join-Path $env:LOCALAPPDATA 'AZ03-MT5'))
$ErrorActionPreference = 'Stop'
$WorkspacePath = Split-Path -Parent $PSScriptRoot
$PythonPath = Join-Path $WorkspacePath '.venv/Scripts/python.exe'
$EntryPath = Join-Path $PSScriptRoot 'az03_mt5_bot.py'
$env:PYTHONPATH = Join-Path $WorkspacePath 'src'
& $PythonPath $EntryPath install --home $BotHome
if ($LASTEXITCODE -ne 0) { throw 'Bot installation failed.' }
New-Item -ItemType Directory -Force -Path $BotHome | Out-Null
$WorkspaceLiteral = $WorkspacePath.Replace("'", "''")
$BotLiteral = $BotHome.Replace("'", "''")
@"
param([ValidateSet('observe','stop','status','preflight')][string]`$Action = 'observe')
`$env:PYTHONPATH = '$WorkspaceLiteral/src'
& '$WorkspaceLiteral/.venv/Scripts/python.exe' '$WorkspaceLiteral/scripts/az03_mt5_bot.py' `$Action --home '$BotLiteral'
"@ | Set-Content -Encoding utf8 -LiteralPath (Join-Path $BotHome 'control.ps1')
$ShortcutShell = New-Object -ComObject WScript.Shell
$DesktopPath = [Environment]::GetFolderPath('Desktop')
foreach ($ActionName in @('observe','stop','status','preflight')) {
    $Shortcut = $ShortcutShell.CreateShortcut((Join-Path $DesktopPath "AZ03 MT5 $ActionName.lnk"))
    $Shortcut.TargetPath = 'powershell.exe'
    $Shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $BotHome 'control.ps1')`" -Action $ActionName"
    if ($ActionName -in @('status','preflight')) {
        $Shortcut.Arguments = "-NoExit $($Shortcut.Arguments)"
    }
    $Shortcut.WorkingDirectory = $WorkspacePath
    $Shortcut.WindowStyle = $(if ($ActionName -eq 'observe') { 7 } else { 1 })
    $Shortcut.Description = "AZ03 NAS100 $ActionName; observer installation, no live activation"
    $Shortcut.Save()
}
Write-Output "Observer controls installed in $BotHome and desktop. Live mode remains disabled."
