"""Rebuild the playable profile using the player's own original archives."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import assault_hud
from build_no_return import SPECS
from capture import capped, timer, verify_capped, verify_timer
from check_percent import read_package, require
from no_return_percent import SIEGE, WAVES, edit_values, load_game, package, scaled
from stage1 import verify_stage1
from stage2 import assault_only
from title_labels import build_labels

BASE = 'NRE_Hunted_Holdout.psarc'
ROSTERS = 'NRE_Assault_Capture.psarc'
TIMER = 'NRE_Capture_Timer.psarc'
TITLE = 'NRE_Title.psarc'
HUD = 'NRE_Assault_HUD_5slots.psarc'


def profile_files(title, hud):
    names = {BASE, ROSTERS, TIMER}
    if title:
        names.add(TITLE)
    if hud:
        names.add(HUD)
    return names


def settings(percent, factor):
    require(type(percent) is int and percent > 0, 'Use a positive integer percentage.')
    factor = Fraction(factor)
    require(factor >= 0, 'Timer factor cannot be negative.')
    timer_pct = percent * factor
    require(max(scaled(180,percent), scaled(180,timer_pct)) <= 65535, 'Value exceeds script field.')
    return scaled(3,percent), timer_pct


def preview(percent, factor, hud=True):
    waves, timer_pct = settings(percent, factor)
    display = '5 bars' if hud and waves==5 else 'original HUD'
    print(f'Assault: 3 -> {waves} waves ({display})')
    for name, (_, _, levels, _) in SPECS.items():
        print(name, 'seconds' if name=='Hunted' else 'kills', [scaled(n,percent) for n in levels])
    print('Capture seconds:', [scaled(n,timer_pct) for n in (150,140,130,120,120)],
          'default:', scaled(180,timer_pct))
    print('Capture rosters: existing groups only, capped at 8 or 9. Rewards unchanged.')
    if percent != 50 or Fraction(factor) != Fraction(1,2):
        print('Custom profile: not play-tested. Extreme values may prevent completion.')


def build(game, folder, percent=50, factor='0.5', title=True, hud=True):
    require(__debug__, 'Run Python without -O.')
    waves, timer_pct = settings(percent, factor)
    source = load_game(game)
    scripts = {}
    for name, start, levels, _ in SPECS.values():
        edits = [(start+74+128*i,n,'H') for i,n in enumerate(levels)]
        scripts[name] = edit_values(source[name],edits,percent)
    assault = assault_only(source[WAVES],waves)
    menus = build_labels(game,percent) if title else {}
    blobs = {
        BASE: package(scripts),
        ROSTERS: package({WAVES:capped(assault,percent)}),
        TIMER: package({SIEGE:timer(source[SIEGE],timer_pct)}),
    }
    if title:
        blobs[TITLE] = package({},menus)
    if hud and waves==5:
        widget_source = assault_hud.original(game)
        blobs[HUD] = assault_hud.build_hud(widget_source)
    folder = Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    for name, blob in blobs.items():
        with (folder/name).open('xb') as stream:
            stream.write(blob)
    verify_stage1(folder/BASE,source,percent)
    verify_capped(assault,read_package(folder/ROSTERS,[WAVES])[WAVES],percent)
    verify_timer(source[SIEGE],read_package(folder/TIMER,[SIEGE])[SIEGE],timer_pct)
    if title:
        read_package(folder/TITLE,[],menus)
    if HUD in blobs:
        assault_hud.verify(folder/HUD,widget_source)
    return {name:sha256(data).hexdigest() for name,data in blobs.items()}
