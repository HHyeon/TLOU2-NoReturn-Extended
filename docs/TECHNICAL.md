# 구현과 재현 방법

## 설치 경로와 소유 범위

`NoReturn.cmd` → `main.py menu` → `profile_build.py` 순으로 실행합니다. Steam 레지스트리와 `steamapps/libraryfolders.vdf`를 읽어 게임을 찾습니다. `--game`으로 직접 지정할 수도 있습니다. Python 표준 라이브러리만 사용합니다. 이 도구는 네트워크 다운로드, 게임 실행, 프로세스 메모리 접근을 수행하지 않습니다. 설치와 제거 전 Windows의 `tasklist`로 실행 여부를 확인합니다.

설치 전에는 원본 해시, 대상 리소스가 겹치는 PSARC, 직접 대응하는 loose file, 기존 관리 폴더의 파일 목록과 해시를 확인합니다. 모든 종류의 로더 확장과 충돌을 감지하지는 못합니다. 새 파일은 게임 폴더 안의 임시 경로에 작성하고 검증을 통과하면 `mods/NoReturnExtended`로 이동합니다. 기존 설치는 `NoReturnExtended-backups`로 옮깁니다. 교체 중 예외가 발생하면 기존 폴더로 되돌립니다. 비정상 종료나 전원 차단 후에는 백업 폴더를 확인하세요.

## 생성 및 검증

[PSARC 처리 코드](../build_no_return.py)가 원본 `build/pc/main/bin.psarc`와 `core.psarc`에서 DSAR 블록과 LZ4 데이터를 읽습니다. [패키징 코드](../no_return_percent.py)는 원본 조회에 `dc1/ss-rogue/`, 모드 내부 경로에 `bin/dc1/ss-rogue/`를 사용합니다. [dconstruct](https://github.com/DeepQuantum/dconstruct)를 스크립트 분석에 참고했습니다.

| 패키지 | 내부 데이터와 검사 |
|---|---|
| `NRE_Hunted_Holdout.psarc` | `ss-survival-manager.bin` 및 `ss-prep-defense-manager.bin`의 6개 분기씩 수정. 분기 실행 결과와 변경 범위 검사 |
| `NRE_Assault_Capture.psarc` | `wave-manager-definitions.bin`에 일반 돌격전 7종과 사본 7개의 웨이브 수 변경. 함락전 편성 참조 162개를 검사해 같은 진영·사본·유형의 기존 편성을 선택 |
| `NRE_Capture_Timer.psarc` | `ss-siege-manager.bin`의 시간 분기 5개와 기본값 수정. 시간 변경을 되돌린 값과 원본을 비교하여 보상 등 나머지 바이트 보존을 확인 |
| `NRE_Title.psarc` | `text2/kor.common` 및 `text2/eng.common`에서 각 3개 항목 변경. 전체 문자열과 인덱스를 재검사. `--no-title`로 제외 가능 |

기본 빌드와 대조할 네 파일의 SHA-256은 [테스트 코드](../test_profile.py)의 `EXPECTED`에 있습니다. [역대 실험판 해시](experimental-builds.sha256)는 원래의 로컬 산출물 경로를 기준으로 기록했습니다. V1과 V2를 새 도구의 설치 대상으로 사용하지 않습니다.

## 증가율 계산

`floor(원본 × (1 + 증가율 × 계수 / 100) + 0.5)`를 적용합니다. 기본 증가율은 50이며 금고 시간만 계수 0.5를 사용합니다. 함락전은 계산한 목표 이하에서 원본보다 인원이 적지 않은 가장 큰 호환 편성을 선택합니다.

| 강도 | 포위전 초 | 방어전 기본 목표 | 함락전 인원 | 금고 초 |
|---|---|---|---|---|
| 1 | 90 → 135 | 15 → 23 | 4 → 6 | 150 → 188 |
| 2 | 105 → 158 | 20 → 30 | 5 → 8 | 140 → 175 |
| 3 | 120 → 180 | 25 → 38 | 6 → 8~9 | 130 → 163 |
| 4 | 135 → 203 | 30 → 45 | 7 → 8~9 | 120 → 150 |
| 5 | 150 → 225 | 35 → 53 | 8 → 8~9 | 120 → 150 |
| 6 | 180 → 270 | 40 → 60 | 8~9 유지 | 별도 분기 미확인 |

금고 기본값은 180초에서 225초로 변경합니다. 양조장 Hard Assault, HUD 그래픽, 동시 등장 상한, 보상 설정은 유지합니다.

## 테스트

```powershell
python -B -m unittest -v
$env:NRE_TEST_GAME = "D:\SteamLibrary\steamapps\common\The Last of Us Part II"
python -B -m unittest -v
```

첫 실행에서는 게임 파일 없이 계산, 충돌, 실행 중 설치 차단, 변조된 파일 보호, 설치·변경·제거 및 교체 실패 시 복구를 검사합니다. 환경 변수를 지정하면 실제 원본으로 기본 빌드 4개를 다시 생성해 기존 해시와 비교하고 타이틀이 없는 75% 예제도 만듭니다. 설치 경로는 테스트용 임시 폴더입니다. 실제 게임과 로더의 동작은 별도 확인해야 합니다.
