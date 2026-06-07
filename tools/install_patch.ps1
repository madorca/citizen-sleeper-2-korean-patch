param(
    [string]$GameDir = "",

    [string]$Translation = "translations\ko\sample_patch.json",

    [switch]$DryRun,

    [switch]$Restore,

    [switch]$Status,

    [switch]$InstallFontLoader,

    [switch]$RemoveFontLoader,

    [switch]$InstallBepInEx,

    [string]$BepInExVersion = "5.4.23.5",

    [switch]$SkipTextPatch,

    [switch]$SkipUiPatch,

    [switch]$SkipSharedUiPatch,

    [switch]$SkipLevelLabelPatch,

    [string]$FontBundle = "",

    [string]$FontFile = "",

    [switch]$SkipDependencyInstall
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$pythonScript = Join-Path $repoRoot "tools\apply_patch.py"
$sharedUiPatchScript = Join-Path $repoRoot "tools\patch_sharedassets_ui.py"
$uiPatchScript = Join-Path $repoRoot "tools\patch_level0_ui.py"
$levelLabelPatchScript = Join-Path $repoRoot "tools\patch_level_labels.py"
$findGameScript = Join-Path $repoRoot "tools\find_game_dir.py"
$manifest = Join-Path $repoRoot "patch_manifest.json"
$translationPath = Join-Path $repoRoot $Translation
$requirements = Join-Path $repoRoot "requirements.txt"

if ($InstallFontLoader -and $Restore) {
    throw "-InstallFontLoader cannot be combined with -Restore."
}
if ($InstallFontLoader -and $RemoveFontLoader) {
    throw "-InstallFontLoader cannot be combined with -RemoveFontLoader."
}
if (($SkipTextPatch -or $SkipUiPatch -or $SkipSharedUiPatch -or $SkipLevelLabelPatch) -and $Restore) {
    throw "-SkipTextPatch/-SkipUiPatch/-SkipSharedUiPatch/-SkipLevelLabelPatch cannot be combined with -Restore."
}
if ($Status -and ($Restore -or $SkipTextPatch -or $SkipUiPatch -or $SkipSharedUiPatch -or $SkipLevelLabelPatch -or $InstallFontLoader -or $RemoveFontLoader -or $InstallBepInEx)) {
    throw "-Status cannot be combined with install, restore, or font loader options."
}

function Install-BepInEx {
    param(
        [string]$TargetGameDir,
        [string]$Version,
        [bool]$WhatIfOnly
    )

    $coreDll = Join-Path $TargetGameDir "BepInEx\core\BepInEx.dll"
    if (Test-Path -LiteralPath $coreDll) {
        Write-Host "BepInEx is already installed: $coreDll"
        return
    }

    $zipName = "BepInEx_win_x64_$Version.zip"
    $url = "https://github.com/BepInEx/BepInEx/releases/download/v$Version/$zipName"
    $cacheDir = Join-Path $repoRoot "build\bepinex"
    $zipPath = Join-Path $cacheDir $zipName
    $extractDir = Join-Path $cacheDir "extract-$Version"

    if ($WhatIfOnly) {
        Write-Host "Would download and install BepInEx $Version from $url"
        return
    }

    New-Item -ItemType Directory -Force -Path $cacheDir | Out-Null
    if (-not (Test-Path -LiteralPath $zipPath)) {
        Write-Host "Downloading BepInEx $Version..."
        Invoke-WebRequest -Uri $url -OutFile $zipPath
    }

    if (Test-Path -LiteralPath $extractDir) {
        Remove-Item -LiteralPath $extractDir -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $extractDir | Out-Null
    Expand-Archive -LiteralPath $zipPath -DestinationPath $extractDir -Force

    Copy-Item -LiteralPath (Join-Path $extractDir "BepInEx") -Destination $TargetGameDir -Recurse -Force
    Copy-Item -LiteralPath (Join-Path $extractDir "doorstop_config.ini") -Destination $TargetGameDir -Force
    Copy-Item -LiteralPath (Join-Path $extractDir "winhttp.dll") -Destination $TargetGameDir -Force
    Write-Host "Installed BepInEx $Version to: $TargetGameDir"
}

python --version | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Python is required. Install Python 3.12 or newer and run this script again."
}

if (-not $GameDir) {
    Write-Host "GameDir was not provided. Searching Steam libraries..."
    $detectedGameDir = python $findGameScript
    if ($LASTEXITCODE -ne 0 -or -not $detectedGameDir) {
        throw "Could not find Citizen Sleeper 2 automatically. Pass -GameDir manually."
    }
    $GameDir = $detectedGameDir.Trim()
}

if (-not $SkipDependencyInstall) {
    python -c "import UnityPy" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing Python dependencies from requirements.txt..."
        python -m pip install -r $requirements
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to install Python dependencies."
        }
    }
}

$arguments = @(
    $pythonScript,
    "--game-dir", $GameDir,
    "--manifest", $manifest
)

if ($Status) {
    $arguments += "--status"
} elseif ($Restore) {
    $arguments += "--restore"
} else {
    $arguments += @("--translation", $translationPath)
}

if ($DryRun) {
    $arguments += "--dry-run"
}

Write-Host "Citizen Sleeper 2 Korean Patch"
Write-Host "GameDir: $GameDir"
Write-Host "Mode: $(if ($Status) { 'Status' } elseif ($Restore) { if ($DryRun) { 'DryRun Restore' } else { 'Restore' } } elseif ($DryRun) { 'DryRun Install' } else { 'Install' })"

if ($InstallBepInEx) {
    Install-BepInEx -TargetGameDir $GameDir -Version $BepInExVersion -WhatIfOnly:$DryRun
}

if (-not $SkipTextPatch) {
    python @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Patch command failed with exit code $LASTEXITCODE"
    }
} else {
    Write-Host "Skipping TextAsset patch step."
}

if (-not $Status -and -not $Restore -and -not $SkipSharedUiPatch) {
    $sharedUiArguments = @($sharedUiPatchScript, "--game-dir", $GameDir)
    if ($DryRun) {
        $sharedUiArguments += "--dry-run"
    }
    python @sharedUiArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Shared UI patch command failed with exit code $LASTEXITCODE"
    }
} elseif ($SkipSharedUiPatch) {
    Write-Host "Skipping shared UI/item patch step."
}

if (-not $Status -and -not $SkipUiPatch) {
    $uiArguments = @($uiPatchScript, "--game-dir", $GameDir)
    if ($DryRun) {
        $uiArguments += "--dry-run"
    }
    if ($Restore) {
        $uiArguments += "--restore"
    }
    python @uiArguments
    if ($LASTEXITCODE -ne 0) {
        throw "UI patch command failed with exit code $LASTEXITCODE"
    }
} else {
    Write-Host "Skipping level0 UI patch step."
}

if (-not $Status -and -not $SkipLevelLabelPatch) {
    $levelLabelArguments = @($levelLabelPatchScript, "--game-dir", $GameDir)
    if ($DryRun) {
        $levelLabelArguments += "--dry-run"
    }
    if ($Restore) {
        $levelLabelArguments += "--restore"
    }
    python @levelLabelArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Level label patch command failed with exit code $LASTEXITCODE"
    }
} else {
    Write-Host "Skipping repeated level label patch step."
}

if ($RemoveFontLoader) {
    $pluginDir = Join-Path $GameDir "BepInEx\plugins\CitizenSleeper2KoreanPatch"
    if ($DryRun) {
        Write-Host "Would remove Korean font loader plugin directory: $pluginDir"
    } elseif (Test-Path -LiteralPath $pluginDir) {
        Remove-Item -LiteralPath $pluginDir -Recurse -Force
        Write-Host "Removed Korean font loader plugin directory: $pluginDir"
    } else {
        Write-Host "Korean font loader plugin directory is already absent: $pluginDir"
    }
}

if ($InstallFontLoader) {
    $pluginSource = Join-Path $repoRoot "plugins\CitizenSleeper2KoreanFontLoader\bin\Release\CitizenSleeper2KoreanFontLoader.dll"
    if (-not (Test-Path -LiteralPath $pluginSource)) {
        throw "Font loader plugin is not built: $pluginSource. Run tools\build_font_loader.ps1 first, then package or install again."
    }

    $bepInExCore = Join-Path $GameDir "BepInEx\core"
    if (-not (Test-Path -LiteralPath (Join-Path $bepInExCore "BepInEx.dll")) -and -not ($DryRun -and $InstallBepInEx)) {
        throw "BepInEx 5 Mono is not installed in the game folder. Rerun with -InstallBepInEx, or install BepInEx first."
    }

    $pluginDir = Join-Path $GameDir "BepInEx\plugins\CitizenSleeper2KoreanPatch"
    $fontDir = Join-Path $pluginDir "fonts"
    if (-not $DryRun) {
        New-Item -ItemType Directory -Force -Path $fontDir | Out-Null
        Copy-Item -LiteralPath $pluginSource -Destination (Join-Path $pluginDir "CitizenSleeper2KoreanFontLoader.dll") -Force
    }

    if ($FontBundle) {
        if (-not (Test-Path -LiteralPath $FontBundle)) {
            throw "Font bundle not found: $FontBundle"
        }
        $fontReport = python (Join-Path $repoRoot "tools\probe_tmp_bundle.py") $FontBundle --game-unity-version "2022.3.40f1" | ConvertFrom-Json
        $fontAssets = @($fontReport.tmp_font_assets)
        if (-not $fontAssets -or -not $fontAssets[0].hangul_sample_supported) {
            throw "Font bundle does not pass Hangul TMP coverage check: $FontBundle"
        }
        if (-not $DryRun) {
            Copy-Item -LiteralPath $FontBundle -Destination (Join-Path $fontDir (Split-Path -Leaf $FontBundle)) -Force
        }
        if ($DryRun) {
            Write-Host "Validated Korean TMP font bundle: $FontBundle"
        } else {
            Write-Host "Installed Korean TMP font bundle: $FontBundle"
        }
    } else {
        if (-not $FontFile) {
            $defaultFontFile = Join-Path $repoRoot "third_party\fonts\nanumgothic\NanumGothic-Regular.ttf"
            if (Test-Path -LiteralPath $defaultFontFile) {
                $FontFile = $defaultFontFile
            }
        }
    }

    if ($FontFile) {
        if (-not (Test-Path -LiteralPath $FontFile)) {
            throw "Font file not found: $FontFile"
        }
        if (-not $DryRun) {
            Copy-Item -LiteralPath $FontFile -Destination (Join-Path $fontDir (Split-Path -Leaf $FontFile)) -Force
            $licenseCandidate = Join-Path (Split-Path -Parent $FontFile) "OFL.txt"
            if (Test-Path -LiteralPath $licenseCandidate) {
                Copy-Item -LiteralPath $licenseCandidate -Destination (Join-Path $fontDir "OFL.txt") -Force
            }
        }
        if ($DryRun) {
            Write-Host "Would install Korean TTF font file: $FontFile"
        } else {
            Write-Host "Installed Korean TTF font file: $FontFile"
        }
    }

    if (-not $FontBundle -and -not $FontFile) {
        Write-Warning "No -FontBundle or -FontFile was provided. Hangul fallback will not load until a Korean font is copied to $fontDir."
    }

    if ($DryRun) {
        Write-Host "Would install Korean font loader plugin to: $pluginDir"
    } else {
        Write-Host "Installed Korean font loader plugin to: $pluginDir"
    }
}
