param(
    [string]$GameDir = "",
    [switch]$SkipDependencyInstall
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$installer = Join-Path $root "tools\install_patch.ps1"
$argsList = @(
    "-ExecutionPolicy", "Bypass",
    "-File", $installer,
    "-Status"
)

if ($GameDir) {
    $argsList += @("-GameDir", $GameDir)
}
if ($SkipDependencyInstall) {
    $argsList += "-SkipDependencyInstall"
}

& powershell @argsList
if ($LASTEXITCODE -ne 0) {
    throw "Status check failed with exit code $LASTEXITCODE"
}
