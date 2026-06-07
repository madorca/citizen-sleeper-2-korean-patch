from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path
from typing import Any


TARGET_RELATIVE_DIR = Path("Citizen Sleeper 2_Data")
BACKUP_DIR_NAME = "_korean_patch_backup"
LABEL_REPLACEMENTS = {
    "CARGO": "화물",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def aligned_string_blob(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<i", len(encoded)) + encoded + (b"\x00" * ((4 - (len(encoded) % 4)) % 4))


def patch_file(path: Path, dry_run: bool) -> dict[str, Any]:
    raw = path.read_bytes()
    replacements = 0
    already = 0
    for source, target in LABEL_REPLACEMENTS.items():
        source_blob = aligned_string_blob(source)
        target_blob = aligned_string_blob(target)
        source_count = raw.count(source_blob)
        target_count = raw.count(target_blob)
        if source_count:
            replacements += source_count
            if not dry_run:
                raw = raw.replace(source_blob, target_blob)
        already += target_count

    result: dict[str, Any] = {
        "file": str(path),
        "replacements": replacements,
        "already_translated": already,
    }
    if replacements and not dry_run:
        path.write_bytes(raw)
        result["patched_sha256"] = sha256_file(path)
    return result


def source_replacement_count(path: Path) -> int:
    raw = path.read_bytes()
    return sum(raw.count(aligned_string_blob(source)) for source in LABEL_REPLACEMENTS)


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch repeated level UI labels in Citizen Sleeper 2 scene files.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--restore", action="store_true")
    args = parser.parse_args()

    game_dir = args.game_dir.resolve()
    data_dir = game_dir / TARGET_RELATIVE_DIR
    backup_dir = game_dir / BACKUP_DIR_NAME / TARGET_RELATIVE_DIR
    if not data_dir.is_dir():
        raise FileNotFoundError(data_dir)

    if args.restore:
        results = []
        for backup in sorted(backup_dir.glob("level*")):
            target = data_dir / backup.name
            if not target.exists():
                continue
            result: dict[str, Any] = {
                "file": str(target),
                "backup": str(backup),
                "backup_sha256": sha256_file(backup),
            }
            if not args.dry_run:
                shutil.copy2(backup, target)
                result["restored_sha256"] = sha256_file(target)
            results.append(result)
        print(json.dumps({
            "mode": "dry-run-restore" if args.dry_run else "restore",
            "files": len(results),
            "results": results,
        }, ensure_ascii=False, indent=2))
        return 0

    results = []
    for path in sorted(data_dir.glob("level*")):
        if not path.is_file():
            continue
        needs_patch = source_replacement_count(path)
        if needs_patch and not args.dry_run:
            backup = backup_dir / path.name
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                shutil.copy2(path, backup)
        result = patch_file(path, args.dry_run)
        if result["replacements"]:
            results.append(result)
        elif result["already_translated"]:
            results.append(result)

    summary = {
        "mode": "dry-run" if args.dry_run else "install",
        "files": len(results),
        "replacements": sum(item["replacements"] for item in results),
        "already_translated": sum(item["already_translated"] for item in results),
        "results": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
