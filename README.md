# Citizen Sleeper 2 Korean Patch Workflow

This repository contains a local patch workflow for **Citizen Sleeper 2: Starward Vector**.

The patcher does not distribute original game assets. It reads the user's installed Steam copy, verifies the supported asset hash, backs up the original file, and injects Korean translation entries into the local Unity Ink TextAsset.

Korean user instructions are available in `README.ko.md`.

Latest public builds are attached to GitHub Releases:

```text
https://github.com/madorca/citizen-sleeper-2-korean-patch/releases
```

## Current Status

- Supported game version: `1.2.23`
- Unity version observed: `2022.3.40f1`
- Current patch payload: proof-of-concept Korean replacement for 2 early English Ink strings
- Target asset: `Citizen Sleeper 2_Data/sharedassets0.assets`
- Text object: `CS-Main Ink`, path ID `395`

This is not a complete Korean translation yet. It proves the installation and local asset rewrite workflow.

## Install Dry Run

If the game is installed through Steam, the installer can usually find it automatically:

```powershell
powershell -ExecutionPolicy Bypass -File Install-KoreanPatch.ps1 -DryRun
```

```powershell
powershell -ExecutionPolicy Bypass -File tools\install_patch.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -DryRun
```

Check the current install state:

```powershell
powershell -ExecutionPolicy Bypass -File Check-Status.ps1
```

Useful states:

- `original-supported`: the target asset matches the supported clean game hash.
- `patched-matching-translation`: the target asset is already patched with the selected translation.
- `modified-or-patched`: the target asset differs from the supported hash and does not match the selected translation.

Create a diagnostic report for support:

```powershell
powershell -ExecutionPolicy Bypass -File Diagnose-Install.ps1
```

## Install Sample Patch

```powershell
powershell -ExecutionPolicy Bypass -File Install-KoreanPatch.ps1
```

The installer checks for Python and installs `requirements.txt` dependencies if `UnityPy` is missing.

The installer creates a backup under:

```text
<GameDir>\_korean_patch_backup\
```

Re-running the installer with the same translation is safe. If the current asset already contains the selected Korean entries, it reports `already-installed` instead of failing.

## Font Loader Install

Citizen Sleeper 2 uses Unity Mono, so the current font strategy is a small BepInEx 5 plugin that registers the bundled Nanum Gothic TTF as a process-private font, creates a dynamic Korean TextMeshPro font asset, and appends it to TMP fallback tables at runtime.

Prerequisites:

- `plugins\CitizenSleeper2KoreanFontLoader\bin\Release\CitizenSleeper2KoreanFontLoader.dll` built or included in the release package.

Build the plugin locally:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_font_loader.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -BepInExCoreDir "D:\path\to\BepInEx\core"
```

Install the text patch plus the font loader:

```powershell
powershell -ExecutionPolicy Bypass -File tools\install_patch.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -InstallBepInEx -InstallFontLoader
```

The plugin, `NanumGothic-Regular.ttf`, and `OFL.txt` are copied to:

```text
<GameDir>\BepInEx\plugins\CitizenSleeper2KoreanPatch\
```

## Restore Original Asset

```powershell
powershell -ExecutionPolicy Bypass -File Restore-Original.ps1
```

Remove the text patch and this patch's BepInEx font loader files:

```powershell
powershell -ExecutionPolicy Bypass -File Restore-Original.ps1
```

`-RemoveFontLoader` removes only `BepInEx\plugins\CitizenSleeper2KoreanPatch`. It does not remove BepInEx itself, because another mod may be using it.

## Development Commands

Probe localization candidates:

```powershell
python tools\asset_probe.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --limit 80
```

Probe a TextMeshPro font AssetBundle for Korean coverage, if using the optional bundle path:

```powershell
python tools\probe_tmp_bundle.py "D:\path\to\korean_tmp_font_bundle" --game-unity-version 2022.3.40f1
```

Extract English Ink strings into a local, non-distributed JSONL file:

```powershell
python tools\extract_text.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --language en --output translations\source_en.jsonl
```

Run tests:

```powershell
python -m pytest tests\test_apply_patch.py tests\test_manifest.py tests\test_translation_schema.py -q
```

Check translation progress:

```powershell
python tools\translation_status.py --translation translations\ko\sample_patch.json
```

Validate a distributable translation file:

```powershell
python tools\validate_translation.py --translation translations\ko\sample_patch.json
```

Create a distributable zip that excludes original game assets:

```powershell
powershell -ExecutionPolicy Bypass -File tools\package_release.ps1 -Version "poc-0.1"
```

Verify an existing release zip:

```powershell
python tools\verify_release_package.py dist\release\CitizenSleeper2KoreanPatch-poc-0.1.zip
```

## Translation Workflow

Extract source strings locally. This file is private work data and is not included in release zips:

```powershell
python tools\extract_text.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --language en --output translations\source_en.jsonl
```

Split the extracted source into private translator chunks:

```powershell
python tools\create_translation_chunks.py --source translations\source_en.jsonl --output-dir translations\work\ko_chunks --chunk-size 500 --include-full-source
```

After translators fill `ko` fields, merge translated chunks into a distributable patch JSON. Full source text is stripped automatically:

```powershell
python tools\merge_translation_chunks.py --input-dir translations\work\ko_chunks --output translations\ko\merged_patch.json
python tools\validate_translation.py --translation translations\ko\merged_patch.json
```

Install a completed translation file:

```powershell
powershell -ExecutionPolicy Bypass -File tools\install_patch.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -Translation translations\ko\merged_patch.json -InstallBepInEx -InstallFontLoader
```

## Font Notes

`tools\probe_fonts.py` can inspect Unity `Font` objects, but the current build's relevant UI text is primarily TextMeshPro SDF-based. The probe did not find embedded raw TTF data in Unity `Font` objects.

An existing local TMP bundle named `arialuni_sdf_u2019` was inspected as a possible Korean fallback prototype. It contains one `TMP_FontAsset`, an `8192x8192` atlas, and complete modern Hangul syllable coverage (`11,172` syllables). Its bundle header targets Unity `2019.1.0f2`, while Citizen Sleeper 2 uses Unity `2022.3.40f1`, so it should be treated as a useful proof source, not the final distributable font file.

For public release, the patch does not redistribute a font bundle copied from another installed game. It includes Nanum Gothic from Google Fonts under the SIL Open Font License 1.1 and lets the plugin create the TMP fallback at runtime.

`CitizenSleeper2KoreanFontLoader` implements the runtime fallback path. It first looks for `NanumGothic-Regular.ttf` or `NanumGothic.ttf` under the plugin `fonts` folder. It also retains an optional TMP AssetBundle path for testing, looking for `cs2_ko_tmp_font`, `cs2_ko_tmp_font.bundle`, or `arialuni_sdf_u2019`.

Runtime proof with bundled Nanum Gothic TTF:

- BepInEx `5.4.23.5` starts under CS2 Unity `2022.3.40`.
- The plugin registers `NanumGothic-Regular.ttf` as a private process font.
- The plugin creates a dynamic Korean TMP font asset from that TTF.
- The plugin log reports `Patched font assets: 18, refreshed texts: 360`.
- The two-entry Korean sample renders in the opening scene without missing glyph boxes.

## Next Work

- Replace the 2-entry sample with a full Korean translation set.
- Decide whether to patch the English slot or one official non-English slot for public release.
- Expand visual QA beyond the first opening line and check Korean layout in menus, dialogue, and choice buttons.
