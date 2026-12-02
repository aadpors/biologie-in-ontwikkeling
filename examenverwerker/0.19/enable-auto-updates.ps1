# Eenmalige activering van automatische updates voor een bestaande installatie.
# Plaats dit bestand in dezelfde map als start.bat en voer het één keer uit.
# Daarna verzorgt start.bat de updates automatisch vóór iedere start.

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

# De bestaande Examenverwerker gebruikt Python 3.12. De updater zelf heeft
# uitsluitend standaardbibliotheken nodig en draait dus buiten de .venv.
$Launcher = Get-Command py -ErrorAction SilentlyContinue
if (-not $Launcher) {
    throw "De Windows Python Launcher (py) is niet gevonden. Start eerst de bestaande Examenverwerker en controleer de Python-installatie."
}
& py -3.12 --version
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.12 is niet beschikbaar. Installeer of herstel Python 3.12 voordat automatische updates worden geactiveerd."
}

# Download alleen het kleine bootstrapbestand. Het haalt vervolgens de
# overige programmabestanden rechtstreeks en gecontroleerd van GitHub op.
$UpdaterDirectory = Join-Path $PSScriptRoot 'examenverwerker'
New-Item -ItemType Directory -Force -Path $UpdaterDirectory | Out-Null
$Updater = Join-Path $UpdaterDirectory 'auto_update.py'
$Branch = 'bouw/examenverwerker-0.19-voorzichtig'
$ApiUrl = 'https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/contents/examenverwerker/0.19/examenverwerker/auto_update.py?ref=' + [uri]::EscapeDataString($Branch)
$Headers = @{ 'Accept' = 'application/vnd.github+json'; 'User-Agent' = 'Examenverwerker-Automatische-Update' }
$BootstrapUrl = 'https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/bouw/examenverwerker-0.19-voorzichtig/examenverwerker/0.19/examenverwerker/auto_update.py?cache=' + [guid]::NewGuid().ToString('N')
Invoke-WebRequest -Uri $BootstrapUrl -OutFile $Updater -TimeoutSec 35 -UseBasicParsing

Write-Host 'Automatische programmaupdates activeren...'
$AppPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (Test-Path $AppPython) {
    & $AppPython $Updater
}
else {
    & py -3.12 $Updater
}
if ($LASTEXITCODE -ne 0) {
    throw 'De automatische updater kon niet worden gestart.'
}

# Controleer dat de startprocedure daadwerkelijk is bijgewerkt. De updater
# laat de bestaande installatie bewust ongemoeid wanneer GitHub niet bereikbaar is.
$StartScript = Join-Path $PSScriptRoot 'start.bat'
if (-not (Select-String -Path $StartScript -Pattern 'Automatische updatevoorziening initialiseren' -Quiet)) {
    throw 'De updater kon start.bat niet bijwerken. Controleer de internetverbinding en voer dit script later opnieuw uit.'
}
Write-Host 'Activering voltooid. Start de Examenverwerker voortaan zoals gebruikelijk met start.bat.'
