# Controleer en installeer waar nodig de lokale AI-motor voor Examenverwerker.
# Ollama en qwen3:8b worden alleen opgehaald als ze nog ontbreken; inhoud blijft lokaal.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$defaultEndpoint = "http://127.0.0.1:11434/v1/chat/completions"
if ($env:EXAMENVERWERKER_SKIP_LOCAL_AI -eq "1") {
    Write-Host "Lokale AI-installatie expliciet overgeslagen via EXAMENVERWERKER_SKIP_LOCAL_AI."
    return
}
$endpointOverride = ([string]$env:EXAMENVERWERKER_AI_ENDPOINT).Trim()
if ($endpointOverride -and $endpointOverride -ne $defaultEndpoint) {
    Write-Host "Aangepaste AI-endpoint gedetecteerd; lokale installatie van Ollama en Qwen3 8B overgeslagen."
    return
}

Write-Host ""
Write-Host "Examenverwerker - lokale AI-rubricering" -ForegroundColor Cyan
Write-Host "De AI draait op deze computer. Er is geen betaalde API-sleutel nodig."
Write-Host ""

$ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollamaCommand) {
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if (-not $winget) {
        Start-Process "https://ollama.com/download/windows"
        throw "Installeer Ollama via de geopende downloadpagina en voer dit script daarna opnieuw uit."
    }

    Write-Host "Ollama installeren..."
    $installArguments = @("install", "--id", "Ollama.Ollama", "--exact", "--silent", "--accept-source-agreements", "--accept-package-agreements")
    & $winget.Source @installArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Ollama kon niet via winget worden geïnstalleerd. Installeer Ollama via de officiële Windows-downloadpagina en probeer opnieuw."
    }
}

$ollamaPath = $null
$ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
if ($ollamaCommand) {
    $ollamaPath = $ollamaCommand.Source
}
if (-not $ollamaPath) {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"),
        (Join-Path $env:ProgramFiles "Ollama\ollama.exe")
    )
    $ollamaPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $ollamaPath) {
    throw "Ollama is geïnstalleerd, maar ollama.exe is niet gevonden. Start Windows opnieuw en voer dit script nogmaals uit."
}

$serverReady = $false
try {
    $serverTags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
    $serverReady = $true
} catch {
    $serverReady = $false
}
if (-not $serverReady) {
    # De huidige Windows-installatie gebruikt de aparte achtergrondapp als
    # standaardstarter. Dit is dezelfde route die de Ollama-CLI zelf gebruikt.
    $ollamaAppCandidates = @()
    if ($ollamaPath) {
        $ollamaAppCandidates += Join-Path (Split-Path -Parent $ollamaPath) "ollama app.exe"
    }
    $ollamaAppCandidates += @(
        (Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama app.exe"),
        (Join-Path $env:LOCALAPPDATA "Ollama\ollama app.exe")
    )
    $ollamaAppPath = $ollamaAppCandidates |
        Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } |
        Select-Object -First 1

    if ($ollamaAppPath) {
        Write-Host "Ollama-achtergrondapp starten..."
        try {
            Start-Process -FilePath $ollamaAppPath -ArgumentList @("--hide", "--fast-startup") -WindowStyle Hidden
        } catch {
            Write-Warning "De Ollama-achtergrondapp kon niet worden gestart: $($_.Exception.Message)"
        }

        # Geef de desktopapp maximaal 20 seconden om de lokale API te starten.
        for ($attempt = 0; $attempt -lt 10; $attempt++) {
            Start-Sleep -Seconds 2
            try {
                $serverTags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
                $serverReady = $true
                break
            } catch {
                $serverReady = $false
            }
        }
    }

    # CLI-terugvalroute voor oudere of standalone-installaties zonder app.exe,
    # of wanneer de achtergrondapp de server niet binnen de wachttijd start.
    if (-not $serverReady) {
        Write-Host "Ollama-server via de CLI starten..."
        try {
            Start-Process -FilePath $ollamaPath -ArgumentList "serve" -WindowStyle Hidden
        } catch {
            Write-Warning "De Ollama CLI-server kon niet worden gestart: $($_.Exception.Message)"
        }
        for ($attempt = 0; $attempt -lt 20; $attempt++) {
            Start-Sleep -Seconds 2
            try {
                $serverTags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
                $serverReady = $true
                break
            } catch {
                $serverReady = $false
            }
        }
    }
}
if (-not $serverReady) {
    throw "De lokale AI-server reageert niet op poort 11434. Start Ollama en voer dit script opnieuw uit."
}

$modelName = "qwen3:8b"
$modelInstalled = @($serverTags.models | Where-Object { $_.name -eq $modelName -or $_.model -eq $modelName }).Count -gt 0
if ($modelInstalled) {
    Write-Host "AI-model $modelName is al geïnstalleerd; geen download nodig." -ForegroundColor Green
} else {
    Write-Host "AI-model $modelName ontbreekt. Eenmalige download starten (ongeveer 5,2 GB)..."
    & $ollamaPath pull $modelName
    if ($LASTEXITCODE -ne 0) {
        throw "Het model $modelName kon niet worden gedownload. Controleer de internetverbinding en voer start.bat opnieuw uit."
    }
    $serverTags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 10
    $modelInstalled = @($serverTags.models | Where-Object { $_.name -eq $modelName -or $_.model -eq $modelName }).Count -gt 0
    if (-not $modelInstalled) {
        throw "Ollama meldde een geslaagde download, maar $modelName ontbreekt in de lokale modellenlijst."
    }
}

Write-Host ""
Write-Host "Gereed. De lokale AI-rubricering is beschikbaar; Examenverwerker kan nu starten." -ForegroundColor Green
Write-Host ""
