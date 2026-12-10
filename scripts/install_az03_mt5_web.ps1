param([string]$BotHome = (Join-Path $env:LOCALAPPDATA 'AZ03-MT5'))
$ErrorActionPreference = 'Stop'
$BotWorkspace = Split-Path -Parent $PSScriptRoot
$WorkspaceLiteral = $BotWorkspace.Replace("'", "''")
$HomeLiteral = $BotHome.Replace("'", "''")
@"
`$env:PYTHONPATH = '$WorkspaceLiteral/src'
`$WebUrl = 'http://127.0.0.1:8780'
try {
    `$ExistingWeb = Invoke-RestMethod -Uri "`$WebUrl/api/health" -TimeoutSec 4
} catch {
    Start-Process -FilePath '$WorkspaceLiteral/.venv/Scripts/python.exe' -ArgumentList @('$WorkspaceLiteral/scripts/az03_mt5_web.py','--home','$HomeLiteral') -WorkingDirectory '$WorkspaceLiteral' -WindowStyle Hidden -RedirectStandardOutput '$HomeLiteral/web.stdout.log' -RedirectStandardError '$HomeLiteral/web.stderr.log' | Out-Null
    Start-Sleep -Seconds 2
}
Start-Process `$WebUrl
"@ | Set-Content -LiteralPath (Join-Path $BotHome 'open-web.ps1') -Encoding utf8
$ShortcutShell = New-Object -ComObject WScript.Shell
$Shortcut = $ShortcutShell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'AZ03 MT5 dashboard.lnk'))
$Shortcut.TargetPath = 'powershell.exe'
$Shortcut.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $BotHome 'open-web.ps1')`""
$Shortcut.WorkingDirectory = $BotWorkspace
$Shortcut.WindowStyle = 7
$Shortcut.Description = 'AZ03 local dashboard: bot control, orders and logs'
$Shortcut.Save()
Write-Output 'Desktop AZ03 MT5 dashboard installed. Bot trading process unchanged.'
