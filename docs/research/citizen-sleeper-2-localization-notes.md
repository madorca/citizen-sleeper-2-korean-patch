# Citizen Sleeper 2 Localization Notes

## Environment

- Game install: `D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector`
- Game version: `1.2.23`
- Unity version from launch log: `2022.3.40f1`
- Main data folder: `Citizen Sleeper 2_Data`

## Confirmed Middleware

- PlayMaker: `Citizen Sleeper 2_Data\Managed\PlayMaker.dll`
- Ink: `Citizen Sleeper 2_Data\Managed\Ink-Libraries.dll`
- Pixel Crushers Dialogue System: visible in serialized type names and `Assembly-CSharp-firstpass.dll`
- TextMeshPro: `Citizen Sleeper 2_Data\Managed\Unity.TextMeshPro.dll`

## Current Hypothesis

The large story and localization payload is most likely serialized in `sharedassets0.assets`, with dialogue/UI controllers in `resources.assets` and/or `sharedassets2.assets`. First PoC should replace a small string in an existing official language slot before attempting to add Korean as a new language.

## Probe Findings

`python tools\asset_probe.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --limit 80`

### `resources.assets`

- SHA-256: `efb0f5c0950bcd644421a56ffe7e8d234f05516afad7a60c66ce8ced5d5f18a3`
- Object counts include `TextAsset:5`, `Font:2`, `MonoBehaviour:64`.
- Relevant text/font objects:
  - `TextAsset` path_id `131`: `LineBreaking Leading Characters`
  - `TextAsset` path_id `132`: `LineBreaking Following Characters`
  - `Font` path_id `153`: `orange kid`
  - `Font` path_id `154`: `LiberationSans`
  - `GameObject` path_id `198`: `Default Dialogue UI`

### `sharedassets0.assets`

- SHA-256: `ea40b807872899fd204c7839092bb3ab03e3e091216cb6171f375810d5122d10`
- Object counts include `TextAsset:4`, `Font:18`, `MonoBehaviour:690`.
- Primary story/localization candidates:
  - `TextAsset` path_id `395`: `CS-Main Ink`
  - `TextAsset` path_id `396`: `CS-Main Ink`
  - `TextAsset` path_id `397`: `CS-Main Ink`
  - `TextAsset` path_id `398`: `CS-Main Ink`
- Font candidates:
  - `Material` path_id `2`: `DelaGothicOne-Regular Atlas Material`
  - `Material` path_id `4`: `Kontrapunkt-Light SDF Material`
  - `Texture2D` path_id `261`: `DelaGothicOne-Regular SDF Atlas`
  - `Font` path_id `485`: `NotoSansSC-Black`
  - `Font` path_id `487`: `NotoSerifJP-Regular`
  - `Font` path_id `488`: `Kosugi-Regular`
  - `Font` path_id `493`: `NotoSerifSC-Regular`
  - `Font` path_id `495`: `NotoSansSC-Light`
  - `Font` path_id `496`: `DelaGothicOne-Regular`

### `sharedassets2.assets`

- SHA-256: `a2b98fcd0d5b676f06d2b2bab9e2394bc210f323fee75f8889711de2fa5078f1`
- Object counts include `MonoBehaviour:81`, `GameObject:46`.
- Relevant controller candidate:
  - `GameObject` path_id `493`: `CS Dialogue Manager`

## Immediate Next Questions

- Map `CS-Main Ink` path IDs `395`-`398` to actual languages. Current mapping:
  - `395`: English, length `1649725`, text SHA-256 `b21adcd1fa72df0914cab0a3a13b81b65f37173aa1357b6093d90c4dc70627eb`
  - `396`: French, length `1929403`, text SHA-256 `d9875c69a40894e00ea7c29ce2431dac653f2420d24cb6ebdc644a633904aec2`
  - `397`: Simplified Chinese, length `959156`, text SHA-256 `dcde347067910bcc6dddaa7b707c5773e970c0395846b19a3ed323b0e10c4614`
  - `398`: Japanese, length `1077072`, text SHA-256 `e102d8a105d0f6eeaf1960357118f469d9eda5315de2985fbb67bb773c809d97`
- Determine whether UnityPy can serialize a modified `TextAsset` back into `sharedassets0.assets` for a small backed-up PoC.
- Determine whether existing CJK font assets include Hangul. If not, add or replace TMP fallback assets.

## Install/Restore PoC

- `tools\install_patch.ps1` now calls `tools\apply_patch.py` and patches the user's local installed asset directly.
- The patch workflow does not require distributing a full `sharedassets0.assets`.
- Verified install:
  - Original hash: `ea40b807872899fd204c7839092bb3ab03e3e091216cb6171f375810d5122d10`
  - Replacements: `2`
  - Patched hash: `887322bdef66cddfe8b6968b66c2e44ddb0b5aeba62c4877da42f8022e7ba516`
  - Reopened patched asset and verified both Korean entries by JSON pointer.
- Verified launch:
  - Patched game launched through direct exe with `-logFile`.
  - Log reached `Finished showing splash screen`.
  - Direct exe launch still reports Steam API init failure, same as the unpatched launch check.
- Verified restore:
  - Restored hash returned to `ea40b807872899fd204c7839092bb3ab03e3e091216cb6171f375810d5122d10`.

## Font Probe

`python tools\probe_fonts.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --output docs\research\font_probe.json`

- Unity `Font` objects were found in `resources.assets` and `sharedassets0.assets`.
- No inspected `Font` object exposed embedded raw TTF/OTF bytes through UnityPy.
- Names present include `NotoSansSC-Black`, `NotoSansSC-Light`, `NotoSerifJP-Regular`, `NotoSerifSC-Regular`, `Kosugi-Regular`, and `DelaGothicOne-Regular`.
- Because the game uses TextMeshPro SDF assets, Hangul support cannot be proven from `Font` objects alone. In-game rendering or TMP FontAsset patching remains required.

## TMP Korean Fallback Candidate

`python tools\probe_tmp_bundle.py "D:\Steam\steamapps\common\Moonless Moon\arialuni_sdf_u2019" --game-unity-version 2022.3.40f1`

- The inspected file is a UnityFS AssetBundle built with Unity `2019.1.0f2`.
- It contains one `TMP_FontAsset` named `ARIALUNI SDF`, one `8192x8192` atlas texture, one material, and TextMeshPro shader data.
- The serialized TMP tables include `48,953` codepoints and all `11,172` modern Hangul syllables.
- The sample string `가나다라마바사아자차카타파하한글` is fully supported.
- Metadata still reports `Arial Unicode MS Regular`; there is no serialized `Nanum Gothic` name. This proves Hangul TMP coverage, not the original source font identity.
- Citizen Sleeper 2 uses Unity `2022.3.40f1`, so this Unity 2019 bundle is a prototype compatibility risk. The final public patch should build a fresh Unity 2022 TMP SDF bundle from a redistributable Korean font, preferably Nanum Gothic, rather than distributing a file copied from another installed game.
- Later work replaced this as the preferred path with direct runtime TTF loading from Nanum Gothic, avoiding the need to distribute any copied TMP bundle.

Additional CS2 scan:

- `rg` and UnityPy inspection show TextMeshPro shaders and many SDF atlas/material names in `resources.assets`, `sharedassets0.assets`, and scene `level*` files.
- A first UnityPy pass did not expose CS2 `TMP_FontAsset` MonoBehaviour character tables directly, so the current likely implementation paths are:
  - runtime injection: load a Korean TMP AssetBundle and add it to TextMeshPro fallback fonts, or
  - asset patching: locate the serialized TMP font asset/fallback references with a lower-level Unity asset tool and append the Korean fallback.

## Runtime Font Loader Path

- CS2 has no `GameAssembly.dll` and includes normal `Citizen Sleeper 2_Data\Managed` assemblies, so it is a Unity Mono build rather than IL2CPP.
- This makes a BepInEx 5 Mono plugin viable for the first distributable font workflow.
- `plugins\CitizenSleeper2KoreanFontLoader` builds a small plugin that:
  - loads a Korean TMP font AssetBundle from `BepInEx\plugins\CitizenSleeper2KoreanPatch\fonts`,
  - adds the loaded `TMP_FontAsset` to `TMP_Settings.fallbackFontAssets`,
  - appends it to existing `TMP_FontAsset.fallbackFontAssetTable` values found at runtime,
  - refreshes loaded `TMP_Text` objects.
- Build verified locally against CS2 managed assemblies and a BepInEx 5 Mono core folder:
  - `powershell -ExecutionPolicy Bypass -File tools\build_font_loader.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -BepInExCoreDir "D:\Steam\steamapps\common\GNOSIA\BepInEx\core"`
  - Output: `plugins\CitizenSleeper2KoreanFontLoader\bin\Release\CitizenSleeper2KoreanFontLoader.dll`
- Remaining proof needed:
  - Expand visual QA beyond the first opening line.
  - Replace the 2-entry sample with the full Korean translation.

Runtime verification with prototype bundle:

- Installed BepInEx `5.4.23.5` from the official GitHub release into the local CS2 folder.
- Rebuilt `CitizenSleeper2KoreanFontLoader.dll` against the local CS2 managed assemblies and BepInEx 5 core.
- Installed the sample text patch plus `D:\Steam\steamapps\common\Moonless Moon\arialuni_sdf_u2019` as a prototype font bundle.
- `BepInEx\LogOutput.log` confirms:
  - `BepInEx 5.4.23.5 - Citizen Sleeper 2`
  - `Running under Unity v2022.3.40.13360550`
  - `Loading [Citizen Sleeper 2 Korean Font Loader 0.1.0]`
  - `Loaded Korean TMP font 'ARIALUNI SDF'`
  - `Installed Korean TMP fallback 'ARIALUNI SDF'. Patched font assets: 18, refreshed texts: 360.`
- Window screenshot captured at `build\screenshots\cs2_newgame_03_wait.png` shows the sample Korean opening line rendered without missing glyph boxes:
  - `깨어나기 직전, 의식이라는 생각이 떠오르기 전의 어둠 속에서, 당신은 흩어진 자신의 조각들을 찾아 헤맨다.`

Runtime verification with bundled Nanum Gothic TTF:

- Downloaded `NanumGothic-Regular.ttf` and `OFL.txt` from the Google Fonts repository.
- The OFL file states Nanum Gothic is licensed under the SIL Open Font License 1.1.
- Unity batch AssetBundle generation was attempted but blocked by the local Unity editor license: `No valid Unity Editor license found. Please activate your license.`
- The plugin was updated to avoid the AssetBundle requirement:
  - registers `NanumGothic-Regular.ttf` with `AddFontResourceEx(..., FR_PRIVATE)`,
  - creates a dynamic `TMP_FontAsset` directly from the TTF path,
  - verifies the Hangul probe `가나다라마바사아자차카타파하한글`,
  - adds the generated TMP font as fallback.
- `BepInEx\LogOutput.log` confirms:
  - `Registered private font file ... NanumGothic-Regular.ttf result=2`
  - `Created dynamic Korean TMP font from font file ... NanumGothic-Regular.ttf`
  - `Installed Korean TMP fallback ... Patched font assets: 18, refreshed texts: 360.`
- Window screenshot captured at `build\screenshots\cs2_nanum_ttf_runtime_proof.png` shows the same sample Korean opening line rendered without missing glyph boxes using only bundled Nanum Gothic TTF.
