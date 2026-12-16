"""Build a local No Return percentage mod. All input archives stay read-only."""
import argparse
import hashlib
import struct
from pathlib import Path
from build_no_return import Archive, pack_lz4, SPECS

GAME = Path(r'D:\SteamLibrary\steamapps\common\The Last of Us Part II')
ROOT = Path(__file__).resolve().parent
WAVES = 'wave-manager-definitions'
SIEGE = 'ss-siege-manager'
REWARDS = 'rogue-random-generator-defines'
HASHES = {
    WAVES: '4da6f86eb7eb702433fb3358a2315bd70af71261192764fee46cc562d9ba02e6',
    SIEGE: 'bba42e862526dfa9c244cee52581a77e9675c59be7f9a23d180fe5a5f6c8b6c8',
    REWARDS: 'cf701b07a35a03eed063799105b894939358758531ddd0b8a5afafc627dd6519',
    **{s[0]:s[3] for s in SPECS.values()},
}
# Seven standard Assault variants, exported definitions and per-map copies.
ASSAULT = (0x9c0, 0x15b0, 0x1880, 0x1210, 0x1390, 0x1178, 0x16b0)
CAPTURE = (0x16e8, 0x1080, 0x9f8)
TIMES = (150,140,130,120,120)
COINS = (3,4,5,6,7)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def scaled(n, pct):
    return (n*(100+pct)+50)//100


def q(data, offset):
    return struct.unpack_from('<Q', data, offset)[0]


def d(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def load_game(game):
    source = Archive(game / 'build/pc/main/bin.psarc')
    index = {row[0]:i for i,row in enumerate(source.items)}
    out = {}
    for name, digest in HASHES.items():
        data = source.get(index[hashlib.md5(source_filename(name)).digest()])
        check(hashlib.sha256(data).hexdigest() == digest, 'Unsupported game file: '+name)
        out[name] = data
    return out


def source_filename(name):
    # bin.psarc already supplies the bin/ mount point for its own entries.
    return ('dc1/ss-rogue/'+name+'.bin').encode()


def mod_filename(name):
    # Standalone mod archives are mounted at the game data root.
    return b'bin/' + source_filename(name)


def edit_values(data, edits, pct):
    out = bytearray(data)
    for pos, expected, kind in edits:
        if kind == 'H':
            check(data[pos-2:pos+6] == struct.pack('<BBH4x',12,2,expected), 'Wrong DC instruction')
        check(struct.unpack_from('<'+kind,data,pos)[0] == expected, 'Unexpected original value')
        struct.pack_into('<'+kind,out,pos,scaled(expected,pct))
    return bytes(out)


def patch_waves(data, pct):
    end = d(data,8)
    check(end == d(data,12) == 0x18fa8, 'Expected data-only DC file')
    bits = data[end+4:]
    check(len(bits) == d(data,end) == (end+63)//64, 'Relocation map mismatch')
    def pointer(i):
        return bits[i//64] & (1 << (i//8%8))
    def copies(export):
        return [i for i in range(0x640,end,8) if q(data,i)==q(data,export)]
    out = bytearray(data[:end])
    for export in ASSAULT:
        records = copies(export)
        check(len(records)==2, 'Missing Assault copy')
        for i in records:
            check(q(data,i-8)==0xe5f7284c8d6e5825 and d(data,i+12)==3, 'Wrong wave record')
            struct.pack_into('<I',out,i+12,scaled(3,pct))

    # Capture arrays are repeated in the task map. Expand all instances, but
    # update the one shared Scars roster only once per copy. No new pointers
    # are embedded in roster entries, so only zero bits are added to the map.
    slots = set()
    for export in CAPTURE:
        arrays = {q(data,pos+32) for pos in copies(export)}
        check(len(arrays)==3, 'Missing Capture copy')
        for p in arrays:
            check(d(data,p+8)==6, 'Expected six intensities')
            for k in range(6):
                level = q(data,p)+24*k
                variants = q(data,level+8)
                check(d(data,level)==k+1 and d(data,variants+8)==3, 'Unexpected variants')
                slots.update(q(data,variants)+8*i for i in range(3))
    rosters = {q(data,i) for i in slots}
    check(len(slots)==162 and len(rosters)==159, 'Unexpected Capture roster count')
    check({i for i in range(0,end,8) if pointer(i) and q(data,i) in rosters}==slots,
          'A roster also belongs to another encounter type')
    for pos in sorted(rosters):
        src, count = q(data,pos), d(data,pos+8)
        check(pointer(pos) and 4<=count<=9 and src+16*count<=end, 'Wrong NPC array')
        check(all(not pointer(i) for i in range(src,src+count*16,8)), 'Unexpected NPC pointer')
        new_count = scaled(count,pct)
        if new_count == count:
            continue
        struct.pack_into('<QI',out,pos,len(out),new_count)
        out.extend(data[src:src+16*count])
        # Sample evenly across this exact variant without changing the original order.
        extra = new_count-count
        for k in range(extra):
            i = src + 16*((2*k+1)*count//(2*extra))
            out.extend(data[i:i+16])
    check(len(out)<262144, 'DC block too large for this packer')
    struct.pack_into('<II', out, 8, len(out), len(out))
    size = (len(out)+63)//64
    return bytes(out)+struct.pack('<I',size)+bits.ljust(size,b'\0')


def transform(source,pct):
    result = {WAVES:patch_waves(source[WAVES],pct)}
    for name,start,levels,_ in SPECS.values():
        result[name] = edit_values(source[name],[(start+74+128*i,n,'H') for i,n in enumerate(levels)],pct)
    timer = [(0x1132+192*i,n,'H') for i,n in enumerate(TIMES)]
    coins = [(0x1172+192*i,n,'H') for i,n in enumerate(COINS)]
    result[SIEGE] = edit_values(source[SIEGE],timer+coins+[(0x5448,180,'I')],pct)
    result[REWARDS] = edit_values(source[REWARDS],[(0x880,6,'I'),(0x884,9,'I'),
                                                    (0x8b0,16,'I'),(0x8b4,20,'I')],pct)
    return result


def package(scripts, menus=None):
    files = sorted((mod_filename(name),data) for name,data in scripts.items())
    if menus:
        files.extend(sorted(menus.items()))
    blocks = [b'\0'.join(name for name,_ in files)] + [data for _,data in files]
    keys = [bytes(16)] + [hashlib.md5(name).digest() for name,_ in files]
    sizes = []
    entries = []
    pos = 0
    for key, data in zip(keys,blocks):
        entries.append((key,len(sizes),len(data),pos))
        sizes.extend(min(65536,len(data)-i)%65536 for i in range(0,len(data),65536))
        pos += len(data)
    toc_size = 32+30*len(entries)+2*len(sizes)
    toc = struct.pack('>4sI4s5I',b'PSAR',0x10004,b'zlib',toc_size,30,len(entries),65536,12)
    for key,index,length,offset in sorted(entries):
        toc += key+struct.pack('>I',index)+length.to_bytes(5,'big')+(toc_size+offset).to_bytes(5,'big')
    toc += struct.pack('>'+str(len(sizes))+'H',*sizes)
    blocks = [toc] + [block[i:i+262144] for block in blocks
                      for i in range(0,len(block),262144)]
    start = 32*(1+len(blocks))
    header = struct.pack('<4sIIIQ8s',b'DSAR',0x10003,len(blocks),start,sum(map(len,blocks)),b'PADDING*')
    payload = bytearray()
    offset = 0
    for block in blocks:
        payload.extend(bytes(-len(payload)%16))
        packed = pack_lz4(block)
        header += struct.pack('<QQIIB7s',offset,start+len(payload),len(block),len(packed),3,b'TUUUUUU')
        payload.extend(packed)
        offset += len(block)
    return header+payload


def main():
    parser = argparse.ArgumentParser(description='Build and verify a percentage mod from original game files')
    parser.add_argument('--game',type=Path,default=GAME)
    parser.add_argument('--percent',type=int,default=50,help='Increase over vanilla, e.g. 50 for 1.5x')
    parser.add_argument('--verify',action='store_true',help='Only verify an existing package')
    parser.add_argument('--title',action='store_true',help='Include the percentage in Korean and English No Return menu labels')
    args = parser.parse_args()
    pct = args.percent
    if pct<=0 or scaled(180,pct)>65535:
        parser.error('Invalid percentage or increase exceeds the supported file layout')
    original = load_game(args.game)
    folder = ROOT/'output'/f'plus_{pct}pct'/'v2'
    menus = None
    if args.title:
        from title_labels import build_labels
        menus = build_labels(args.game,pct)
        folder = folder/'with_title'
    suffix = '_title' if args.title else ''
    target = folder/f'NR_All_plus{pct}pct{suffix}_v2.psarc'
    from check_percent import verify
    if args.verify:
        verify(target,original,pct,menus)
    else:
        blob = package(transform(original,pct),menus)
        folder.mkdir(exist_ok=True,parents=True)
        if target.exists():
            check(target.read_bytes()==blob,'Existing package differs, keep it separate before rebuilding')
            verify(target,original,pct,menus)
        else:
            temp = target.with_suffix('.partial')
            with temp.open('xb') as f:
                f.write(blob)
            verify(temp,original,pct,menus)
            temp.rename(target)
    print(target)
    print('SHA256',hashlib.sha256(target.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
