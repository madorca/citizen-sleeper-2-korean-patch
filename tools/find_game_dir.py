from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path


APP_ID = "2442460"
GAME_NAME = "Citizen Sleeper 2: Starward Vector"
EXPECTED_EXE = "Citizen Sleeper 2.exe"
EXPECTED_DATA_DIR = "Citizen Sleeper 2_Data"


def acf_value(text: str, key: str) -> str | None:
    match = re.search(rf'"{re.escape(key)}"\s+"([^"]*)"', text)
    return match.group(1) if match else None


def steam_roots() -> list[Path]:
    candidates: list[Path] = []
    for env_name in ("STEAM_DIR", "STEAM_PATH"):
        value = os.environ.get(env_name)
        if value:
            candidates.append(Path(value))
    candidates.extend(
        [
            Path(r"C:\Program Files (x86)\Steam"),
            Path(r"C:\Program Files\Steam"),
            Path(r"D:\Steam"),
            Path(r"E:\Steam"),
        ]
    )
    seen: set[str] = set()
    unique: list[Path] = []
    for candidate in candidates:
        key = str(candidate).lower()
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def parse_libraryfolders(path: Path) -> list[Path]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    libraries = [path.parent.parent]
    for raw in re.findall(r'"path"\s+"([^"]+)"', text):
        libraries.append(Path(raw.replace("\\\\", "\\")))
    return libraries


def steam_libraries(extra_roots: list[Path] | None = None) -> list[Path]:
    roots = list(extra_roots or []) + steam_roots()
    libraries: list[Path] = []
    for root in roots:
        steamapps = root / "steamapps"
        if steamapps.is_dir():
            libraries.append(root)
            libraries.extend(parse_libraryfolders(steamapps / "libraryfolders.vdf"))

    seen: set[str] = set()
    unique: list[Path] = []
    for library in libraries:
        key = str(library.resolve() if library.exists() else library).lower()
        if key not in seen:
            seen.add(key)
            unique.append(library)
    return unique


def valid_game_dir(path: Path) -> bool:
    return (path / EXPECTED_EXE).is_file() and (path / EXPECTED_DATA_DIR).is_dir()


def find_game_dir(extra_roots: list[Path] | None = None) -> Path | None:
    for library in steam_libraries(extra_roots):
        manifest = library / "steamapps" / f"appmanifest_{APP_ID}.acf"
        if not manifest.is_file():
            continue
        text = manifest.read_text(encoding="utf-8", errors="replace")
        installdir = acf_value(text, "installdir")
        if not installdir:
            continue
        game_dir = library / "steamapps" / "common" / installdir
        if valid_game_dir(game_dir):
            return game_dir

    for library in steam_libraries(extra_roots):
        candidate = library / "steamapps" / "common" / "Citizen Sleeper 2 Starward Vector"
        if valid_game_dir(candidate):
            return candidate
    return None


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description=f"Find the installed Steam path for {GAME_NAME}.")
    parser.add_argument("--steam-root", action="append", default=[], type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    game_dir = find_game_dir(args.steam_root)
    if game_dir is None:
        print(f"{GAME_NAME} was not found in known Steam libraries.", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"game_dir": str(game_dir), "appid": APP_ID}, ensure_ascii=False, indent=2))
    else:
        print(str(game_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
