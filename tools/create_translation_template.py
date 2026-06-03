from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DEFAULT_SOURCE_COUNT = 10179


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def preview(text: str, limit: int = 120) -> str:
    compact = " ".join(text.split())
    if len(compact) > limit:
        return compact[: limit - 3] + "..."
    return compact


def build_template(source_rows: list[dict[str, Any]], include_full_source: bool) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for row in source_rows:
        entry = {
            "id": row["id"],
            "asset_file": row["asset_file"],
            "path_id": row["path_id"],
            "pointer": row["pointer"],
            "source_preview": preview(row["source"]),
            "ko": "",
        }
        if include_full_source:
            entry["source"] = row["source"]
        entries.append(entry)
    return {
        "game": "Citizen Sleeper 2: Starward Vector",
        "game_version": "1.2.23",
        "source_language": "en",
        "target_language": "ko",
        "source_entries": len(source_rows),
        "entries": entries,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Create a Korean translation template from extracted source JSONL.")
    parser.add_argument("--source", default=Path("translations/source_en.jsonl"), type=Path)
    parser.add_argument("--output", default=Path("translations/ko/template_full.json"), type=Path)
    parser.add_argument("--include-full-source", action="store_true")
    parser.add_argument("--expected-count", type=int, default=DEFAULT_SOURCE_COUNT)
    args = parser.parse_args()

    rows = read_jsonl(args.source)
    if len(rows) != args.expected_count:
        raise SystemExit(f"expected {args.expected_count} source rows, found {len(rows)}")

    template = build_template(rows, args.include_full_source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(template, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({"output": str(args.output), "entries": len(rows), "include_full_source": args.include_full_source}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
