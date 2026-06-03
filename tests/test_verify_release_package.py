from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from tools.verify_release_package import REQUIRED_SUFFIXES, verify_zip


def write_release_zip(path: Path, extra_files: dict[str, bytes] | None = None) -> None:
    root = "CitizenSleeper2KoreanPatch-test"
    with zipfile.ZipFile(path, "w") as archive:
        for suffix in REQUIRED_SUFFIXES:
            payload = b"placeholder"
            if suffix == "patch_manifest.json":
                payload = json.dumps({"font_strategy": {"status": "runtime_verified"}}).encode("utf-8")
            archive.writestr(f"{root}/{suffix}", payload)
        for suffix, payload in (extra_files or {}).items():
            archive.writestr(f"{root}/{suffix}", payload)


def test_verify_zip_accepts_expected_release_shape(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path)

    report = verify_zip(path)

    assert report["required_files"] == len(REQUIRED_SUFFIXES)
    assert report["top_level"] == "CitizenSleeper2KoreanPatch-test"


def test_verify_zip_rejects_forbidden_private_source(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path, {"translations/source_en.jsonl": b"private source"})

    with pytest.raises(ValueError, match="forbidden file"):
        verify_zip(path)


def test_verify_zip_rejects_game_asset_files(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path, {"Citizen Sleeper 2_Data/sharedassets0.assets": b"nope"})

    with pytest.raises(ValueError, match="forbidden file"):
        verify_zip(path)
