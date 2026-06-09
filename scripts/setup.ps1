$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$python = Join-Path $root ".venv\Scripts\python.exe"

& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

Write-Host ""
Write-Host "Setup complete."
Write-Host "Next:"
Write-Host "1. ollama pull llama3"
Write-Host "2. .\scripts\run_local.ps1"

