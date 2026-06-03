from __future__ import annotations

from pathlib import Path

import pytest

from tools import apply_patch
from tools.apply_patch import get_json_pointer, install_patch, patch_status, resolve_under_root, set_json_pointer


def test_resolve_under_root_rejects_absolute_paths() -> None:
    with pytest.raises(ValueError):
        resolve_under_root(Path("C:/game"), "C:/Windows/not-allowed")


def test_resolve_under_root_rejects_parent_traversal() -> None:
    with pytest.raises(ValueError):
        resolve_under_root(Path("C:/game"), "../not-allowed")


def test_set_and_get_json_pointer_for_nested_ink_nodes() -> None:
    root = {"root": [["^old", {"nested": ["^keep"]}]]}
    set_json_pointer(root, "/root/0/0", "^새 문장")
    assert get_json_pointer(root, "/root/0/0") == "^새 문장"
    assert get_json_pointer(root, "/root/0/1/nested/0") == "^keep"


def test_install_patch_reports_already_installed_when_translation_matches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game_dir = tmp_path / "game"
    asset = game_dir / "Citizen Sleeper 2_Data" / "sharedassets0.assets"
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"patched")
    manifest = {
        "targets": [
            {
                "relative_path": "Citizen Sleeper 2_Data/sharedassets0.assets",
                "sha256": "0" * 64,
            }
        ]
    }
    translation = {"entries": [{"path_id": 395, "pointer": "/root/0", "ko": "문장"}]}

    monkeypatch.setattr(apply_patch, "sha256_file", lambda path: "1" * 64)
    monkeypatch.setattr(apply_patch, "translation_matches_asset", lambda path, entries: True)

    result = install_patch(game_dir, manifest, translation, dry_run=False)

    assert result["mode"] == "already-installed"
    assert result["translation_matches"] is True


def test_patch_status_identifies_original_supported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    game_dir = tmp_path / "game"
    asset = game_dir / "Citizen Sleeper 2_Data" / "sharedassets0.assets"
    asset.parent.mkdir(parents=True)
    asset.write_bytes(b"original")
    manifest = {
        "targets": [
            {
                "relative_path": "Citizen Sleeper 2_Data/sharedassets0.assets",
                "sha256": "a" * 64,
            }
        ]
    }

    monkeypatch.setattr(apply_patch, "sha256_file", lambda path: "a" * 64)

    result = patch_status(game_dir, manifest)

    assert result["state"] == "original-supported"
