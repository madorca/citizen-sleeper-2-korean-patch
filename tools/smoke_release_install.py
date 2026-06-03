from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    from verify_release_package import verify_zip
except ModuleNotFoundError:
    from tools.verify_release_package import verify_zip


ROOT_SCRIPTS = {
    "Install-KoreanPatch.ps1",
    "Restore-Original.ps1",
    "Check-Status.ps1",
    "Diagnose-Install.ps1",
}

USER_VISIBLE_DOCS = {
    "README.md",
    "README.ko.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
}


def normalize(path: Path | str) -> str:
    return str(path).replace("\\", "/").strip("/")


def smoke_release_zip(path: Path) -> dict[str, object]:
    verify_zip(path)

    with tempfile.TemporaryDirectory(prefix="cs2_kr_release_smoke_") as temp:
        temp_dir = Path(temp)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(temp_dir)

        roots = [entry for entry in temp_dir.iterdir() if entry.is_dir()]
        if len(roots) != 1:
            raise ValueError(f"expected one extracted package root, found {len(roots)}")

        package_root = roots[0]
        files = {normalize(item.relative_to(package_root)) for item in package_root.rglob("*") if item.is_file()}

        missing_scripts = sorted(ROOT_SCRIPTS - files)
        if missing_scripts:
            raise ValueError("missing root scripts after extraction: " + ", ".join(missing_scripts))

        missing_docs = sorted(USER_VISIBLE_DOCS - files)
        if missing_docs:
            raise ValueError("missing user-visible docs after extraction: " + ", ".join(missing_docs))

        forbidden_dirs = ["translations/work", "diagnostics", "build", "dist"]
        for file in files:
            lowered = file.lower()
            if any(lowered.startswith(prefix) for prefix in forbidden_dirs):
                raise ValueError(f"forbidden generated/private directory in package: {file}")

        font_loader = package_root / "plugins" / "CitizenSleeper2KoreanFontLoader" / "bin" / "Release" / "CitizenSleeper2KoreanFontLoader.dll"
        nanum_font = package_root / "third_party" / "fonts" / "nanumgothic" / "NanumGothic-Regular.ttf"
        sample_patch = package_root / "translations" / "ko" / "sample_patch.json"

        if not font_loader.is_file():
            raise ValueError("font loader DLL is missing after extraction")
        if not nanum_font.is_file():
            raise ValueError("Nanum Gothic TTF is missing after extraction")

        data = json.loads(sample_patch.read_text(encoding="utf-8"))
        translated = sum(1 for entry in data.get("entries", []) if entry.get("ko", "").strip())

        return {
            "zip": str(path),
            "top_level": package_root.name,
            "files": len(files),
            "translated_entries": translated,
            "font_loader_bytes": font_loader.stat().st_size,
            "nanum_font_bytes": nanum_font.stat().st_size,
        }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Extract a release zip and smoke-test user-facing package shape.")
    parser.add_argument("zip", type=Path)
    args = parser.parse_args()

    try:
        report = smoke_release_zip(args.zip)
    except (ValueError, zipfile.BadZipFile, OSError, shutil.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
