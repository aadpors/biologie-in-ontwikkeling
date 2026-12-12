$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$url = "http://127.0.0.1:8765/examenoefenen.html"

if (Get-Command py -ErrorAction SilentlyContinue) {
    $python = "py"
    $pythonArgs = @("-3", "-m", "http.server", "8765", "--bind", "127.0.0.1")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = "python"
    $pythonArgs = @("-m", "http.server", "8765", "--bind", "127.0.0.1")
} else {
    throw "Python 3 is niet gevonden. Installeer Python 3 of gebruik de Python Launcher (py)."
}

$server = Start-Process -FilePath $python -ArgumentList $pythonArgs -WorkingDirectory $root -PassThru -WindowStyle Hidden
try {
    Start-Sleep -Seconds 2
    if ($server.HasExited) { throw "De lokale webserver kon niet starten." }
    Start-Process $url
    Write-Host "BioScope examenoefenen-preview draait op $url"
    Write-Host "Laat dit venster open zolang je test. Druk op Enter om de server te stoppen."
    [void](Read-Host)
} finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue
    }
}
