from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


FORBIDDEN_SUFFIXES = {
    ".assets",
    ".ress",
    ".resource",
    ".bundle",
}

FORBIDDEN_PATH_PARTS = {
    "translations/work",
}

FORBIDDEN_NAMES = (
    "source_",
    "template_full",
)

DEFAULT_MAX_BYTES = 10 * 1024 * 1024


def normalize(path: Path | str) -> str:
    return str(path).replace("\\", "/").strip("/")


def git_tracked_files(root: Path) -> list[Path] | None:
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None

    names = [name for name in result.stdout.decode("utf-8").split("\0") if name]
    return [root / name for name in names]


def discover_files(root: Path) -> list[Path]:
    tracked = git_tracked_files(root)
    if tracked is not None:
        return tracked

    skipped_dirs = {".git", ".pytest_cache", "__pycache__", "build", "dist", "diagnostics"}
    files: list[Path] = []
    for path in root.rglob("*"):
        if any(part in skipped_dirs for part in path.relative_to(root).parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def check_file(path: Path, root: Path, max_bytes: int) -> list[str]:
    errors: list[str] = []
    relative = normalize(path.relative_to(root))
    lowered = relative.lower()

    if any(part in lowered for part in FORBIDDEN_PATH_PARTS):
        errors.append(f"forbidden private work path: {relative}")

    name = path.name.lower()
    if any(name.startswith(prefix) for prefix in FORBIDDEN_NAMES):
        errors.append(f"forbidden extracted source/template file: {relative}")

    if path.suffix.lower() in FORBIDDEN_SUFFIXES:
        errors.append(f"forbidden Unity/game asset-like file: {relative}")

    try:
        size = path.stat().st_size
    except FileNotFoundError:
        return errors

    if size > max_bytes:
        errors.append(f"file exceeds {max_bytes} bytes: {relative} ({size})")

    return errors


def check_repository(root: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> list[str]:
    errors: list[str] = []
    for path in discover_files(root):
        errors.extend(check_file(path, root, max_bytes))
    return errors


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(
        description="Fail if public repository files include private source text or game assets."
    )
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    args = parser.parse_args()

    root = args.root.resolve()
    errors = check_repository(root, args.max_bytes)
    if errors:
        print("Public repository safety check failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 2

    print("Public repository safety check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
