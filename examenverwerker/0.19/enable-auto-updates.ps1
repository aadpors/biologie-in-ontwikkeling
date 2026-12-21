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
$Branch = if ($env:EXAMENVERWERKER_UPDATE_BRANCH) { $env:EXAMENVERWERKER_UPDATE_BRANCH } else { 'main' }
if ($Branch.Length -lt 1 -or $Branch.Length -gt 120 -or
    $Branch -match '[^A-Za-z0-9._/-]' -or
    $Branch.StartsWith('/')) {
    throw 'De updatebranch is ongeldig; automatische updates zijn niet aangepast.'
}
$BootstrapUrl = 'https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/' + $Branch + '/examenverwerker/0.19/examenverwerker/auto_update.py?cache=' + [guid]::NewGuid().ToString('N')
$UpdaterTemporary = Join-Path $UpdaterDirectory 'auto_update.bootstrap.tmp'
try {
    Invoke-WebRequest -Uri $BootstrapUrl -OutFile $UpdaterTemporary -TimeoutSec 35 -UseBasicParsing
    $UpdaterContent = Get-Content -LiteralPath $UpdaterTemporary -Raw -Encoding UTF8
    $ExpectedUpdaterLine = 'BRANCH = os.environ.get("EXAMENVERWERKER_UPDATE_BRANCH", "main")'
    if ($UpdaterContent.IndexOf($ExpectedUpdaterLine, [System.StringComparison]::Ordinal) -lt 0 -or
        $UpdaterContent -notmatch '_VERSION_PATTERN\s*=\s*re\.compile' -or
        $UpdaterContent -notmatch '"static", "templates", "tools"') {
        throw 'De opgehaalde updater gebruikt niet de veilige main-default met expliciete branchoverride of mist versie-/templatecontroles.'
    }
    Move-Item -LiteralPath $UpdaterTemporary -Destination $Updater -Force
}
catch {
    Remove-Item -LiteralPath $UpdaterTemporary -Force -ErrorAction SilentlyContinue
    throw "De veilige 0.21-updatevoorziening kon niet worden geïnstalleerd: $($_.Exception.Message)"
}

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
if (-not (Select-String -Path $StartScript -Pattern 'EXAMENVERWERKER_UPDATE_BRANCH' -Quiet) -or
    -not (Select-String -Path $StartScript -Pattern 'auto_update\.bootstrap\.tmp' -Quiet)) {
    throw 'start.bat gebruikt niet de beveiligde updatebranch-instelling. Controleer de installatie voordat automatische updates worden hervat.'
}
Write-Host 'Activering voltooid. Start de Examenverwerker voortaan zoals gebruikelijk met start.bat.'
 -or $Branch.StartsWith('/')) {
    throw 'De updatebranch is ongeldig; automatische updates zijn niet aangepast.'
}
$BootstrapUrl = 'https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/' + $Branch + '/examenverwerker/0.19/examenverwerker/auto_update.py?cache=' + [guid]::NewGuid().ToString('N')
$UpdaterTemporary = Join-Path $UpdaterDirectory 'auto_update.bootstrap.tmp'
try {
    Invoke-WebRequest -Uri $BootstrapUrl -OutFile $UpdaterTemporary -TimeoutSec 35 -UseBasicParsing
    $UpdaterContent = Get-Content -LiteralPath $UpdaterTemporary -Raw -Encoding UTF8
    $ExpectedBranch = 'BRANCH = "' + $Branch + '"'
    if ($UpdaterContent.IndexOf($ExpectedBranch, [System.StringComparison]::Ordinal) -lt 0 -or
        $UpdaterContent -notmatch '_VERSION_PATTERN\s*=\s*re\.compile' -or
        $UpdaterContent -notmatch '"static", "templates", "tools"') {
        throw 'De opgehaalde updater hoort niet bij de verwachte 0.21-release of mist versie-/templatecontroles.'
    }
    Move-Item -LiteralPath $UpdaterTemporary -Destination $Updater -Force
}
catch {
    Remove-Item -LiteralPath $UpdaterTemporary -Force -ErrorAction SilentlyContinue
    throw "De veilige 0.21-updatevoorziening kon niet worden geïnstalleerd: $($_.Exception.Message)"
}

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
if (-not (Select-String -Path $StartScript -Pattern ([regex]::Escape($Branch)) -Quiet) -or
    -not (Select-String -Path $StartScript -Pattern 'auto_update\.bootstrap\.tmp' -Quiet)) {
    throw 'De updater kon start.bat niet aan de gecontroleerde 0.21-releasebranch koppelen. Controleer de internetverbinding en voer dit script later opnieuw uit.'
}
Write-Host 'Activering voltooid. Start de Examenverwerker voortaan zoals gebruikelijk met start.bat.'
