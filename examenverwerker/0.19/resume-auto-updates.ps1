# Hervat automatische programmaupdates na een beoordeelde rollback.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$updater = Join-Path $PSScriptRoot "examenverwerker\auto_update.py"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    Write-Host "De lokale Python-omgeving is niet gevonden."
    exit 1
}
if (-not (Test-Path -LiteralPath $updater -PathType Leaf)) {
    Write-Host "De automatische updater ontbreekt."
    exit 1
}

& $python $updater --resume-auto-updates
if ($LASTEXITCODE -ne 0) {
    Write-Host "Automatische updates konden niet worden hervat."
    exit $LASTEXITCODE
}
Write-Host "Automatische updates worden bij de volgende start hervat."
