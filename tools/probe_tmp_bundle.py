from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import UnityPy


HANGUL_SAMPLE = "가나다라마바사아자차카타파하한글"


def object_type_name(obj: Any) -> str:
    type_obj = getattr(obj, "type", None)
    name = getattr(type_obj, "name", None)
    if name:
        return str(name)
    return str(type_obj)


def safe_name(data: Any) -> str:
    for attr in ("name", "m_Name"):
        value = getattr(data, attr, None)
        if value:
            return str(value)
    return ""


def unity_versions(env: Any) -> list[str]:
    versions: set[str] = set()
    for file in getattr(env, "files", {}).values():
        version = getattr(file, "unity_version", None)
        if version:
            versions.add(str(version))
    return sorted(versions)


def unityfs_player_version(path: Path) -> str:
    data = path.read_bytes()[:512]
    if not data.startswith(b"UnityFS\x00"):
        return ""
    match = re.search(rb"20\d{2}\.\d+\.\d+[a-z]\d+", data)
    if not match:
        return ""
    return match.group(0).decode("ascii", errors="replace")


def collect_codepoints(tree: dict[str, Any]) -> set[int]:
    codepoints: set[int] = set()
    for key in ("m_CharacterTable", "m_GlyphTable"):
        table = tree.get(key)
        if not isinstance(table, list):
            continue
        for entry in table:
            if not isinstance(entry, dict):
                continue
            for field in ("m_Unicode", "unicode", "m_unicode", "m_Index", "index", "id"):
                value = entry.get(field)
                if isinstance(value, int):
                    codepoints.add(value)
                    break

    legacy_table = tree.get("m_glyphInfoList")
    if isinstance(legacy_table, list):
        for entry in legacy_table:
            if isinstance(entry, dict) and isinstance(entry.get("id"), int):
                codepoints.add(entry["id"])
    return codepoints


def face_name(tree: dict[str, Any]) -> str:
    face_info = tree.get("m_FaceInfo")
    if isinstance(face_info, dict):
        family = face_info.get("m_FamilyName") or ""
        style = face_info.get("m_StyleName") or ""
        return " ".join(part for part in (family, style) if part).strip()

    font_info = tree.get("m_fontInfo")
    if isinstance(font_info, dict):
        return str(font_info.get("Name") or "").strip()
    return ""


def atlas_dimensions(env: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for obj in env.objects:
        if object_type_name(obj) != "Texture2D":
            continue
        try:
            data = obj.read()
        except Exception as exc:
            rows.append({"path_id": obj.path_id, "read_error": type(exc).__name__})
            continue
        rows.append(
            {
                "path_id": obj.path_id,
                "name": safe_name(data),
                "width": getattr(data, "m_Width", None),
                "height": getattr(data, "m_Height", None),
            }
        )
    return rows


def probe_bundle(path: Path) -> dict[str, Any]:
    env = UnityPy.load(str(path))
    type_counts: dict[str, int] = {}
    fonts: list[dict[str, Any]] = []

    for obj in env.objects:
        type_name = object_type_name(obj)
        type_counts[type_name] = type_counts.get(type_name, 0) + 1
        if type_name != "MonoBehaviour":
            continue

        try:
            data = obj.read()
            tree = obj.read_typetree()
        except Exception as exc:
            fonts.append(
                {
                    "path_id": obj.path_id,
                    "read_error": type(exc).__name__,
                }
            )
            continue

        keys = set(tree.keys())
        if not (
            {"m_CharacterTable", "m_GlyphTable", "m_FaceInfo"} & keys
            or "m_glyphInfoList" in keys
            or "fallbackFontAssets" in keys
            or "m_FallbackFontAssetTable" in keys
        ):
            continue

        codepoints = collect_codepoints(tree)
        hangul_count = sum(1 for value in codepoints if 0xAC00 <= value <= 0xD7A3)
        fonts.append(
            {
                "path_id": obj.path_id,
                "name": safe_name(data),
                "face": face_name(tree),
                "codepoints": len(codepoints),
                "hangul_syllables": hangul_count,
                "hangul_complete": hangul_count == 11172,
                "hangul_sample_supported": all(ord(char) in codepoints for char in HANGUL_SAMPLE),
                "tables": sorted(
                    key
                    for key in (
                        "m_CharacterTable",
                        "m_GlyphTable",
                        "m_FaceInfo",
                        "m_glyphInfoList",
                        "fallbackFontAssets",
                        "m_FallbackFontAssetTable",
                    )
                    if key in keys
                ),
            }
        )

    return {
        "file": str(path),
        "unityfs_player_version": unityfs_player_version(path),
        "unity_versions": unity_versions(env),
        "type_counts": dict(sorted(type_counts.items())),
        "atlases": atlas_dimensions(env),
        "tmp_font_assets": fonts,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Probe a TextMeshPro font AssetBundle for Korean coverage.")
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--game-unity-version", help="Optional target game Unity version, for compatibility notes.")
    args = parser.parse_args()

    if not args.bundle.is_file():
        raise SystemExit(f"Bundle not found: {args.bundle}")

    report = probe_bundle(args.bundle)
    if args.game_unity_version:
        bundle_versions = [report["unityfs_player_version"], *report["unity_versions"]]
        report["target_unity_version"] = args.game_unity_version
        report["unity_major_match"] = any(
            version.split(".", 1)[0] == args.game_unity_version.split(".", 1)[0]
            for version in bundle_versions
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
