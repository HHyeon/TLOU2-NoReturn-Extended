"""Build separate offline test mods for TLOU Part II Remastered PC 1.6.10721.105."""
import argparse
import hashlib
from pathlib import Path
import struct
from bisect import bisect_right

def unpack_lz4(data, size):
    buf = bytearray()
    i = 0
    def length(n):
        nonlocal i
        if n == 15:
            while True:
                v = data[i]
                i += 1
                n += v
                if v < 255:
                    break
        return n
    while i < len(data):
        token = data[i]
        i += 1
        n = length(token >> 4)
        buf.extend(data[i:i+n])
        i += n
        if i == len(data):
            break
        dist = int.from_bytes(data[i:i+2], 'little')
        i += 2
        n = 4 + length(token & 15)
        if not 0 < dist <= len(buf) or len(buf)+n > size:
            raise ValueError('Invalid LZ4 block')
        start = len(buf)-dist
        buf.extend((buf[start:start+n] * ((n+dist-1)//dist))[:n])
    if len(buf) != size:
        raise ValueError('Wrong block size')
    return bytes(buf)

class Archive:
    def __init__(self, path):
        self.path = path
        with path.open("rb") as f:
            magic, version, count, offset, total = struct.unpack('<4sIIIQ8x', f.read(32))
            if magic != b'DSAR' or offset != 32+32*count:
                raise ValueError('Unknown wrapper')
            self.blocks = list(struct.iter_unpack('<QQIIB7x', f.read(count * 32)))
            self.starts = [b[0] for b in self.blocks]
        # core.psarc has an index spanning several compressed blocks.
        header = self.read(0, 32)
        self.toc = self.read(0, struct.unpack_from('>I', header, 12)[0])
        if self.toc[:4] != b'PSAR':
            raise ValueError("Unknown archive")
        size, stride, count = struct.unpack_from('>III',self.toc,12)
        if stride != 30 or size != len(self.toc):
            raise ValueError('Unknown index')
        self.items = []
        for i in range(count):
            row = self.toc[32+i*30:62+i*30]
            self.items.append((row[:16],int.from_bytes(row[20:25],'big'),int.from_bytes(row[25:30],'big')))

    def read(self, start, size):
        index = bisect_right(self.starts, start)-1
        parts = []
        with self.path.open('rb') as f:
            while size > 0:
                off, pos, raw, stored, typ = self.blocks[index]
                f.seek(pos)
                b = f.read(stored)
                if typ == 3:
                    b = unpack_lz4(b,raw)
                elif raw != stored:
                    raise ValueError(f'Compression {typ}')
                n = min(size,raw+off-start)
                if n <= 0:
                    raise ValueError('Block gap')
                parts.append(b[start-off:start-off+n])
                size -= n
                start += n
                index += 1
        return b''.join(parts)

    def get(self, i):
        _, size, start = self.items[i]
        return self.read(start,size)


def pack_lz4(data):
    """Encode independent LZ4 blocks with a 64 KiB history window."""
    out = bytearray()
    last = {}

    def extra(n):
        if n >= 15:
            x, y = divmod(n-15, 255)
            out.extend(b'\xff' * x)
            out.append(y)

    def literal(start, end, match):
        n = end-start
        out.append((min(n, 15) << 4) | min(match, 15))
        extra(n)
        out.extend(data[start:end])

    i = start = 0
    while i <= len(data)-12:
        key = data[i:i+4]
        prev = last.get(key)
        last[key] = i
        if prev is None or i-prev > 65535:
            i += 1
            continue
        n = 4
        while i+n < len(data)-5 and data[i+n] == data[prev+n]:
            n += 1
        literal(start, i, n-4)
        out.extend(struct.pack('<H', i-prev))
        extra(n-4)
        i += n
        start = i
    literal(start, len(data), 0)
    return bytes(out)


def single_archive(name, data):
    """Match the PC game's one-file steam.psarc layout."""
    block_sizes = [len(name)] + [min(65536, len(data)-i) for i in range(0,len(data),65536)]
    sizes = b''.join(struct.pack('>H', n % 65536) for n in block_sizes)
    base = 32 + 2*30 + len(sizes)
    toc = struct.pack('>4sI4s5I', b'PSAR', 0x10004, b'zlib', base, 30, 2, 65536, 12)
    for digest, idx, pos, size in [(bytes(16), 0, base, len(name)),
                                   (hashlib.md5(name).digest(), 1, base+len(name), len(data))]:
        toc += digest + struct.pack('>I', idx) + size.to_bytes(5,'big') + pos.to_bytes(5,'big')
    blocks = [toc+sizes, name, data]
    header = struct.pack('<4sIIIQ8s', b'DSAR', 0x10003, 3, 128, sum(map(len, blocks)), b'PADDING*')
    payload = bytearray()
    offset = 0
    for block in blocks:
        payload.extend(bytes(-len(payload) % 16))
        packed = pack_lz4(block)
        header += struct.pack('<QQIIB7s', offset, 128+len(payload), len(block),
                              len(packed), 3, b'TUUUUUU')
        payload.extend(packed)
        offset += len(block)
    return header+payload


# Each branch calls set-int32 with a LoadU16Imm at instruction 9.
# Identified via the installed game's DC constants and dconstruct SID names.
SPECS = {
    'Hunted': ('ss-survival-manager', 0xAF88, [90,105,120,135,150,180],
               'ad1f49640a2d174517751f0348c07bb354a8dd024c2b74a21b8d39fc25b5b48a'),
    'Holdout': ('ss-prep-defense-manager', 0x40E8, [15,20,25,30,35,40],
                'c54de73ad33f674e7889ba77aa067a8625b4c63991da3890cb01ae673a09097b'),
}


def patch(data, spec, increase):
    _, start, old, digest = spec
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Unknown script version. Recheck the game build before patching.')
    if not 0 < increase <= 65535-max(old):
        raise ValueError('Invalid increase')
    result = bytearray(data)
    for i, value in enumerate(old):
        pos = start + i*128 + 72
        if data[pos:pos+8] != struct.pack('<BBH4x', 12, 2, value):
            raise ValueError('Unexpected instruction')
        struct.pack_into('<H', result, pos+2, value+increase)
    return bytes(result)


def main():
    parser = argparse.ArgumentParser(description='Build optional No Return .psarc files outside the game.')
    parser.add_argument('--game', type=Path, default=Path(r'D:\SteamLibrary\steamapps\common\The Last of Us Part II'))
    parser.add_argument('--seconds', type=int, default=60, help='Hunted time added in seconds, 0 to skip')
    parser.add_argument('--kills', type=int, default=5, help='Holdout base target increase, 0 to skip')
    args = parser.parse_args()
    if min(args.seconds, args.kills) < 0 or not (args.seconds or args.kills):
        parser.error('Specify at least one positive increase, no negative values.')
    base = Archive(args.game / 'build/pc/main/bin.psarc')
    index = {row[0]:i for i,row in enumerate(base.items)}
    result_dir = Path(__file__).resolve().parent / 'output'
    result_dir.mkdir(exist_ok=True)
    for mode, amount in [('Hunted',args.seconds),('Holdout',args.kills)]:
        if not amount:
            continue
        spec = SPECS[mode]
        name = f'dc1/ss-rogue/{spec[0]}.bin'.encode()
        key = hashlib.md5(name).digest()
        original = base.get(index[key])
        changed = patch(original, spec, amount)
        package = single_archive(name, changed)
        path = result_dir / f'NR_{mode}_plus{amount}.psarc'
        if path.exists():
            if path.read_bytes() != package:
                raise FileExistsError(f'Existing output differs: {path}')
        else:
            with path.open('xb') as f:
                f.write(package)
        check = Archive(path)
        if (len(check.items) != 2 or check.items[1][0] != key or
                check.get(0) != name or check.get(1) != changed):
            raise ValueError('Output did not round-trip')
        print(path.name, spec[2], '->', [x+amount for x in spec[2]], 'OK')


if __name__ == '__main__':
    main()
