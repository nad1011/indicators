# Preview: .\scripts\clean_generated_files.ps1
# Delete only the listed generated files: .\scripts\clean_generated_files.ps1 -Apply
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Apply)

$ErrorActionPreference = 'Stop'
$CleanupRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$CleanupTargets = @()
foreach ($CleanupRelative in @('.pytest_cache', '.ruff_cache', 'build', '.tmp\commit-wheel', '.tmp\az03-pine-validation\node_modules')) {
    $CleanupCandidate = Join-Path $CleanupRoot $CleanupRelative
    if (Test-Path -LiteralPath $CleanupCandidate) {
        $CleanupTargets += Get-Item -Force -LiteralPath $CleanupCandidate
    }
}
foreach ($CleanupParent in @('src', 'scripts', 'tests', '.tmp')) {
    $CleanupTargets += Get-ChildItem -LiteralPath (Join-Path $CleanupRoot $CleanupParent) -Directory -Filter '__pycache__' -Recurse -Force
}

# Validate every target before deleting any. Source, research evidence, the
# virtual environment and external live bot state are never cleanup targets.
foreach ($CleanupItem in ($CleanupTargets | Sort-Object -Property FullName -Unique)) {
    $CleanupResolved = (Resolve-Path -LiteralPath $CleanupItem.FullName).Path
    if (-not $CleanupResolved.StartsWith($CleanupRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Cleanup target outside workspace'
    }
    $CleanupEntries = @($CleanupItem) + @(Get-ChildItem -LiteralPath $CleanupResolved -Recurse -Force)
    if ($CleanupEntries | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }) {
        throw 'Cleanup refuses reparse points'
    }
    $CleanupTracked = @(git -C $CleanupRoot ls-files -- $CleanupResolved)
    if ($LASTEXITCODE -ne 0 -or $CleanupTracked.Count -gt 0) {
        throw 'Cleanup refuses tracked files or an unverifiable Git status'
    }
}
foreach ($CleanupItem in ($CleanupTargets | Sort-Object -Property FullName -Unique)) {
    if (-not $Apply) {
        Write-Output "Preview: $($CleanupItem.FullName)"
    } elseif ($PSCmdlet.ShouldProcess($CleanupItem.FullName, 'Remove generated cache')) {
        Remove-Item -LiteralPath $CleanupItem.FullName -Recurse -Force
    }
}
if (-not $Apply) { Write-Output 'Preview only. Use -Apply to delete these generated files.' }
