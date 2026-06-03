param(
    [string]$GameDir = "",
    [switch]$DryRun,
    [switch]$KeepFontLoader,
    [switch]$SkipDependencyInstall
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$installer = Join-Path $root "tools\install_patch.ps1"
$argsList = @(
    "-ExecutionPolicy", "Bypass",
    "-File", $installer,
    "-Restore"
)

if (-not $KeepFontLoader) {
    $argsList += "-RemoveFontLoader"
}
if ($GameDir) {
    $argsList += @("-GameDir", $GameDir)
}
if ($DryRun) {
    $argsList += "-DryRun"
}
if ($SkipDependencyInstall) {
    $argsList += "-SkipDependencyInstall"
}

& powershell @argsList
if ($LASTEXITCODE -ne 0) {
    throw "Restore failed with exit code $LASTEXITCODE"
}
