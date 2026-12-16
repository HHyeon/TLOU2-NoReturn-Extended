"""Independent checks for the combined No Return package, including each map copy."""
import hashlib
import struct
from decimal import Decimal, ROUND_HALF_UP
from build_no_return import Archive
from verify_no_return import evaluate


def require(ok, why):
    if not ok:
        raise ValueError('Verification failed: '+why)


def read_package(path, expected, menus=None):
    a = Archive(path)
    names = {f'bin/dc1/ss-rogue/{s}.bin'.encode():s for s in expected}
    require(not any(path.startswith(b'dc1/') for path in a.get(0).split(b'\0')),
            'missing bin/ mount prefix in standalone mod')
    if menus:
        names.update({key:key for key in menus})
    require(a.get(0).split(b'\0') == sorted(names), 'file list')
    require(len(a.items)==1+len(names) and a.items==sorted(a.items), 'index')
    require(all(b[4]==3 and b[1]%16==0 and 0<b[2]<=262144 for b in a.blocks), 'DSAR blocks')
    require(all(x[0]+x[2]==y[0] for x,y in zip(a.blocks,a.blocks[1:])), 'DSAR continuity')
    require(a.blocks[-1][1]+a.blocks[-1][3]==path.stat().st_size, 'file length')
    entries = {key:i for i,(key,_,_) in enumerate(a.items)}
    out = {}
    offset = len(a.toc)
    chunk = 0
    for name in [None]+sorted(names):
        i = 0 if name is None else entries[hashlib.md5(name).digest()]
        _,size,addr = a.items[i]
        require(addr==offset and addr in a.starts, 'data offset')
        require(struct.unpack_from('>I',a.toc,48+30*i)[0]==chunk, 'PSARC chunk index')
        for k in range(0,size,65536):
            count = struct.unpack_from('>H',a.toc,32+30*len(a.items)+2*chunk)[0] or 65536
            require(count==min(65536,size-k), 'PSARC chunk size')
            chunk += 1
        offset += size
        if name:
            out[names[name]] = a.get(i)
    require(offset==struct.unpack_from('<Q',path.read_bytes(),16)[0], 'uncompressed size')
    for key, data in (menus or {}).items():
        require(out.pop(key)==data, 'menu contents')
    return out


def verify(path,original,pct,menus=None):
    require(__debug__, 'use Python without optimization for branch tests')
    def scale(n):
        return int((Decimal(n)*(100+pct)/100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    def word(data,i):
        return int.from_bytes(data[i:i+4],'little')
    def ptr(data,i):
        return int.from_bytes(data[i:i+8],'little')
    def fields(name,changes):
        expected = bytearray(original[name])
        for offset,fmt,n in changes:
            require(struct.unpack_from(fmt,expected,offset)[0]==n, name+' baseline')
            struct.pack_into(fmt,expected,offset,scale(n))
        require(expected==loaded[name],name+' changed outside the intended fields')

    loaded = read_package(path,original,menus)
    for name,first,values,target in [
            ('ss-survival-manager',0xafd2,[90,105,120,135,150,180],0x26e6fe46943bbc7e),
            ('ss-prep-defense-manager',0x4132,[15,20,25,30,35,40],0xc75d966632533f17)]:
        fields(name,[(first+128*k,'<H',v) for k,v in enumerate(values)])
        for level,n in enumerate(values,1):
            require(evaluate(loaded[name],first-74,level,target)==scale(n),name+' assignment')
        print(name,[scale(n) for n in values])
    siege = 'ss-siege-manager'
    changes = [(0x5448,'<I',180)]
    for k,n in enumerate([150,140,130,120,120]):
        start = 0x10e8+192*k
        require(word(loaded[siege],start+32)==(k+1)*65536+0x10c, 'Capture intensity')
        for index,v in [(9,n),(17,k+3)]:
            changes.append((start+index*8+2,'<H',v))
    fields(siege,changes)
    fields('rogue-random-generator-defines',[(pos,'<I',v) for pos,v in
                                           [(2176,6),(2180,9),(2224,16),(2228,20)]])
    print('Capture: timer, currency, parts and supplements OK')

    name = 'wave-manager-definitions'
    old, new = original[name], loaded[name]
    end, expanded = word(old,8),word(new,8)
    require(expanded==word(new,12) and expanded%8==0, 'DC boundary')
    bits = new[expanded+4:]
    require(len(bits)==word(new,expanded)==(expanded+63)//64,'DC pointer bitmap size')
    require(bits==old[end+4:].ljust(len(bits),b'\0'),'DC pointer flags')
    for slot in range(0,expanded,8):
        if bits[slot//64] & (1 << (slot//8%8)):
            require(0<ptr(new,slot)<expanded,'DC pointer out of range')
    restored = bytearray(new[:end])
    restored[8:16] = old[8:16]
    for pos in [0x9c0,0x1178,0x1210,0x1390,0x15b0,0x16b0,0x1880,
                0x2ed8,0x32e8,0x3a58,0x3d00,0x3e18,0x3ef8,0x4040]:
        require(word(old,pos+12)==3 and word(new,pos+12)==scale(3),'Assault wave count')
        restored[pos+12:pos+16] = old[pos+12:pos+16]
    print('Assault: 14 records, waves =',scale(3))
    ranges = {}
    visited = 0
    for root in [0x1a50,0x3cb8,0xd860,0x1c80,0x3bf8,0xc690,0x1c28,0x3bb0,0xd728]:
        for level in range(6):
            variants = ptr(new,ptr(new,root)+24*level+8)
            for idx in range(3):
                visited += 1
                descriptor = ptr(new,ptr(new,variants)+8*idx)
                prev,now = ptr(old,descriptor),ptr(new,descriptor)
                n,m = word(old,descriptor+8),word(new,descriptor+8)
                require(m==scale(n) and n in range(4,10),'Capture roster count')
                rows = [old[j:j+16] for j in range(prev,prev+n*16,16)]
                require(new[now:now+16*n]==b''.join(rows),'Original enemies missing')
                for j in range(now+n*16,now+m*16,16):
                    require(new[j:j+16] in rows,'Added NPC outside original roster')
                if n!=m:
                    ranges[descriptor] = (now,now+16*m)
                restored[descriptor:descriptor+12] = old[descriptor:descriptor+12]
    pos = end
    for start,stop in sorted(ranges.values()):
        require(start==pos,'Roster overlap or gap')
        pos = stop
    require(visited==162 and pos==expanded and restored==old[:end], 'Unexpected DC changes')
    print('Capture: 162 selections checked, roster sizes =',[scale(n) for n in range(4,10)])
