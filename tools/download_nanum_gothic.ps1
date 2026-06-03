param(
    [string]$OutputDir = "third_party\fonts\nanumgothic"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$fontDir = Join-Path $repoRoot $OutputDir
$fontPath = Join-Path $fontDir "NanumGothic-Regular.ttf"
$licensePath = Join-Path $fontDir "OFL.txt"

New-Item -ItemType Directory -Force -Path $fontDir | Out-Null

if (-not (Test-Path -LiteralPath $fontPath)) {
    Invoke-WebRequest `
        -Uri "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Regular.ttf" `
        -OutFile $fontPath
}

if (-not (Test-Path -LiteralPath $licensePath)) {
    Invoke-WebRequest `
        -Uri "https://raw.githubusercontent.com/google/fonts/main/ofl/nanumgothic/OFL.txt" `
        -OutFile $licensePath
}

Write-Host "Font: $fontPath"
Write-Host "License: $licensePath"
