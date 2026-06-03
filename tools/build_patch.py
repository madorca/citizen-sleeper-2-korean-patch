from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import UnityPy


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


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


def apply_translations(asset_path: Path, entries: list[dict[str, Any]]) -> int:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for entry in entries:
        grouped.setdefault(int(entry["path_id"]), []).append(entry)

    env = UnityPy.load(str(asset_path))
    replacements = 0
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
            target = "^" + entry["ko"]
            set_json_pointer(ink, entry["pointer"], target)
            replacements += 1

        script = json.dumps(ink, ensure_ascii=False, separators=(",", ":"))
        data.m_Script = ("\ufeff" if has_bom else "") + script
        obj.save_typetree(data)

    asset_path.write_bytes(env.file.save())
    return replacements


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Build a Citizen Sleeper 2 Korean patch payload.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--manifest", default=Path("patch_manifest.json"), type=Path)
    parser.add_argument("--translation", default=Path("translations/ko/sample_patch.json"), type=Path)
    parser.add_argument("--output-dir", default=Path("dist/CitizenSleeper2KoreanPatch"), type=Path)
    args = parser.parse_args()

    manifest = load_json(args.manifest)
    translation = load_json(args.translation)
    target_rel = "Citizen Sleeper 2_Data/sharedassets0.assets"
    target = target_by_path(manifest, target_rel)

    source_asset = args.game_dir / target_rel
    if not source_asset.is_file():
        raise SystemExit(f"missing game asset: {source_asset}")

    actual_hash = sha256_file(source_asset)
    if actual_hash.lower() != target["sha256"].lower():
        raise SystemExit(f"unsupported asset hash for {source_asset}: {actual_hash}")

    output_asset = args.output_dir / target_rel
    output_asset.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_asset, output_asset)

    replacements = apply_translations(output_asset, translation["entries"])
    build_info = {
        "manifest": manifest["name"],
        "game_version": manifest["supported_game_version"],
        "translation": str(args.translation),
        "replacements": replacements,
        "target": target_rel,
        "patched_sha256": sha256_file(output_asset),
    }
    (args.output_dir / "patch_build_info.json").write_text(
        json.dumps(build_info, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(build_info, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
