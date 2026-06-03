from __future__ import annotations

import json
from pathlib import Path

from tools.create_translation_chunks import write_chunks
from tools.merge_translation_chunks import merge_chunks


def write_source(path: Path) -> None:
    rows = [
        {
            "id": "0000000000000001",
            "language": "en",
            "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
            "path_id": 395,
            "pointer": "/root/0/0",
            "source": "First source line.",
        },
        {
            "id": "0000000000000002",
            "language": "en",
            "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
            "path_id": 395,
            "pointer": "/root/0/1",
            "source": "Second source line.",
        },
        {
            "id": "0000000000000003",
            "language": "en",
            "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
            "path_id": 395,
            "pointer": "/root/0/2",
            "source": "Third source line.",
        },
    ]
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def test_write_chunks_can_include_private_full_source(tmp_path: Path) -> None:
    source = tmp_path / "source.jsonl"
    out_dir = tmp_path / "chunks"
    write_source(source)

    report = write_chunks(source, out_dir, size=2, include_full_source=True, expected_count=3)

    assert report["chunks"] == 2
    first_chunk = json.loads((out_dir / "chunk_0001.json").read_text(encoding="utf-8"))
    assert first_chunk["entries"][0]["source"] == "First source line."
    assert first_chunk["entries"][0]["ko"] == ""


def test_merge_chunks_outputs_distributable_translated_entries_only(tmp_path: Path) -> None:
    source = tmp_path / "source.jsonl"
    out_dir = tmp_path / "chunks"
    write_source(source)
    write_chunks(source, out_dir, size=2, include_full_source=True, expected_count=3)

    chunk = json.loads((out_dir / "chunk_0001.json").read_text(encoding="utf-8"))
    chunk["entries"][0]["ko"] = "첫 번째 번역입니다."
    (out_dir / "chunk_0001.json").write_text(json.dumps(chunk, ensure_ascii=False), encoding="utf-8")

    merged = merge_chunks(out_dir, include_empty=False)

    assert len(merged["entries"]) == 1
    assert merged["entries"][0]["ko"] == "첫 번째 번역입니다."
    assert "source" not in merged["entries"][0]
