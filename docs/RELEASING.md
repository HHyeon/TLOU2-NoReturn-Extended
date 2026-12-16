# 태그별 배포 절차

`main`은 소스, 테스트, 개발 기록과 배포 도구를 보관합니다. 사용자용 문서와 배포 노트는 게임 버전 태그에 둡니다. GitHub Releases에서 설치 ZIP과 SHA-256 목록을 제공합니다.

## 버전 선택

게임 시작 로그에 표시된 버전의 앞자리 0을 보존합니다. 최초 예시는 `v1.6.10721.0105`입니다. 같은 게임 버전에서 배포본을 고치면 `-r2`, `-r3` 순서로 새 태그를 발행합니다. 배포된 태그는 다른 커밋으로 이동하지 않습니다.

## 다음 배포

1. 원본 해시와 스크립트 구조를 확인하고 해당 게임 빌드에서 테스트합니다. 소스 변경과 회귀 테스트를 `main`에 먼저 커밋합니다.
2. 별도 로컬 브랜치를 생성합니다. 예를 들어 `git switch -c codex/release-버전 main`을 사용합니다. 직전 태그의 사용자 문서만 가져옵니다.
3. `README.md`, `docs/ENGLISH.md`, `RELEASE.md`에서 태그, Steam 빌드, 링크, 실제 검증 결과를 갱신합니다. `RELEASE.md` 첫 줄은 `# No Return Extended · 버전태그` 형식입니다. 새 ZIP 이름도 확인합니다.
4. 아래 테스트와 패키징을 실행합니다. 예시의 태그와 이전 버전을 실제 값으로 바꿉니다. 게임과 로더는 배포하지 않습니다.

```powershell
$previous = 'v1.6.10721.0105'
$tag = 'v1.6.10721.0105-r2'
git restore --source=$previous -- README.md docs/ENGLISH.md RELEASE.md
# Edit all three guides before running the next commands.
python -B -m unittest -v
python -B tools/package_release.py $tag
```

5. `dist/<태그>`의 ZIP을 새 폴더에 풀어 `NoReturn.cmd`와 파일 생성 결과를 확인합니다. `NRE_TEST_GAME` 환경 변수에 실제 게임 경로를 지정하면 원본 비교 테스트도 실행됩니다. 태그 대상의 사용자 문서를 커밋하고 해당 커밋에 주석 태그를 만듭니다.

```powershell
git add -- README.md docs/ENGLISH.md RELEASE.md
git commit -m "Prepare installer guides for $tag"
git tag -a $tag -m "No Return Extended for TLOU2 $tag"
git push origin "refs/tags/$tag"
git switch main
```

6. 태그 푸시로 [배포 워크플로](../.github/workflows/release.yml)가 실행됩니다. 게임 파일 없는 테스트, ZIP 생성, 실행 진입점 확인 후 릴리스를 만듭니다. [Actions](https://github.com/HHyeon/TLOU2-NoReturn-Extended/actions)와 [Releases](https://github.com/HHyeon/TLOU2-NoReturn-Extended/releases)에서 결과를 확인하고, 업로드된 ZIP을 다시 내려받아 `Get-FileHash`로 로컬 SHA-256과 비교합니다. 기존 태그를 덮어쓰지 않습니다.

워크플로 실행이 제한된 환경에서는 해당 태그를 체크아웃한 상태에서 동일한 패키징 명령을 실행한 뒤 GitHub에서 기존 태그를 선택해 `RELEASE.md`와 ZIP, `SHA256SUMS.txt`를 등록할 수 있습니다.
