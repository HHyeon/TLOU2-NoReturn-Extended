# No Return Extended

**The Last of Us Part II Remastered · No Return · Steam PC**

돌격전 웨이브, 포위전 시간, 방어전 처치 목표, 함락전 적 편성과 금고 시간을 조절하는 비공식 Windows 도구입니다. 사용자 PC에 설치된 게임 데이터로 모드를 만듭니다.

**[버전별 다운로드 · Releases](https://github.com/HHyeon/TLOU2-NoReturn-Extended/releases)**　·　[English](docs/ENGLISH.md)

## 설치하려면

설치된 게임 버전과 같은 [릴리스](https://github.com/HHyeon/TLOU2-NoReturn-Extended/releases)를 선택하세요. 각 릴리스의 **Assets**에 있는 `NoReturnExtended-게임버전-Windows.zip`에 실행 스크립트와 한국어·영어 설명서가 들어 있습니다. 버전별 요구 사항, 적용 수치, 알려진 제한 사항과 복구 방법은 해당 태그의 안내를 확인하세요.

## 개발하려면

`main`에서 소스와 실험 기록을 관리합니다. 게임 원본, 생성된 PSARC, 모드 로더 바이너리와 개인 로그는 포함하지 않습니다.

| 문서 | 내용 |
|---|---|
| [개발 및 검증 기록](docs/HISTORY.md) | V1 경로 오류, V2 충돌, 단계별 변경과 검증 범위 |
| [기술 문서](docs/TECHNICAL.md) | 아카이브 구조, 증가율 계산, 충돌 검사, 테스트 |
| [배포 절차](docs/RELEASING.md) | 버전 태그, 패키징, GitHub Releases 자동 배포 |
| [원래 작업 노트](docs/ORIGINAL-NOTES.md) | 초기 실험과 복구 기록 |
| [실험판 해시](docs/experimental-builds.sha256) | 개발 중 생성한 파일의 SHA-256 |

개발 환경에서는 Python 3.12 이상으로 `python -B -m unittest -v`를 실행합니다. 게임 파일을 읽는 선택 테스트는 [기술 문서](docs/TECHNICAL.md)에 설명돼 있습니다.

**제작자 제공 정보** · 이 프로젝트는 GPT-6.3을 활용해 만들었습니다.
