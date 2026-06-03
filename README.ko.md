# Citizen Sleeper 2 한글패치 워크플로

이 패키지는 **Citizen Sleeper 2: Starward Vector**의 설치된 Steam판을 로컬에서 확인하고, 원본 파일을 백업한 뒤 한국어 번역 데이터를 주입하는 한글패치 워크플로입니다.

현재 포함된 번역은 전체 번역이 아니라, 오프닝 2문장으로 설치/폰트/복구 과정을 검증하는 PoC입니다.

## 빠른 설치

압축을 푼 폴더에서 PowerShell로 실행합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\Install-KoreanPatch.ps1
```

Steam 설치 경로는 자동으로 찾습니다. 자동 탐지가 실패하면 게임 폴더를 직접 지정합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\Install-KoreanPatch.ps1 -GameDir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector"
```

설치 스크립트는 다음을 수행합니다.

- Steam판 Citizen Sleeper 2 설치 경로 확인
- 지원되는 게임 파일 hash 확인
- 원본 `sharedassets0.assets` 백업
- 한국어 번역 JSON 주입
- BepInEx 5 설치
- Nanum Gothic 기반 TextMeshPro 한글 fallback 로더 설치

## 상태 확인

```powershell
powershell -ExecutionPolicy Bypass -File .\Check-Status.ps1
```

주요 상태:

- `original-supported`: 깨끗한 원본 상태입니다.
- `patched-matching-translation`: 현재 선택된 번역이 이미 적용되어 있습니다.
- `modified-or-patched`: 파일이 원본과 다르지만 현재 번역과 일치하지 않습니다.

## 문제 진단

설치가 됐는지, 폰트 로더가 실행됐는지 확인하는 JSON 리포트를 생성합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\Diagnose-Install.ps1
```

리포트는 기본적으로 `diagnostics\cs2_korean_patch_diagnosis.json`에 저장됩니다.

## 복구 / 제거

원본 asset으로 복구하고, 이 패치가 설치한 폰트 로더 폴더도 제거합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\Restore-Original.ps1
```

`Restore-Original.ps1`은 `BepInEx\plugins\CitizenSleeper2KoreanPatch`만 제거합니다. BepInEx 자체는 다른 모드가 사용할 수 있으므로 자동으로 삭제하지 않습니다.

## 번역 작업 흐름

개발/번역 작업자는 설치된 게임에서 원문을 추출한 뒤 private 작업 chunk로 나눠 번역할 수 있습니다.

```powershell
python tools\extract_text.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --language en --output translations\source_en.jsonl
python tools\create_translation_chunks.py --source translations\source_en.jsonl --output-dir translations\work\ko_chunks --chunk-size 500 --include-full-source
```

번역이 끝난 chunk는 배포용 JSON으로 병합합니다. 병합 결과에는 원문 전문이 포함되지 않습니다.

```powershell
python tools\merge_translation_chunks.py --input-dir translations\work\ko_chunks --output translations\ko\merged_patch.json
python tools\validate_translation.py --translation translations\ko\merged_patch.json
```

## 배포 안전성

릴리스 zip에는 원본 게임 asset, 추출 원문 전문, private 작업 chunk가 들어가지 않도록 검증합니다.

```powershell
python tools\verify_release_package.py dist\release\CitizenSleeper2KoreanPatch-poc-1.2-auto-detect-wrapper.zip
```

Nanum Gothic은 SIL Open Font License 1.1로 포함됩니다. 라이선스 파일은 `third_party\fonts\nanumgothic\OFL.txt`에 있습니다.
