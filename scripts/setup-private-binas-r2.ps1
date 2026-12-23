[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$PdfPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Uploads only the private BiNaS 7 source. It never deploys or enables the Worker.
$BucketName = "bioscope-private-binas"
$ObjectKey = "sources/binas-7e-editie.pdf"
$ExpectedSha256 = "3cc3083cc4a8f6b11f55cba870b00947d771d3bd0a5e9f5a89e13b68b37bf5c3"
$MaximumUploadBytes = 300MB
$ProjectDirectory = Join-Path $PSScriptRoot "..\cloudflare\ai-exam-coach"
$WranglerCommand = Join-Path $ProjectDirectory "node_modules\.bin\wrangler.cmd"

$resolvedPdf = (Resolve-Path -LiteralPath $PdfPath).Path
$pdfItem = Get-Item -LiteralPath $resolvedPdf
if ($pdfItem.Length -le 0 -or $pdfItem.Length -gt $MaximumUploadBytes) {
    throw "PDF-grootte valt buiten de toegestane uploadgrens van 1 tot 300 MB."
}

$stream = [System.IO.File]::OpenRead($resolvedPdf)
try {
    $header = New-Object byte[] 5
    $read = $stream.Read($header, 0, 5)
    $signature = [System.Text.Encoding]::ASCII.GetString($header, 0, $read)
}
finally {
    $stream.Dispose()
}
if ($signature -ne "%PDF-") {
    throw "Het opgegeven bestand heeft geen geldige PDF-header."
}

$actualSha256 = (Get-FileHash -LiteralPath $resolvedPdf -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualSha256 -ne $ExpectedSha256) {
    throw "SHA-256 komt niet overeen met de in BioScope vastgelegde BiNaS 7-upload. Er is niets geüpload."
}

Push-Location $ProjectDirectory
try {
    if (-not (Test-Path -LiteralPath $WranglerCommand)) {
        Write-Host "Lokale Wrangler-afhankelijkheid ontbreekt; installeren volgens package.json..."
        & npm install --no-package-lock --no-audit --no-fund
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $WranglerCommand)) {
            throw "Installatie van de vastgepinde Wrangler-afhankelijkheid is mislukt."
        }
    }

    $identityOutput = & $WranglerCommand whoami 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Wrangler is niet aangemeld. Voer eerst npx wrangler login uit in dit project en start dit script opnieuw. $($identityOutput -join ' ')"
    }

    # Look up the EU bucket. If absent, create it in that jurisdiction.
    $bucketInfoOutput = & $WranglerCommand r2 bucket info $BucketName --jurisdiction eu --json 2>&1
    if ($LASTEXITCODE -ne 0) {
        $createOutput = & $WranglerCommand r2 bucket create $BucketName --jurisdiction eu 2>&1
        if ($LASTEXITCODE -ne 0) {
            $bucketInfoOutput = & $WranglerCommand r2 bucket info $BucketName --jurisdiction eu --json 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw "R2-bucket kon niet veilig in EU-jurisdictie worden aangemaakt of gecontroleerd. $($createOutput -join ' ')"
            }
        }
        else {
            $bucketInfoOutput = & $WranglerCommand r2 bucket info $BucketName --jurisdiction eu --json 2>&1
            if ($LASTEXITCODE -ne 0) {
                throw "Bucket is aangemaakt, maar de EU-jurisdictie kon niet worden geverifieerd."
            }
        }
    }

    $infoText = ($bucketInfoOutput | ForEach-Object { [string]$_ }) -join [Environment]::NewLine
    $jsonStart = $infoText.IndexOf("{")
    if ($jsonStart -lt 0) {
        throw "Cloudflare gaf geen controleerbare JSON-bucketinformatie terug."
    }
    $bucketInfo = $infoText.Substring($jsonStart) | ConvertFrom-Json
    if ($null -ne $bucketInfo.result) { $bucketInfo = $bucketInfo.result }
    if ([string]$bucketInfo.jurisdiction -ne "eu") {
        throw "De bestaande R2-bucket heeft niet aantoonbaar de EU-jurisdictie. Upload afgebroken."
    }

    # R2 buckets are private by default. Explicitly disable the public r2.dev endpoint too.
    $disablePublicOutput = & $WranglerCommand r2 bucket dev-url disable $BucketName --jurisdiction eu --force 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Publieke r2.dev-toegang kon niet aantoonbaar worden uitgeschakeld. Upload afgebroken. $($disablePublicOutput -join ' ')"
    }

    # Also fail closed if an existing bucket has any custom domain attached.
    $domainOutput = & $WranglerCommand r2 bucket domain list $BucketName --jurisdiction eu 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "De custom-domainstatus kon niet worden gecontroleerd. Upload afgebroken. $($domainOutput -join ' ')"
    }
    $domainText = ($domainOutput | ForEach-Object { [string]$_ }) -join [Environment]::NewLine
    $domainMatches = [regex]::Matches($domainText, '(?i)\\b(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\.)+[a-z]{2,}\\b')
    if ($domainMatches.Count -gt 0) {
        $domains = ($domainMatches | ForEach-Object { $_.Value } | Select-Object -Unique) -join ", "
        throw "Deze bucket heeft een custom domain gekoppeld ($domains). Verwijder die eerst in Cloudflare R2 en voer de upload daarna opnieuw uit."
    }

    Write-Host "Upload naar private R2-opslag (EU-jurisdictie)..."
    $putArguments = @(
        "r2", "object", "put", "$BucketName/$ObjectKey",
        "--file", $resolvedPdf,
        "--content-type", "application/pdf",
        "--content-disposition", 'attachment; filename="BiNaS-7e-editie.pdf"',
        "--cache-control", "private, no-store",
        "--jurisdiction", "eu",
        "--remote"
    )
    $putOutput = & $WranglerCommand @putArguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Upload naar R2 is mislukt. $($putOutput -join ' ')"
    }

    # Read the object back and compare the complete checksum before reporting success.
    $verificationFile = [System.IO.Path]::GetTempFileName()
    try {
        $getArguments = @(
            "r2", "object", "get", "$BucketName/$ObjectKey",
            "--file", $verificationFile,
            "--jurisdiction", "eu",
            "--remote"
        )
        $getOutput = & $WranglerCommand @getArguments 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "R2-upload is uitgevoerd, maar het object kon niet worden teruggelezen. $($getOutput -join ' ')"
        }
        $storedSha256 = (Get-FileHash -LiteralPath $verificationFile -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($storedSha256 -ne $ExpectedSha256) {
            throw "SHA-256-controle van het teruggelezen R2-object is mislukt."
        }
    }
    finally {
        Remove-Item -LiteralPath $verificationFile -Force -ErrorAction SilentlyContinue
    }

    # Validate the production Worker config without deploying it.
    $dryRunOutput = & $WranglerCommand deploy --dry-run 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Het R2-object is geüpload en geverifieerd, maar de Worker dry-run faalde. De Worker is niet gedeployed. $($dryRunOutput -join ' ')"
    }

    Write-Host ""
    Write-Host "BiNaS 7 staat privé in Cloudflare R2 en de volledige SHA-256-controle is geslaagd."
    Write-Host "Bucket: $BucketName (EU-jurisdictie)"
    Write-Host "Object: $ObjectKey"
    Write-Host "SHA-256: $ExpectedSha256"
    Write-Host "Publieke r2.dev-toegang: uitgeschakeld"
    Write-Host "Worker-binding: BINAS_PRIVATE (alleen productieconfiguratie)"
    Write-Host "Worker-deployment: bewust overgeslagen; AI_ENABLED blijft false."
}
finally {
    Pop-Location
}
