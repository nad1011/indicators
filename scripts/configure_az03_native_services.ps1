<#
.SYNOPSIS
  Provision AZ03 native service credentials locally (S1).
.DESCRIPTION
  Writes a credential file under the bound Common Files home with an
  owner-only ACL. The token is NEVER accepted as a CLI argument and is
  NEVER echoed to the console: it is read as a SecureString and stored
  with Windows DPAPI (ConvertFrom-SecureString, local user scope).
  Existing DPAPI ciphertext is never copied as plaintext.
  Parameters: -Home (bound Common Files home), -Server, -Login,
  -Symbol, -Magic, -BotUsername, -ChatRef. No token parameter exists
  by design. Documented MT5 URL allowlist: api.telegram.org and
  nfs.faireconomy.media must be added in Tools > Options > Expert
  Advisors > Allow WebRequest for listed URL, by the user, before the
  service program runs.
#>
param(
  [Parameter(Mandatory=$true)][string]$Home,
  [Parameter(Mandatory=$true)][string]$Server,
  [Parameter(Mandatory=$true)][string]$Login,
  [Parameter(Mandatory=$true)][string]$Symbol,
  [Parameter(Mandatory=$true)][string]$Magic,
  [Parameter(Mandatory=$true)][string]$BotUsername,
  [Parameter(Mandatory=$true)][string]$ChatRef
)
$ErrorActionPreference = 'Stop'
$secure = Read-Host -Prompt 'Telegram bot token (hidden, never echoed)' -AsSecureString
$protected = ConvertFrom-SecureString -SecureString $secure
$lines = @(
  "server=$Server", "login=$Login", "symbol=$Symbol", "magic=$Magic",
  "bot_username=$BotUsername", "chat_ref=$ChatRef", "token=dpapi:$protected"
)
$path = Join-Path $Home 'az03-services.credentials'
$lines | Set-Content -Path $path -Encoding UTF8
icacls $path /inheritance:r /grant:r "$env:USERNAME:(R,W)" | Out-Null
Write-Host 'Credential file written with owner-only ACL. Token was not printed.'
