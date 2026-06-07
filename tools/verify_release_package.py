from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path


REQUIRED_SUFFIXES = {
    "Check-Status.ps1",
    "Diagnose-Install.ps1",
    "Install-KoreanPatch.ps1",
    "Restore-Original.ps1",
    "README.md",
    "README.ko.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "THIRD_PARTY_NOTICES.md",
    "docs/translation-workflow.ko.md",
    "patch_manifest.json",
    "requirements.txt",
    "tools/apply_patch.py",
    "tools/install_patch.ps1",
    "tools/patch_level0_ui.py",
    "tools/patch_level_labels.py",
    "tools/patch_sharedassets_ui.py",
    "tools/find_game_dir.py",
    "tools/diagnose_install.py",
    "tools/check_public_safety.py",
    "tools/smoke_release_install.py",
    "tools/validate_translation.py",
    "plugins/CitizenSleeper2KoreanFontLoader/bin/Release/CitizenSleeper2KoreanFontLoader.dll",
    "third_party/fonts/nanumgothic/NanumGothic-Regular.ttf",
    "third_party/fonts/nanumgothic/OFL.txt",
    "translations/ko/sample_patch.json",
}

FORBIDDEN_PATTERNS = (
    re.compile(r"\.(assets|resS|resource|bundle)$", re.IGNORECASE),
    re.compile(r"(^|/)translations/source_", re.IGNORECASE),
    re.compile(r"(^|/)translations/work/", re.IGNORECASE),
    re.compile(r"(^|/)translations/ko/template_full", re.IGNORECASE),
)


def normalize(name: str) -> str:
    return name.replace("\\", "/").strip("/")


def strip_root(name: str) -> str:
    parts = normalize(name).split("/")
    if len(parts) <= 1:
        return parts[0]
    return "/".join(parts[1:])


def verify_zip(path: Path, max_file_size: int = 10 * 1024 * 1024) -> dict[str, object]:
    if not path.is_file():
        raise ValueError(f"zip not found: {path}")

    errors: list[str] = []
    with zipfile.ZipFile(path) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        names = [normalize(info.filename) for info in infos]
        stripped = {strip_root(name) for name in names}

        roots = {name.split("/", 1)[0] for name in names if "/" in name}
        if len(roots) != 1:
            errors.append(f"expected one top-level directory, found {sorted(roots)}")

        missing = sorted(REQUIRED_SUFFIXES - stripped)
        if missing:
            errors.append("missing required files: " + ", ".join(missing))

        for info, name in zip(infos, names):
            relative = strip_root(name)
            if info.file_size > max_file_size:
                errors.append(f"file exceeds {max_file_size} bytes: {relative} ({info.file_size})")
            for pattern in FORBIDDEN_PATTERNS:
                if pattern.search(relative):
                    errors.append(f"forbidden file in release: {relative}")

        try:
            manifest_name = next(name for name in names if strip_root(name) == "patch_manifest.json")
            manifest = json.loads(archive.read(manifest_name).decode("utf-8"))
            if manifest.get("font_strategy", {}).get("status") != "runtime_verified":
                errors.append("manifest font_strategy.status must be runtime_verified")
        except StopIteration:
            pass

    if errors:
        raise ValueError("\n".join(errors))

    return {
        "zip": str(path),
        "files": len(infos),
        "top_level": sorted(roots)[0] if roots else "",
        "required_files": len(REQUIRED_SUFFIXES),
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Verify a Citizen Sleeper 2 Korean patch release zip.")
    parser.add_argument("zip", type=Path)
    args = parser.parse_args()

    try:
        report = verify_zip(args.zip)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
