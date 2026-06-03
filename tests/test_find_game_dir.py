from __future__ import annotations

from pathlib import Path

from tools.find_game_dir import APP_ID, find_game_dir


def test_find_game_dir_from_appmanifest(tmp_path: Path) -> None:
    steam = tmp_path / "Steam"
    steamapps = steam / "steamapps"
    game = steamapps / "common" / "Citizen Sleeper 2 Starward Vector"
    game_data = game / "Citizen Sleeper 2_Data"
    game_data.mkdir(parents=True)
    (game / "Citizen Sleeper 2.exe").write_bytes(b"exe")
    (steamapps / f"appmanifest_{APP_ID}.acf").write_text(
        '"AppState"\n{\n'
        f'    "appid" "{APP_ID}"\n'
        '    "name" "Citizen Sleeper 2: Starward Vector"\n'
        '    "installdir" "Citizen Sleeper 2 Starward Vector"\n'
        '}\n',
        encoding="utf-8",
    )

    assert find_game_dir([steam]) == game
