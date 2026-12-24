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
    $pythonArgs = @("-3", "-m", "http.server", "$port", "--bind", "127.0.0.1", "--directory", $repoRoot)
} else {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        throw "Python 3 is niet gevonden. Installeer Python 3 of start handmatig: python -m http.server $port --bind 127.0.0.1"
    }
    $pythonArgs = @("-m", "http.server", "$port", "--bind", "127.0.0.1", "--directory", $repoRoot)
}

$server = Start-Process -FilePath $python.Source -ArgumentList $pythonArgs -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2
if ($server.HasExited) { throw "De lokale previewserver kon niet starten." }

$url = "http://127.0.0.1:$port/preview/practice-set-conversations/"
Start-Process $url
Write-Host ""
Write-Host "BioScope lokale preview draait op $url" -ForegroundColor Green
Write-Host "Deze PowerShell-sessie open laten zolang je test."
Write-Host "Druk op Enter om de lokale server te stoppen."
[void](Read-Host)
if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force }
