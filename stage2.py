"""Build the Assault-only add-on to the known-good V3-1 package."""
import argparse
import hashlib
import struct
from pathlib import Path

from check_percent import read_package, require
from no_return_percent import ASSAULT, GAME, ROOT, WAVES, d, load_game, package, q, scaled


def assault_only(raw, waves):
    edited = bytearray(raw)
    end = d(raw, 8)
    require(end == d(raw, 12) == 0x18fa8, 'wave data boundary')
    for export in ASSAULT:
        copies = [p for p in range(0x640, end, 8) if q(raw, p) == q(raw, export)]
        require(len(copies) == 2, 'Assault copy count')
        for p in copies:
            require(q(raw, p-8) == 0xe5f7284c8d6e5825 and
                    q(raw, p+8) == 0x3ffffffff and q(raw, p+16) == 0x10100,
                    'unexpected Assault record')
            struct.pack_into('<I', edited, p+12, waves)
    return bytes(edited)


def verify(path, raw, waves):
    new = read_package(path, [WAVES])[WAVES]
    require(len(new) == len(raw), 'wave file length')
    restored = bytearray(new)
    pairs = [(0x9c0,0x3a58), (0x15b0,0x3ef8), (0x1880,0x4040),
             (0x1210,0x32e8), (0x1390,0x3e18), (0x1178,0x3d00), (0x16b0,0x2ed8)]
    for a, b in pairs:
        require(q(new, a) == q(new, b), 'definition and copy disagree')
        for pos in (a, b):
            require(d(raw, pos+12) == 3 and d(new, pos+12) == waves, 'wave count')
            struct.pack_into('<I', restored, pos+12, 3)
    require(restored == raw, 'changes outside 14 wave counts')
    print('Assault: 7 pairs, 3 ->', waves, 'waves. Raw size:', len(raw),
          'changed bytes:', sum(x != y for x,y in zip(raw, new)))
    print(path, hashlib.sha256(path.read_bytes()).hexdigest())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--percent', type=int, default=50)
    parser.add_argument('--verify', type=Path)
    args = parser.parse_args()
    waves = scaled(3, args.percent)
    require(3 < waves <= 0x7fffffff, 'invalid or unchanged wave count')
    raw = load_game(GAME)[WAVES]
    if args.verify:
        verify(args.verify, raw, waves)
        return
    folder = ROOT/'output'/f'plus_{args.percent}pct'/'v3-2'
    path = folder/f'NR_Assault_{waves}waves_v3-2.psarc'
    data = package({WAVES: assault_only(raw, waves)})
    folder.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.read_bytes() == data, 'existing output differs')
    else:
        temp = path.with_suffix('.partial')
        with temp.open('xb') as stream:
            stream.write(data)
        verify(temp, raw, waves)
        temp.rename(path)
    verify(path, raw, waves)


if __name__ == '__main__':
    main()
