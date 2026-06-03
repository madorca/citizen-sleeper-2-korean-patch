from __future__ import annotations

import json
import re
from pathlib import Path


SAMPLE_PATH = Path("translations/ko/sample_patch.json")


def load_sample() -> dict:
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


def test_sample_patch_has_required_top_level_fields() -> None:
    data = load_sample()
    assert data["game"] == "Citizen Sleeper 2: Starward Vector"
    assert data["game_version"] == "1.2.23"
    assert data["source_language"] == "en"
    assert data["target_language"] == "ko"
    assert isinstance(data["entries"], list)
    assert data["entries"]


def test_entries_have_stable_ids_and_korean_text() -> None:
    data = load_sample()
    for entry in data["entries"]:
        assert re.fullmatch(r"[0-9a-f]{16}", entry["id"])
        assert entry["asset_file"] == "Citizen Sleeper 2_Data/sharedassets0.assets"
        assert isinstance(entry["path_id"], int)
        assert entry["pointer"].startswith("/")
        assert entry["source_preview"].strip()
        assert re.search(r"[\uac00-\ud7af]", entry["ko"])
        assert entry["ko"].strip()
        assert "?" not in entry["ko"]
        assert "\ufffd" not in entry["ko"]


def test_entries_do_not_embed_full_source_text() -> None:
    data = load_sample()
    for entry in data["entries"]:
        assert "source" not in entry
        assert len(entry["source_preview"]) <= 120
