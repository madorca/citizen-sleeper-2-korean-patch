from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import UnityPy


LANGUAGE_PATH_IDS = {
    "en": 395,
    "fr": 396,
    "zh-Hans": 397,
    "ja": 398,
}


def load_text_asset(asset_file: Path, path_id: int) -> str:
    env = UnityPy.load(str(asset_file))
    for obj in env.objects:
        if obj.path_id == path_id:
            data = obj.read()
            raw = getattr(data, "m_Script", b"")
            return raw if isinstance(raw, str) else raw.decode("utf-8-sig", errors="replace")
    raise ValueError(f"path_id {path_id} not found in {asset_file}")


def clean_ink_text(value: str) -> str:
    value = value[1:] if value.startswith("^") else value
    return value.replace("\\n", "\n").strip()


def pointer(parts: list[str]) -> str:
    return "/" + "/".join(parts)


def walk(node: Any, parts: list[str] | None = None) -> Iterator[tuple[str, str]]:
    parts = parts or []
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, [*parts, str(key)])
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, [*parts, str(index)])
    elif isinstance(node, str) and node.startswith("^"):
        text = clean_ink_text(node)
        if text:
            yield pointer(parts), text


def stable_id(language: str, item_pointer: str, text: str) -> str:
    digest = hashlib.sha1(f"{language}\0{item_pointer}\0{text}".encode("utf-8")).hexdigest()
    return digest[:16]


def summarize_text(text: str) -> dict[str, int]:
    return {
        "total_strings": 0,
        "hangul_strings": len(re.findall(r"[\uac00-\ud7af]", text)),
        "cjk_strings": len(re.findall(r"[\u4e00-\u9fff]", text)),
        "kana_strings": len(re.findall(r"[\u3040-\u30ff]", text)),
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Extract localizable Ink strings from Citizen Sleeper 2 TextAssets.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--language", choices=sorted(LANGUAGE_PATH_IDS), default="en")
    parser.add_argument("--path-id", type=int, help="Override TextAsset path_id.")
    parser.add_argument("--output", type=Path, help="Write JSONL entries to this path.")
    parser.add_argument("--limit", type=int, default=20, help="Preview rows printed to stdout.")
    args = parser.parse_args()

    asset_file = args.game_dir / "Citizen Sleeper 2_Data" / "sharedassets0.assets"
    path_id = args.path_id or LANGUAGE_PATH_IDS[args.language]
    raw_text = load_text_asset(asset_file, path_id)
    ink = json.loads(raw_text.lstrip("\ufeff"))

    entries = []
    for item_pointer, source in walk(ink):
        entries.append(
            {
                "id": stable_id(args.language, item_pointer, source),
                "language": args.language,
                "asset_file": "Citizen Sleeper 2_Data/sharedassets0.assets",
                "path_id": path_id,
                "pointer": item_pointer,
                "source": source,
            }
        )

    summary = summarize_text(raw_text)
    summary["total_strings"] = len(entries)
    summary["asset_sha256"] = hashlib.sha256(raw_text.encode("utf-8", errors="surrogatepass")).hexdigest()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for row in entries[: args.limit]:
        preview = re.sub(r"\s+", " ", row["source"])[:120]
        print(f"- {row['id']} {row['pointer']} {preview!r}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="\n") as file:
            for row in entries:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"wrote {len(entries)} entries to {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
