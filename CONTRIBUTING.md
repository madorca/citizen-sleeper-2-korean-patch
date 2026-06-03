# Contributing

이 저장소는 Citizen Sleeper 2: Starward Vector의 비공식 한국어 패치 제작을 위한 작업 공간입니다.

## 원칙

- 원본 게임 파일, 추출된 전체 원문, 유료 에셋은 커밋하지 않습니다.
- 공개 가능한 패치 도구, 샘플 번역, 검증 스크립트, 재배포 가능한 폰트만 저장소에 둡니다.
- 번역 작업 파일은 `translations/work/` 아래에서 나누어 작업하고, 공개 PR에는 필요한 범위만 포함합니다.
- 배포 전에는 설치, 복구, 진단 스크립트가 모두 같은 manifest 기준으로 동작하는지 확인합니다.

## 개발 확인

```powershell
python tools\check_public_safety.py
python -m pytest tests -q
python tools\validate_translation.py --translation translations\ko\sample_patch.json
powershell -ExecutionPolicy Bypass -File tools\package_release.ps1 -Version "local-check"
```

## 번역 흐름

1. 합법적으로 설치된 개인 PC의 게임 파일에서만 원문을 추출합니다.
2. `tools\create_translation_template.py` 또는 `tools\create_translation_chunks.py`로 작업 파일을 만듭니다.
3. 번역 후 `tools\validate_translation.py`로 JSON 구조와 항목을 확인합니다.
4. 최종 패치에는 번역 결과만 포함하고, 추출 원문 전체는 공개하지 않습니다.

자세한 번역 협업 흐름은 `docs/translation-workflow.ko.md`를 참고하세요.

## 라이선스

프로젝트 코드는 MIT License입니다. 포함된 Nanum Gothic 폰트는 SIL Open Font License 1.1을 따르며, 자세한 내용은 `third_party/fonts/nanumgothic/OFL.txt`를 확인하세요.

## 릴리스

`poc-*` 또는 `release-*` 태그를 push하면 GitHub Actions가 테스트와 공개 안전성 검사를 실행한 뒤 release zip을 생성합니다.

```powershell
git tag poc-1.7-example
git push origin poc-1.7-example
```

전체 번역이 끝나기 전 검증용 빌드는 `poc-*` 태그를 사용하고, 플레이어용 정식 배포 후보는 `release-*` 태그를 사용합니다.
