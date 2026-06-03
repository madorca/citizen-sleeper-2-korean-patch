from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from apply_patch import load_json, patch_status
    from find_game_dir import find_game_dir
except ImportError:
    from tools.apply_patch import load_json, patch_status
    from tools.find_game_dir import find_game_dir


PLUGIN_RELATIVE = Path("BepInEx/plugins/CitizenSleeper2KoreanPatch")
LOG_RELATIVE = Path("BepInEx/LogOutput.log")


def file_info(path: Path) -> dict[str, Any]:
    return {
        "path": str(path),
        "exists": path.exists(),
        "size": path.stat().st_size if path.is_file() else None,
    }


def log_signals(log_path: Path) -> dict[str, Any]:
    if not log_path.is_file():
        return {
            "exists": False,
            "bepinex_started": False,
            "font_loader_loaded": False,
            "korean_font_created": False,
            "fallback_installed": False,
        }

    text = log_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    return {
        "exists": True,
        "path": str(log_path),
        "bepinex_started": "BepInEx 5." in text and "Chainloader startup complete" in text,
        "font_loader_loaded": "Citizen Sleeper 2 Korean Font Loader" in text,
        "korean_font_created": "Created dynamic Korean TMP font" in text or "Loaded Korean TMP font" in text,
        "fallback_installed": "Installed Korean TMP fallback" in text,
        "tail": lines[-20:],
    }


def diagnose(game_dir: Path | None, manifest_path: Path, translation_path: Path) -> dict[str, Any]:
    if game_dir is None:
        game_dir = find_game_dir()

    report: dict[str, Any] = {
        "game_dir": str(game_dir) if game_dir else None,
        "game_dir_found": game_dir is not None,
    }
    if game_dir is None:
        report["summary"] = "game-not-found"
        return report

    manifest = load_json(manifest_path)
    translation = load_json(translation_path) if translation_path.is_file() else None
    try:
        report["asset_status"] = patch_status(game_dir, manifest, translation)
    except Exception as exc:
        report["asset_status_error"] = f"{type(exc).__name__}: {exc}"

    plugin_dir = game_dir / PLUGIN_RELATIVE
    report["bepinex"] = {
        "core": file_info(game_dir / "BepInEx/core/BepInEx.dll"),
        "doorstop": file_info(game_dir / "winhttp.dll"),
    }
    report["font_loader"] = {
        "plugin_dir": str(plugin_dir),
        "plugin_dll": file_info(plugin_dir / "CitizenSleeper2KoreanFontLoader.dll"),
        "nanum_ttf": file_info(plugin_dir / "fonts/NanumGothic-Regular.ttf"),
        "license": file_info(plugin_dir / "fonts/OFL.txt"),
    }
    report["log"] = log_signals(game_dir / LOG_RELATIVE)

    asset_state = report.get("asset_status", {}).get("state")
    if (
        asset_state in {"patched-matching-translation", "original-supported"}
        and report["bepinex"]["core"]["exists"]
        and report["font_loader"]["plugin_dll"]["exists"]
        and report["font_loader"]["nanum_ttf"]["exists"]
        and report["log"]["fallback_installed"]
    ):
        report["summary"] = "ok"
    elif asset_state == "patched-matching-translation" and not report["log"]["fallback_installed"]:
        report["summary"] = "text-patched-font-not-confirmed"
    else:
        report["summary"] = "needs-attention"
    return report


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Create a CS2 Korean patch install diagnostic report.")
    parser.add_argument("--game-dir", type=Path)
    parser.add_argument("--manifest", default=Path("patch_manifest.json"), type=Path)
    parser.add_argument("--translation", default=Path("translations/ko/sample_patch.json"), type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    report = diagnose(args.game_dir, args.manifest, args.translation)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0 if report.get("summary") == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
