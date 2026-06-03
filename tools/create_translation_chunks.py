from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from create_translation_template import preview, read_jsonl
except ImportError:
    from tools.create_translation_template import preview, read_jsonl


DEFAULT_SOURCE_COUNT = 10179


def chunk_rows(rows: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [rows[index : index + size] for index in range(0, len(rows), size)]


def build_chunk(rows: list[dict[str, Any]], chunk_index: int, chunk_count: int, include_full_source: bool) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for row in rows:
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
        "chunk_index": chunk_index,
        "chunk_count": chunk_count,
        "entries": entries,
    }


def write_chunks(
    source_path: Path,
    output_dir: Path,
    size: int,
    include_full_source: bool,
    expected_count: int,
) -> dict[str, Any]:
    rows = read_jsonl(source_path)
    if len(rows) != expected_count:
        raise ValueError(f"expected {expected_count} source rows, found {len(rows)}")

    chunks = chunk_rows(rows, size)
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[str] = []
    for index, rows_chunk in enumerate(chunks, start=1):
        data = build_chunk(rows_chunk, index, len(chunks), include_full_source)
        path = output_dir / f"chunk_{index:04d}.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        outputs.append(str(path))

    manifest = {
        "source": str(source_path),
        "output_dir": str(output_dir),
        "entries": len(rows),
        "chunk_size": size,
        "chunks": len(chunks),
        "include_full_source": include_full_source,
        "files": outputs,
    }
    (output_dir / "chunks_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Split extracted CS2 source text into private translation chunks.")
    parser.add_argument("--source", default=Path("translations/source_en.jsonl"), type=Path)
    parser.add_argument("--output-dir", default=Path("translations/work/ko_chunks"), type=Path)
    parser.add_argument("--chunk-size", type=int, default=250)
    parser.add_argument("--include-full-source", action="store_true")
    parser.add_argument("--expected-count", type=int, default=DEFAULT_SOURCE_COUNT)
    args = parser.parse_args()

    try:
        report = write_chunks(
            args.source,
            args.output_dir,
            args.chunk_size,
            args.include_full_source,
            args.expected_count,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
