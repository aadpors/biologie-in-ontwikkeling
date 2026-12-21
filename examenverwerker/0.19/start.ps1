# Zelfstandige Windows-startprocedure voor Examenverwerker.
# Start de geïntegreerde Examenverwerker op Windows.
# Python 3.12 wordt bewust gekozen omdat de lokale OCR-engine ONNX Runtime
# nodig heeft en daarvoor op Windows stabiele Python 3.12-wheels beschikbaar
# zijn. Zo voorkomt dit script incompatibele Python-versies op de PATH.

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

# Gebruik de Windows Python Launcher om niet per ongeluk een andere
# Python-versie te kiezen die toevallig als eerste op de PATH staat.
$Launcher = Get-Command py -ErrorAction SilentlyContinue
if (-not $Launcher) {
    throw "De Windows Python Launcher (py) is niet gevonden. Installeer Python 3.12 via https://www.python.org/downloads/ en vink 'Python Launcher' aan."
}

# Installeer de runtime met de moderne Python-installatiemanager wanneer
# de launcher 3.12 nog niet kan vinden. Dit voorkomt dat gebruikers zelf
# eerst een aparte installer moeten downloaden en configureren.
& py -3.12 --version *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Python 3.12 is nog niet geïnstalleerd. Installatie starten…'
    & py install 3.12
    if ($LASTEXITCODE -ne 0) {
        throw 'Python 3.12 kon niet automatisch worden geïnstalleerd. Voer handmatig "py install 3.12" uit en start daarna opnieuw.'
    }
}

# Verifieer dat de runtime na installatie daadwerkelijk vindbaar is.
& py -3.12 --version
if ($LASTEXITCODE -ne 0) {
    throw 'Python 3.12 is na installatie niet beschikbaar via de launcher. Voer "py install 3.12" handmatig uit en start opnieuw.'
}

# Haal vóór iedere updatecontrole de actuele updater op van main.
# In CI kan EXAMENVERWERKER_UPDATE_BRANCH tijdelijk naar de kandidaatbranch wijzen.
# Ook bestaande installaties moeten eerst de nieuwe bootstrap krijgen; een oude
# auto_update.py kan nog naar main wijzen en de programmaversie terugzetten.
# Download naar een tijdelijk bestand en vervang pas na een geslaagde download.
$Updater = Join-Path $PSScriptRoot 'examenverwerker\auto_update.py'
$UpdaterTemporary = Join-Path $PSScriptRoot 'examenverwerker\auto_update.bootstrap.tmp'
$UpdaterReady = $false
try {
    $UpdaterDirectory = Split-Path $Updater -Parent
    New-Item -ItemType Directory -Force -Path $UpdaterDirectory | Out-Null
    $UpdateBranch = if ($env:EXAMENVERWERKER_UPDATE_BRANCH) { $env:EXAMENVERWERKER_UPDATE_BRANCH } else { 'main' }
    if ($UpdateBranch.Length -lt 1 -or $UpdateBranch.Length -gt 120 -or
        $UpdateBranch -match '[^A-Za-z0-9._/-]' -or
        $UpdateBranch.StartsWith('/')) {
        throw 'De updatebranch is ongeldig; de bestaande programmaversie blijft behouden.'
    }
    Invoke-WebRequest -Uri $UpdaterUrl -OutFile $UpdaterTemporary -TimeoutSec 20 -UseBasicParsing
    Move-Item -LiteralPath $UpdaterTemporary -Destination $Updater -Force
    $UpdaterReady = $true
}
catch {
    Remove-Item -LiteralPath $UpdaterTemporary -Force -ErrorAction SilentlyContinue
    Write-Host "Automatische update overgeslagen; de bestaande programmaversie blijft behouden. $($_.Exception.Message)"
}
if ($UpdaterReady) {
    Write-Host 'Controleren op programmupdates…'
    $ExistingAppPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (Test-Path $ExistingAppPython) {
        & $ExistingAppPython $Updater
    }
    else {
        & py -3.12 $Updater
    }
}
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

# Een bestaande virtuele omgeving kan met een nieuwere, incompatibele
# Python-versie zijn aangemaakt. Verwijder in dat geval uitsluitend .venv;
# de examendatabase en alle bronbestanden staan buiten deze omgeving.
if (Test-Path $Python) {
    & $Python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)"
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Bestaande Python-omgeving is niet compatibel; omgeving opnieuw aanmaken…'
        Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    }
}

if (-not (Test-Path $Python)) {
    Write-Host 'Python 3.12-omgeving aanmaken…'
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        throw 'De virtuele Python 3.12-omgeving kon niet worden aangemaakt.'
    }
}

# Werk pip bij en installeer alle applicatieafhankelijkheden in de
# gecontroleerde Python 3.12-omgeving.
Write-Host 'Benodigde Python-pakketten controleren…'
# Herstel pip eerst vanuit ensurepip: een venv kan een pip-package bevatten
# zonder pip.__main__, waardoor de normale pip-opdracht niet uitvoerbaar is.
& $Python -m ensurepip --upgrade
if ($LASTEXITCODE -ne 0) {
    Write-Host 'pip-bootstrap mislukt; de lokale .venv wordt opnieuw aangemaakt…'
    Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python-omgeving opnieuw aanmaken is mislukt.' }
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $Python -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw 'pip kon ook na opnieuw aanmaken niet worden hersteld.' }
}
# Test of pip daadwerkelijk uitvoerbaar is, niet alleen als pakket geregistreerd.
& $Python -m pip --version
if ($LASTEXITCODE -ne 0) {
    Write-Host 'pip is beschadigd; de lokale .venv wordt opnieuw aangemaakt…'
    Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python-omgeving opnieuw aanmaken is mislukt.' }
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $Python -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw 'pip kon na opnieuw aanmaken niet worden geinitialiseerd.' }
    & $Python -m pip --version
    if ($LASTEXITCODE -ne 0) { throw 'pip werkt ook in de nieuwe omgeving niet.' }
}
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw 'pip kon niet worden bijgewerkt.'
}
& $Python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw 'De benodigde Python-pakketten konden niet worden geïnstalleerd.'
}

# Curriculumrubricering wordt na publicatie buiten deze lokale werkruimte uitgevoerd.
# De normale starter installeert of start daarom geen Ollama-model.

# Kies dezelfde vrije-poortstrategie als start.bat. We beëindigen nooit
# automatisch een bestaand proces: dat kan een andere examenverwerker zijn.
$Port = $null
for ($CandidatePort = 8000; $CandidatePort -le 8010; $CandidatePort++) {
    $Listener = $null
    try {
        $Listener = [System.Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $CandidatePort)
        $Listener.Start()
        $Port = $CandidatePort
        break
    }
    catch {
        # De poort is bezet; probeer de volgende zonder het proces te storen.
    }
    finally {
        if ($Listener) { $Listener.Stop() }
    }
}
if (-not $Port) {
    throw 'Geen vrije lokale poort gevonden tussen 8000 en 8010. Sluit een oude lokale Examenverwerker of kies een andere poort.'
}

Write-Host ''
Write-Host "Examenverwerker initialiseren op http://127.0.0.1:$Port"
Write-Host 'De webpagina opent zodra de server volledig gereed is.'
Write-Host 'De server sluit automatisch wanneer het laatste browsertabblad wordt gesloten.'
Write-Host 'Ctrl+C blijft beschikbaar als noodstop.'
& $Python -m examenverwerker.launcher --host 127.0.0.1 --port $Port
 -or $UpdateBranch.StartsWith('/')) {
        throw 'De updatebranch is ongeldig; de bestaande programmaversie blijft behouden.'
    }
    $UpdaterUrl = 'https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/' + $UpdateBranch + '/examenverwerker/0.19/examenverwerker/auto_update.py'
    Invoke-WebRequest -Uri $UpdaterUrl -OutFile $UpdaterTemporary -TimeoutSec 20 -UseBasicParsing
    Move-Item -LiteralPath $UpdaterTemporary -Destination $Updater -Force
    $UpdaterReady = $true
}
catch {
    Remove-Item -LiteralPath $UpdaterTemporary -Force -ErrorAction SilentlyContinue
    Write-Host "Automatische update overgeslagen; de bestaande programmaversie blijft behouden. $($_.Exception.Message)"
}
if ($UpdaterReady) {
    Write-Host 'Controleren op programmupdates…'
    $ExistingAppPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (Test-Path $ExistingAppPython) {
        & $ExistingAppPython $Updater
    }
    else {
        & py -3.12 $Updater
    }
}
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

# Een bestaande virtuele omgeving kan met een nieuwere, incompatibele
# Python-versie zijn aangemaakt. Verwijder in dat geval uitsluitend .venv;
# de examendatabase en alle bronbestanden staan buiten deze omgeving.
if (Test-Path $Python) {
    & $Python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)"
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Bestaande Python-omgeving is niet compatibel; omgeving opnieuw aanmaken…'
        Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    }
}

if (-not (Test-Path $Python)) {
    Write-Host 'Python 3.12-omgeving aanmaken…'
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        throw 'De virtuele Python 3.12-omgeving kon niet worden aangemaakt.'
    }
}

# Werk pip bij en installeer alle applicatieafhankelijkheden in de
# gecontroleerde Python 3.12-omgeving.
Write-Host 'Benodigde Python-pakketten controleren…'
# Herstel pip eerst vanuit ensurepip: een venv kan een pip-package bevatten
# zonder pip.__main__, waardoor de normale pip-opdracht niet uitvoerbaar is.
& $Python -m ensurepip --upgrade
if ($LASTEXITCODE -ne 0) {
    Write-Host 'pip-bootstrap mislukt; de lokale .venv wordt opnieuw aangemaakt…'
    Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python-omgeving opnieuw aanmaken is mislukt.' }
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $Python -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw 'pip kon ook na opnieuw aanmaken niet worden hersteld.' }
}
# Test of pip daadwerkelijk uitvoerbaar is, niet alleen als pakket geregistreerd.
& $Python -m pip --version
if ($LASTEXITCODE -ne 0) {
    Write-Host 'pip is beschadigd; de lokale .venv wordt opnieuw aangemaakt…'
    Remove-Item -Recurse -Force (Join-Path $PSScriptRoot '.venv')
    & py -3.12 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python-omgeving opnieuw aanmaken is mislukt.' }
    $Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $Python -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw 'pip kon na opnieuw aanmaken niet worden geinitialiseerd.' }
    & $Python -m pip --version
    if ($LASTEXITCODE -ne 0) { throw 'pip werkt ook in de nieuwe omgeving niet.' }
}
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw 'pip kon niet worden bijgewerkt.'
}
& $Python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw 'De benodigde Python-pakketten konden niet worden geïnstalleerd.'
}

# Curriculumrubricering wordt na publicatie buiten deze lokale werkruimte uitgevoerd.
# De normale starter installeert of start daarom geen Ollama-model.

# Kies dezelfde vrije-poortstrategie als start.bat. We beëindigen nooit
# automatisch een bestaand proces: dat kan een andere examenverwerker zijn.
$Port = $null
for ($CandidatePort = 8000; $CandidatePort -le 8010; $CandidatePort++) {
    $Listener = $null
    try {
        $Listener = [System.Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $CandidatePort)
        $Listener.Start()
        $Port = $CandidatePort
        break
    }
    catch {
        # De poort is bezet; probeer de volgende zonder het proces te storen.
    }
    finally {
        if ($Listener) { $Listener.Stop() }
    }
}
if (-not $Port) {
    throw 'Geen vrije lokale poort gevonden tussen 8000 en 8010. Sluit een oude lokale Examenverwerker of kies een andere poort.'
}

Write-Host ''
Write-Host "Examenverwerker initialiseren op http://127.0.0.1:$Port"
Write-Host 'De webpagina opent zodra de server volledig gereed is.'
Write-Host 'De server sluit automatisch wanneer het laatste browsertabblad wordt gesloten.'
Write-Host 'Ctrl+C blijft beschikbaar als noodstop.'
& $Python -m examenverwerker.launcher --host 127.0.0.1 --port $Port
