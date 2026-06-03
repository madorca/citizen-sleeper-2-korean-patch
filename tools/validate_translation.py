from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


HANGUL_RE = re.compile(r"[\uac00-\ud7af]")
ID_RE = re.compile(r"^[0-9a-f]{16}$")


class ValidationError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_translation(data: dict[str, Any], allow_full_source: bool = False) -> dict[str, Any]:
    required_top = {
        "game": "Citizen Sleeper 2: Starward Vector",
        "game_version": "1.2.23",
        "source_language": "en",
        "target_language": "ko",
    }
    errors: list[str] = []
    for key, expected in required_top.items():
        if data.get(key) != expected:
            errors.append(f"{key} must be {expected!r}")

    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        errors.append("entries must be a non-empty list")
        entries = []

    seen: set[str] = set()
    translated = 0
    empty = 0
    for index, entry in enumerate(entries):
        prefix = f"entries[{index}]"
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not ID_RE.fullmatch(entry_id):
            errors.append(f"{prefix}.id must be 16 lowercase hex chars")
        elif entry_id in seen:
            errors.append(f"{prefix}.id duplicate: {entry_id}")
        else:
            seen.add(entry_id)

        if entry.get("asset_file") != "Citizen Sleeper 2_Data/sharedassets0.assets":
            errors.append(f"{prefix}.asset_file is unsupported")
        if not isinstance(entry.get("path_id"), int):
            errors.append(f"{prefix}.path_id must be int")
        pointer = entry.get("pointer")
        if not isinstance(pointer, str) or not pointer.startswith("/") or ".." in pointer:
            errors.append(f"{prefix}.pointer is invalid")
        source_preview = entry.get("source_preview")
        if not isinstance(source_preview, str) or not source_preview.strip() or len(source_preview) > 160:
            errors.append(f"{prefix}.source_preview must be 1-160 chars")
        if "source" in entry and not allow_full_source:
            errors.append(f"{prefix}.source is not allowed in distributable translation files")

        ko = entry.get("ko")
        if not isinstance(ko, str):
            errors.append(f"{prefix}.ko must be string")
            continue
        if ko.strip():
            translated += 1
            if not HANGUL_RE.search(ko):
                errors.append(f"{prefix}.ko must contain Hangul when non-empty")
            if "\ufffd" in ko:
                errors.append(f"{prefix}.ko contains replacement character")
        else:
            empty += 1

    if errors:
        raise ValidationError("\n".join(errors))
    return {
        "entries": len(entries),
        "translated_entries": translated,
        "empty_entries": empty,
        "allow_full_source": allow_full_source,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Validate Citizen Sleeper 2 Korean translation JSON.")
    parser.add_argument("--translation", default=Path("translations/ko/sample_patch.json"), type=Path)
    parser.add_argument("--allow-full-source", action="store_true")
    args = parser.parse_args()

    try:
        report = validate_translation(load_json(args.translation), allow_full_source=args.allow_full_source)
    except ValidationError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
