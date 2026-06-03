from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from tools.verify_release_package import REQUIRED_SUFFIXES
from tools.smoke_release_install import smoke_release_zip


def write_release_zip(path: Path, omit: set[str] | None = None, extra_files: dict[str, bytes] | None = None) -> None:
    root = "CitizenSleeper2KoreanPatch-test"
    omitted = omit or set()
    with zipfile.ZipFile(path, "w") as archive:
        for suffix in REQUIRED_SUFFIXES:
            if suffix in omitted:
                continue
            payload = b"placeholder"
            if suffix == "patch_manifest.json":
                payload = json.dumps({"font_strategy": {"status": "runtime_verified"}}).encode("utf-8")
            elif suffix == "translations/ko/sample_patch.json":
                payload = json.dumps({"entries": [{"ko": "테스트"}]}, ensure_ascii=False).encode("utf-8")
            archive.writestr(f"{root}/{suffix}", payload)
        for suffix, payload in (extra_files or {}).items():
            archive.writestr(f"{root}/{suffix}", payload)


def test_smoke_release_zip_accepts_extracted_package_shape(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path)

    report = smoke_release_zip(path)

    assert report["top_level"] == "CitizenSleeper2KoreanPatch-test"
    assert report["translated_entries"] == 1


def test_smoke_release_zip_rejects_missing_root_installer(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path, omit={"Install-KoreanPatch.ps1"})

    with pytest.raises(ValueError, match="missing required files|missing root scripts"):
        smoke_release_zip(path)


def test_smoke_release_zip_rejects_generated_private_directory(tmp_path: Path) -> None:
    path = tmp_path / "release.zip"
    write_release_zip(path, extra_files={"diagnostics/report.json": b"{}"})

    with pytest.raises(ValueError, match="forbidden generated/private directory"):
        smoke_release_zip(path)
