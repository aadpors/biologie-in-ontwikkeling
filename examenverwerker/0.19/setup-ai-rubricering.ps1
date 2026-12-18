# Eenmalige installatie van de lokale AI-motor voor Examenverwerker.
# Dit script installeert Ollama en downloadt qwen3:8b. Exameninhoud blijft lokaal.
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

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

$ollamaPath = (Get-Command ollama -ErrorAction SilentlyContinue).Source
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

$env:EXAMENVERWERKER_AI_ENDPOINT = "http://127.0.0.1:11434/v1/chat/completions"
$env:EXAMENVERWERKER_AI_MODEL = "qwen3:8b"

$serverReady = $false
try {
    Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3 | Out-Null
    $serverReady = $true
} catch {
    $serverReady = $false
}
if (-not $serverReady) {
    Write-Host "Lokale AI-server starten..."
    Start-Process -FilePath $ollamaPath -ArgumentList "serve" -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 2
        try {
            Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3 | Out-Null
            $serverReady = $true
            break
        } catch {
            $serverReady = $false
        }
    }
}
if (-not $serverReady) {
    throw "De lokale AI-server reageert niet op poort 11434. Start Ollama en voer dit script opnieuw uit."
}

Write-Host "AI-model qwen3:8b downloaden. Dit is een eenmalige download van ongeveer 5,2 GB..."
& $ollamaPath pull qwen3:8b
if ($LASTEXITCODE -ne 0) {
    throw "Het model qwen3:8b kon niet worden gedownload. Controleer de internetverbinding en voer het script opnieuw uit."
}

Write-Host ""
Write-Host "Gereed. De lokale AI-rubricering is beschikbaar." -ForegroundColor Green
Write-Host "Sluit Examenverwerker volledig af en start opnieuw met start.bat."
Write-Host "Daarna worden de bestaande havo- en vwo-examens automatisch opnieuw gerubriceerd."
Write-Host ""
