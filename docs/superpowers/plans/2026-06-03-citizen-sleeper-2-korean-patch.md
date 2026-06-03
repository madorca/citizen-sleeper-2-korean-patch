# Citizen Sleeper 2 Korean Patch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a distributable Korean patch workflow for Citizen Sleeper 2: Starward Vector that lets players apply Korean text and required fonts to an installed Steam copy.

**Architecture:** Use a non-destructive external project that extracts localizable Unity/Ink/PixelCrushers text into structured translation files, validates Korean coverage, and builds an installer-style patch package. The first milestone proves a small in-game Korean text replacement without modifying original files until backup and restore are implemented.

**Tech Stack:** PowerShell launcher scripts, Python 3.12 tooling, UnityPy or AssetTools-based asset inspection, TextMeshPro font replacement/fallback assets, optional BepInEx/Harmony runtime patch if direct asset patching proves too brittle.

---

## File Structure

- `docs/research/citizen-sleeper-2-localization-notes.md`: Living notes for findings, asset names, object IDs, and language behavior.
- `tools/asset_probe.py`: Scans Unity asset files and reports TextAsset, MonoBehaviour, font, and likely localization objects without dumping copyrighted full text.
- `tools/extract_text.py`: Extracts identified text resources into patch-owned JSON/JSONL files with IDs and short previews.
- `tools/build_patch.py`: Builds a patch package from Korean translation files and validated asset targets.
- `tools/install_patch.ps1`: End-user installer that locates the Steam game, backs up changed files, applies patch files, and writes an install log.
- `translations/ko/sample_patch.json`: Small hand-written Korean proof-of-concept translation set.
- `patch_manifest.json`: Machine-readable manifest with supported game version, target files, hashes, backups, and patch strategy.
- `tests/test_manifest.py`: Verifies manifest shape, hashes, and path safety.
- `tests/test_translation_schema.py`: Verifies translation JSON contains stable IDs, Korean text, and no missing required fields.

## Task 1: Asset Probe PoC

**Files:**
- Create: `tools/asset_probe.py`
- Create: `docs/research/citizen-sleeper-2-localization-notes.md`

- [ ] **Step 1: Install asset inspection dependency**

Run:

```powershell
python -m pip install UnityPy
```

Expected: `Successfully installed UnityPy` or `Requirement already satisfied`.

- [ ] **Step 2: Create the probe script**

The script must accept `--game-dir`, scan `resources.assets`, `sharedassets0.assets`, and `sharedassets2.assets`, and print object type/name/path_id plus short previews only.

- [ ] **Step 3: Run the probe**

Run:

```powershell
python tools/asset_probe.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --limit 80
```

Expected: a compact report showing candidate TextAsset/MonoBehaviour/font objects and no full story dumps.

- [ ] **Step 4: Record findings**

Update `docs/research/citizen-sleeper-2-localization-notes.md` with exact asset files and candidate object names/path IDs.

## Task 2: Translation Schema

**Files:**
- Create: `translations/ko/sample_patch.json`
- Create: `tests/test_translation_schema.py`

- [ ] **Step 1: Add a sample translation JSON**

Use stable fields: `asset_file`, `path_id`, `entry_id`, `source_preview`, `ko`.

- [ ] **Step 2: Add schema tests**

Tests must reject empty Korean strings, missing IDs, and entries with only ASCII in `ko`.

- [ ] **Step 3: Run schema tests**

Run:

```powershell
python -m pytest tests/test_translation_schema.py -q
```

Expected: all schema tests pass.

## Task 3: Patch Strategy Decision

**Files:**
- Create: `patch_manifest.json`
- Modify: `docs/research/citizen-sleeper-2-localization-notes.md`

- [ ] **Step 1: Hash target files**

Record SHA-256 for `BundleVersion.txt`, `sharedassets0.assets`, `resources.assets`, and any selected target files.

- [ ] **Step 2: Choose first patch path**

Prefer direct asset patch only if the selected text object can be serialized back reliably. Choose BepInEx runtime patch if object replacement risks corrupting Unity serialized data.

- [ ] **Step 3: Write manifest**

Manifest must include game version `1.2.23`, Unity version `2022.3.40f1`, target file hashes, patch strategy, and backup paths.

## Task 4: Installer Skeleton

**Files:**
- Create: `tools/install_patch.ps1`
- Create: `tests/test_manifest.py`

- [ ] **Step 1: Implement dry-run installer**

Installer must support `-GameDir`, `-DryRun`, and `-Restore`. In dry-run, it validates files and prints intended actions without writing to the game directory.

- [ ] **Step 2: Add manifest tests**

Tests must verify that target paths are relative, hashes are valid SHA-256, and backup operations cannot escape the game directory.

- [ ] **Step 3: Run dry-run**

Run:

```powershell
powershell -ExecutionPolicy Bypass -File tools/install_patch.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" -DryRun
```

Expected: reports supported version and planned file operations.

## Task 5: In-Game Korean Proof

**Files:**
- Modify: selected patch tooling from earlier tasks
- Update: `docs/research/citizen-sleeper-2-localization-notes.md`

- [ ] **Step 1: Build a tiny Korean patch**

Replace one low-risk menu or early dialogue string in an existing non-English language slot.

- [ ] **Step 2: Apply to a backed-up local copy**

Never write to the Steam install before backup verification passes.

- [ ] **Step 3: Launch through Steam or with logging**

Run the game and verify the Korean string renders with readable glyphs.

- [ ] **Step 4: Document screenshot/log evidence**

Record the tested language slot, visible string, font behavior, and any layout issues.

## Self-Review

- Spec coverage: The plan covers text discovery, translation data, patch packaging, installer safety, and in-game proof.
- Placeholder scan: No task depends on unspecified implementation details without an explicit discovery step.
- Type consistency: Translation and manifest field names are consistent across planned files.
