"""Build a game-versioned Windows package from a release checkout."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MODULES = (
    'main.py', 'profile_build.py', 'build_no_return.py', 'no_return_percent.py',
    'check_percent.py', 'verify_no_return.py', 'capture.py', 'stage1.py',
    'stage2.py', 'title_labels.py', 'assault_hud.py',
)


def write_once(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Existing file differs: {path}')
        return
    with path.open('xb') as stream:
        stream.write(data)


def package(tag):
    if not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+(?:-r[1-9][0-9]*)?', tag):
        raise ValueError('Expected a version such as v1.6.10721.0105 or v1.6.10721.0105-r2')
    stem = f'NoReturnExtended-{tag}-Windows'
    folder = ROOT/'dist'/tag
    notes = (ROOT/'RELEASE.md').read_text(encoding='utf-8')
    if notes.splitlines()[0] != f'# No Return Extended · {tag}':
        raise ValueError('RELEASE.md must match the requested tag.')
    files = {}
    for src, dest in [('README.md','README_KO.md'),('docs/ENGLISH.md','README_EN.md')]:
        guide = (ROOT/src).read_text(encoding='utf-8')
        if tag not in guide:
            raise ValueError(f'{src} is missing the release version')
        guide = guide.replace('](docs/ENGLISH.md)','](README_EN.md)')
        guide = guide.replace('](../README.md)','](README_KO.md)')
        files[dest] = guide.encode()
    launcher = (ROOT/'NoReturn.cmd').read_text(encoding='utf-8')
    if '%~dp0main.py' not in launcher:
        raise ValueError('Check launcher paths before packaging')
    launcher = launcher.replace('%~dp0main.py',r'%~dp0app\main.py')
    files['NoReturn.cmd'] = launcher.replace('\n','\r\n').encode()
    for name in MODULES:
        source = (ROOT/name).read_text(encoding='utf-8')
        compile(source, name, 'exec')
        files['app/'+name] = source.encode()
    # Use fixed timestamps, order and stored bytes for cross-platform checksums.
    archive = io.BytesIO()
    with zipfile.ZipFile(archive,'w') as z:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(f'{stem}/{name}')
            item.create_system = 0
            item.external_attr = 0x20
            z.writestr(item, data)
    folder.mkdir(parents=True,exist_ok=True)
    blob = archive.getvalue()
    digest = hashlib.sha256(blob).hexdigest()
    write_once(folder/(stem+'.zip'),blob)
    write_once(folder/'SHA256SUMS.txt',f'{digest}  {stem}.zip\n'.encode())
    print(tag, digest, folder)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('tag')
    package(parser.parse_args().tag)
