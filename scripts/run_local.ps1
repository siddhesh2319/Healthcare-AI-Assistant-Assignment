param(
    [switch]$SkipIngest
)

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found. Run .\scripts\setup.ps1 first."
    exit 1
}

if (-not $SkipIngest) {
    & $python ingest.py
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

& $python -m uvicorn app.main:app --reload

