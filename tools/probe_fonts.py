from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import UnityPy
from fontTools.ttLib import TTFont


DEFAULT_ASSETS = ("resources.assets", "sharedassets0.assets")
HANGUL_SAMPLE = "가나다라마바사아자차카타파하한글"


def safe_name(data: Any) -> str:
    for attr in ("m_Name", "name"):
        value = getattr(data, attr, None)
        if value:
            return str(value)
    return ""


def extract_font_bytes(data: Any) -> bytes | None:
    for attr in ("m_FontData", "font_data"):
        value = getattr(data, attr, None)
        if isinstance(value, bytes) and len(value) > 128:
            return value
        if isinstance(value, bytearray) and len(value) > 128:
            return bytes(value)
    return None


def cmap_codepoints(font_bytes: bytes) -> set[int]:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".ttf") as tmp:
        tmp.write(font_bytes)
        tmp_path = Path(tmp.name)
    try:
        font = TTFont(str(tmp_path), lazy=True)
        codepoints: set[int] = set()
        for table in font["cmap"].tables:
            codepoints.update(table.cmap.keys())
        font.close()
        return codepoints
    finally:
        tmp_path.unlink(missing_ok=True)


def probe_asset(path: Path) -> list[dict[str, Any]]:
    env = UnityPy.load(str(path))
    rows: list[dict[str, Any]] = []
    for obj in env.objects:
        type_name = getattr(getattr(obj, "type", None), "name", str(getattr(obj, "type", "")))
        if type_name != "Font":
            continue
        data = obj.read()
        name = safe_name(data)
        font_bytes = extract_font_bytes(data)
        row: dict[str, Any] = {
            "asset": path.name,
            "path_id": obj.path_id,
            "name": name,
            "embedded_font_bytes": len(font_bytes) if font_bytes else 0,
            "hangul_sample_supported": False,
            "supported_hangul_sample": "",
        }
        if font_bytes:
            try:
                codepoints = cmap_codepoints(font_bytes)
                supported = "".join(char for char in HANGUL_SAMPLE if ord(char) in codepoints)
                row["hangul_sample_supported"] = supported == HANGUL_SAMPLE
                row["supported_hangul_sample"] = supported
                row["cmap_size"] = len(codepoints)
            except Exception as exc:
                row["font_parse_error"] = type(exc).__name__
        rows.append(row)
    return rows


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Probe embedded Unity Font objects for Hangul coverage.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--asset", action="append", dest="assets")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    data_dir = args.game_dir / "Citizen Sleeper 2_Data"
    rows: list[dict[str, Any]] = []
    for asset in args.assets or DEFAULT_ASSETS:
        rows.extend(probe_asset(data_dir / asset))

    report = {
        "hangul_sample": HANGUL_SAMPLE,
        "fonts": rows,
        "fonts_with_full_hangul_sample": [row["name"] for row in rows if row["hangul_sample_supported"]],
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
