# Gerichte herstelactie voor een bestaande Examenverwerker-installatie.
#
# Plaats dit bestand in de map tools van de bestaande 0.19-installatie en
# voer het uit nadat de Examenverwerker volledig is afgesloten.
# Dit script omzeilt de GitHub REST API en de mogelijk verouderde lokale updater:
# het downloadt de vereiste programmabestanden rechtstreeks via raw.githubusercontent.com,
# controleert ze, maakt terugvalkopieën en vervangt daarna alleen deze codebestanden.
#
# De gedeelde data-, synced-data-, test-data- en .venv-mappen worden niet benaderd.

$ErrorActionPreference = 'Stop'

$branch = if ($env:EXAMENVERWERKER_REPAIR_BRANCH) { $env:EXAMENVERWERKER_REPAIR_BRANCH } else { 'main' }
if ($branch -notmatch '^[A-Za-z0-9._/-]{1,120}$' -or $branch.StartsWith('/')) {
    throw 'De herstelbranch is ongeldig; er zijn geen bestanden gewijzigd.'
}
$repository = 'aadpors/biologie-in-ontwikkeling'
$appRoot = Split-Path -Parent $PSScriptRoot
$remotePrefix = 'examenverwerker/0.19/'

$programFiles = @(
    'templates/index.html',
    'static/app.js',
    'examenverwerker/main.py',
    'examenverwerker/question_analysis.py',
    'examenverwerker/learning.py',
    'examenverwerker/question_fragments.py',
    'examenverwerker/learning_diagnostics.py',
    'examenverwerker/visual_boundary_audit.py',
    'examenverwerker/auto_update.py',
    'examenverwerker/launcher.py',
    'examenverwerker/browser_sessions.py',
    'examenverwerker/__init__.py',
    'start.bat',
    'start.ps1'
)

# Controleer eerst of het script vanuit de hoofdmap van de juiste applicatie
# is geplaatst. Een verkeerd gekozen map veroorzaakt geen wijzigingen.
$requiredPaths = @(
    'start.bat',
    'examenverwerker\main.py',
    'examenverwerker\question_analysis.py',
    'examenverwerker\launcher.py',
    'examenverwerker\browser_sessions.py',
    'examenverwerker\question_fragments.py',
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

$stageRoot = Join-Path $env:TEMP ("examenverwerker-ui-repair-" + [guid]::NewGuid().ToString('N'))
$backupStamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRoot = Join-Path $env:LOCALAPPDATA "Examenverwerker\repair-backups\$backupStamp"
$appliedFiles = @()

try {
    New-Item -ItemType Directory -Force -Path $stageRoot | Out-Null
    Write-Host "Bestanden ophalen van $repository op branch $branch ..."
    Write-Host 'Deze herstelroute gebruikt rechtstreekse HTTPS-bestandsdownloads en niet de GitHub API.'

    # Download eerst alle bestanden naar een tijdelijke map. Er wordt nog
    # niets in de bestaande installatie gewijzigd.
    foreach ($relative in $programFiles) {
        $remotePath = $remotePrefix + $relative
        $encodedPath = $remotePath -replace '\\', '/'
        $url = "https://raw.githubusercontent.com/$repository/$branch/$encodedPath"
        $downloadUrl = $url + '?cache=' + [guid]::NewGuid().ToString('N')
        $stageFile = Join-Path $stageRoot ($relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar))
        $stageDirectory = Split-Path -Parent $stageFile
        New-Item -ItemType Directory -Force -Path $stageDirectory | Out-Null
        Invoke-WebRequest -Uri $downloadUrl -OutFile $stageFile -TimeoutSec 60 -UseBasicParsing
        if (-not (Test-Path -LiteralPath $stageFile -PathType Leaf) -or
            (Get-Item -LiteralPath $stageFile).Length -lt 20) {
            throw "Download of bestandsgrootte niet geldig voor $relative. Er zijn nog geen programmabestanden gewijzigd."
        }
        Write-Host "  gecontroleerd opgehaald: $relative"
    }

    # Valideer samenhang vóór de eerste wijziging.
    $stagedVersion = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\__init__.py') -Raw -Encoding UTF8
    $stagedTemplate = Get-Content -LiteralPath (Join-Path $stageRoot 'templates\index.html') -Raw -Encoding UTF8
    $stagedJavaScript = Get-Content -LiteralPath (Join-Path $stageRoot 'static\app.js') -Raw -Encoding UTF8
    $stagedBackend = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\main.py') -Raw -Encoding UTF8
    $stagedAnalysis = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\question_analysis.py') -Raw -Encoding UTF8
    $stagedLearning = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\learning.py') -Raw -Encoding UTF8
    $stagedUpdater = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\auto_update.py') -Raw -Encoding UTF8
    $stagedLauncher = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\launcher.py') -Raw -Encoding UTF8
    $stagedSessions = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\browser_sessions.py') -Raw -Encoding UTF8
    $stagedVisualAudit = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\visual_boundary_audit.py') -Raw -Encoding UTF8
    $stagedFragments = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\question_fragments.py') -Raw -Encoding UTF8

    if ($stagedVersion -notmatch '__version__\s*=\s*"0\.19\.38"') {
        throw 'De opgehaalde bestanden hebben niet allemaal de verwachte versie 0.19.39. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedAnalysis -notmatch 'def _is_numbered_classification_instruction' -or
        $stagedAnalysis -notmatch 'shared_suffix_patterns') {
        throw 'De vraaganalyse bevat niet de herkenning van meerledige gesloten classificatievragen. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLearning -notmatch 'def _exam_balanced_median') {
        throw 'De opgehaalde leerlaag bevat niet de gelijk gewogen grensoffsets. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLearning -notmatch 'def restore_question_context_overlaps') {
        throw 'De opgehaalde leerlaag bevat niet de beveiliging tegen overlap tussen vraag- en contextfragmenten. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLauncher -notmatch 'while not server\.started' -or
        $stagedLauncher -notmatch 'webbrowser\.open' -or
        $stagedSessions -notmatch 'class BrowserSessionRegistry') {
        throw 'De browser-start- en afsluitmodules ontbreken of zijn onvolledig. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedVisualAudit -notmatch 'def _visual_audit_input_signature' -or
        $stagedVisualAudit -notmatch 'previous_audit: dict\[str, Any\] \| None') {
        throw 'De visuele analyse bevat niet de cache voor ongewijzigde examens. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedBackend -notmatch 'previous_audit=previous_visual_audit' -or
        $stagedBackend -notmatch 'unchanged_documents_skipped') {
        throw 'De analysebackend gebruikt de incrementele grenscache niet. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedFragments -notmatch '_serialize_fragment_generation_by_destination' -or
        $stagedFragments -notmatch 'old_file\.unlink\(missing_ok=True\)') {
        throw 'De vraagfragmentgenerator bevat niet de verwachte bescherming tegen gelijktijdige regeneratie. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedTemplate -notmatch 'id="runLearningAnalysis"' -or
        $stagedTemplate -notmatch 'Analyseer en synchroniseer automatisch') {
        throw 'De opgehaalde HTML-template bevat de analyseknop niet. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedJavaScript -notmatch "api\('/api/learning/analyse'" -or
        $stagedBackend -notmatch '@app\.post\("/api/learning/analyse"\)') {
        throw 'De frontend en backend bevatten niet beide de analysefunctie. Er zijn geen programmabestanden gewijzigd.'
    }
    $expectedBranchLine = 'BRANCH = "' + $branch + '"'
    if ($stagedUpdater.IndexOf($expectedBranchLine, [System.StringComparison]::Ordinal) -lt 0 -or
        $stagedUpdater -notmatch '"static", "templates", "tools"') {
        throw 'De opgehaalde updater heeft niet de verwachte branch- en template-ondersteuning. Er zijn geen programmabestanden gewijzigd.'
    }

    # Bewaar alle bestaande doelbestanden buiten de installatie. De map met
    # examengegevens wordt niet gelezen, gekopieerd of gewijzigd.
    New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
    foreach ($relative in $programFiles) {
        $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
        $source = Join-Path $appRoot $localRelative
        $backup = Join-Path $backupRoot $localRelative
        $backupDirectory = Split-Path -Parent $backup
        New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            Copy-Item -LiteralPath $source -Destination $backup
        }
    }

    # Vervang de programmabestanden pas nadat alle downloads en controles
    # zijn geslaagd. Bij een schrijfprobleem worden reeds vervangen bestanden
    # vanuit de reservekopieën teruggezet.
    try {
        foreach ($relative in $programFiles) {
            $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
            $source = Join-Path $stageRoot $localRelative
            $destination = Join-Path $appRoot $localRelative
            $temporaryDestination = $destination + '.repair-tmp'
            Copy-Item -LiteralPath $source -Destination $temporaryDestination -Force
            Move-Item -LiteralPath $temporaryDestination -Destination $destination -Force
            $appliedFiles += $relative
        }
    }
    catch {
        foreach ($relative in $appliedFiles) {
            $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
            $destination = Join-Path $appRoot $localRelative
            $backup = Join-Path $backupRoot $localRelative
            if (Test-Path -LiteralPath $backup -PathType Leaf) {
                Copy-Item -LiteralPath $backup -Destination $destination -Force
            }
        }
        throw "Installatie van herstelbestanden is afgebroken; reeds vervangen bestanden zijn teruggezet. Oorzaak: $($_.Exception.Message)"
    }

    # Lees de werkelijk geïnstalleerde bestanden terug en controleer opnieuw.
    $installedVersion = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\__init__.py') -Raw -Encoding UTF8
    $installedTemplate = Get-Content -LiteralPath (Join-Path $appRoot 'templates\index.html') -Raw -Encoding UTF8
    $installedJavaScript = Get-Content -LiteralPath (Join-Path $appRoot 'static\app.js') -Raw -Encoding UTF8
    $installedBackend = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\main.py') -Raw -Encoding UTF8
    $installedLearning = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\learning.py') -Raw -Encoding UTF8
    $installedLauncher = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\launcher.py') -Raw -Encoding UTF8
    $installedSessions = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\browser_sessions.py') -Raw -Encoding UTF8
    $installedVisualAudit = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\visual_boundary_audit.py') -Raw -Encoding UTF8
    $installedFragments = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\question_fragments.py') -Raw -Encoding UTF8

    if ($installedLearning -notmatch 'def _exam_balanced_median' -or
        $installedLearning -notmatch 'def restore_question_context_overlaps' -or
        $installedLauncher -notmatch 'while not server\.started' -or
        $installedSessions -notmatch 'class BrowserSessionRegistry' -or
        $installedVisualAudit -notmatch 'def _visual_audit_input_signature' -or
        $installedVersion -notmatch '__version__\s*=\s*"0\.19\.38"' -or
        $installedFragments -notmatch '_serialize_fragment_generation_by_destination' -or
        $installedFragments -notmatch 'old_file\.unlink\(missing_ok=True\)' -or
        $installedTemplate -notmatch 'id="runLearningAnalysis"' -or
        $installedJavaScript -notmatch "api\('/api/learning/analyse'" -or
        $installedBackend -notmatch '@app\.post\("/api/learning/analyse"\)') {
        throw "De nacontrole van de geïnstalleerde programmabestanden is mislukt. Reservekopieën staan in $backupRoot"
    }

    Write-Host ''
    Write-Host 'HERSTEL GESLAAGD' -ForegroundColor Green
    Write-Host 'Versie: 0.19.39'
    Write-Host 'De serverlauncher wacht op volledige startup.'
    Write-Host 'De browser-sessieregistratie en automatische afsluiting zijn aanwezig.'
    Write-Host 'De HTML-knop, JavaScript-handler en backend-API zijn aanwezig.'
    Write-Host 'De updater neemt voortaan ook templates/ mee.'
    Write-Host "Terugvalkopieën: $backupRoot"
    Write-Host 'Start nu start.bat opnieuw. De examenbibliotheek en de examendata zijn niet aangepast.'
}
finally {
    Remove-Item -LiteralPath $stageRoot -Recurse -Force -ErrorAction SilentlyContinue
}
 -or $branch.StartsWith('/')) {
    throw 'De herstelbranch is ongeldig; er zijn geen bestanden gewijzigd.'
}
$repository = 'aadpors/biologie-in-ontwikkeling'
$appRoot = Split-Path -Parent $PSScriptRoot
$remotePrefix = 'examenverwerker/0.19/'

$programFiles = @(
    'templates/index.html',
    'static/app.js',
    'examenverwerker/main.py',
    'examenverwerker/question_analysis.py',
    'examenverwerker/learning.py',
    'examenverwerker/question_fragments.py',
    'examenverwerker/learning_diagnostics.py',
    'examenverwerker/visual_boundary_audit.py',
    'examenverwerker/auto_update.py',
    'examenverwerker/launcher.py',
    'examenverwerker/browser_sessions.py',
    'examenverwerker/__init__.py',
    'start.bat',
    'start.ps1'
)

# Controleer eerst of het script vanuit de hoofdmap van de juiste applicatie
# is geplaatst. Een verkeerd gekozen map veroorzaakt geen wijzigingen.
$requiredPaths = @(
    'start.bat',
    'examenverwerker\main.py',
    'examenverwerker\question_analysis.py',
    'examenverwerker\launcher.py',
    'examenverwerker\browser_sessions.py',
    'examenverwerker\question_fragments.py',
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

$stageRoot = Join-Path $env:TEMP ("examenverwerker-ui-repair-" + [guid]::NewGuid().ToString('N'))
$backupStamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupRoot = Join-Path $env:LOCALAPPDATA "Examenverwerker\repair-backups\$backupStamp"
$appliedFiles = @()

try {
    New-Item -ItemType Directory -Force -Path $stageRoot | Out-Null
    Write-Host "Bestanden ophalen van $repository op branch $branch ..."
    Write-Host 'Deze herstelroute gebruikt rechtstreekse HTTPS-bestandsdownloads en niet de GitHub API.'

    # Download eerst alle bestanden naar een tijdelijke map. Er wordt nog
    # niets in de bestaande installatie gewijzigd.
    foreach ($relative in $programFiles) {
        $remotePath = $remotePrefix + $relative
        $encodedPath = $remotePath -replace '\\', '/'
        $url = "https://raw.githubusercontent.com/$repository/$branch/$encodedPath"
        $downloadUrl = $url + '?cache=' + [guid]::NewGuid().ToString('N')
        $stageFile = Join-Path $stageRoot ($relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar))
        $stageDirectory = Split-Path -Parent $stageFile
        New-Item -ItemType Directory -Force -Path $stageDirectory | Out-Null
        Invoke-WebRequest -Uri $downloadUrl -OutFile $stageFile -TimeoutSec 60 -UseBasicParsing
        if (-not (Test-Path -LiteralPath $stageFile -PathType Leaf) -or
            (Get-Item -LiteralPath $stageFile).Length -lt 20) {
            throw "Download of bestandsgrootte niet geldig voor $relative. Er zijn nog geen programmabestanden gewijzigd."
        }
        Write-Host "  gecontroleerd opgehaald: $relative"
    }

    # Valideer samenhang vóór de eerste wijziging.
    $stagedVersion = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\__init__.py') -Raw -Encoding UTF8
    $stagedTemplate = Get-Content -LiteralPath (Join-Path $stageRoot 'templates\index.html') -Raw -Encoding UTF8
    $stagedJavaScript = Get-Content -LiteralPath (Join-Path $stageRoot 'static\app.js') -Raw -Encoding UTF8
    $stagedBackend = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\main.py') -Raw -Encoding UTF8
    $stagedAnalysis = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\question_analysis.py') -Raw -Encoding UTF8
    $stagedLearning = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\learning.py') -Raw -Encoding UTF8
    $stagedUpdater = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\auto_update.py') -Raw -Encoding UTF8
    $stagedLauncher = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\launcher.py') -Raw -Encoding UTF8
    $stagedSessions = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\browser_sessions.py') -Raw -Encoding UTF8
    $stagedVisualAudit = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\visual_boundary_audit.py') -Raw -Encoding UTF8
    $stagedFragments = Get-Content -LiteralPath (Join-Path $stageRoot 'examenverwerker\question_fragments.py') -Raw -Encoding UTF8

    if ($stagedVersion -notmatch '__version__\s*=\s*"0\.19\.38"') {
        throw 'De opgehaalde bestanden hebben niet allemaal de verwachte versie 0.19.39. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedAnalysis -notmatch 'def _is_numbered_classification_instruction' -or
        $stagedAnalysis -notmatch 'shared_suffix_patterns') {
        throw 'De vraaganalyse bevat niet de herkenning van meerledige gesloten classificatievragen. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLearning -notmatch 'def _exam_balanced_median') {
        throw 'De opgehaalde leerlaag bevat niet de gelijk gewogen grensoffsets. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLearning -notmatch 'def restore_question_context_overlaps') {
        throw 'De opgehaalde leerlaag bevat niet de beveiliging tegen overlap tussen vraag- en contextfragmenten. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedLauncher -notmatch 'while not server\.started' -or
        $stagedLauncher -notmatch 'webbrowser\.open' -or
        $stagedSessions -notmatch 'class BrowserSessionRegistry') {
        throw 'De browser-start- en afsluitmodules ontbreken of zijn onvolledig. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedVisualAudit -notmatch 'def _visual_audit_input_signature' -or
        $stagedVisualAudit -notmatch 'previous_audit: dict\[str, Any\] \| None') {
        throw 'De visuele analyse bevat niet de cache voor ongewijzigde examens. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedBackend -notmatch 'previous_audit=previous_visual_audit' -or
        $stagedBackend -notmatch 'unchanged_documents_skipped') {
        throw 'De analysebackend gebruikt de incrementele grenscache niet. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedFragments -notmatch '_serialize_fragment_generation_by_destination' -or
        $stagedFragments -notmatch 'old_file\.unlink\(missing_ok=True\)') {
        throw 'De vraagfragmentgenerator bevat niet de verwachte bescherming tegen gelijktijdige regeneratie. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedTemplate -notmatch 'id="runLearningAnalysis"' -or
        $stagedTemplate -notmatch 'Analyseer en synchroniseer automatisch') {
        throw 'De opgehaalde HTML-template bevat de analyseknop niet. Er zijn geen programmabestanden gewijzigd.'
    }
    if ($stagedJavaScript -notmatch "api\('/api/learning/analyse'" -or
        $stagedBackend -notmatch '@app\.post\("/api/learning/analyse"\)') {
        throw 'De frontend en backend bevatten niet beide de analysefunctie. Er zijn geen programmabestanden gewijzigd.'
    }
    $expectedBranchLine = 'BRANCH = "' + $branch + '"'
    if ($stagedUpdater.IndexOf($expectedBranchLine, [System.StringComparison]::Ordinal) -lt 0 -or
        $stagedUpdater -notmatch '"static", "templates", "tools"') {
        throw 'De opgehaalde updater heeft niet de verwachte branch- en template-ondersteuning. Er zijn geen programmabestanden gewijzigd.'
    }

    # Bewaar alle bestaande doelbestanden buiten de installatie. De map met
    # examengegevens wordt niet gelezen, gekopieerd of gewijzigd.
    New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
    foreach ($relative in $programFiles) {
        $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
        $source = Join-Path $appRoot $localRelative
        $backup = Join-Path $backupRoot $localRelative
        $backupDirectory = Split-Path -Parent $backup
        New-Item -ItemType Directory -Force -Path $backupDirectory | Out-Null
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            Copy-Item -LiteralPath $source -Destination $backup
        }
    }

    # Vervang de programmabestanden pas nadat alle downloads en controles
    # zijn geslaagd. Bij een schrijfprobleem worden reeds vervangen bestanden
    # vanuit de reservekopieën teruggezet.
    try {
        foreach ($relative in $programFiles) {
            $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
            $source = Join-Path $stageRoot $localRelative
            $destination = Join-Path $appRoot $localRelative
            $temporaryDestination = $destination + '.repair-tmp'
            Copy-Item -LiteralPath $source -Destination $temporaryDestination -Force
            Move-Item -LiteralPath $temporaryDestination -Destination $destination -Force
            $appliedFiles += $relative
        }
    }
    catch {
        foreach ($relative in $appliedFiles) {
            $localRelative = $relative.Replace('/', [System.IO.Path]::DirectorySeparatorChar)
            $destination = Join-Path $appRoot $localRelative
            $backup = Join-Path $backupRoot $localRelative
            if (Test-Path -LiteralPath $backup -PathType Leaf) {
                Copy-Item -LiteralPath $backup -Destination $destination -Force
            }
        }
        throw "Installatie van herstelbestanden is afgebroken; reeds vervangen bestanden zijn teruggezet. Oorzaak: $($_.Exception.Message)"
    }

    # Lees de werkelijk geïnstalleerde bestanden terug en controleer opnieuw.
    $installedVersion = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\__init__.py') -Raw -Encoding UTF8
    $installedTemplate = Get-Content -LiteralPath (Join-Path $appRoot 'templates\index.html') -Raw -Encoding UTF8
    $installedJavaScript = Get-Content -LiteralPath (Join-Path $appRoot 'static\app.js') -Raw -Encoding UTF8
    $installedBackend = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\main.py') -Raw -Encoding UTF8
    $installedLearning = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\learning.py') -Raw -Encoding UTF8
    $installedLauncher = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\launcher.py') -Raw -Encoding UTF8
    $installedSessions = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\browser_sessions.py') -Raw -Encoding UTF8
    $installedVisualAudit = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\visual_boundary_audit.py') -Raw -Encoding UTF8
    $installedFragments = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\question_fragments.py') -Raw -Encoding UTF8

    if ($installedLearning -notmatch 'def _exam_balanced_median' -or
        $installedLearning -notmatch 'def restore_question_context_overlaps' -or
        $installedLauncher -notmatch 'while not server\.started' -or
        $installedSessions -notmatch 'class BrowserSessionRegistry' -or
        $installedVisualAudit -notmatch 'def _visual_audit_input_signature' -or
        $installedVersion -notmatch '__version__\s*=\s*"0\.19\.38"' -or
        $installedFragments -notmatch '_serialize_fragment_generation_by_destination' -or
        $installedFragments -notmatch 'old_file\.unlink\(missing_ok=True\)' -or
        $installedTemplate -notmatch 'id="runLearningAnalysis"' -or
        $installedJavaScript -notmatch "api\('/api/learning/analyse'" -or
        $installedBackend -notmatch '@app\.post\("/api/learning/analyse"\)') {
        throw "De nacontrole van de geïnstalleerde programmabestanden is mislukt. Reservekopieën staan in $backupRoot"
    }

    Write-Host ''
    Write-Host 'HERSTEL GESLAAGD' -ForegroundColor Green
    Write-Host 'Versie: 0.19.39'
    Write-Host 'De serverlauncher wacht op volledige startup.'
    Write-Host 'De browser-sessieregistratie en automatische afsluiting zijn aanwezig.'
    Write-Host 'De HTML-knop, JavaScript-handler en backend-API zijn aanwezig.'
    Write-Host 'De updater neemt voortaan ook templates/ mee.'
    Write-Host "Terugvalkopieën: $backupRoot"
    Write-Host 'Start nu start.bat opnieuw. De examenbibliotheek en de examendata zijn niet aangepast.'
}
finally {
    Remove-Item -LiteralPath $stageRoot -Recurse -Force -ErrorAction SilentlyContinue
}
