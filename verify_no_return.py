"""Check the two default packages against this PC's vanilla scripts."""
from build_no_return import Archive, SPECS, patch
from pathlib import Path
import hashlib
import struct
import sys


def evaluate(data, start, level, target):
    # Interpret just the 98-instruction branch chain that assigns each target.
    table = start + 98*8
    symbols = struct.unpack_from('<5Q', data, table)
    assert symbols == (0x0e83fdaaDA3acd23, 0x0fcc25c0cb675047, 0xcf56ce6213bb9c96,
                       target, 0x2d19e518d40792b7)
    registers = {}
    assignments = []
    pc = 0
    for _ in range(98):
        assert pc < 98
        op, d, x, y = struct.unpack_from('4B', data, start+8*pc)
        pc += 1
        if op == 0:
            assert len(assignments) == 1
            return assignments[0]
        if op in (21, 74):
            registers[d] = symbols[x+256*y]
        elif op == 67:
            registers[d] = registers[x]
        elif op == 27:
            assert (registers[x], registers[49], y) == (symbols[0], symbols[1], 1)
            registers[d] = level
        elif op == 12:
            registers[d] = x+256*y
        elif op == 29:
            registers[d] = registers[x] == registers[y]
        elif op == 47:
            if not registers[x]:
                pc = d+256*y
        elif op == 45:
            pc = d+256*y
        elif op == 28:
            assert (registers[x], y, registers[49], registers[51]) == (symbols[2], 3, target, symbols[4])
            assignments.append(registers[50])
        else:
            raise AssertionError(op)
    raise AssertionError('Missing return')


def main(game):
    original = Archive(game / 'build/pc/main/bin.psarc')
    for mode, delta, target in [('Hunted',60,0x26e6fe46943bbc7e), ('Holdout',5,0xc75d966632533f17)]:
        spec = SPECS[mode]
        filename, start, levels, digest = spec
        name = f'dc1/ss-rogue/{filename}.bin'.encode()
        key = hashlib.md5(name).digest()
        vanilla = original.get(next(i for i,x in enumerate(original.items) if x[0] == key))
        assert hashlib.sha256(vanilla).hexdigest() == digest
        mod = Archive(Path(__file__).parent / 'output' / f'NR_{mode}_plus{delta}.psarc')
        assert len(mod.items) == 2 and mod.get(0) == name and mod.items[1][0] == key
        assert struct.unpack_from('>3H',mod.toc,92) == (len(name),0,len(vanilla)-65536)
        edited = mod.get(1)
        assert len(edited) == len(vanilla)
        diff = [i for i,(a,b) in enumerate(zip(vanilla,edited)) if a!=b]
        assert diff == [start+74+128*i for i in range(6)]
        for i,expected in enumerate(levels,1):
            assert evaluate(vanilla,start,i,target) == expected
            assert evaluate(edited,start,i,target) == expected+delta
        try:
            patch(edited,spec,delta)
        except ValueError:
            pass
        else:
            raise AssertionError('Already modified input accepted')
        print(mode, 'OK: 6/6 levels, modified offsets:', [hex(x) for x in diff])


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run without Python optimization flags.')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(r'D:\SteamLibrary\steamapps\common\The Last of Us Part II'))
