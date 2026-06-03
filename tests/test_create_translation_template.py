from __future__ import annotations

import json
from pathlib import Path

from tools.create_translation_template import build_template


def test_build_template_keeps_patch_fields_and_empty_ko() -> None:
    source_rows = [
        {
            "id": "abc123",
            "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
            "path_id": 395,
            "pointer": "/root/2/example/0",
            "source": "A source line that needs translation.",
        }
    ]
    data = build_template(source_rows, include_full_source=False)
    assert data["source_entries"] == 1
    entry = data["entries"][0]
    assert entry["id"] == "abc123"
    assert entry["source_preview"] == "A source line that needs translation."
    assert entry["ko"] == ""
    assert "source" not in entry


def test_build_template_can_include_full_source_for_private_work_files() -> None:
    source_rows = [
        {
            "id": "abc123",
            "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
            "path_id": 395,
            "pointer": "/root/2/example/0",
            "source": "A source line.",
        }
    ]
    data = build_template(source_rows, include_full_source=True)
    assert data["entries"][0]["source"] == "A source line."
