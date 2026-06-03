param(
    [Parameter(Mandatory = $true)]
    [string]$GameDir,

    [string]$BepInExCoreDir = "",

    [string]$Configuration = "Release"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$project = Join-Path $repoRoot "plugins\CitizenSleeper2KoreanFontLoader\CitizenSleeper2KoreanFontLoader.csproj"
$managedDir = Join-Path $GameDir "Citizen Sleeper 2_Data\Managed"

if (-not (Test-Path -LiteralPath $managedDir)) {
    throw "Managed assembly folder not found: $managedDir"
}

if (-not $BepInExCoreDir) {
    $candidate = Join-Path $GameDir "BepInEx\core"
    if ((Test-Path -LiteralPath (Join-Path $candidate "BepInEx.dll")) -or (Test-Path -LiteralPath (Join-Path $candidate "BepInEx.Unity.dll"))) {
        $BepInExCoreDir = $candidate
    }
}

$bepInExAssembly = Join-Path $BepInExCoreDir "BepInEx.dll"
if (-not (Test-Path -LiteralPath $bepInExAssembly)) {
    $bepInExAssembly = Join-Path $BepInExCoreDir "BepInEx.Unity.dll"
}

if (-not $BepInExCoreDir -or -not (Test-Path -LiteralPath $bepInExAssembly)) {
    throw "BepInEx core directory is required. Pass -BepInExCoreDir pointing to a BepInEx 5 Mono core folder."
}

dotnet build $project `
    -c $Configuration `
    -p:GameManagedDir="$managedDir" `
    -p:BepInExCoreDir="$BepInExCoreDir" `
    -p:BepInExAssembly="$bepInExAssembly"

if ($LASTEXITCODE -ne 0) {
    throw "Font loader build failed with exit code $LASTEXITCODE"
}
