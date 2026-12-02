$ErrorActionPreference = "Stop"

Set-Location (Split-Path $PSScriptRoot -Parent)

$stage = Join-Path (Get-Location).Path "build\online-payload"

$files = git ls-files -- quicktray.py core ui QuickTray.ico QuickTray.png QuickTray.svg requirements.txt LICENSE PRIVACY.md ONLINE_INSTALLATION.md ONLINE_THIRD_PARTY_NOTICES.md

if ($LASTEXITCODE -ne 0 -or -not $files) {
    throw "Unable to retrieve application inventory."
}

if (Test-Path -LiteralPath $stage) {
    Remove-Item -LiteralPath $stage -Recurse -Force
}

New-Item -ItemType Directory -Force $stage | Out-Null

foreach ($file in $files) {
    $destination = Join-Path $stage $file

    New-Item -ItemType Directory -Force `
        (Split-Path $destination -Parent) | Out-Null

    Copy-Item -LiteralPath $file -Destination $destination -Force
}

Write-Host "PASS: Application payload prepared."
Write-Host "Files prepared:" $files.Count
