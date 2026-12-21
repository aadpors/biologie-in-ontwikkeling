# Rooktest voor de echte Windows-start- én automatische updateprocedure.
#
# Deze test simuleert een bestaande 0.20-installatie en start de normale
# start.bat. Daarmee worden de updater-bootstrap, semantische versiecontrole,
# upgrade van een oudere versie naar de actuele pakketversie, Python-omgeving, server en EXAMENVERWERKER_DATA
# gecontroleerd. De test gebruikt uitsluitend test-data/ binnen deze versie-map.

$ErrorActionPreference = 'Stop'
$appRoot = Split-Path -Parent $PSScriptRoot
# Houd de verwachte pakketversie op één plek, zodat een versie-update niet
# ongemerkt een verouderde controle achterlaat.
$versionFile = Join-Path $appRoot 'examenverwerker\__init__.py'
$versionSource = Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8
$versionMatch = [regex]::Match($versionSource, '__version__\s*=\s*"(?<version>\d+\.\d+\.\d+)"')
if (-not $versionMatch.Success) {
    throw "Kan de canonieke applicatieversie niet lezen uit $versionFile"
}
$expectedVersion = $versionMatch.Groups['version'].Value
$testData = Join-Path $appRoot 'test-data'
$stdoutLog = Join-Path $env:RUNNER_TEMP 'examenverwerker-windows-smoke.stdout.log'
$stderrLog = Join-Path $env:RUNNER_TEMP 'examenverwerker-windows-smoke.stderr.log'

# Verwijder uitsluitend de wegwerp-testbibliotheek van deze CI-check.
# De gedeelde productiegegevensmap wordt nergens aangeraakt.
if (Test-Path $testData) { Remove-Item -Recurse -Force $testData }
Remove-Item -Force $stdoutLog, $stderrLog -ErrorAction SilentlyContinue

# Parse ook de handmatige rollback-/hervatscripts zonder ze uit te voeren.
# Zo wordt syntaxfoutencontrole onderdeel van de Windows-CI.
foreach ($scriptName in @('rollback-latest.ps1', 'resume-auto-updates.ps1', 'start.ps1')) {
    $scriptPath = Join-Path $appRoot $scriptName
    if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) {
        throw "Beheerscript ontbreekt: $scriptPath"
    }
    $tokens = $null
    $parseErrors = $null
    [System.Management.Automation.Language.Parser]::ParseFile(
        $scriptPath, [ref]$tokens, [ref]$parseErrors
    ) | Out-Null
    if ($parseErrors.Count -gt 0) {
        throw "PowerShell-syntaxfout in $scriptName - $($parseErrors[0].Message)"
    }
}

# Parse ook de eenmalige herstelprocedure. Die wordt door de gebruiker
# direct uit de repository gedownload wanneer een oude updater niet kan bijwerken.
$repairScript = Join-Path $appRoot 'tools\repair-analysis-ui.ps1'
if (-not (Test-Path -LiteralPath $repairScript -PathType Leaf)) {
    throw "Herstelscript ontbreekt: $repairScript"
}
$repairTokens = $null
$repairErrors = $null
[System.Management.Automation.Language.Parser]::ParseFile(
    $repairScript, [ref]$repairTokens, [ref]$repairErrors
) | Out-Null
if ($repairErrors.Count -gt 0) {
    throw "PowerShell-syntaxfout in repair-analysis-ui.ps1 - $($repairErrors[0].Message)"
}

# De lokale workflow doet geen AI-rubricering meer. Controleer expliciet dat
# geen Windows-starter of updater Ollama/Qwen3 op de achtergrond installeert.
$startBatch = Get-Content -LiteralPath (Join-Path $appRoot 'start.bat') -Raw -Encoding UTF8
$startPowerShell = Get-Content -LiteralPath (Join-Path $appRoot 'start.ps1') -Raw -Encoding UTF8
$updaterSource = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\auto_update.py') -Raw -Encoding UTF8
foreach ($entry in @(
    @{Name='start.bat'; Source=$startBatch},
    @{Name='start.ps1'; Source=$startPowerShell}
)) {
    if ($entry.Source -match 'setup-ai-rubricering\.ps1|EXAMENVERWERKER_SKIP_LOCAL_AI|ollama\.exe.*serve|ollama pull') {
        throw "$($entry.Name) probeert nog lokale AI te installeren of te starten."
    }
}
if ($updaterSource -match 'ai_setup\s*=\s*root.*setup-ai-rubricering|subprocess\.run\(.*setup-ai-rubricering') {
    throw 'De updater probeert na programmaupdates nog Ollama/Qwen3 te installeren.'
}

# Voer het herstel in de geïsoleerde CI-checkout daadwerkelijk uit. Dit
# valideert de rechtstreekse HTTPS-downloads, controles, reservekopieën en
# veilige vervanging van programmabestanden zonder productiegegevens.
Write-Host 'Test de eenmalige herstelprocedure op de geïsoleerde CI-installatie...'
& $repairScript

$launcher = $null
$originalVersionSource = $versionSource
# Voorkom dat de Windows-rooktest een browservenster opent en isoleer de
# bibliotheek. Gebruik nadrukkelijk NIET start-test.bat: die schakelt updates
# uit en zou de gevraagde start.bat-update niet testen.
$env:EXAMENVERWERKER_NO_BROWSER = '1'
$env:EXAMENVERWERKER_DATA = $testData
Remove-Item Env:EXAMENVERWERKER_SKIP_AUTO_UPDATE -ErrorAction SilentlyContinue
try {
    # Simuleer een oudere installatie. start.bat haalt de updaterbootstrap
    # op van de branch die deze Windows-CI-run test, werkt programmabestanden
    # bij en start daarna de server zonder een lokale AI-engine te installeren.
    $olderVersionSource = $originalVersionSource.Replace(
        '__version__ = "' + $expectedVersion + '"',
        '__version__ = "0.20.0"'
    )
    if ($olderVersionSource -eq $originalVersionSource) {
        throw 'Kon de geïsoleerde oude 0.20-versiemarker niet voorbereiden.'
    }
    [System.IO.File]::WriteAllText(
        $versionFile,
        $olderVersionSource,
        [System.Text.UTF8Encoding]::new($false)
    )

    Write-Host 'Start de normale start.bat vanuit een gesimuleerde 0.20-installatie...'
    $launchArgs = @('/d', '/c', 'start.bat')
    $launcher = Start-Process -FilePath $env:ComSpec -ArgumentList $launchArgs -WorkingDirectory $appRoot -PassThru -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog

    $deadline = (Get-Date).AddMinutes(12)
    $baseUrl = $null
    while ((Get-Date) -lt $deadline) {
        if ($launcher.HasExited) {
            throw "start.bat stopte voortijdig (exitcode $($launcher.ExitCode))."
        }

        # De launcher kiest de eerste vrije poort tussen 8000 en 8010.
        # Controleer die reeks zodat een bezette standaardpoort geen valse
        # fout veroorzaakt en we nooit een bestaand proces hoeven te stoppen.
        foreach ($port in 8000..8010) {
            try {
                $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port/" -UseBasicParsing -TimeoutSec 2
                if ($response.StatusCode -eq 200 -and $response.Content -match "versie $([regex]::Escape($expectedVersion))") {
                    $baseUrl = "http://127.0.0.1:$port"
                    break
                }
            }
            catch {
                # Server nog niet gereed of deze poort is niet van deze app.
            }
        }
        if ($baseUrl) { break }
        Start-Sleep -Seconds 2
    }

    if (-not $baseUrl) {
        $stdout = if (Test-Path $stdoutLog) { Get-Content $stdoutLog -Raw } else { '(geen stdout)' }
        $stderr = if (Test-Path $stderrLog) { Get-Content $stderrLog -Raw } else { '(geen stderr)' }
        throw "De Windows-startprocedure leverde binnen 12 minuten geen versie $expectedVersion op.`nSTDOUT:`n$stdout`nSTDERR:`n$stderr"
    }

    $installedVersionSource = Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8
    if ($installedVersionSource -notmatch ('__version__\s*=\s*"' + [regex]::Escape($expectedVersion) + '"')) {
        throw "start.bat heeft de programmaversie niet bijgewerkt naar $expectedVersion."
    }
    $startupOutput = if (Test-Path $stdoutLog) { Get-Content $stdoutLog -Raw } else { '' }
    if ($startupOutput -match 'Lokale AI-engine controleren|Ollama installeren|qwen3:8b downloaden') {
        throw "De normale startprocedure heeft onverwacht lokale AI-installatie gestart. STDOUT:`n$startupOutput"
    }
    $updatedUpdater = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\auto_update.py') -Raw -Encoding UTF8
    if ($updatedUpdater -match 'ai_setup\s*=\s*root.*setup-ai-rubricering|subprocess\.run\(.*setup-ai-rubricering') {
        throw 'De bijgewerkte updater voert nog lokale AI-installatie uit.'
    }
    if ($startupOutput -notmatch 'Automatische update toegepast:') {
        throw "start.bat heeft de server gestart, maar de automatische upgrade van 0.20.0 naar $expectedVersion is niet aantoonbaar uitgevoerd. STDOUT:`n$startupOutput"
    }
    $installedUpdater = Get-Content -LiteralPath (Join-Path $appRoot 'examenverwerker\auto_update.py') -Raw -Encoding UTF8
    if ($installedUpdater -notmatch 'EXAMENVERWERKER_UPDATE_BRANCH' -or
        $installedUpdater -notmatch 'DEFAULT_BRANCH = "main"') {
        throw 'De geüpdatete lokale updater mist de veilige main-default of CI-branchoverride.'
    }
    $expectedUpdateBranch = $env:EXAMENVERWERKER_UPDATE_BRANCH
    if ([string]::IsNullOrWhiteSpace($expectedUpdateBranch)) {
        $expectedUpdateBranch = 'main'
    }
    if ($expectedUpdateBranch -match '[^A-Za-z0-9._/-]' -or
        $expectedUpdateBranch.StartsWith('/') -or
        (($expectedUpdateBranch -split '/') -contains '..')) {
        throw 'De Windows-smoketest heeft een ongeldige updatebranch ontvangen.'
    }

    # Controleer ook dat de analyseknop in de werkelijk geserveerde
    # examenbibliotheek aanwezig is. Alleen een correcte pakketversie is
    # onvoldoende wanneer een oude HTML-template wordt gebruikt.
    $homePage = Invoke-WebRequest -Uri "$baseUrl/" -UseBasicParsing -TimeoutSec 10
    if ($homePage.Content -notmatch 'id="runLearningAnalysis"') {
        throw 'De analyseknop ontbreekt in de door de server geserveerde examenbibliotheek.'
    }
    if ($homePage.Content -notmatch 'id="learningAnalysisMessage"') {
        throw 'Het statusveld van de analysefunctie ontbreekt in de geserveerde HTML.'
    }

    # Test de volledige analyseketen in de geïsoleerde testbibliotheek:
    # pakket aanmaken, lokaal opslaan en het nieuwste JSON-pakket downloaden.
    # Er is geen GitHub-configuratie en er zijn geen examens nodig voor deze rooktest.
    try {
        $analysis = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/learning/analyse" -TimeoutSec 30
    }
    catch {
        $stdout = if (Test-Path $stdoutLog) { Get-Content $stdoutLog -Raw } else { '(geen stdout)' }
        $stderr = if (Test-Path $stderrLog) { Get-Content $stderrLog -Raw } else { '(geen stderr)' }
        throw "De analyse-API faalde: $($_.Exception.Message)`nSTDOUT:`n$stdout`nSTDERR:`n$stderr"
    }
    if ($analysis.status -ne 'created') {
        throw "De analyse-API heeft geen pakket aangemaakt: $($analysis | ConvertTo-Json -Compress)"
    }
    $analysisDirectory = Join-Path $testData 'learning-analysis'
    if (-not (Test-Path $analysisDirectory)) {
        throw 'De analyse-API heeft de lokale map test-data/learning-analysis niet aangemaakt.'
    }
    $analysisReports = @(Get-ChildItem -LiteralPath $analysisDirectory -Filter 'analysis-*.json' -File)
    if ($analysisReports.Count -ne 1) {
        throw "Verwacht één analysepakket in de lege testbibliotheek, gevonden: $($analysisReports.Count)."
    }
    $downloadedAnalysis = Invoke-WebRequest -Uri "$baseUrl/api/learning/analysis/latest" -UseBasicParsing -TimeoutSec 10
    if ($downloadedAnalysis.StatusCode -ne 200) {
        throw "Download van het nieuwste analysepakket gaf HTTP $($downloadedAnalysis.StatusCode)."
    }
    $analysisPackage = $downloadedAnalysis.Content | ConvertFrom-Json
    if ($analysisPackage.export_type -ne 'manual_program_improvement_analysis') {
        throw 'Het gedownloade bestand heeft niet het verwachte analysepakketformaat.'
    }
    if ($analysisPackage.policy.automatic_detector_changes -ne $false) {
        throw 'Het analysepakket meldt ten onrechte dat detectoren automatisch mogen worden aangepast.'
    }

    # De HTML-versie en FastAPI/OpenAPI-versie moeten uit dezelfde pakket-
    # versie komen. Dit vangt het soort versieverschil op dat eerder optrad.
    $openApi = Invoke-RestMethod -Uri "$baseUrl/openapi.json" -TimeoutSec 10
    if ($openApi.info.version -ne $expectedVersion) {
        throw "OpenAPI meldt versie '$($openApi.info.version)' in plaats van $expectedVersion."
    }

    # Een schone testbibliotheek hoort leeg te zijn. Dit bewijst tegelijk dat
    # de launcher de EXAMENVERWERKER_DATA-override uit start-test.bat gebruikt.
    # Invoke-RestMethod kan een lege JSON-array in PowerShell als $null
    # teruggeven. Een @($null).Count levert dan misleidend 1 op. Controleer
    # daarom de ruwe JSON-representatie van de API in plaats van de
    # PowerShell-arraylengte.
    $examsJson = (Invoke-WebRequest -Uri "$baseUrl/api/exams" -UseBasicParsing -TimeoutSec 10).Content.Trim()
    if ($examsJson -ne '[]') {
        throw "De nieuwe testbibliotheek is niet leeg. API-antwoord: $examsJson"
    }
    if (-not (Test-Path $testData)) {
        throw 'De map test-data is niet aangemaakt; de geïsoleerde opslag is niet actief.'
    }
    $testDatabase = Join-Path $testData 'examenverwerker.sqlite3'
    if (-not (Test-Path $testDatabase)) {
        throw "De database is niet in de geïsoleerde testmap aangemaakt: $testDatabase"
    }

    # Simuleer het sluiten van het laatste browsertabblad via de lifecycle-API.
    $browserClientId = [guid]::NewGuid().ToString()
    $browserPayload = @{ client_id = $browserClientId } | ConvertTo-Json -Compress
    $connectResult = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/runtime/browser-session/connect" -ContentType 'application/json' -Body $browserPayload -TimeoutSec 10
    if (-not $connectResult.connected) {
        throw 'De browser-sessie kon niet bij de server worden geregistreerd.'
    }
    $disconnectResult = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/runtime/browser-session/disconnect" -ContentType 'application/json' -Body $browserPayload -TimeoutSec 10
    if (-not $disconnectResult.disconnected -or $disconnectResult.active_sessions -ne 0) {
        throw 'De server heeft het sluiten van het laatste browsertabblad niet geregistreerd.'
    }

    $shutdownDeadline = (Get-Date).AddSeconds(35)
    while (-not $launcher.HasExited -and (Get-Date) -lt $shutdownDeadline) {
        Start-Sleep -Milliseconds 250
    }
    if (-not $launcher.HasExited) {
        throw 'De server/console sloot niet automatisch nadat het laatste browsertabblad werd afgemeld.'
    }
    if ($launcher.ExitCode -ne 0) {
        throw "De server sloot automatisch, maar de launcher eindigde met exitcode $($launcher.ExitCode)."
    }

    Write-Host "Windows-starttest geslaagd: $baseUrl, versie $expectedVersion; server en console sloten automatisch na laatste tabblad."
}
finally {
    # Stop alleen het proces dat deze rooktest zelf heeft gestart, inclusief
    # de door de batchfile gestarte Python-server. Andere processen blijven staan.
    if ($launcher -and -not $launcher.HasExited) {
        & taskkill.exe /PID $launcher.Id /T /F | Out-Null
    }
    Remove-Item Env:EXAMENVERWERKER_DATA -ErrorAction SilentlyContinue
    Remove-Item Env:EXAMENVERWERKER_NO_BROWSER -ErrorAction SilentlyContinue
    Remove-Item Env:EXAMENVERWERKER_SKIP_AUTO_UPDATE -ErrorAction SilentlyContinue
    # Als de update zelf niet aan de versiemodule toekwam, herstel dan alleen
    # deze wegwerp-checkout; productie-installaties/data worden nooit geraakt.
    $finalVersionSource = Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8
    if ($finalVersionSource -match '__version__\s*=\s*"0\.20\.0"') {
        [System.IO.File]::WriteAllText(
            $versionFile,
            $originalVersionSource,
            [System.Text.UTF8Encoding]::new($false)
        )
    }
}
 -or
        ($expectedUpdateBranch.Split('/') -contains '..')) {
        throw 'De Windows-smoketest heeft een ongeldige updatebranch ontvangen.'
    }

    # Controleer ook dat de analyseknop in de werkelijk geserveerde
    # examenbibliotheek aanwezig is. Alleen een correcte pakketversie is
    # onvoldoende wanneer een oude HTML-template wordt gebruikt.
    $homePage = Invoke-WebRequest -Uri "$baseUrl/" -UseBasicParsing -TimeoutSec 10
    if ($homePage.Content -notmatch 'id="runLearningAnalysis"') {
        throw 'De analyseknop ontbreekt in de door de server geserveerde examenbibliotheek.'
    }
    if ($homePage.Content -notmatch 'id="learningAnalysisMessage"') {
        throw 'Het statusveld van de analysefunctie ontbreekt in de geserveerde HTML.'
    }

    # Test de volledige analyseketen in de geïsoleerde testbibliotheek:
    # pakket aanmaken, lokaal opslaan en het nieuwste JSON-pakket downloaden.
    # Er is geen GitHub-configuratie en er zijn geen examens nodig voor deze rooktest.
    try {
        $analysis = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/learning/analyse" -TimeoutSec 30
    }
    catch {
        $stdout = if (Test-Path $stdoutLog) { Get-Content $stdoutLog -Raw } else { '(geen stdout)' }
        $stderr = if (Test-Path $stderrLog) { Get-Content $stderrLog -Raw } else { '(geen stderr)' }
        throw "De analyse-API faalde: $($_.Exception.Message)`nSTDOUT:`n$stdout`nSTDERR:`n$stderr"
    }
    if ($analysis.status -ne 'created') {
        throw "De analyse-API heeft geen pakket aangemaakt: $($analysis | ConvertTo-Json -Compress)"
    }
    $analysisDirectory = Join-Path $testData 'learning-analysis'
    if (-not (Test-Path $analysisDirectory)) {
        throw 'De analyse-API heeft de lokale map test-data/learning-analysis niet aangemaakt.'
    }
    $analysisReports = @(Get-ChildItem -LiteralPath $analysisDirectory -Filter 'analysis-*.json' -File)
    if ($analysisReports.Count -ne 1) {
        throw "Verwacht één analysepakket in de lege testbibliotheek, gevonden: $($analysisReports.Count)."
    }
    $downloadedAnalysis = Invoke-WebRequest -Uri "$baseUrl/api/learning/analysis/latest" -UseBasicParsing -TimeoutSec 10
    if ($downloadedAnalysis.StatusCode -ne 200) {
        throw "Download van het nieuwste analysepakket gaf HTTP $($downloadedAnalysis.StatusCode)."
    }
    $analysisPackage = $downloadedAnalysis.Content | ConvertFrom-Json
    if ($analysisPackage.export_type -ne 'manual_program_improvement_analysis') {
        throw 'Het gedownloade bestand heeft niet het verwachte analysepakketformaat.'
    }
    if ($analysisPackage.policy.automatic_detector_changes -ne $false) {
        throw 'Het analysepakket meldt ten onrechte dat detectoren automatisch mogen worden aangepast.'
    }

    # De HTML-versie en FastAPI/OpenAPI-versie moeten uit dezelfde pakket-
    # versie komen. Dit vangt het soort versieverschil op dat eerder optrad.
    $openApi = Invoke-RestMethod -Uri "$baseUrl/openapi.json" -TimeoutSec 10
    if ($openApi.info.version -ne $expectedVersion) {
        throw "OpenAPI meldt versie '$($openApi.info.version)' in plaats van $expectedVersion."
    }

    # Een schone testbibliotheek hoort leeg te zijn. Dit bewijst tegelijk dat
    # de launcher de EXAMENVERWERKER_DATA-override uit start-test.bat gebruikt.
    # Invoke-RestMethod kan een lege JSON-array in PowerShell als $null
    # teruggeven. Een @($null).Count levert dan misleidend 1 op. Controleer
    # daarom de ruwe JSON-representatie van de API in plaats van de
    # PowerShell-arraylengte.
    $examsJson = (Invoke-WebRequest -Uri "$baseUrl/api/exams" -UseBasicParsing -TimeoutSec 10).Content.Trim()
    if ($examsJson -ne '[]') {
        throw "De nieuwe testbibliotheek is niet leeg. API-antwoord: $examsJson"
    }
    if (-not (Test-Path $testData)) {
        throw 'De map test-data is niet aangemaakt; de geïsoleerde opslag is niet actief.'
    }
    $testDatabase = Join-Path $testData 'examenverwerker.sqlite3'
    if (-not (Test-Path $testDatabase)) {
        throw "De database is niet in de geïsoleerde testmap aangemaakt: $testDatabase"
    }

    # Simuleer het sluiten van het laatste browsertabblad via de lifecycle-API.
    $browserClientId = [guid]::NewGuid().ToString()
    $browserPayload = @{ client_id = $browserClientId } | ConvertTo-Json -Compress
    $connectResult = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/runtime/browser-session/connect" -ContentType 'application/json' -Body $browserPayload -TimeoutSec 10
    if (-not $connectResult.connected) {
        throw 'De browser-sessie kon niet bij de server worden geregistreerd.'
    }
    $disconnectResult = Invoke-RestMethod -Method Post -Uri "$baseUrl/api/runtime/browser-session/disconnect" -ContentType 'application/json' -Body $browserPayload -TimeoutSec 10
    if (-not $disconnectResult.disconnected -or $disconnectResult.active_sessions -ne 0) {
        throw 'De server heeft het sluiten van het laatste browsertabblad niet geregistreerd.'
    }

    $shutdownDeadline = (Get-Date).AddSeconds(35)
    while (-not $launcher.HasExited -and (Get-Date) -lt $shutdownDeadline) {
        Start-Sleep -Milliseconds 250
    }
    if (-not $launcher.HasExited) {
        throw 'De server/console sloot niet automatisch nadat het laatste browsertabblad werd afgemeld.'
    }
    if ($launcher.ExitCode -ne 0) {
        throw "De server sloot automatisch, maar de launcher eindigde met exitcode $($launcher.ExitCode)."
    }

    Write-Host "Windows-starttest geslaagd: $baseUrl, versie $expectedVersion; server en console sloten automatisch na laatste tabblad."
}
finally {
    # Stop alleen het proces dat deze rooktest zelf heeft gestart, inclusief
    # de door de batchfile gestarte Python-server. Andere processen blijven staan.
    if ($launcher -and -not $launcher.HasExited) {
        & taskkill.exe /PID $launcher.Id /T /F | Out-Null
    }
    Remove-Item Env:EXAMENVERWERKER_DATA -ErrorAction SilentlyContinue
    Remove-Item Env:EXAMENVERWERKER_NO_BROWSER -ErrorAction SilentlyContinue
    Remove-Item Env:EXAMENVERWERKER_SKIP_AUTO_UPDATE -ErrorAction SilentlyContinue
    # Als de update zelf niet aan de versiemodule toekwam, herstel dan alleen
    # deze wegwerp-checkout; productie-installaties/data worden nooit geraakt.
    $finalVersionSource = Get-Content -LiteralPath $versionFile -Raw -Encoding UTF8
    if ($finalVersionSource -match '__version__\s*=\s*"0\.20\.0"') {
        [System.IO.File]::WriteAllText(
            $versionFile,
            $originalVersionSource,
            [System.Text.UTF8Encoding]::new($false)
        )
    }
}
