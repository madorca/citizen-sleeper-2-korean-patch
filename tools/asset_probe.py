from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

import UnityPy


DEFAULT_ASSETS = (
    "resources.assets",
    "sharedassets0.assets",
    "sharedassets2.assets",
)

KEYWORDS = (
    "language",
    "localization",
    "localized",
    "dialogue",
    "ink",
    "story",
    "english",
    "french",
    "japanese",
    "simplified",
    "chinese",
    "font",
    "tmp",
    "textmesh",
    "dela",
    "kontrapunkt",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clean_preview(value: Any, limit: int = 160) -> str:
    text = str(value)
    text = text.encode("utf-8", errors="backslashreplace").decode("utf-8", errors="replace")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def safe_name(data: Any) -> str:
    for attr in ("name", "m_Name"):
        value = getattr(data, attr, None)
        if value:
            return str(value)
    return ""


def text_asset_payload(data: Any) -> str:
    for attr in ("script", "m_Script"):
        value = getattr(data, attr, None)
        if isinstance(value, bytes):
            return value.decode("utf-8", errors="replace")
        if isinstance(value, str):
            return value
    return ""


def looks_textual(payload: str) -> bool:
    if not payload:
        return False
    sample = payload[:4096]
    if "\ufffd" in sample:
        return False
    printable = sum(1 for char in sample if char.isprintable() or char.isspace())
    return printable / max(len(sample), 1) > 0.85


def object_type_name(obj: Any) -> str:
    type_obj = getattr(obj, "type", None)
    name = getattr(type_obj, "name", None)
    if name:
        return str(name)
    return str(type_obj)


def is_candidate(type_name: str, name: str, preview: str) -> bool:
    haystack = f"{type_name} {name} {preview}".lower()
    if type_name in {"TextAsset", "MonoBehaviour", "Font", "TMP_FontAsset"}:
        return True
    return any(keyword in haystack for keyword in KEYWORDS)


def iter_assets(game_dir: Path, requested: list[str]) -> list[Path]:
    data_dir = game_dir / "Citizen Sleeper 2_Data"
    return [data_dir / item for item in requested]


def probe_file(path: Path, limit: int) -> dict[str, Any]:
    env = UnityPy.load(str(path))
    rows: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    for obj in env.objects:
        type_name = object_type_name(obj)
        counts[type_name] = counts.get(type_name, 0) + 1
        if len(rows) >= limit:
            continue

        try:
            data = obj.read()
        except Exception as exc:
            rows.append(
                {
                    "type": type_name,
                    "path_id": obj.path_id,
                    "name": "",
                    "preview": f"<read failed: {type(exc).__name__}>",
                }
            )
            continue

        name = safe_name(data)
        payload = text_asset_payload(data)
        if payload and not looks_textual(payload):
            payload = ""
        preview = clean_preview(payload or name)
        if is_candidate(type_name, name, preview):
            rows.append(
                {
                    "type": type_name,
                    "path_id": obj.path_id,
                    "name": name,
                    "preview": preview,
                }
            )

    return {
        "file": str(path),
        "size": path.stat().st_size,
        "sha256": sha256(path),
        "type_counts": dict(sorted(counts.items())),
        "candidates": rows,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Probe Citizen Sleeper 2 Unity assets for localization candidates.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--asset", action="append", dest="assets", help="Asset filename under Citizen Sleeper 2_Data.")
    parser.add_argument("--limit", type=int, default=60, help="Maximum candidate rows per asset file.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of compact text.")
    args = parser.parse_args()

    asset_names = args.assets or list(DEFAULT_ASSETS)
    paths = iter_assets(args.game_dir, asset_names)
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise SystemExit(f"Missing asset files: {missing}")

    report = [probe_file(path, args.limit) for path in paths]
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    for item in report:
        print(f"\n== {Path(item['file']).name} ==")
        print(f"size={item['size']} sha256={item['sha256']}")
        print("types=" + ", ".join(f"{key}:{value}" for key, value in item["type_counts"].items()))
        for row in item["candidates"]:
            print(f"- {row['type']} path_id={row['path_id']} name={row['name']!r} preview={row['preview']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
