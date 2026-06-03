from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Report Citizen Sleeper 2 Korean translation progress.")
    parser.add_argument("--translation", default=Path("translations/ko/sample_patch.json"), type=Path)
    parser.add_argument("--source-count", type=int, default=10179)
    args = parser.parse_args()

    data = load_json(args.translation)
    entries = data.get("entries", [])
    translated = [entry for entry in entries if entry.get("ko", "").strip()]
    unique_ids = {entry.get("id") for entry in translated}
    progress = len(unique_ids) / args.source_count if args.source_count else 0
    report = {
        "translation": str(args.translation),
        "target_language": data.get("target_language"),
        "translated_entries": len(unique_ids),
        "known_source_entries": args.source_count,
        "progress_percent": round(progress * 100, 2),
        "duplicate_ids": len(translated) - len(unique_ids),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
