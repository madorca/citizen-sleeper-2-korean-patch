# 번역 협업 워크플로

이 문서는 Citizen Sleeper 2 한국어 패치를 여러 사람이 함께 번역할 때의 기본 흐름을 정리합니다.

## 공개 저장소에 올릴 수 있는 것

- 패치 도구와 테스트 코드
- 직접 작성한 한국어 번역 결과
- 샘플 번역 파일
- 재배포 가능한 폰트와 해당 라이선스
- 설치/복구/진단 문서

## 공개 저장소에 올리면 안 되는 것

- 게임에서 추출한 전체 원문 파일: `translations/source_*.jsonl`
- 원문이 포함된 전체 템플릿: `translations/ko/template_full*.json`
- 원문을 포함한 작업 chunk: `translations/work/`
- `sharedassets*.assets`, `*.resS`, `*.resource`, `*.bundle` 같은 게임 에셋
- 다른 게임 설치 폴더에서 가져온 폰트 bundle

## 작업 준비

개인 PC에 합법적으로 설치된 게임에서 원문을 추출합니다. 추출 결과는 로컬 작업 파일이며 공개 저장소에 올리지 않습니다.

```powershell
python tools\extract_text.py --game-dir "D:\Steam\steamapps\common\Citizen Sleeper 2 Starward Vector" --language en --output translations\source_en.jsonl
```

번역자에게 나누어 줄 작업 chunk를 만듭니다. 이 chunk에는 원문이 들어가므로 공개 PR에 그대로 올리지 않습니다.

```powershell
python tools\create_translation_chunks.py --source translations\source_en.jsonl --output-dir translations\work\ko_chunks --chunk-size 500 --include-full-source
```

## 병합과 검증

번역이 끝난 chunk를 배포 가능한 JSON으로 병합합니다. 병합 결과에는 원문 전문을 포함하지 않습니다.

```powershell
python tools\merge_translation_chunks.py --input-dir translations\work\ko_chunks --output translations\ko\merged_patch.json
python tools\validate_translation.py --translation translations\ko\merged_patch.json
python tools\translation_status.py --translation translations\ko\merged_patch.json
```

## 배포 패키지 확인

배포 zip을 만들고 공개 금지 파일이 섞이지 않았는지 검사합니다.

```powershell
python tools\check_public_safety.py
powershell -ExecutionPolicy Bypass -File tools\package_release.ps1 -Version "local"
```

## PR 기준

- 번역 JSON은 `tools\validate_translation.py`를 통과해야 합니다.
- PR에는 원문 전체, 작업 chunk, 게임 에셋이 없어야 합니다.
- UI 폭이 좁은 선택지/버튼 텍스트는 가능하면 짧고 자연스럽게 다듬습니다.
- 용어가 흔들릴 때는 같은 파일 안에서 억지로 맞추기보다 용어집 이슈를 열어 합의합니다.
