param(
    [string]$Version = "poc-0.1",
    [string]$OutputDir = "dist\release"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$outputRoot = Join-Path $repoRoot $OutputDir
$packageName = "CitizenSleeper2KoreanPatch-$Version"
$packageRoot = Join-Path $outputRoot $packageName
$zipPath = Join-Path $outputRoot "$packageName.zip"

if (Test-Path -LiteralPath $packageRoot) {
    Remove-Item -LiteralPath $packageRoot -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $packageRoot | Out-Null

$files = @(
    "Check-Status.ps1",
    "Diagnose-Install.ps1",
    "Install-KoreanPatch.ps1",
    "Restore-Original.ps1",
    "README.md",
    "README.ko.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "THIRD_PARTY_NOTICES.md",
    "docs\translation-workflow.ko.md",
    "patch_manifest.json",
    "requirements.txt",
    "tools\apply_patch.py",
    "tools\build_font_loader.ps1",
    "tools\build_tmp_font_bundle.ps1",
    "tools\create_translation_chunks.py",
    "tools\create_translation_template.py",
    "tools\diagnose_install.py",
    "tools\download_nanum_gothic.ps1",
    "tools\extract_text.py",
    "tools\find_game_dir.py",
    "tools\install_patch.ps1",
    "tools\patch_level0_ui.py",
    "tools\patch_level_labels.py",
    "tools\patch_sharedassets_ui.py",
    "tools\merge_translation_chunks.py",
    "tools\probe_tmp_bundle.py",
    "tools\translation_status.py",
    "tools\validate_translation.py",
    "tools\verify_release_package.py",
    "tools\check_public_safety.py",
    "tools\smoke_release_install.py",
    "plugins\CitizenSleeper2KoreanFontLoader\CitizenSleeper2KoreanFontLoader.cs",
    "plugins\CitizenSleeper2KoreanFontLoader\CitizenSleeper2KoreanFontLoader.csproj",
    "third_party\fonts\nanumgothic\NanumGothic-Regular.ttf",
    "third_party\fonts\nanumgothic\OFL.txt",
    "translations\ko\sample_patch.json"
)

foreach ($relative in $files) {
    $source = Join-Path $repoRoot $relative
    $destination = Join-Path $packageRoot $relative
    if (-not (Test-Path -LiteralPath $source)) {
        throw "Missing release file: $relative"
    }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
    Copy-Item -LiteralPath $source -Destination $destination -Force
}

$fontLoaderDll = Join-Path $repoRoot "plugins\CitizenSleeper2KoreanFontLoader\bin\Release\CitizenSleeper2KoreanFontLoader.dll"
if (Test-Path -LiteralPath $fontLoaderDll) {
    $destination = Join-Path $packageRoot "plugins\CitizenSleeper2KoreanFontLoader\bin\Release\CitizenSleeper2KoreanFontLoader.dll"
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
    Copy-Item -LiteralPath $fontLoaderDll -Destination $destination -Force
}

$forbidden = Get-ChildItem -LiteralPath $packageRoot -Recurse -File | Where-Object {
    $_.Name -match '\.(assets|resS|resource|bundle)$' -or $_.Length -gt 10MB
}
if ($forbidden) {
    $names = ($forbidden | ForEach-Object { $_.FullName }) -join "`n"
    throw "Release package contains forbidden large/game asset files:`n$names"
}

if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}
Compress-Archive -LiteralPath $packageRoot -DestinationPath $zipPath -Force

python (Join-Path $repoRoot "tools\verify_release_package.py") $zipPath
if ($LASTEXITCODE -ne 0) {
    throw "Release package verification failed with exit code $LASTEXITCODE"
}

python (Join-Path $repoRoot "tools\smoke_release_install.py") $zipPath
if ($LASTEXITCODE -ne 0) {
    throw "Release package smoke test failed with exit code $LASTEXITCODE"
}

Write-Host "Release package created: $zipPath"
