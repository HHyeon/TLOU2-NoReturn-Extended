"""Optional 5-slot Assault HUD for Steam v1.6.10721.0105."""
import argparse
import hashlib
import struct
from pathlib import Path

from build_no_return import Archive
from check_percent import read_package, require
from no_return_percent import GAME, ROOT, d, package, q

RESOURCE = b'actor97/gui2-widgets.pak'
ORIGINAL = '4933ebb5e2ce568d896455ee236eca0442ef2671c04c6af0c7e1402dbda3f175'
WIDGET = '20a518dad9a92fff98ef72ff4d3e1f876ec7553be7ecfb63ef353a912e0f0b9d'
BASE, SIZE = 0x30fc08, 0x7c48
LIST = 0x1b8
FILENAME = 'NR_Assault_HUD_5slots.psarc'
BAR = b't2r-hud-rogue/t2r-hud-challenge-progress.widget'
ENEMY = b't2r-hud-rogue/t2r-hud-enemy-left.widget'
WIDTH, GAP = 58, 5.5


def digest(data):
    return hashlib.sha256(data).hexdigest()


def original(game):
    arc = Archive(game/'build/pc/main/common.psarc')
    index = {row[0]:i for i,row in enumerate(arc.items)}
    raw = arc.get(index[hashlib.md5(RESOURCE).digest()])
    require(digest(raw)==ORIGINAL and digest(raw[BASE:BASE+SIZE])==WIDGET,
            'unsupported UI archive')
    require(d(raw,BASE-32)==SIZE==d(raw,BASE+56),'wrong BO extent')
    return raw


def nodes(w):
    count = d(w,LIST+4)
    data, types, keys = struct.unpack_from('<QQQ',w,LIST+8)
    require(count in (34,36) and keys==0 and data==0x1d8,'node list header')
    require(w[types:types+count]==bytes([6])*count,'node list types')
    return list(struct.unpack_from('<'+str(count)+'Q',w,data))


def field(w, node, index):
    return q(w,node+8)+index*8


def string(w, node, index):
    p = q(w,field(w,node,index))
    return w[p:w.index(0,p)]


def number(w, node, index):
    return struct.unpack_from('<f',w,field(w,node,index))[0]


def make_widget(src):
    require(digest(src)==WIDGET,'unexpected Assault widget')
    old = nodes(src)
    dst = bytearray(src)

    # Reuse identical field-name hash tables. Do not move existing values.
    def free_keys(index, sibling, size):
        pos, other = old[index], old[sibling]
        start, shared = q(src,pos+24), q(src,other+24)
        require(d(src,pos+4)*8==size==d(src,other+4)*8,'key count')
        require(src[start:start+size]==src[shared:shared+size],'different keys')
        require(start+size==q(src,pos+8),'key boundary')
        refs = [i for i in range(0,SIZE,8) if start<=q(src,i)<start+size]
        require(refs==[pos+24],'unexpected reference to original key table')
        struct.pack_into('<Q',dst,pos+24,shared)
        return start

    space = free_keys(10,3,352)
    values = [free_keys(i,11,288) for i in (12,13)]
    require(space==0x2900 and values==[0x2ff8,0x3310],'unexpected spare regions')
    group = old[10]
    require(string(src,group,27)==b'wave-progress-group' and
            string(src,group,8)==b'RightToLeft' and number(src,group,15)==6,'group')
    require(string(src,old[16],27)==b'enemies-left-group','enemy group')
    # Grow the pointer array in place and relocate the type array.
    require(0x1d8+36*8<=old[0],'list overflow')
    dst[space:space+352] = bytes(352)
    dst[space:space+36] = bytes([6])*36
    struct.pack_into('<IQQ',dst,LIST+4,36,0x1d8,space)
    template = old[11]
    child = q(src,field(src,template,0))
    require(child==0x2f18 and d(src,child+4)==1 and d(src,child+60)==0,
            'unexpected child metadata')
    require(q(src,field(src,template,9))==child+88,'child metadata extent')
    added = []
    for i,v in enumerate(values):
        # Private 32-byte header, 88-byte nested properties and distinct GUID.
        new = space+40+120*i
        nested = new+32
        guid = space+280+33*i
        dst[new:new+32] = src[template:template+32]
        struct.pack_into('<Q',dst,new+8,v)
        dst[nested:nested+88] = src[child:child+88]
        for offset,relative in [(8,40),(16,48),(24,32),(40,56)]:
            require(q(src,child+offset)==child+relative,'nested link')
            struct.pack_into('<Q',dst,nested+offset,nested+relative)
        ident = hashlib.sha256(f'NRE/Assault/slot/{i+3}'.encode()).hexdigest()[:32].encode()
        require(ident not in src and guid+33<=space+352,'GUID storage')
        dst[guid:guid+33] = ident+b'\0'
        start = q(src,template+8)
        dst[v:v+288] = src[start:start+288]
        # The original widget interns identical indicator names across groups.
        for slot,value in [(0,nested),(9,guid),(19,q(src,field(src,old[20+i],19)))]:
            struct.pack_into('<Q',dst,v+slot*8,value)
        struct.pack_into('<f',dst,v+7*8,i+3)
        added.append(new)
    ordered = old[:14]+added+old[14:]
    struct.pack_into('<36Q',dst,0x1d8,*ordered)
    struct.pack_into('<f',dst,field(dst,group,15),GAP)
    for i,node in enumerate(ordered[11:16]):
        struct.pack_into('<f',dst,field(dst,node,27),WIDTH)
        struct.pack_into('<f',dst,field(dst,node,22),-WIDTH/2-(4-i)*(WIDTH+GAP))
    require(len(dst)==SIZE,'widget resized')
    return bytes(dst)


def decode(w):
    """Resolve the complete typed widget tree, ignoring offsets and padding."""
    def walk(at, kind):
        require(0<at<len(w) and w[at]==kind,'nested widget type')
        count, vals, types, keys = struct.unpack_from('<IQQQ',w,at+4)
        require(count<500 and max(vals+count*8,types+count,keys+count*8)<=len(w),
                'nested widget bounds')
        def value(t,p):
            if t in (5,6):
                return walk(q(w,p),t)
            if t==4:
                start = q(w,p)
                return w[start:w.index(0,start)] if start else None
            return d(w,p) if t in (1,2) else q(w,p)
        return [(q(w,keys+8*i) if keys else None, w[types+i],
                 value(w[types+i],vals+8*i)) for i in range(count)]
    return walk(q(w,32),6)


def verify(path, raw):
    archive = Archive(path)
    require(archive.get(0)==RESOURCE and len(archive.items)==2,'HUD-only archive')
    patched = archive.get(1)
    read_package(path,[],{RESOURCE:patched})
    require(len(patched)==len(raw) and patched[:BASE]==raw[:BASE] and
            patched[BASE+SIZE:]==raw[BASE+SIZE:],'non-Assault bytes changed')
    src, dst = (data[BASE:BASE+SIZE] for data in (raw,patched))
    old,new = nodes(src),nodes(dst)
    require(len(set(new))==36 and new[:14]+new[16:]==old,'original node order')
    require(dst[old[14]:]==src[old[14]:],'enemy, polyline or timer changes')
    require(dst==make_widget(src),'package differs from expected patch')
    a,b = decode(src),decode(dst)
    before,after = a[10][2],b[10][2]
    require(a[:10]==b[:10] and a[11:]==b[11:] and before[:10]==after[:10]
            and before[14:]==after[16:],'unrelated widget changed')
    for i in range(10,16):
        left,right = before[min(i,13)][2],after[i][2]
        allowed = [15] if i==10 else ([22,27] if i<=13 else [7,9,19,22,27])
        require(len(left)==len(right) and [j for j,(x,y) in enumerate(zip(left,right))
                if x!=y]==allowed,'unexpected wave property change')
    group = new[10]
    require(string(dst,group,27)==b'wave-progress-group','wave group')
    guid = string(dst,group,17)
    positions = []
    for i,node in enumerate(new[11:16]):
        require(number(dst,node,7)==i and string(dst,node,19)==f'progress-indicator{i}'.encode(),
                'slot index or name')
        require(string(dst,node,21)==guid and string(dst,node,31)==BAR,'wave parent or template')
        require(number(dst,node,27)==WIDTH,'slot width')
        positions.append(number(dst,node,22))
    require(len({string(dst,n,9) for n in new[11:16]})==5,'duplicate GUID')
    require(positions[0]-WIDTH/2==-312 and positions[-1]+WIDTH/2==0,'total width')
    require(all(y-x==WIDTH+number(dst,group,15) for x,y in zip(positions,positions[1:])),
            'indicator spacing')
    for i,node in enumerate(new[19:29]):
        require(string(dst,node,31)==ENEMY and string(dst,node,21)==string(dst,new[18],17)
                and string(dst,node,19)==f'progress-indicator{i}'.encode(),'enemy counter')
    print('Assault: 5 slots, centers',positions,'enemy counters: 10, widget size:',len(dst))
    print(path,digest(path.read_bytes()))


def build_hud(raw):
    updated = raw[:BASE]+make_widget(raw[BASE:BASE+SIZE])+raw[BASE+SIZE:]
    return package({},{RESOURCE:updated})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path,default=GAME)
    parser.add_argument('--verify',type=Path)
    args = parser.parse_args()
    raw = original(args.game)
    if args.verify:
        verify(args.verify,raw)
        return
    out = ROOT/'output'/'hud-5slots'/FILENAME
    out.parent.mkdir(exist_ok=True,parents=True)
    if not out.exists():
        blob = build_hud(raw)
        tmp = out.with_suffix('.partial')
        with tmp.open('xb') as stream:
            stream.write(blob)
        verify(tmp,raw)
        tmp.rename(out)
    verify(out,raw)


if __name__=='__main__':
    main()
