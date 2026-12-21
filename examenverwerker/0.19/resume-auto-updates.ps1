# Hervat automatische programmupdates na een beoordeelde rollback.
# Haal eerst de gecontroleerde 0.21-updater op; voer nooit een oudere,
# teruggezette updater uit die nog naar main kan verwijzen.
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$Branch = if ($env:EXAMENVERWERKER_UPDATE_BRANCH) { $env:EXAMENVERWERKER_UPDATE_BRANCH } else { 'main' }
if ($Branch.Length -lt 1 -or $Branch.Length -gt 120 -or
    $Branch -match '[^A-Za-z0-9._/-]' -or
    $Branch.StartsWith('/')) {
    throw 'De updatebranch is ongeldig; automatische updates zijn niet hervat.'
}
$UpdaterDirectory = Join-Path $PSScriptRoot "examenverwerker"
New-Item -ItemType Directory -Force -Path $UpdaterDirectory | Out-Null
$Updater = Join-Path $UpdaterDirectory "auto_update.py"
$TemporaryUpdater = Join-Path $UpdaterDirectory "auto_update.bootstrap.tmp"
$BootstrapUrl = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/$Branch/examenverwerker/0.19/examenverwerker/auto_update.py"

try {
    Invoke-WebRequest -Uri $BootstrapUrl -OutFile $TemporaryUpdater -TimeoutSec 35 -UseBasicParsing
    $UpdaterContent = Get-Content -LiteralPath $TemporaryUpdater -Raw -Encoding UTF8
    $ExpectedUpdaterLine = 'BRANCH = os.environ.get("EXAMENVERWERKER_UPDATE_BRANCH", "main")'
    if (
        $UpdaterContent.IndexOf($ExpectedUpdaterLine, [System.StringComparison]::Ordinal) -lt 0 -or
        $UpdaterContent -notmatch '_VERSION_PATTERN\s*=\s*re\.compile' -or
        $UpdaterContent -notmatch '"static", "templates", "tools"'
    ) {
        throw "De gedownloade updater gebruikt niet de veilige main-default met expliciete branchoverride."
    }
    Move-Item -LiteralPath $TemporaryUpdater -Destination $Updater -Force
}
catch {
    Remove-Item -LiteralPath $TemporaryUpdater -Force -ErrorAction SilentlyContinue
    Write-Error "Automatische updates zijn niet hervat: de veilige 0.21-updater kon niet worden opgehaald. $($_.Exception.Message)"
    exit 1
}

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $Python -PathType Leaf) {
    & $Python $Updater --resume-auto-updates
}
else {
    & py -3.12 $Updater --resume-auto-updates
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "Automatische updates konden niet worden hervat."
    exit $LASTEXITCODE
}
Write-Host "Automatische updates zijn hervat via $Branch."
 -or $Branch.StartsWith('/')) {
    throw "De updatebranch is ongeldig; automatische updates zijn niet hervat."
}
$UpdaterDirectory = Join-Path $PSScriptRoot "examenverwerker"
New-Item -ItemType Directory -Force -Path $UpdaterDirectory | Out-Null
$Updater = Join-Path $UpdaterDirectory "auto_update.py"
$TemporaryUpdater = Join-Path $UpdaterDirectory "auto_update.bootstrap.tmp"
$BootstrapUrl = "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/$Branch/examenverwerker/0.19/examenverwerker/auto_update.py"

try {
    Invoke-WebRequest -Uri $BootstrapUrl -OutFile $TemporaryUpdater -TimeoutSec 35 -UseBasicParsing
    $UpdaterContent = Get-Content -LiteralPath $TemporaryUpdater -Raw -Encoding UTF8
    $ExpectedBranch = 'BRANCH = "' + $Branch + '"'
    if (
        $UpdaterContent.IndexOf($ExpectedBranch, [System.StringComparison]::Ordinal) -lt 0 -or
        $UpdaterContent -notmatch '_VERSION_PATTERN\s*=\s*re\.compile' -or
        $UpdaterContent -notmatch '"static", "templates", "tools"'
    ) {
        throw "De gedownloade updater is niet de gecontroleerde 0.21-updater."
    }
    Move-Item -LiteralPath $TemporaryUpdater -Destination $Updater -Force
}
catch {
    Remove-Item -LiteralPath $TemporaryUpdater -Force -ErrorAction SilentlyContinue
    Write-Error "Automatische updates zijn niet hervat: de veilige 0.21-updater kon niet worden opgehaald. $($_.Exception.Message)"
    exit 1
}

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $Python -PathType Leaf) {
    & $Python $Updater --resume-auto-updates
}
else {
    & py -3.12 $Updater --resume-auto-updates
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "Automatische updates konden niet worden hervat."
    exit $LASTEXITCODE
}
Write-Host "Automatische updates zijn hervat via $Branch."
