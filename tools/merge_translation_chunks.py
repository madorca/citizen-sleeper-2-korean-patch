from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from validate_translation import validate_translation
except ImportError:
    from tools.validate_translation import validate_translation


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def iter_chunk_files(input_dir: Path) -> list[Path]:
    return sorted(path for path in input_dir.glob("chunk_*.json") if path.is_file())


def strip_distributable_fields(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": entry["id"],
        "asset_file": entry["asset_file"],
        "path_id": entry["path_id"],
        "pointer": entry["pointer"],
        "source_preview": entry["source_preview"],
        "ko": entry["ko"],
    }


def merge_chunks(input_dir: Path, include_empty: bool) -> dict[str, Any]:
    files = iter_chunk_files(input_dir)
    if not files:
        raise ValueError(f"no chunk_*.json files found in {input_dir}")

    merged: dict[str, dict[str, Any]] = {}
    duplicates: list[str] = []
    for path in files:
        data = load_json(path)
        for entry in data.get("entries", []):
            entry_id = entry.get("id")
            if not entry_id:
                raise ValueError(f"{path}: entry without id")
            ko = entry.get("ko", "")
            if not include_empty and not ko.strip():
                continue
            if entry_id in merged:
                duplicates.append(str(entry_id))
            merged[str(entry_id)] = strip_distributable_fields(entry)

    if duplicates:
        raise ValueError("duplicate translated ids: " + ", ".join(sorted(set(duplicates))[:20]))

    return {
        "game": "Citizen Sleeper 2: Starward Vector",
        "game_version": "1.2.23",
        "source_language": "en",
        "target_language": "ko",
        "entries": list(merged.values()),
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Merge translated CS2 chunk files into a distributable Korean patch JSON.")
    parser.add_argument("--input-dir", default=Path("translations/work/ko_chunks"), type=Path)
    parser.add_argument("--output", default=Path("translations/ko/merged_patch.json"), type=Path)
    parser.add_argument("--include-empty", action="store_true")
    args = parser.parse_args()

    try:
        data = merge_chunks(args.input_dir, args.include_empty)
        report = validate_translation(data)
    except (ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"output": str(args.output), **report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
