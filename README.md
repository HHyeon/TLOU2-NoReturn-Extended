# No Return Extended

**The Last of Us Part II Remastered · Steam PC** | [English guide](docs/ENGLISH.md) · [개발 기록](docs/HISTORY.md) · [기술 문서](docs/TECHNICAL.md)

No Return의 전투 분량을 조절하는 비공식 Windows 도구입니다. 기본 증가율은 50%입니다. 사용자 PC에 설치된 게임에서 데이터를 읽어 모드를 생성합니다. 게임 원본과 세이브는 수정하지 않습니다.

| 전투 | 원본 | 기본 설정 | 실제 확인 범위 |
|---|---|---|---|
| 돌격전 | 3웨이브 | 5웨이브 | 일반 돌격전 5웨이브, 숫자 `1/5` 확인. 막대는 3칸 |
| 포위전 | 90~180초 | 135~270초 | 2단계에서 약 2분 37초 표시 |
| 방어전 | 15~40명 | 23~60명 | 23명 표시 및 6개 설정값 확인 |
| 함락전 적 | 4~9명 | 6~9명 | 3번째 전투에서 8명 확인. 후반부 상한 유지 |
| 함락전 금고 | 120~150초 | 150~188초 | 시간 증분 계수 0.5. 변경 후 파일 검사 완료 |

증가율은 목표값입니다. 인원과 시간은 반올림하며, 함락전은 같은 진영의 기존 편성까지만 늘립니다. 보상은 원본 그대로입니다. 선택 사항인 `노 리턴 +50%` 표시는 전체 설정값을 보여 줍니다. 전투 수치가 실제로 로드됐는지 판정하는 기능은 없습니다.

## 시작하기

1. Steam PC판을 설치합니다. **검증 기준은 1.6.10721.105, 빌드 19297819**입니다. 원본 데이터의 SHA-256이 다르면 생성을 중단합니다.
2. [Python 3.12 이상](https://www.python.org/downloads/windows/)을 설치합니다. `py` 또는 `python` 명령을 사용할 수 있어야 합니다. 추가 Python 패키지는 필요 없습니다.
3. [Endure and Survive 2.0.0](https://github.com/mwith77/Endure-and-Survive/releases/tag/v2.0.0)의 **Part II용** 로더를 별도로 설치합니다. `tlou-ii.exe` 옆에 `winmm.dll`과 `endure_and_survive.asi`가 있어야 합니다. 이미 다른 로더가 있다면 같은 이름의 파일을 덮어쓰기 전에 호환성을 확인하세요.
4. 저장소 전체를 내려받아 게임 폴더 **밖에** 압축을 풉니다. 게임을 닫고 **`NoReturn.cmd`** 를 실행합니다. 한국어는 1번, 설치 또는 변경은 다시 1번입니다.
5. 자동으로 표시된 경로를 확인하세요. 올바르지 않으면 `tlou-ii.exe`가 있는 폴더를 입력합니다. 증가율은 엔터를 누르면 50%입니다. 한국어·영어 문구를 바꿀지 선택하고 `y`로 설치합니다.
6. Steam에서 실행하고 커스텀 런으로 확인합니다. 검증 메뉴는 설치된 파일을 원본에서 다시 만든 결과와 비교합니다. 실제 플레이 확인은 별도입니다.

> **기존 시험판 사용자** · `mods`에 이전 `NR_*.psarc`가 있으면 같은 리소스를 덮어쓸 수 있습니다. 게임을 종료하고 겹치는 시험판만 `mods` 밖에 보관한 뒤 설치하세요. 이 도구는 기존 수동 설치 파일을 자동으로 교체하지 않습니다. 공용 문구 파일을 바꾸는 번역 모드가 있다면 타이틀 표시를 끄세요.

## 변경과 복구

- **설정 변경** · 메뉴 1번에서 원하는 증가율로 설치를 반복합니다. 이미 적용된 값에 더하지 않고 매번 게임 원본에서 계산합니다.
- **검증** · 메뉴 2번에서 현재 관리 폴더의 파일과 해시를 검사합니다.
- **제거** · 메뉴 3번은 도구가 관리하는 `mods\NoReturnExtended`만 백업 위치로 이동합니다. 로더와 다른 모드는 남습니다.
- **이전 설정 복원** · 게임을 종료하고 현재 버전을 메뉴 3번으로 제거합니다. 게임 폴더의 `NoReturnExtended-backups\<시각>` 중 원하는 버전의 `profile.json`을 확인하고 그 폴더 전체를 `mods\NoReturnExtended`로 **복사**한 뒤 메뉴 2번으로 검증합니다. 게임이 업데이트됐다면 먼저 새 원본과의 호환성을 확인합니다.
- **생성만** · 메뉴 4번은 게임 폴더를 변경하지 않습니다. 결과는 `output\NoReturnExtended`에 생성됩니다.

## 명령줄

```powershell
python main.py preview --percent 50
python main.py build --percent 50
python main.py install --percent 50 --timer-factor 0.5
python main.py verify
python main.py uninstall
```

자동 탐색이 실패하면 `preview` 외의 명령에 `--game "D:\SteamLibrary\steamapps\common\The Last of Us Part II"`를 붙입니다. `install`과 `build`에는 `--no-title`을 사용할 수 있습니다. 증가율은 양의 정수입니다. 50% 이외의 설정은 플레이 검증 전이며 지나치게 높은 값에서는 전투가 끝나지 않을 수 있습니다.

## 프로젝트 기록

- [버전별 결과, V2 충돌, 보류한 기능](docs/HISTORY.md)
- [구현 방식과 재현 테스트](docs/TECHNICAL.md)
- [최초 작업 노트](docs/ORIGINAL-NOTES.md) · [실험판 해시](docs/experimental-builds.sha256)

기존 `Restore-V3-*.cmd`, `Disable-Title.cmd`와 단계별 생성기는 개발 당시의 로컬 경로와 백업에 의존합니다. 공개 도구에서는 `NoReturn.cmd` 또는 `main.py`를 사용합니다. 게임 데이터, 생성한 모드, 로더 바이너리, 원본 로그는 저장소에 포함하지 않습니다.
