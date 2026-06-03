from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import UnityPy

try:
    from validate_translation import validate_translation
except ImportError:
    from tools.validate_translation import validate_translation


TARGET_RELATIVE_PATH = "Citizen Sleeper 2_Data/sharedassets0.assets"
BACKUP_DIR_NAME = "_korean_patch_backup"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_under_root(root: Path, relative_path: str) -> Path:
    candidate = Path(relative_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"unsafe relative path: {relative_path}")
    root_full = root.resolve()
    target = (root_full / candidate).resolve()
    if root_full != target and root_full not in target.parents:
        raise ValueError(f"path escapes root: {relative_path}")
    return target


def target_by_path(manifest: dict[str, Any], relative_path: str) -> dict[str, Any]:
    for target in manifest["targets"]:
        if target["relative_path"] == relative_path:
            return target
    raise ValueError(f"manifest target not found: {relative_path}")


def set_json_pointer(root: Any, pointer: str, value: str) -> None:
    parts = [part for part in pointer.split("/") if part]
    if not parts:
        raise ValueError("empty JSON pointer")
    node = root
    for part in parts[:-1]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    leaf = parts[-1]
    if isinstance(node, list):
        node[int(leaf)] = value
    else:
        node[leaf] = value


def get_json_pointer(root: Any, pointer: str) -> Any:
    node = root
    for part in [part for part in pointer.split("/") if part]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def load_ink_textasset(asset_path: Path, path_id: int) -> Any:
    env = UnityPy.load(str(asset_path))
    for obj in env.objects:
        if obj.path_id != path_id:
            continue
        data = obj.read()
        script = getattr(data, "m_Script", "")
        if not isinstance(script, str):
            script = script.decode("utf-8-sig", errors="replace")
        return json.loads(script.lstrip("\ufeff"))
    raise ValueError(f"path_id not found in asset: {path_id}")


def translation_matches_asset(asset_path: Path, entries: list[dict[str, Any]]) -> bool:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for entry in entries:
        grouped.setdefault(int(entry["path_id"]), []).append(entry)

    for path_id, path_entries in grouped.items():
        ink = load_ink_textasset(asset_path, path_id)
        for entry in path_entries:
            if get_json_pointer(ink, entry["pointer"]) != "^" + entry["ko"]:
                return False
    return True


def apply_translations_to_asset(asset_path: Path, entries: list[dict[str, Any]]) -> int:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for entry in entries:
        grouped.setdefault(int(entry["path_id"]), []).append(entry)

    env = UnityPy.load(str(asset_path))
    replacements = 0
    verified = 0

    for obj in env.objects:
        if obj.path_id not in grouped:
            continue
        data = obj.read()
        script = getattr(data, "m_Script", "")
        if not isinstance(script, str):
            script = script.decode("utf-8-sig", errors="replace")

        has_bom = script.startswith("\ufeff")
        ink = json.loads(script.lstrip("\ufeff"))
        for entry in grouped[obj.path_id]:
            set_json_pointer(ink, entry["pointer"], "^" + entry["ko"])
            replacements += 1
        for entry in grouped[obj.path_id]:
            if get_json_pointer(ink, entry["pointer"]) != "^" + entry["ko"]:
                raise ValueError(f"failed to verify entry {entry['id']}")
            verified += 1

        data.m_Script = ("\ufeff" if has_bom else "") + json.dumps(ink, ensure_ascii=False, separators=(",", ":"))
        obj.save_typetree(data)

    if replacements != len(entries) or verified != len(entries):
        raise ValueError(f"expected {len(entries)} replacements, applied {replacements}, verified {verified}")

    asset_path.write_bytes(env.file.save())
    return replacements


def patch_status(game_dir: Path, manifest: dict[str, Any], translation: dict[str, Any] | None = None) -> dict[str, Any]:
    game_dir = game_dir.resolve()
    target = target_by_path(manifest, TARGET_RELATIVE_PATH)
    game_asset = resolve_under_root(game_dir, TARGET_RELATIVE_PATH)
    backup_asset = resolve_under_root(game_dir / BACKUP_DIR_NAME, TARGET_RELATIVE_PATH)

    expected_hash = target["sha256"].lower()
    result: dict[str, Any] = {
        "mode": "status",
        "target": str(game_asset),
        "backup": str(backup_asset),
        "expected_sha256": expected_hash,
        "target_exists": game_asset.is_file(),
        "backup_exists": backup_asset.is_file(),
    }
    if not game_asset.is_file():
        result["state"] = "missing"
        return result

    current_hash = sha256_file(game_asset)
    result["current_sha256"] = current_hash
    if current_hash == expected_hash:
        result["state"] = "original-supported"
    else:
        result["state"] = "modified-or-patched"

    if backup_asset.is_file():
        result["backup_sha256"] = sha256_file(backup_asset)

    if translation is not None and current_hash != expected_hash:
        try:
            result["translation_matches"] = translation_matches_asset(game_asset, translation["entries"])
            if result["translation_matches"]:
                result["state"] = "patched-matching-translation"
        except Exception as exc:
            result["translation_match_error"] = type(exc).__name__
    return result


def install_patch(game_dir: Path, manifest: dict[str, Any], translation: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    game_dir = game_dir.resolve()
    target = target_by_path(manifest, TARGET_RELATIVE_PATH)
    game_asset = resolve_under_root(game_dir, TARGET_RELATIVE_PATH)
    backup_asset = resolve_under_root(game_dir / BACKUP_DIR_NAME, TARGET_RELATIVE_PATH)
    work_asset = resolve_under_root(game_dir / BACKUP_DIR_NAME / "work", TARGET_RELATIVE_PATH)

    if not game_asset.is_file():
        raise FileNotFoundError(f"game asset not found: {game_asset}")

    expected_hash = target["sha256"].lower()
    current_hash = sha256_file(game_asset)
    if current_hash != expected_hash:
        if translation_matches_asset(game_asset, translation["entries"]):
            return {
                "mode": "already-installed" if not dry_run else "dry-run-already-installed",
                "target": str(game_asset),
                "backup": str(backup_asset),
                "expected_sha256": expected_hash,
                "current_sha256": current_hash,
                "entries": len(translation["entries"]),
                "translation_matches": True,
            }
        if backup_asset.is_file() and sha256_file(backup_asset) == expected_hash:
            source_asset = backup_asset
        else:
            raise ValueError(f"unsupported or already modified game asset: expected {expected_hash}, got {current_hash}")
    else:
        source_asset = game_asset

    result = {
        "mode": "dry-run" if dry_run else "install",
        "target": str(game_asset),
        "backup": str(backup_asset),
        "expected_sha256": expected_hash,
        "current_sha256": current_hash,
        "entries": len(translation["entries"]),
    }
    if dry_run:
        return result

    backup_asset.parent.mkdir(parents=True, exist_ok=True)
    work_asset.parent.mkdir(parents=True, exist_ok=True)
    if not backup_asset.exists():
        shutil.copy2(game_asset, backup_asset)
    shutil.copy2(source_asset, work_asset)
    replacements = apply_translations_to_asset(work_asset, translation["entries"])
    shutil.copy2(work_asset, game_asset)
    result["replacements"] = replacements
    result["patched_sha256"] = sha256_file(game_asset)
    return result


def restore_patch(game_dir: Path, manifest: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    game_dir = game_dir.resolve()
    game_asset = resolve_under_root(game_dir, TARGET_RELATIVE_PATH)
    backup_asset = resolve_under_root(game_dir / BACKUP_DIR_NAME, TARGET_RELATIVE_PATH)
    if not backup_asset.is_file():
        raise FileNotFoundError(f"backup asset not found: {backup_asset}")

    result = {
        "mode": "dry-run-restore" if dry_run else "restore",
        "target": str(game_asset),
        "backup": str(backup_asset),
        "backup_sha256": sha256_file(backup_asset),
    }
    if dry_run:
        return result

    shutil.copy2(backup_asset, game_asset)
    result["restored_sha256"] = sha256_file(game_asset)
    return result


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Apply or restore the Citizen Sleeper 2 Korean patch locally.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--manifest", default=Path("patch_manifest.json"), type=Path)
    parser.add_argument("--translation", default=Path("translations/ko/sample_patch.json"), type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()

    manifest = load_json(args.manifest)
    translation = None
    if args.translation.is_file():
        translation = load_json(args.translation)

    if args.status:
        if translation is not None:
            validate_translation(translation)
        result = patch_status(args.game_dir, manifest, translation)
    elif args.restore:
        result = restore_patch(args.game_dir, manifest, args.dry_run)
    else:
        if translation is None:
            raise FileNotFoundError(f"translation file not found: {args.translation}")
        validate_translation(translation)
        result = install_patch(args.game_dir, manifest, translation, args.dry_run)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
