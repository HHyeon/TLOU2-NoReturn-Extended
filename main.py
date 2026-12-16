"""No Return Extended. All changes are confined to a dedicated mod folder."""
import argparse
import csv
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
from datetime import datetime
from fractions import Fraction
from pathlib import Path

from build_no_return import Archive, SPECS
from check_percent import require
from no_return_percent import SIEGE, WAVES, mod_filename
from profile_build import FILES, build, preview, settings
from title_labels import LANGUAGES

NAME = 'NoReturnExtended'
MANIFEST = 'profile.json'
ROOT = Path(__file__).resolve().parent


def detect_game():
    steam = Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam'
    if os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
                steam = Path(winreg.QueryValueEx(key,'SteamPath')[0])
        except OSError:
            pass
    libraries = [steam]
    vdf = steam/'steamapps/libraryfolders.vdf'
    if vdf.is_file():
        for path in re.findall(r'"path"\s+"([^"]+)"',vdf.read_text(encoding='utf-8-sig')):
            libraries.append(Path(path.replace('\\\\','\\')))
    for library in libraries:
        game = library/'steamapps/common/The Last of Us Part II'
        if (game/'tlou-ii.exe').is_file():
            return game
    return None


def require_closed():
    if os.name == 'nt':
        tool = Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
        rows = subprocess.check_output([str(tool),'/FI','IMAGENAME eq tlou-ii.exe','/FO','CSV','/NH'])
        for row in csv.reader(rows.decode(errors='replace').splitlines()):
            require(not row or row[0].lower()!='tlou-ii.exe','Close the game first.')


def check_loader(game):
    for name in ('winmm.dll','endure_and_survive.asi'):
        require((game/name).is_file(),
                f'Missing {name}. Install Endure and Survive for Part II first. See README.')


def safe_dir(path):
    require(not path.is_symlink() and not path.is_junction(),f'Linked directory: {path}')
    require(not path.exists() or path.is_dir(),f'Not a directory: {path}')


def inspect(folder):
    safe_dir(folder)
    require(folder.is_dir(), f'No managed installation at {folder}')
    for item in folder.iterdir():
        require(item.is_file() and not item.is_symlink(),f'Unexpected entry: {item}')
    data = json.loads((folder/MANIFEST).read_text(encoding='utf-8'))
    require(isinstance(data,dict) and data.get('tool')==NAME and data.get('format')==1,
            'Unknown profile. No changes made.')
    require(type(data.get('title')) is bool and isinstance(data.get('files'),dict),'Invalid profile')
    settings(data['percent'],data['timer_factor'])
    names = set(FILES if data['title'] else FILES[:-1])
    require(set(data['files'])==names and {p.name for p in folder.iterdir()}==names|{MANIFEST},
            'Folder has extra or missing files. Inspect before proceeding.')
    for name in names:
        digest = hashlib.sha256((folder/name).read_bytes()).hexdigest()
        require(digest==data['files'][name],f'File changed: {name}')
    return data


def check_conflicts(mods, title):
    paths = {mod_filename(n) for n in [SIEGE,WAVES]+[s[0] for s in SPECS.values()]}
    if title:
        paths.update(LANGUAGES)
    keys = {hashlib.md5(s).digest() for s in paths}
    for path in mods.rglob('*'):
        rel = path.relative_to(mods)
        if rel.parts[0]==NAME or 'disabled' in [s.lower() for s in rel.parts[:-1]]:
            continue
        if rel.parts[0].lower()=='loose files':
            if any(rel.as_posix().lower().endswith('/'+s.decode()) for s in paths):
                raise ValueError(f'Conflicting loose file: {path}')
        elif path.suffix.lower()=='.psarc':
            require(path.name.lower() not in {n.lower() for n in FILES},f'Duplicate name: {path}')
            try:
                other = Archive(path)
            except (ValueError,IndexError,OSError,OverflowError,struct.error) as error:
                raise ValueError(f'Cannot check archive: {path}') from error
            require(not keys.intersection(entry[0] for entry in other.items),
                    f'Conflicting archive: {path}. Disable the overlapping mod first.')


def prepare(game, folder, percent, factor, title):
    hashes = build(game,folder,percent,factor,title)
    info = dict(tool=NAME,format=1,percent=percent,timer_factor=str(factor),title=title,files=hashes)
    with (folder/MANIFEST).open('x',encoding='utf-8') as stream:
        json.dump(info,stream,indent=2)
    require(inspect(folder)==info,'Build verification failed')
    return info


def backup(game, active):
    root = game/(NAME+'-backups')
    safe_dir(root)
    root.mkdir(exist_ok=True)
    dest = root/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    active.rename(dest)
    print('Backup:',dest)
    return dest


def run(action, game, percent=50, factor='0.5', title=True, output=None):
    game = game.resolve()
    mods = game/'mods'
    active = mods/NAME
    print('Game:',game)
    safe_dir(mods)
    safe_dir(active)
    if action=='build':
        preview(percent,factor)
        output = (output or ROOT/'output'/NAME/datetime.now().strftime('%Y%m%d-%H%M%S-%f')).resolve()
        require(not output.is_relative_to(game),'Build outside the game directory.')
        output.mkdir(parents=True,exist_ok=False)
        prepare(game,output,percent,factor,title)
        print('Built:',output)
        return
    require((game/'tlou-ii.exe').is_file(),'Select the folder containing tlou-ii.exe.')
    old = inspect(active) if active.exists() else None
    if action=='uninstall':
        if old:
            require_closed()
            backup(game,active)
            print('Mod removed. Loader and other mods unchanged.')
        else:
            print('No managed mod to remove.')
        return
    check_loader(game)
    if action=='verify':
        require(old is not None,'No managed installation found.')
        check_conflicts(mods,old['title'])
        with tempfile.TemporaryDirectory() as temp:
            expected = build(game,Path(temp),old['percent'],old['timer_factor'],old['title'])
        require(expected==old['files'],'Installed profile differs from a fresh build.')
        print('Verified installed files against the original game. Gameplay not tested.')
        return
    require(action=='install','Unknown action')
    preview(percent,factor)
    require_closed()
    check_conflicts(mods,title)
    with tempfile.TemporaryDirectory(dir=game,prefix='nre-stage-') as temp:
        ready = Path(temp)/NAME
        info = prepare(game,ready,percent,factor,title)
        if old == info:
            print('Already installed and verified.')
            return
        require_closed()
        mods.mkdir(exist_ok=True)
        safe_dir(mods)
        check_conflicts(mods,title)
        require((inspect(active) if active.exists() else None)==old,'Installation changed during build')
        saved = backup(game,active) if old else None
        try:
            ready.rename(active)
            require(inspect(active)==info,'Installed profile mismatch')
        except BaseException:
            if not ready.exists() and active.exists():
                active.rename(ready)
            if saved and not active.exists():
                saved.rename(active)
            raise
    print('Installed and verified:',active)


def menu():
    korean = input('1. 한국어   2. English  [1] > ').strip() != '2'
    def say(ko,en):
        return ko if korean else en
    print(say('1. 설치 또는 변경    2. 설치 검증    3. 제거    4. 파일만 생성',
              '1. Install/update    2. Verify    3. Uninstall    4. Build only'))
    action = {'1':'install','2':'verify','3':'uninstall','4':'build'}.get(input('> ').strip())
    if not action:
        return
    detected = detect_game()
    print(say('tlou-ii.exe가 있는 폴더를 입력하세요. 엔터를 누르면 표시된 경로를 사용합니다.',
              'Enter the folder containing tlou-ii.exe or press Enter to accept the path.'))
    path = input(f'[{detected or ""}] > ').strip().strip('"')
    game = Path(path) if path else detected
    require(game is not None,'Specify the game directory.')
    options = {}
    if action in ('build','install'):
        percent = int(input(say('증가율(%)','Increase (%)')+' [50] > ').strip() or 50)
        title = input(say('한글 및 영어 타이틀 표시?','Menu labels in Korean and English?')+
                      ' [Y/n] > ').strip().lower() not in ('n','no')
        preview(percent,'0.5')
        options.update(percent=percent,title=title)
    if action in ('install','uninstall'):
        print(game/'mods'/NAME)
        if input(say('게임을 종료한 뒤 진행할까요?', 'Close the game. Proceed?')+
                 ' [y/N] > ').strip().lower() not in ('y','yes'):
            return
    run(action,game,**options)
    print(say('완료했습니다.', 'Done.'))


def main():
    if sys.version_info < (3,12):
        sys.exit('Python 3.12+ is required.')
    if sys.stdout:
        sys.stdout.reconfigure(errors='replace')
    if sys.argv[1:]==['menu']:
        return menu()
    parser = argparse.ArgumentParser(description='No Return Extended | Steam PC')
    sub = parser.add_subparsers(dest='action',required=True)
    for action in ('preview','build','install','verify','uninstall'):
        p = sub.add_parser(action)
        if action!='preview':
            p.add_argument('--game',type=Path,help='Folder containing tlou-ii.exe')
        if action in ('preview','build','install'):
            p.add_argument('--percent',type=int,default=50)
            p.add_argument('--timer-factor',type=Fraction,default=Fraction(1,2))
        if action in ('build','install'):
            p.add_argument('--no-title',action='store_true')
        if action=='build':
            p.add_argument('--output',type=Path,help='New directory for the build')
    options = vars(parser.parse_args())
    if options['action']=='preview':
        return preview(options['percent'],options['timer_factor'])
    options['game'] = options['game'] or detect_game()
    require(options['game'] is not None,'Steam game not found. Specify --game "path to game".')
    if 'no_title' in options:
        options['title'] = not options.pop('no_title')
        options['factor'] = options.pop('timer_factor')
    run(**options)


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,AssertionError,struct.error,
            subprocess.SubprocessError,EOFError) as error:
        sys.exit(f'Error: {error}')
