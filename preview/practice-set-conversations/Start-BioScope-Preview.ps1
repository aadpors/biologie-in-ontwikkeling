$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$port = 8765

$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
try {
    $listener.Start()
    $listener.Stop()
} catch {
    try { $listener.Stop() } catch {}
    throw "Poort $port is al in gebruik. Stop de bestaande lokale server of wijzig de poort in dit script."
}

$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) {
    $pythonArgs = "-3 -m http.server $port --bind 127.0.0.1 --directory `"$repoRoot`""
} else {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        throw "Python 3 is niet gevonden. Installeer Python 3 of start handmatig: python -m http.server $port --bind 127.0.0.1"
    }
    $pythonArgs = "-m http.server $port --bind 127.0.0.1 --directory `"$repoRoot`""
}

$server = Start-Process -FilePath $python.Source -ArgumentList $pythonArgs -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2
if ($server.HasExited) { throw "De lokale previewserver kon niet starten." }

$url = "http://127.0.0.1:$port/preview/practice-set-conversations/"

# Prefer the Windows default browser, but explicitly request its private mode.
$defaultProgId = $null
try {
    $defaultProgId = (Get-ItemProperty "HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice" -Name ProgId -ErrorAction Stop).ProgId
} catch {}

$browserCandidates = @()
if ($defaultProgId -match "MSEdge") {
    $browserCandidates += @{ Name = "Microsoft Edge"; Kind = "edge"; Paths = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    ) }
}
if ($defaultProgId -match "Chrome") {
    $browserCandidates += @{ Name = "Google Chrome"; Kind = "chrome"; Paths = @(
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
    ) }
}
if ($defaultProgId -match "Firefox") {
    $browserCandidates += @{ Name = "Mozilla Firefox"; Kind = "firefox"; Paths = @(
        "$env:ProgramFiles\Mozilla Firefox\firefox.exe",
        "${env:ProgramFiles(x86)}\Mozilla Firefox\firefox.exe"
    ) }
}

# If the default browser could not be resolved, try installed browsers in a predictable order.
if ($browserCandidates.Count -eq 0) {
    $browserCandidates = @(
        @{ Name = "Microsoft Edge"; Kind = "edge"; Paths = @(
            "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
            "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
            "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
        ) },
        @{ Name = "Google Chrome"; Kind = "chrome"; Paths = @(
            "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
            "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
            "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
        ) },
        @{ Name = "Mozilla Firefox"; Kind = "firefox"; Paths = @(
            "$env:ProgramFiles\Mozilla Firefox\firefox.exe",
            "${env:ProgramFiles(x86)}\Mozilla Firefox\firefox.exe"
        ) }
    )
}

$browser = $null
foreach ($candidate in $browserCandidates) {
    foreach ($candidatePath in $candidate.Paths) {
        if ($candidatePath -and (Test-Path -LiteralPath $candidatePath)) {
            $browser = @{ Name = $candidate.Name; Kind = $candidate.Kind; Path = $candidatePath }
            break
        }
    }
    if ($browser) { break }
}

if (-not $browser) {
    Stop-Process -Id $server.Id -Force
    throw "Geen ondersteunde browser gevonden. Start de preview handmatig in een InPrivate-/incognitovenster: $url"
}

switch ($browser.Kind) {
    "edge"   { $privateArgument = "--inprivate" }
    "chrome" { $privateArgument = "--incognito" }
    "firefox" { $privateArgument = "--private-window" }
}

Start-Process -FilePath $browser.Path -ArgumentList @($privateArgument, $url)

Write-Host ""
Write-Host "BioScope lokale preview draait op $url" -ForegroundColor Green
Write-Host "Browser: $($browser.Name) · privévenster gestart" -ForegroundColor Green
Write-Host "Je bestaande BioScope-aanmeldingen en normale browsercookies worden niet gebruikt."
Write-Host "De demo gebruikt fictieve leerling- en docentrollen in de lokale preview."
Write-Host "Deze PowerShell-sessie open laten zolang je test."
Write-Host "Druk op Enter om de lokale server te stoppen."
[void](Read-Host)
if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force }
