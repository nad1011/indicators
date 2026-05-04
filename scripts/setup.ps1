param(
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"

if (-not $Python) {
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "py",
        "python"
    )

    foreach ($candidate in $candidates) {
        try {
            & $candidate --version *> $null
            if ($LASTEXITCODE -eq 0) {
                $Python = $candidate
                break
            }
        }
        catch {
            continue
        }
    }
}

if (-not $Python) {
    throw "Python was not found. Install Python 3.12 or pass -Python C:\Path\To\python.exe"
}

New-Item -ItemType Directory -Force .pip-tmp | Out-Null
$env:TEMP = (Resolve-Path .pip-tmp).Path
$env:TMP = $env:TEMP

if (-not (Test-Path ".venv")) {
    & $Python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
& .\.venv\Scripts\python.exe -m ipykernel install --user --name trading-indicators --display-name "Python (trading-indicators)"

Write-Host "Setup complete. Activate with: .\.venv\Scripts\Activate.ps1"
