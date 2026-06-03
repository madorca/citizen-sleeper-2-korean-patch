from __future__ import annotations

import json
import re
from pathlib import PurePosixPath


def load_manifest() -> dict:
    with open("patch_manifest.json", encoding="utf-8") as file:
        return json.load(file)


def test_manifest_targets_are_relative_and_safe() -> None:
    manifest = load_manifest()
    for target in manifest["targets"]:
        path = PurePosixPath(target["relative_path"])
        assert not path.is_absolute()
        assert ".." not in path.parts
        assert target["relative_path"].startswith("Citizen Sleeper 2_Data/")


def test_manifest_hashes_are_sha256() -> None:
    manifest = load_manifest()
    for target in manifest["targets"]:
        assert re.fullmatch(r"[0-9a-f]{64}", target["sha256"])


def test_manifest_declares_supported_version_and_strategy() -> None:
    manifest = load_manifest()
    assert manifest["supported_game_version"] == "1.2.23"
    assert manifest["unity_version"] == "2022.3.40f1"
    assert manifest["strategy"] == "local_direct_unity_textasset_repack"
