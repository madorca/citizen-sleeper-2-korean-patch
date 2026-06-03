from __future__ import annotations

import subprocess
from pathlib import Path

from tools.check_public_safety import check_repository


def git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=path, check=True, stdout=subprocess.PIPE)


def test_check_repository_accepts_public_files(tmp_path: Path) -> None:
    git_init(tmp_path)
    (tmp_path / "translations" / "ko").mkdir(parents=True)
    (tmp_path / "translations" / "ko" / "sample_patch.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)

    assert check_repository(tmp_path) == []


def test_check_repository_rejects_tracked_source_extract(tmp_path: Path) -> None:
    git_init(tmp_path)
    (tmp_path / "translations").mkdir()
    (tmp_path / "translations" / "source_en.jsonl").write_text("private", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)

    errors = check_repository(tmp_path)

    assert any("forbidden extracted source" in error for error in errors)


def test_check_repository_rejects_tracked_game_asset(tmp_path: Path) -> None:
    git_init(tmp_path)
    (tmp_path / "sharedassets0.assets").write_bytes(b"asset")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)

    errors = check_repository(tmp_path)

    assert any("forbidden Unity/game asset" in error for error in errors)
