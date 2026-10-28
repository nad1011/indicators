<#
.SYNOPSIS
Provision local native service credentials; never activates service or sends HTTP.
.DESCRIPTION
Token is securely prompted, with no CLI token, output or terminal Inputs.
Native MQL5 requires owner-only ACL plaintext. Re-enter protected credentials
locally; DPAPI ciphertext cannot be used without native decryption support.
Home must be the existing bound Common Files AZ03-Native/<binding SHA256>.
MT5 Tools > Options > Expert Advisors > Allow WebRequest must list exact URLs:
https://api.telegram.org and, after S3, https://nfs.faireconomy.media,
https://www.cloudflare.com and https://www.google.com. This script edits no
terminal settings. S2/S3 remain required before service use.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)][Alias('Home')][string]$ServiceHome,
  [Parameter(Mandatory=$true)][string]$Server,
  [Parameter(Mandatory=$true)][string]$Login,
  [Parameter(Mandatory=$true)][string]$Symbol,
  [Parameter(Mandatory=$true)][string]$Magic,
  [Parameter(Mandatory=$true)][string]$BotUsername,
  [Parameter(Mandatory=$true)][string]$ChatRef
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
function Assert-ServiceNoReparse([string]$Target) {
    $cursor=[IO.Path]::GetFullPath($Target)
    while ($cursor) {
        if ((Test-Path -LiteralPath $cursor) -and
            ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Credential paths must not contain reparse points'
        }
        $cursor=[IO.Path]::GetDirectoryName($cursor)
    }
}
foreach ($value in @($Server,$Login,$Symbol,$Magic,$BotUsername,$ChatRef)) {
    if ([string]::IsNullOrWhiteSpace($value) -or $value -match '[\x00-\x1f=]') { throw 'Invalid credential metadata' }
}
if ($Login -notmatch '^\d+$' -or $Magic -notmatch '^\d+$') { throw 'String decimal login/magic required' }
$encoding=[Text.UTF8Encoding]::new($false,$true)
$stream=[IO.MemoryStream]::new()
try {
    foreach ($value in @($Server,$Login,$Symbol,$Magic)) {
        $bytes=$encoding.GetBytes($value)
        $length=[BitConverter]::GetBytes([int]$bytes.Length)
        $stream.Write($length,0,4); $stream.Write($bytes,0,$bytes.Length)
    }
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $digest=[BitConverter]::ToString($sha.ComputeHash($stream.ToArray())).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
} finally { $stream.Dispose() }
$commonRoot=Join-Path $env:APPDATA 'MetaQuotes\Terminal\Common\Files\AZ03-Native'
$expected=[IO.Path]::GetFullPath((Join-Path $commonRoot $digest))
$directory=[IO.Path]::GetFullPath($ServiceHome).TrimEnd('\','/')
if ($directory -ne $expected -or -not (Test-Path -LiteralPath $directory -PathType Container)) {
    throw 'Home must be the existing exact bound Common Files namespace'
}
Assert-ServiceNoReparse $directory
$path=Join-Path $directory 'az03-services.credentials'
Assert-ServiceNoReparse $path
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=[Security.AccessControl.FileSecurity]::new()
$acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','Allow'))
$tempPath=Join-Path $directory ([Guid]::NewGuid().ToString('N')+'.credentials.tmp')
$secure=$null; $bstr=[IntPtr]::Zero; $plain=$null; $payload=$null; $file=$null
try {
    # Apply ACL at creation and retain the exclusive handle until bytes are flushed.
    $file=[IO.FileStream]::new($tempPath,[IO.FileMode]::CreateNew,
        [Security.AccessControl.FileSystemRights]::FullControl,[IO.FileShare]::None,
        4096,[IO.FileOptions]::None,$acl)
    $actual=Get-Acl -LiteralPath $tempPath
    if (-not $actual.AreAccessRulesProtected -or $actual.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value -or
        @($actual.Access).Count -ne 1 -or $actual.Access[0].IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) {
        throw 'Owner-only credential ACL verification failed'
    }
    $secure=Read-Host -Prompt 'Telegram bot token' -AsSecureString
    $bstr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    $plain=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    if ($plain -cnotmatch '^\d+:[A-Za-z0-9_-]+$') { throw 'Invalid token encoding; re-enter native token locally' }
    $text="server=$Server`nlogin=$Login`nsymbol=$Symbol`nmagic=$Magic`nbot_username=$BotUsername`nchat_ref=$ChatRef`ntoken=$plain`n"
    $payload=$encoding.GetBytes($text)
    if ($payload.Length -gt 16384) { throw 'Credential set exceeds native loader limit' }
    $file.Write($payload,0,$payload.Length); $file.Flush($true)
    $file.Dispose(); $file=$null
    Assert-ServiceNoReparse $path
    if (Test-Path -LiteralPath $path) {
        # File.Replace preserves destination ACL on Windows. Restrict before replace.
        Set-Acl -LiteralPath $path -AclObject $acl
        [IO.File]::Replace($tempPath,$path,$null)
    } else { [IO.File]::Move($tempPath,$path) }
    Write-Output 'Native credentials configured with owner-only ACL. Service remains inactive.'
} catch {
    throw 'Local native credential provisioning failed; previous delivery state was not modified'
} finally {
    if ($file) { $file.Dispose() }
    if ($bstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr) }
    if ($payload) { [Array]::Clear($payload,0,$payload.Length) }
    $plain=$null; $text=$null
    if ($secure) { $secure.Dispose() }
    if (Test-Path -LiteralPath $tempPath) { Remove-Item -LiteralPath $tempPath -Force }
}
