"""Build No Return labels for a standalone menu archive or a combined mod."""
import hashlib
import struct
from bisect import bisect_right
from build_no_return import Archive


# MENU_ROGUE_ENTER, MENU_CATEGORY_ROGUE, MENU_MSG_TITLE_ROGUE
KEYS = {0xd6d205fa24fc09ae, 0xb62dbd3695a67c6e, 0x8a15dd9da791934c}
LANGUAGES = {
    b'text2/kor.common': ('노 리턴','54b8e21b61a218dd8003e7f4b5d06208d28a44c17af508ab8127e743d9e94e11'),
    b'text2/eng.common': ('NO RETURN','d89c2a45f0f00a54d67b72e5721b76e001a33e719adb744701a9c51c750c9f17'),
}


def parse(raw):
    count, = struct.unpack_from('<I',raw)
    start = 4 + count*16
    entries = list(struct.iter_unpack('<QQ',raw[4:start]))
    strings = {}
    for key,offset in entries:
        pos = start+offset
        strings[key] = raw[pos:raw.index(b'\0',pos)]
    if len(strings)!=count:
        raise ValueError('Duplicate text keys')
    return start,entries,strings


def label(raw,title,pct):
    start, entries, before = parse(raw)
    title = title.encode()
    suffix = f' +{pct}%'.encode()
    if any(before.get(key)!=title for key in KEYS):
        raise ValueError('Unexpected No Return title')
    points = sorted(offset+len(title) for key,offset in entries if key in KEYS)
    patched = bytearray(raw)
    for offset in reversed(points):
        patched[start+offset:start+offset] = suffix
    for i,(_,offset) in enumerate(entries):
        shifted = offset + bisect_right(points,offset)*len(suffix)
        struct.pack_into('<Q',patched,12+16*i,shifted)
    _,_,after = parse(patched)
    expected = dict(before)
    expected.update({key:title+suffix for key in KEYS})
    if after!=expected:
        raise ValueError('Unexpected text changes')
    print((title+suffix).decode(),len(after),'entries checked, 3 updated')
    return bytes(patched)


def build_labels(game,pct):
    archive = Archive(game/'build/pc/main/core.psarc')
    index = {row[0]:i for i,row in enumerate(archive.items)}
    output = {}
    for name,(title,digest) in LANGUAGES.items():
        raw = archive.get(index[hashlib.md5(name).digest()])
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError('Unsupported text table: '+name.decode())
        output[name] = label(raw,title,pct)
    return output


def main():
    import argparse
    from pathlib import Path
    from no_return_percent import GAME, ROOT, package
    from check_percent import read_package, require

    parser = argparse.ArgumentParser(description='Standalone No Return menu labels')
    parser.add_argument('--percent',type=int,default=50)
    parser.add_argument('--verify',type=Path)
    args = parser.parse_args()
    require(args.percent > 0, 'positive percentage required')
    labels = build_labels(GAME,args.percent)
    def verify(path):
        require(read_package(path,[],labels)=={}, 'unexpected gameplay files')
        print(path, hashlib.sha256(path.read_bytes()).hexdigest())
    if args.verify:
        verify(args.verify)
        return
    folder = ROOT/'output'/f'plus_{args.percent}pct'/'title_only'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f'NR_Title_plus{args.percent}pct.psarc'
    blob = package({},labels)
    if path.exists():
        require(path.read_bytes()==blob,'existing title archive differs')
    else:
        tmp = path.with_suffix('.partial')
        with tmp.open('xb') as stream:
            stream.write(blob)
        verify(tmp)
        tmp.rename(path)
    verify(path)


if __name__=='__main__':
    main()
