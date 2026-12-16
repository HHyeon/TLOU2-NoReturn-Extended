"""V3-1: build or read back only Hunted and Holdout. Never overwrite a mod."""
import argparse
import hashlib
import struct
from pathlib import Path

from build_no_return import SPECS
from no_return_percent import GAME, ROOT, edit_values, load_game, package
from check_percent import read_package, require
from verify_no_return import evaluate


def verify_stage1(path, source, pct):
    require(__debug__, 'run without Python optimization')
    checks = [
        ('ss-survival-manager', 0xaf88, [90,105,120,135,150,180], 0x26e6fe46943bbc7e),
        ('ss-prep-defense-manager', 0x40e8, [15,20,25,30,35,40], 0xc75d966632533f17),
    ]
    scripts = read_package(path, [row[0] for row in checks])
    for name, start, base, target in checks:
        raw, modified = source[name], scripts[name]
        expected = bytearray(raw)
        results = []
        for level, value in enumerate(base, 1):
            require(evaluate(raw, start, level, target) == value, 'baseline')
            scaled = value + (value*pct + 50)//100
            struct.pack_into('<H', expected, start + 74 + 128*(level-1), scaled)
            results.append(evaluate(modified, start, level, target))
            require(results[-1] == scaled, f'{name} branch {level}')
        require(modified == expected, name+' unexpected bytes or size change')
        print(name, len(raw), 'bytes:', base, '->', results)
    print(path, hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--percent', type=int, default=50)
    parser.add_argument('--verify', type=Path, help='verify this archive without writing')
    args = parser.parse_args()
    pct = args.percent
    require(0 < pct and (180*(100+pct)+50)//100 <= 65535, 'percentage')
    source = load_game(GAME)
    if args.verify:
        verify_stage1(args.verify, source, pct)
        return
    scripts = {}
    for mode in ('Hunted', 'Holdout'):
        name, start, levels, _ = SPECS[mode]
        edits = [(start+74+128*i, v, 'H') for i, v in enumerate(levels)]
        scripts[name] = edit_values(source[name], edits, pct)
    folder = ROOT/'output'/f'plus_{pct}pct'/'v3-1'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f'NR_Hunted_Holdout_plus{pct}pct_v3-1.psarc'
    data = package(scripts)
    if path.exists():
        require(path.read_bytes() == data, 'existing file differs')
    else:
        temp = path.with_suffix('.partial')
        with temp.open('xb') as f:
            f.write(data)
        verify_stage1(temp, source, pct)
        temp.rename(path)
    verify_stage1(path, source, pct)


if __name__ == '__main__':
    main()
