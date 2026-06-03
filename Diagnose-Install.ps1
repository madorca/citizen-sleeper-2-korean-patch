param(
    [string]$GameDir = "",
    [string]$Output = "diagnostics\cs2_korean_patch_diagnosis.json"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$diagnose = Join-Path $root "tools\diagnose_install.py"
$argsList = @(
    $diagnose,
    "--output", (Join-Path $root $Output)
)

if ($GameDir) {
    $argsList += @("--game-dir", $GameDir)
}

python @argsList
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Diagnosis found an issue. See $Output for details."
}
