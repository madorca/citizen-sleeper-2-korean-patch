param(
    [string]$UnityExe = "C:\Program Files\Unity\Hub\Editor\2023.1.9f1\Editor\Unity.exe",

    [string]$SourceFont = "third_party\fonts\nanumgothic\NanumGothic-Regular.ttf",

    [string]$OutputDir = "dist\font_bundle",

    [string]$ProjectDir = "unity\TmpFontBundleBuilder"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$unityPath = $UnityExe
$projectPath = Join-Path $repoRoot $ProjectDir
$sourceFontPath = Join-Path $repoRoot $SourceFont
$outputPath = Join-Path $repoRoot $OutputDir
$logPath = Join-Path $repoRoot "build\unity_tmp_font_bundle.log"

if (-not (Test-Path -LiteralPath $unityPath)) {
    throw "Unity editor not found: $unityPath"
}
if (-not (Test-Path -LiteralPath $sourceFontPath)) {
    throw "Source font not found: $sourceFontPath. Run tools\download_nanum_gothic.ps1 first."
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $logPath) | Out-Null
New-Item -ItemType Directory -Force -Path $outputPath | Out-Null

& $unityPath `
    -batchmode `
    -quit `
    -nographics `
    -projectPath $projectPath `
    -executeMethod BuildKoreanTmpFontBundle.Build `
    -sourceFont $sourceFontPath `
    -outputDir $outputPath `
    -logFile $logPath

if ($LASTEXITCODE -ne 0) {
    if (Test-Path -LiteralPath $logPath) {
        Get-Content -LiteralPath $logPath -Tail 120
    }
    throw "Unity TMP font bundle build failed with exit code $LASTEXITCODE"
}

$bundle = Join-Path $outputPath "cs2_ko_tmp_font.bundle"
if (-not (Test-Path -LiteralPath $bundle)) {
    throw "Expected bundle was not created: $bundle"
}

Write-Host "Built: $bundle"
