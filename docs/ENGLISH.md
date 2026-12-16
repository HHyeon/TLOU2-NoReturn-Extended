# No Return Extended · v1.6.10721.0105-r2

[한국어](../README.md) · [GitHub Release](https://github.com/HHyeon/TLOU2-NoReturn-Extended/releases/tag/v1.6.10721.0105-r2)

An unofficial Windows tool for the Steam PC edition of The Last of Us Part II Remastered. It builds No Return mods from your own installed game data. The reference release is 1.6.10721.0105, Steam build 19297819. Inputs are checked against known hashes before building.

## New in r2

The five-slot Assault HUD is enabled by default when the computed wave count is five. Other wave counts keep the original HUD. The separate `NRE_Assault_HUD_5slots.psarc` leaves the previous four archives unchanged.

To upgrade, extract the new ZIP into a fresh folder and select **Install/update**. Verification alone keeps your prior profile. Answer `n` at the HUD prompt or use `--no-hud` if another mod changes `actor97/gui2-widgets.pak`. Move the manual test file `NR_Assault_HUD_5slots.psarc` outside `mods` before installing the managed HUD.

## Quick start

1. Install [Python 3.12 or newer](https://www.python.org/downloads/windows/) with the Python launcher or PATH enabled. Only the standard library is used.
2. Install the **Part II** version of [Endure and Survive 2.0.0](https://github.com/mwith77/Endure-and-Survive/releases/tag/v2.0.0) separately. Check for `winmm.dll` and `endure_and_survive.asi` next to `tlou-ii.exe`. Check compatibility before replacing another loader.
3. Extract the `NoReturnExtended-v1.6.10721.0105-r2-Windows.zip` release asset outside the game directory. Close the game and move any overlapping legacy test archives out of `mods`.
4. Run **`NoReturn.cmd`**, select **2** for English, then **1** for install/update. Accept the detected folder or enter the directory containing `tlou-ii.exe`. Press Enter for 50%. Disable title labels if you use another mod replacing the Korean or English common text table. Confirm with `y`.
5. Launch through Steam and try a custom run. Menu option 2 verifies files by rebuilding them. It cannot confirm in-game behavior.

## What the default profile changes

| Encounter | Original | Default |
|---|---|---|
| Assault | 3 waves | 5 waves with five HUD segments. Per-wave updates confirmed in play |
| Hunted | 90–180 seconds | 135–270 seconds |
| Holdout | 15–40 base kills | 23–60 base kills |
| Capture | 4–9 guards | 6–9 guards using existing rosters |
| Capture safe | 120–150 seconds | 150–188 seconds. Rewards unchanged |

The target percentage is rounded to whole values. The safe timer uses half the increase. A 50% target does not guarantee 50% longer encounters. Optional menu labels display the configured percentage. The extended 14-guard experiment crashed during startup alongside other changes. The cause remains unknown. The current build excludes that experiment.

## Windows ZIP commands and recovery

```powershell
python app\main.py preview --percent 50
python app\main.py build --percent 50
python app\main.py install --percent 50 --timer-factor 0.5
python app\main.py verify
python app\main.py uninstall
```

Use `--game "D:\SteamLibrary\steamapps\common\The Last of Us Part II"` when auto-detection fails. Use `--no-title` with install or build. Other percentages are experimental. Keep a backup of your saves before custom play.

Reinstall to change settings. Uninstall moves only the managed `mods\NoReturnExtended` directory to `NoReturnExtended-backups\<timestamp>` under the game folder. To restore a known profile, close the game, uninstall the current profile, then copy the desired backup directory to `mods\NoReturnExtended` and verify. The loader is left in place.

The five default files match the reference installation. In-game loading from the new managed directory is still unverified. Download `SHA256SUMS.txt` from the release assets to verify the ZIP.

**Creator credit** · This project was created with GPT-6.3.
