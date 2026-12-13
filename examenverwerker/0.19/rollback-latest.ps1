# Zet de vorige programmaversie terug. Sluit de Examenverwerker eerst volledig af.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$updater = Join-Path $PSScriptRoot "examenverwerker\auto_update.py"

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    Write-Host "De lokale Python-omgeving is niet gevonden. Start de Examenverwerker eerst een keer."
    exit 1
}
if (-not (Test-Path -LiteralPath $updater -PathType Leaf)) {
    Write-Host "De automatische updater ontbreekt; er kan niet veilig worden teruggezet."
    exit 1
}

& $python $updater --rollback-latest
if ($LASTEXITCODE -ne 0) {
    Write-Host "Rollback is niet uitgevoerd. De huidige programmaversie is behouden."
    exit $LASTEXITCODE
}
Write-Host "De vorige programmaversie is teruggezet. Automatische updates zijn tijdelijk gepauzeerd."
Write-Host "Start de Examenverwerker opnieuw om de teruggezette versie te gebruiken."
