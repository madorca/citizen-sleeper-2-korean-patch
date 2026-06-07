from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from typing import Any

import UnityPy


TARGET_RELATIVE_PATH = Path("Citizen Sleeper 2_Data") / "sharedassets0.assets"


ITEM_SECTION_START = "---------------------------------------------------- ITEMS -------------------------------------------------"
ITEM_SECTION_END = "----------------------------------------------------------ACTIONS-------------------------------------------------------------"


ITEM_REPLACEMENTS: dict[int, dict[str, str]] = {
    1640: {
        "CRYO": "크라이오",
        "Cryptocurrency, stored in airwalled sticks of memory known as chits.": "칩이라 불리는 에어월 메모리 스틱에 저장된 암호화폐.",
        "FEED LINES": "피드 라인",
        "Heavy duty engine feed lines, for hooking up fuel reservoirs.": "연료 저장고를 연결하는 중장비 엔진 피드 라인.",
        "RAW SCRAP": "미가공 스크랩",
        "Plates, pipes, and heavy strut work. Freshly cut and unprocessed.": "막 잘라낸 판재, 배관, 무거운 스트럿 부품. 아직 가공되지 않았다.",
        "SCRAP COMPONENTS": "폐부품",
        "Parts of systems and machines ripe for repurposing into new forms.": "새 형태로 재활용하기 좋은 시스템과 기계의 부품.",
        "SOLHEIM DATA CORE": "솔하임 데이터 코어",
        "Old and worn data core from a Solheim ship or facility.": "솔하임 선박이나 시설에서 나온 낡고 닳은 데이터 코어.",
        "PROCESSED SCRAP": "가공 스크랩",
        "Cut and wrapped scrap plating, ready for the exchange.": "거래할 수 있도록 절단하고 포장한 스크랩 장갑판.",
        "KATZENJAMMER": "카첸야머",
        "System-jamming program on a cat-marked thumbnail drive.": "고양이 표시가 붙은 썸네일 드라이브에 담긴 시스템 교란 프로그램.",
        "UNSTABLE CIPHER": "불안정한 암호 키",
        "Decaying passcode. Will be erased at the end of the contract.": "붕괴 중인 패스코드. 계약이 끝나면 삭제된다.",
        "RARE COMPONENTS": "희귀 부품",
        "Complex machine parts. Valuable objects in the ramshackle belt.": "복잡한 기계 부품. 낡고 거친 벨트에서 가치가 큰 물건.",
        "LOTIC PASS": "로틱 패스",
        "A physical work pass for the Lotic Syndicate pithead on Wellspring.": "웰스프링의 로틱 신디케이트 갱구에 출입하기 위한 실물 작업 패스.",
        "ENGINE COMPONENTS": "엔진 부품",
        "Valves, lines, and pumps for increasing engine capacity and range.": "엔진 용량과 항속거리를 높이는 밸브, 라인, 펌프.",
        "PRIME SHIPMIND": "프라임 쉽마인드",
        "A high-capacity Solheim shipmind, in unknown condition.": "상태를 알 수 없는 고용량 솔하임 쉽마인드.",
        "NAV BEACON": "항법 비컨",
        "Long range beacon to aid hazardous navigation.": "위험한 항로를 보조하는 장거리 비컨.",
        "SERAFIN'S COIN": "세라핀의 동전",
        "A good luck charm, to guide you through the reboot.": "리부트를 끝까지 이끌어 줄 행운의 부적.",
        "STEPSILK HUSK": "스텝실크 껍질",
        "The remains of Aki's precious crop, recovered from the wreck.": "잔해에서 회수한 아키의 귀중한 작물의 흔적.",
        "PACKED SPORES": "포장된 포자",
        "Spores from the inner system, in damaged-looking crates.": "손상된 듯한 상자에 담긴 내계의 포자.",
        "WIDEBEAM ARRAY": "광대역 배열",
        "Powerful Solheim communication array from Holm's Rock.": "홀름스 록에서 나온 강력한 솔하임 통신 배열.",
    }
}

DISPLAY_NAME_OCCURRENCE: dict[tuple[int, str], int] = {
    (1640, "CRYO"): 2,
    (1640, "KATZENJAMMER"): 2,
}

LEGACY_TRANSLATIONS: dict[tuple[int, str, str], list[str]] = {
    (1640, "SCRAP COMPONENTS", "폐부품"): ["스크랩 부품"],
    (1640, "WIDEBEAM ARRAY", "광대역 배열"): ["와이드빔 배열"],
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def aligned_string_blob(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack("<i", len(encoded)) + encoded + (b"\x00" * ((4 - (len(encoded) % 4)) % 4))


def section_bounds(raw: bytes) -> tuple[int, int]:
    start_blob = aligned_string_blob(ITEM_SECTION_START)
    end_blob = aligned_string_blob(ITEM_SECTION_END)
    start = raw.find(start_blob)
    if start < 0:
        return 0, len(raw)
    end = raw.find(end_blob, start + len(start_blob))
    if end < 0:
        return start, len(raw)
    return start, end


def find_nth(haystack: bytes, needle: bytes, occurrence: int) -> int:
    start = 0
    for _ in range(occurrence):
        index = haystack.find(needle, start)
        if index < 0:
            return -1
        start = index + len(needle)
    return index


def replace_aligned_string(raw: bytes, source: str, target: str, occurrence: int = 1) -> tuple[bytes, str]:
    source_blob = aligned_string_blob(source)
    target_blob = aligned_string_blob(target)
    if raw.find(target_blob) >= 0:
        return raw, "already"
    source_index = find_nth(raw, source_blob, occurrence)
    if source_index < 0:
        return raw, "missing"
    return raw[:source_index] + target_blob + raw[source_index + len(source_blob) :], "replaced"


def migrate_legacy_translation(raw: bytes, legacy_values: list[str], target: str) -> tuple[bytes, str]:
    target_blob = aligned_string_blob(target)
    if raw.find(target_blob) >= 0:
        return raw, "already"
    for legacy in legacy_values:
        legacy_blob = aligned_string_blob(legacy)
        legacy_index = raw.find(legacy_blob)
        if legacy_index >= 0:
            return raw[:legacy_index] + target_blob + raw[legacy_index + len(legacy_blob) :], "replaced"
    return raw, "missing"


def patch_asset(asset_path: Path, dry_run: bool) -> dict[str, Any]:
    env = UnityPy.load(str(asset_path))
    objects = {obj.path_id: obj for obj in env.objects}
    replacements = 0
    already = 0
    missing: list[dict[str, Any]] = []

    for path_id, pairs in ITEM_REPLACEMENTS.items():
        obj = objects.get(path_id)
        if obj is None:
            missing.append({"path_id": path_id, "source": "<object missing>"})
            continue
        raw = obj.get_raw_data()
        start, end = section_bounds(raw)
        prefix = raw[:start]
        section = raw[start:end]
        suffix = raw[end:]
        changed = False
        for source, target in pairs.items():
            occurrence = DISPLAY_NAME_OCCURRENCE.get((path_id, source), 1)
            section, status = replace_aligned_string(section, source, target, occurrence)
            if status == "missing":
                section, status = migrate_legacy_translation(
                    section,
                    LEGACY_TRANSLATIONS.get((path_id, source, target), []),
                    target,
                )
            if status == "replaced":
                replacements += 1
                changed = True
            elif status == "already":
                already += 1
            else:
                missing.append({"path_id": path_id, "source": source})
        if changed and not dry_run:
            raw = prefix + section + suffix
            obj.set_raw_data(raw)

    result: dict[str, Any] = {
        "target": str(asset_path),
        "mode": "dry-run" if dry_run else "install",
        "replacements": replacements,
        "already_translated": already,
        "missing": missing,
    }
    if not dry_run and replacements:
        asset_path.write_bytes(env.file.save())
        result["patched_sha256"] = sha256_file(asset_path)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch Citizen Sleeper 2 shared UI/item strings.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    target = args.game_dir.resolve() / TARGET_RELATIVE_PATH
    if not target.is_file():
        raise FileNotFoundError(target)

    result = {"before_sha256": sha256_file(target)}
    result.update(patch_asset(target, args.dry_run))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["missing"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
