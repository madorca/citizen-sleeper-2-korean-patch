from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
from pathlib import Path
from typing import Any

import UnityPy


TARGET_RELATIVE_PATH = Path("Citizen Sleeper 2_Data") / "level0"
BACKUP_DIR_NAME = "_korean_patch_backup"


UI_REPLACEMENTS: dict[int, dict[str, str]] = {
    2222: {"PUSH": "푸시"},
    2223: {"CONFIRM CLASS": "클래스 확정"},
    2227: {"BACK": "뒤로"},
    2228: {
        "MACHINIST sleepers are built to repair and modify automated systems used in corporate resource extraction.\n\nMACHINISTS are very skilled engineers, but their isolated work means they often struggle with tasks requiring a direct approach or social engagement. Their FOCUS skill allows them to focus on a single task, and boost their DICE to excel in it.\n\nSleepers assigned to MACHINIST work are usually diligent, careful, and structured people.": "머시니스트 슬리퍼는 기업 자원 추출에 쓰이는 자동화 시스템을 수리하고 개조하도록 만들어졌습니다.\n\n머시니스트는 공학에 매우 능숙하지만, 고립된 작업 환경 탓에 직접적인 접근이나 사회적 교감이 필요한 일에는 약합니다. 집중 스킬로 하나의 작업에 몰입해 주사위를 강화할 수 있습니다.\n\n머시니스트 업무에 배정된 슬리퍼는 보통 성실하고 신중하며 체계적인 사람들입니다."
    },
    2230: {"NEXT CLASS": "다음 클래스"},
    2231: {"SKILLS": "스킬"},
    2232: {
        "FOR EXPERIENCED PLAYERS WHO WANT AN UNFORGIVING CHALLENGE, WITH NO SECOND CHANCES. \n\n- DICE REPAIRS REQUIRE MORE COMPONENTS.\n- VERY LOW STRESS TOLERANCE.\n- DOUBLE ENERGY DEPLETION.\n\n": "두 번째 기회 없는 가혹한 도전을 원하는 숙련자용.\n\n- 주사위 수리에 더 많은 부품 필요.\n- 스트레스 허용치 매우 낮음.\n- 에너지 소모 두 배.\n\n"
    },
    2236: {"CLASS": "클래스"},
    2237: {"DIFFICULTY": "난이도"},
    2238: {"OPERATOR": "오퍼레이터"},
    2240: {
        'EXTRACTOR sleepers are built to work at the "coal face" of corporate resource extraction, often in hard vacuum environments.\n\nEXTRACTORS have a high level of physical endurance, but their brash nature means they often struggle with tasks requiring intuition. Their RALLY skill allows them to motivate those in their team, boosting their CREW DICE.\n\nSleepers assigned to Extractor work are often confident, self-sufficient, and able to endure the most physically difficult conditions.': "추출자 슬리퍼는 기업 자원 추출의 최전선, 때로는 진공 환경에서 일하도록 만들어졌습니다.\n\n추출자는 신체적 인내력이 뛰어나지만, 거친 성향 때문에 직감이 필요한 일에는 약한 편입니다. 격려 스킬로 팀원을 북돋아 승무원 주사위를 강화할 수 있습니다.\n\n추출자 업무에 배정된 슬리퍼는 보통 자신감 있고 독립적이며, 가장 힘든 물리적 조건도 견뎌내는 사람들입니다."
    },
    2241: {"CLASS": "클래스"},
    2243: {"NEXT CLASS": "다음 클래스"},
    2246: {"SELECT": "선택"},
    2247: {"CONFIRM DIFFICULTY": "난이도 확정"},
    2249: {
        "THE INTENDED DIFFICULTY. \nFOR THOSE HAPPY TO BE CHALLENGED.\n\n- BROKEN DICE CANNOT BE USED.\n- STANDARD STRESS TOLERANCE.\n- DEATH INCURS A SIGNIFICANT PERMANENT PENALTY.": "의도된 난이도.\n도전을 즐기는 플레이어용.\n\n- 망가진 주사위 사용 불가.\n- 기본 스트레스 허용치.\n- 사망 시 큰 영구 페널티."
    },
    2254: {"RISKY": "위험"},
    2255: {"RECOMMENDED": "추천"},
    2257: {"DIFFICULTY CAN BE CHANGED AT ANY TIME FROM THE PAUSE MENU": "난이도는 일시정지 메뉴에서 언제든 변경할 수 있습니다"},
    2264: {"BACK": "뒤로"},
    2266: {"SELECTED": "선택됨"},
    2268: {"SELECT": "선택"},
    2269: {
        "OPERATOR sleepers are built to work with drones and remote machines over local networks to perform corporate resource extraction from a distance. \n\nOPERATORS have expertise in working with interfaces and computer systems, but are more physically fragile than other sleepers. Their REBOOT skill allows them to hack their own systems to REROLL DICE, a risky but potentially powerful move.\n\nSleepers assigned to OPERATOR work are usually cerebral and precise people.\n": "오퍼레이터 슬리퍼는 지역 네트워크를 통해 드론과 원격 기계를 다루며, 멀리서 기업 자원 추출을 수행하도록 만들어졌습니다.\n\n오퍼레이터는 인터페이스와 컴퓨터 시스템에 능숙하지만, 다른 슬리퍼보다 신체적으로 취약합니다. 리부트 스킬로 자신의 시스템을 해킹해 주사위를 다시 굴릴 수 있습니다. 위험하지만 강력한 수단입니다.\n\n오퍼레이터 업무에 배정된 슬리퍼는 보통 지적이고 정밀한 사람들입니다.\n"
    },
    2270: {"TUTORIALS ON": "튜토리얼 켜짐"},
    2273: {"MACHINIST": "머시니스트"},
    2274: {"DANGEROUS": "치명적"},
    2277: {"SELECTED": "선택됨"},
    2278: {"CLASS": "클래스"},
    2279: {"//CHOOSE DIFFICULTY": "//난이도 선택"},
    2283: {"-1 STRESS ON FOCUSED DIE POSITIVE OUTCOME": "집중 주사위 성공 시 스트레스 -1"},
    2285: {"BACK": "뒤로"},
    2286: {"BACK": "뒤로"},
    2288: {"- DEATH IS PERMANENT.": "- 죽음은 영구적입니다."},
    2289: {"//CHOOSE CLASS": "//클래스 선택"},
    2290: {"EXTRACTOR": "추출자"},
    2298: {"SELECT": "선택"},
    2299: {"Accrue STRESS to FOCUS an ACTION DICE.": "스트레스를 쌓아 행동 주사위 하나에 집중합니다."},
    2300: {"FOCUS": "집중"},
    2301: {"+ 1 STRESS // +2 AND FOCUS LOWEST DICE": "+1 스트레스 // 가장 낮은 주사위 +2 및 집중"},
    2302: {"FOCUS CONFIG.": "집중 설정."},
    2303: {"Accrue STRESS to REROLL your ACTION DICE.": "스트레스를 쌓아 행동 주사위를 다시 굴립니다."},
    2304: {"REBOOT": "리부트"},
    2305: {"+1 STRESS // REROLL LOWEST DICE": "+1 스트레스 // 가장 낮은 주사위 재굴림"},
    2306: {"REBOOT CONFIG.": "리부트 설정."},
    2307: {"+1 STRESS // +2 TO LOWEST CREW DICE": "+1 스트레스 // 가장 낮은 승무원 주사위 +2"},
    2308: {"Accrue STRESS to BOOST your CREW DICE.": "스트레스를 쌓아 승무원 주사위를 강화합니다."},
    2309: {"RALLY": "격려"},
    2310: {"RALLY CONFIG.": "격려 설정."},
    2316: {
        "FOR THOSE FOCUSED ON THE STORY. A LOW RISK OPTION.\n\n- BROKEN DICE ARE WORTH 1.\n- HIGHER STRESS TOLERANCE.\n- DEATH IS DISABLED.": "스토리에 집중하고 싶은 플레이어를 위한 저위험 선택지.\n\n- 망가진 주사위는 1로 계산.\n- 스트레스 허용치 높음.\n- 사망 비활성화."
    },
    2323: {"ENGAGE": "교감"},
    2325: {"INTERFACE": "접속"},
    2330: {"ENDURE": "인내"},
    2334: {"INTUIT": "직감"},
    2342: {"ENGINEER": "공학"},
    2358: {"SAFE": "안전"},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def aligned_string_blob(value: str) -> bytes:
    encoded = value.encode("utf-8")
    padding = b"\x00" * ((4 - (len(encoded) % 4)) % 4)
    return struct.pack("<i", len(encoded)) + encoded + padding


def replace_aligned_string(raw: bytes, source: str, target: str) -> tuple[bytes, str]:
    source_blob = aligned_string_blob(source)
    target_blob = aligned_string_blob(target)
    target_index = raw.find(target_blob)
    if target_index >= 0:
        return raw, "already"
    source_index = raw.find(source_blob)
    if source_index < 0:
        return raw, "missing"
    return raw[:source_index] + target_blob + raw[source_index + len(source_blob) :], "replaced"


def patch_asset(asset_path: Path, dry_run: bool) -> dict[str, Any]:
    env = UnityPy.load(str(asset_path))
    objects = {obj.path_id: obj for obj in env.objects}
    replacements = 0
    already = 0
    missing: list[dict[str, Any]] = []

    for path_id, pairs in UI_REPLACEMENTS.items():
        obj = objects.get(path_id)
        if obj is None:
            missing.append({"path_id": path_id, "source": "<object missing>"})
            continue
        raw = obj.get_raw_data()
        changed = False
        for source, target in pairs.items():
            raw, status = replace_aligned_string(raw, source, target)
            if status == "replaced":
                replacements += 1
                changed = True
            elif status == "already":
                already += 1
            else:
                missing.append({"path_id": path_id, "source": source})
        if changed and not dry_run:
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


def restore_asset(target: Path, backup: Path, dry_run: bool) -> dict[str, Any]:
    if not backup.is_file():
        raise FileNotFoundError(f"backup asset not found: {backup}")
    result: dict[str, Any] = {
        "target": str(target),
        "backup": str(backup),
        "mode": "dry-run-restore" if dry_run else "restore",
        "backup_sha256": sha256_file(backup),
    }
    if not dry_run:
        shutil.copy2(backup, target)
        result["restored_sha256"] = sha256_file(target)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Patch Citizen Sleeper 2 level0 character creation UI strings.")
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--restore", action="store_true")
    args = parser.parse_args()

    game_dir = args.game_dir.resolve()
    target = game_dir / TARGET_RELATIVE_PATH
    backup = game_dir / BACKUP_DIR_NAME / TARGET_RELATIVE_PATH
    if not target.is_file():
        raise FileNotFoundError(target)

    if args.restore:
        print(json.dumps(restore_asset(target, backup, args.dry_run), ensure_ascii=False, indent=2))
        return 0

    result = {
        "target": str(target),
        "backup": str(backup),
        "before_sha256": sha256_file(target),
    }

    if not args.dry_run:
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copy2(target, backup)

    result.update(patch_asset(target, args.dry_run))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["missing"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
