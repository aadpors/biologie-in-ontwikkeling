# Gerichte herstelactie voor een bestaande Examenverwerker-installatie.
#
# Plaats dit bestand in de map tools van de bestaande 0.19-installatie en
# voer het uit nadat de Examenverwerker volledig is afgesloten.
# Het script vervangt eerst alleen de updater-bootstrap met een gecontroleerde
# kopie van de vaste ontwikkelbranch. Daarna voert die updater de normale,
# transactionele programmaupdate uit.
#
# De gedeelde data-, synced-data-, test-data- en .venv-mappen worden door de
# updater expliciet uitgesloten. Dit script verwijdert of migreert geen data.

$ErrorActionPreference = 'Stop'

$branch = 'bouw/examenverwerker-0.19-voorzichtig'
$repository = 'aadpors/biologie-in-ontwikkeling'
$appRoot = Split-Path -Parent $PSScriptRoot

$requiredPaths = @(
    'start.bat',
    'examenverwerker\main.py',
    'examenverwerker\__init__.py',
    'templates\index.html',
    'static\app.js'
)
foreach ($relativePath in $requiredPaths) {
    $candidate = Join-Path $appRoot $relativePath
    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
        throw "Dit lijkt niet de hoofdmap van Examenverwerker 0.19. Ontbrekend bestand: $relativePath. Er zijn geen bestanden gewijzigd."
    }
}

# Een expliciete rollbackpauze is een bewuste gebruikerskeuze. Niet omzeilen.
$statePath = Join-Path $appRoot '.auto-update-state.json'
if (Test-Path -LiteralPath $statePath -PathType Leaf) {
    try {
        $state = Get-Content -LiteralPath $statePath -Raw -Encoding UTF8 | ConvertFrom-Json
    }
    catch {
        throw 'De lokale update-status is niet leesbaar. Er zijn geen bestanden gewijzigd; laat deze status eerst controleren.'
    }
    if ($state.rollback_pin) {
        throw "Automatische updates zijn gepauzeerd na een rollback naar $($state.rollback_pin). Dit herstel overschrijft die bewuste pauze niet."
    }
}

$updaterPath = Join-Path $appRoot 'examenverwerker\auto_update.py'
$bootstrapUrl = "https://raw.githubusercontent.com/$repository/$branch/examenverwerker/0.19/examenverwerker/auto_update.py"

# Download eerst naar een tijdelijk bestand. Controleer de inhoud vóórdat
# de bestaande updater wordt aangeraakt.
$tempUpdater = Join-Path $env:TEMP ("examenverwerker-auto_update-" + [guid]::NewGuid().ToString('N') + '.py')
try {
    Write-Host "Gecontroleerde updater ophalen van branch $branch ..."
    $downloadUrl = $bootstrapUrl + '?cache=' + [guid]::NewGuid().ToString('N')
    Invoke-WebRequest -Uri $downloadUrl -OutFile $tempUpdater -TimeoutSec 45 -UseBasicParsing

    $downloadedUpdater = Get-Content -LiteralPath $tempUpdater -Raw -Encoding UTF8
    $expectedBranchLine = 'BRANCH = "' + $branch + '"'
    if ($downloadedUpdater.Length -lt 10000 -or
        $downloadedUpdater.IndexOf($expectedBranchLine, [StringComparison]::Ordinal) -lt 0 -or
        $downloadedUpdater -notmatch '"static", "templates", "tools"') {
        throw 'De opgehaalde updater heeft niet de verwachte branch- en template-ondersteuning. De bestaande installatie is niet gewijzigd.'
    }

    # Bewaar de huidige updater en template buiten de programmamappen.
    # Dit is uitsluitend een extra terugvalkopie; de normale updater maakt
    # daarnaast zijn eigen rollbackset voor programmabestanden.
    $backupStamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backupRoot = Join-Path $env:LOCALAPPDATA "Examenverwerker\repair-backups\$backupStamp"
    New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
    if (Test-Path -LiteralPath $updaterPath -PathType Leaf) {
        Copy-Item -LiteralPath $updaterPath -Destination (Join-Path $backupRoot 'auto_update.py.before')
    }
    Copy-Item -LiteralPath (Join-Path $appRoot 'templates\index.html') -Destination (Join-Path $backupRoot 'index.html.before')

    # Vervang uitsluitend de bootstrap-updater. De normale updater controleert
    # vervolgens alle programmabestanden op Git-blobhash en voert updates
    # transactioneel uit. De data-map valt buiten zijn beheer.
    Copy-Item -LiteralPath $tempUpdater -Destination $updaterPath -Force

    $venvPython = Join-Path $appRoot '.venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
        Write-Host 'De bijgewerkte updater uitvoeren met de bestaande applicatieomgeving...'
        & $venvPython $updaterPath
        $updateExitCode = $LASTEXITCODE
    }
    else {
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if (-not $launcher) {
            throw 'Python Launcher (py) ontbreekt. De bootstrap is bijgewerkt, maar de programmaupdate kon niet starten.'
        }
        Write-Host 'De bijgewerkte updater uitvoeren met Python 3.12...'
        & py -3.12 $updaterPath
        $updateExitCode = $LASTEXITCODE
    }
    if ($updateExitCode -ne 0) {
        throw "De programmaupdater stopte met exitcode $updateExitCode. Controleer de melding hierboven. De updater heeft zijn eigen rollbackbeveiliging."
    }

    # Controleer de bestanden die voor dit probleem doorslaggevend zijn.
    $versionSource = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\__init__.py') -Raw -Encoding UTF8
    $template = Get-Content -LiteralPath (Join-Path $appRoot 'templates\index.html') -Raw -Encoding UTF8
    $updater = Get-Content -LiteralPath $updaterPath -Raw -Encoding UTF8

    if ($versionSource -notmatch '__version__\s*=\s*"0\.19\.23"') {
        throw 'De lokale programmaversie is na de update niet 0.19.23. Er is geen succes gemeld; bekijk de updatermelding.'
    }
    if ($template -notmatch 'id="runLearningAnalysis"' -or
        $template -notmatch 'Analyseer handelingen en verbeter programma') {
        throw 'De lokale HTML-template bevat de analyseknop nog niet. Er is geen succes gemeld.'
    }
    if ($updater -notmatch '"static", "templates", "tools"') {
        throw 'De lokale updater bevat de template-whitelist nog niet. Er is geen succes gemeld.'
    }

    Write-Host ''
    Write-Host 'HERSTEL GESLAAGD' -ForegroundColor Green
    Write-Host 'Versie: 0.19.23'
    Write-Host 'De analyseknop staat in templates/index.html en toekomstige updates nemen templates mee.'
    Write-Host "Terugvalkopieën: $backupRoot"
    Write-Host 'Start nu start.bat opnieuw. De examenbibliotheek en de examendata zijn niet aangepast.'
}
finally {
    Remove-Item -LiteralPath $tempUpdater -Force -ErrorAction SilentlyContinue
}
