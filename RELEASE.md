# No Return Extended · v1.6.10721.0105-r2

**Steam PC · Windows · Build 19297819**

[한국어 설치 안내](https://github.com/HHyeon/TLOU2-NoReturn-Extended/blob/v1.6.10721.0105-r2/README.md) · [English guide](https://github.com/HHyeon/TLOU2-NoReturn-Extended/blob/v1.6.10721.0105-r2/docs/ENGLISH.md)

## 한국어

**r2 변경 사항** · 일반 돌격전 5웨이브에 맞춰 HUD가 5칸으로 표시됩니다. 플레이 중 각 웨이브마다 진행 표시가 갱신되는 것을 확인했습니다. 이전 공개 버전 사용자는 새 ZIP에서 **설치 또는 변경**을 실행하세요.

5웨이브에서만 별도 HUD 파일을 생성합니다. 공용 UI 모드와 충돌하면 HUD 질문에 `n`을 입력하거나 `--no-hud`로 설치하세요.

1. 아래 Assets에서 **`NoReturnExtended-v1.6.10721.0105-r2-Windows.zip`**을 내려받아 게임 폴더 밖에 압축을 풉니다. GitHub가 자동 생성하는 Source code는 개발용입니다.
2. [Python 3.12 이상](https://www.python.org/downloads/windows/)과 [Endure and Survive 2.0.0 Part II](https://github.com/mwith77/Endure-and-Survive/releases/tag/v2.0.0)를 별도로 설치합니다.
3. 게임 종료 후 `NoReturn.cmd`를 실행하고 한국어 → 설치 또는 변경을 선택합니다. 기존 시험판과 중복되는 파일은 먼저 `mods` 밖에 보관하세요.

기본 설정에서 일반 돌격전은 5웨이브, 포위전 생존 시간과 방어전 목표는 +50%입니다. 함락전 적은 기존 편성 6~9명이며 금고 시간은 +25%입니다. 보상은 그대로이고 타이틀 문구는 선택할 수 있습니다. 14명 확장은 포함하지 않습니다.

## English

**New in r2** · Five-wave Assault encounters now have five HUD segments. Progress was confirmed to update each wave in game. To upgrade, run **Install/update** from the new ZIP. The HUD is a separate archive, generated only for five waves. For other shared UI mods, answer `n` to the HUD prompt or use `--no-hud`.

Download **`NoReturnExtended-v1.6.10721.0105-r2-Windows.zip`** under Assets. Extract it outside the game folder. Install Python 3.12+ and the Part II loader linked above. Close the game, run `NoReturn.cmd`, choose English and select Install/update. Remove overlapping legacy mods first.

The default profile uses five Assault waves, +50% Hunted time and Holdout targets, 6–9 Capture guards and +25% safe time. Rewards stay unchanged. The game and loader are not bundled.

**검증 / Testing** · 기본 생성물 5개는 기존 로컬 설치본과 해시가 일치합니다. 새 관리 폴더에서의 인게임 로딩은 추가 확인이 필요합니다. The default files match the local reference builds. In-game loading from the new managed folder remains unverified.

**제작자 제공 정보 / Creator credit** · 이 프로젝트는 GPT-6.3을 활용해 만들었습니다. Created with GPT-6.3.
