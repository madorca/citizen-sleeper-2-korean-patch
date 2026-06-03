from __future__ import annotations

import json

import pytest

from tools.validate_translation import ValidationError, validate_translation


def valid_data() -> dict:
    return {
        "game": "Citizen Sleeper 2: Starward Vector",
        "game_version": "1.2.23",
        "source_language": "en",
        "target_language": "ko",
        "entries": [
            {
                "id": "0123456789abcdef",
                "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
                "path_id": 395,
                "pointer": "/root/2/example/0",
                "source_preview": "Source preview.",
                "ko": "한국어 문장입니다.",
            }
        ],
    }


def test_validate_translation_accepts_valid_distribution_file() -> None:
    report = validate_translation(valid_data())
    assert report["entries"] == 1
    assert report["translated_entries"] == 1
    assert report["empty_entries"] == 0


def test_validate_translation_rejects_full_source_by_default() -> None:
    data = valid_data()
    data["entries"][0]["source"] = "Full original source text."
    with pytest.raises(ValidationError, match="source is not allowed"):
        validate_translation(data)


def test_validate_translation_allows_full_source_for_private_work_files() -> None:
    data = valid_data()
    data["entries"][0]["source"] = "Full original source text."
    report = validate_translation(data, allow_full_source=True)
    assert report["translated_entries"] == 1


def test_validate_translation_rejects_duplicate_ids() -> None:
    data = valid_data()
    data["entries"].append(dict(data["entries"][0]))
    with pytest.raises(ValidationError, match="duplicate"):
        validate_translation(data)


def test_validate_translation_rejects_non_hangul_translated_text() -> None:
    data = valid_data()
    data["entries"][0]["ko"] = "English only"
    with pytest.raises(ValidationError, match="must contain Hangul"):
        validate_translation(data)
